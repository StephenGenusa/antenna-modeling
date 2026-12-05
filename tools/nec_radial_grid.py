#!/usr/bin/env python3
"""Precomputed NEC-2 grid of ELEVATED radial-system feed-point impedance.

WHY A GRID
  Same pattern as tools/nec_grid.py: sweep offline, ship a table, interpolate at
  runtime. PyNEC is then needed only to regenerate, so the designer stays offline
  and fast.

WHY NEC IS ALLOWED HERE, WHEN THE PACKAGE FORBIDS IT ON GROUND SYSTEMS
  The blanket rule came from N6LF's warning that NEC-2 "do[es] not properly model
  the ground-antenna interaction". Measured after rebuilding PyNEC with necpp's
  Sommerfeld fixes (see tools/pynec_pin.py), the rule is too broad -- the failure
  is specific to wires ON or IN the ground, which is the documented NEC-2
  limitation (NEC-3 added buried wires), not to elevated ones:

      ELEVATED  vs N6LF Pt3 Table 1:  mean 0.8 ohm, worst 1.2 ohm
      ON GROUND vs the same table:    mean 21.1 ohm, worst 92.9 ohm

  A 26x gap. So: elevated is gridded here; on-ground is NOT, and comes from
  measured tables and the Abbott divider instead.

  THE PIN IS NOT OPTIONAL. On PyPI's PyNEC 2.3.4 the elevated numbers are wrong
  by 2-16 ohm, worst at the low heights this package cares about. Regeneration
  refuses to run unless tools/pynec_pin.py confirms the fixed library.

RUN
  .venv/bin/python tools/nec_radial_grid.py --stepped        (round 4 geometry, ~35 min)
  .venv/bin/python tools/nec_radial_grid.py --regen [--quick] (the pre-round-4 path)
"""
import argparse, json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "nec_radial_grid.json")
sys.path.insert(0, HERE)
import configurations as cfg

BANDS = {"80m": 3.75, "40m": 7.15, "20m": 14.15, "15m": 21.2, "10m": 28.4}
COUNTS = (1, 2, 4, 8, 16, 32)
LEN_LAMBDA = (0.05, 0.08, 0.11, 0.14, 0.17, 0.20, 0.23, 0.25, 0.26, 0.28, 0.30)
# Height axis, LOG-WEIGHTED TOWARD THE GROUND. The first cut used
# (0.002, 0.005, 0.010, 0.020, ...) and validation caught it immediately: N6LF's
# 6 in and 12 in points BOTH snapped to 0.005, because the knee is at ~0.004 and
# 5.0 of his 5.9 dB is bought below it. Two grid points across the steepest part
# of the curve is not a grid, it is a guess. Resolution follows the physics.
H_LAMBDA = (0.0005, 0.001, 0.002, 0.003, 0.004, 0.006, 0.008,
            0.012, 0.020, 0.030, 0.045, 0.060, 0.080)
SOILS = {"poor": (0.001, 5.0), "average": (0.005, 13.0), "good": (0.015, 30.0)}

# WHIP HEIGHT IS AN AXIS, and the evidence for that is measured, not assumed.
# Applying the FULL-SIZE whip's radial penalty to a short one errs by:
#     20.6 ft (0.60 x l/4)  -0.35 dB
#     12.0 ft (0.35 x l/4)  -0.72 dB
# Systematic, always in the same direction -- it UNDERSTATES how much a short
# whip gains from its ground system, which is precisely the bias N6LF warns
# about, and it lands on Configuration B (80 m and 40 m, where the whip can
# never reach a quarter wave).
#
# Three points, not six: the error is smooth and monotonic in whip length, so
# three capture it and the grid stays a one-evening job rather than a two-day
# one. As fractions of the FREE-SPACE quarter wave, which is the radiator the
# validation experiments used -- NOT 234/f, which is the resonant ELEMENT
# formula and 4% shorter (that mix-up was worth 3.7 ohm of grid error once).
WHIP_FRACTIONS = (1.00, 0.60, 0.35, 0.25, 0.15)   # 0.25, 0.15 added 2026-10-04 (add_whips)
WIRE_R_M = 0.001          # radial wire radius; ALSO the whip radius of the pre-2026-10-19 grid
SEGS_PER_WIRE = 25

# THE WHIP (designer round 4, 2026-10-19; diagnosis 2026-10-18 RC-1, owner decision 1(a)).
# Until this date the vertical was a UNIFORM 1 mm wire. The coil is sized from this grid's
# X, and X depends on the whip's radius: the owner's 14-section 20 -> 6 mm whip needs
# 32-40 uH on 80 m where the 1 mm wire needed 48-56. The grid now uses the SAME stepped
# whip as the sweep engine and the perfect-ground table (tools/nec_grid.py):
# sweep/models.whip_sections, collapsed from the top, at the sweep's 0.5 ft segments
# (thickest section: segment/radius = 15, inside the thin-wire kernel's range).
# A node LONGER than the whip (25 ft: 40 m at 1.0 x λ/4, 80 m at 0.6 and 1.0) cannot be
# this whip; it stays the uniform 1 mm wire, recomputed, and is labelled per node in the
# meta. The designer never reads those nodes (it uses only nodes inside the perfect-ground
# table's 4-25 ft), but group 27 of verify_tables validates the 40 m 1.0 node against
# N6LF's measurement, which was made on HIS antenna, not on this whip.
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "sweep"))
import models as SM                                   # sweep/models.py: ONE whip builder
WHIP_SEG_FT = 0.5                                     # sweep/models.Antenna.seg_ft
FT = 0.3048


def whip_wires(vert_ft):
    """[(length_m, radius_m, nseg)] from the base up, and the geometry label."""
    if vert_ft <= SM.WHIP_MAX_FT + 1e-9:
        return ([(L, r, max(1, round(L / (WHIP_SEG_FT * FT))))
                 for L, r in SM.whip_sections(vert_ft, "stepped", WHIP_SEG_FT)], "stepped")
    return [(vert_ft * FT, WIRE_R_M, SEGS_PER_WIRE)], "uniform1mm"


def _build(n, rad_ft, h_ft, vert_ft, f_mhz, soil, nseg=SEGS_PER_WIRE, whip="stepped"):
    """soil = (sigma, eps_r), or None for the perfect-ground (AGT) twin.
    whip = "stepped" (the owner's whip where it fits, see whip_wires) or "uniform1mm"
    (the pre-2026-10-19 geometry, kept for the regression check)."""
    from PyNEC import nec_context
    H = h_ft * FT
    ctx = nec_context()
    g = ctx.get_geometry()
    if whip == "uniform1mm":
        wires = [(vert_ft * FT, WIRE_R_M, nseg)]
    else:
        wires = whip_wires(vert_ft)[0]
    z, tag = H, 1
    for L, r, ns in wires:
        g.wire(tag, ns, 0, 0, z, 0, 0, z + L, r, 1, 1)
        z += L
        tag += 1
    for k in range(n):
        a = 2 * math.pi * k / n
        g.wire(tag, nseg, 0, 0, H,
               rad_ft * FT * math.cos(a), rad_ft * FT * math.sin(a), H, WIRE_R_M, 1, 1)
        tag += 1
    ctx.geometry_complete(0)
    if soil is None:
        ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        ctx.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f_mhz, 0)
    return ctx


def feed_impedance(n, rad_ft, h_ft, vert_ft, f_mhz, sigma, er, nseg=SEGS_PER_WIRE, whip="stepped"):
    ctx = _build(n, rad_ft, h_ft, vert_ft, f_mhz, (sigma, er), nseg, whip)
    ctx.xq_card(0)
    z = ctx.get_input_parameters(0).get_impedance()[0]
    return z.real, z.imag


def agt_twin(n, rad_ft, h_ft, vert_ft, f_mhz, nseg=SEGS_PER_WIRE, whip="stepped"):
    """Average Gain Test of the SAME geometry over perfect ground, lossless: the hemisphere
    integral of G / 4π from a 1° x 5° pattern (sweep/models.integrate_pattern). 1 for a
    numerically sound model; the grid's R is corrected as R x AGT, as the sweep engine does."""
    import numpy as np
    ctx = _build(n, rad_ft, h_ft, vert_ft, f_mhz, None, nseg, whip)
    ctx.rp_card(0, SM.N_TH, SM.N_PH, 0, 0, 0, 0, 0.0, 0.0, SM.D_TH, SM.D_PH, 0, 0)
    G = np.array(ctx.get_radiation_pattern(0).get_gain(), dtype=float)
    if G.shape == (SM.N_PH, SM.N_TH):
        G = G.T
    return float(SM.integrate_pattern(np.maximum(G, -999.0)))


def regen(quick=False):
    import pynec_pin
    if not pynec_pin.check(verbose=True):
        raise SystemExit("\nREFUSING to regenerate: PyNEC is not the fixed build.\n"
                         "See the rebuild recipe in tools/pynec_pin.py.\n")
    counts = (4, 16) if quick else COUNTS
    whips = (1.0,) if quick else WHIP_FRACTIONS
    lens = LEN_LAMBDA[::3] if quick else LEN_LAMBDA
    hs = H_LAMBDA[::3] if quick else H_LAMBDA
    soils = {"average": SOILS["average"]} if quick else SOILS

    total = len(BANDS) * len(counts) * len(lens) * len(hs) * len(soils) * len(whips)
    print(f"\n{total} grid points\n")
    grid, t0, done, failed = {}, time.time(), 0, 0
    for bid, f in BANDS.items():
        lam = cfg.wavelength_ft(f)
        vert_full = 984.0 / 4 / f          # free-space quarter wave, per the note above
        for sname, (sig, er) in soils.items():
            for wf in whips:
              vert = vert_full * wf
              for n in counts:
                for Ll in lens:
                    for hl in hs:
                        key = f"{bid}|{sname}|{wf}|{n}|{Ll}|{hl}"
                        try:
                            r, x = feed_impedance(n, Ll * lam, hl * lam, vert, f, sig, er, whip="uniform1mm")
                            grid[key] = [round(r, 3), round(x, 3)]
                        except Exception:
                            failed += 1
                        done += 1
                        if done % 250 == 0:
                            el = time.time() - t0
                            print(f"  {done}/{total}  {el:6.0f}s elapsed, "
                                  f"{el/done*(total-done):6.0f}s left, {failed} failed")
    meta = {
        "engine": "NEC-2 via PyNEC, rebuilt from necpp HEAD (Sommerfeld GN2 fixes #130)",
        "ground": "Sommerfeld-Norton (GN 2), real soil",
        "allowed_use": "ELEVATED radial systems only. Validated 0.8 ohm mean against "
                       "N6LF QEX 2009 Pt3 Table 1. NEC-2 is excluded on the ground, "
                       "where the same comparison gives 21.1 ohm mean, 92.9 ohm worst.",
        "x_precision": "R is validated; X is not -- modelled X ran +27.9 against a "
                       "measured +6.4 at 6 in. Quote R, and the SIGN of X only.",
        "counts": list(counts), "len_lambda": list(lens), "h_lambda": list(hs),
        "whip_fractions": list(whips),
        "whip_note": "fraction of the FREE-SPACE quarter wave (984/4f). Key order: band|soil|whip|count|len_lambda|h_lambda",
        "soils": {k: list(v) for k, v in soils.items()},
        "bands": BANDS, "wire_radius_m": WIRE_R_M, "segs_per_wire": SEGS_PER_WIRE,
        "points": len(grid), "failed": failed, "quick": quick,
    }
    json.dump({"meta": meta, "grid": grid}, open(OUT, "w"), indent=0)
    print(f"\nwrote {OUT}  ({len(grid)} points, {failed} failed, "
          f"{time.time()-t0:.0f}s)")


# Added 2026-10-04 (designer round 3; review of round 2, NR2-3/NR2-4). Below the
# lowest node (0.35 x λ/4) the designer had to EXTRAPOLATE a short whip's
# impedance from the 0.35 cell, and on 80 m 0.6 x λ/4 is off the perfect-ground
# table, so 80 m had a single usable node. The review measured the extrapolation
# reading |X| 7-19 % low against direct NEC. Two nodes are added at the SAME
# geometry, soil, count, length and height axes, so every existing point is
# untouched and only new keys are written.
ADDED_WHIPS = (0.25, 0.15)


def _one(job):
    bid, f, sn, wf, n, Ll, hl, sig, er = job
    lam = cfg.wavelength_ft(f)
    try:
        r, x = feed_impedance(n, Ll * lam, hl * lam, 984.0 / 4 / f * wf, f, sig, er, whip="uniform1mm")
        return f"{bid}|{sn}|{wf}|{n}|{Ll}|{hl}", [round(r, 3), round(x, 3)]
    except Exception:
        return f"{bid}|{sn}|{wf}|{n}|{Ll}|{hl}", None


def add_whips(new=ADDED_WHIPS, workers=16):
    import multiprocessing as mp
    import pynec_pin
    if not pynec_pin.check(verbose=True):
        raise SystemExit("\nREFUSING: PyNEC is not the fixed build (tools/pynec_pin.py).\n")
    d = json.load(open(OUT))
    G, GM = d["grid"], d["meta"]
    if os.path.exists(OUT + ".partial"):           # resume a checkpoint
        G.update(json.load(open(OUT + ".partial"))["grid"])
    soils = GM["soils"]
    todo = [(bid, f, sn, wf, n, Ll, hl, soils[sn][0], soils[sn][1])
            for bid, f in BANDS.items() for sn in soils for wf in new
            for n in GM["counts"] for Ll in GM["len_lambda"] for hl in GM["h_lambda"]
            if f"{bid}|{sn}|{wf}|{n}|{Ll}|{hl}" not in G]
    print(f"\n{len(todo)} new grid points (whips {new}), {workers} workers\n", flush=True)
    t0, failed = time.time(), 0
    with mp.Pool(workers) as pool:
        for i, (key, val) in enumerate(pool.imap_unordered(_one, todo, chunksize=8), 1):
            if val is None:
                failed += 1
            else:
                G[key] = val
            if i % 1000 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(todo)}  {el:6.0f}s, {el/i*(len(todo)-i):6.0f}s left, {failed} failed",
                      flush=True)
                json.dump({"meta": GM, "grid": G}, open(OUT + ".partial", "w"), indent=0)
    GM["whip_fractions"] = sorted(set(GM["whip_fractions"]) | set(new), reverse=True)
    GM["points"] = len(G)
    GM["failed"] = GM.get("failed", 0) + failed
    GM["whips_added"] = {"fractions": list(new), "date": "2026-10-04",
                         "why": "designer round 3: nodes below 0.35 x λ/4 (NR2-3, NR2-4)"}
    json.dump({"meta": GM, "grid": G}, open(OUT, "w"), indent=0)
    if os.path.exists(OUT + ".partial"):
        os.remove(OUT + ".partial")
    print(f"\nwrote {OUT}  ({len(G)} points, {failed} failed, {time.time()-t0:.0f}s)")


# ==================================================== round 4: the owner's whip (2026-10-19)
def _job4(job):
    """One (band, whip, count, len, height): Z over each soil, and the AGT twin once (the
    twin is over perfect ground, so it does not depend on the soil)."""
    bid, f, wf, n, Ll, hl, soils = job
    lam = cfg.wavelength_ft(f)
    vert = 984.0 / 4 / f * wf
    out = {}
    try:
        agt = agt_twin(n, Ll * lam, hl * lam, vert, f)
    except Exception:
        agt = None
    for sn, (sig, er) in soils.items():
        try:
            r, x = feed_impedance(n, Ll * lam, hl * lam, vert, f, sig, er)
            out[f"{bid}|{sn}|{wf}|{n}|{Ll}|{hl}"] = [round(r, 3), round(x, 3)]
        except Exception:
            out[f"{bid}|{sn}|{wf}|{n}|{Ll}|{hl}"] = None
    return f"{bid}|{wf}|{n}|{Ll}|{hl}", agt, out


def regen_stepped(workers=22, quick=False):
    """Regenerate EVERY point with the owner's stepped whip (whip_wires), plus the AGT of
    every geometry. Checkpoints to OUT.partial; resumes from it."""
    import multiprocessing as mp
    import pynec_pin
    if not pynec_pin.check(verbose=True):
        raise SystemExit("\nREFUSING: PyNEC is not the fixed build (tools/pynec_pin.py).\n")
    part = OUT + ".partial"
    G, A = {}, {}
    if os.path.exists(part):
        d = json.load(open(part)); G, A = d["grid"], d["agt"]
    counts = (4,) if quick else COUNTS
    todo = [(bid, f, wf, n, Ll, hl, SOILS)
            for bid, f in BANDS.items() for wf in WHIP_FRACTIONS for n in counts
            for Ll in LEN_LAMBDA for hl in H_LAMBDA
            if f"{bid}|{wf}|{n}|{Ll}|{hl}" not in A]
    total = len(todo)
    print(f"\n{total} geometries x {len(SOILS)} soils + AGT twin, {workers} workers\n", flush=True)
    t0, failed = time.time(), 0
    with mp.Pool(workers) as pool:
        for i, (gk, agt, cells) in enumerate(pool.imap_unordered(_job4, todo, chunksize=4), 1):
            A[gk] = agt
            for k, v in cells.items():
                if v is None:
                    failed += 1
                else:
                    G[k] = v
            if i % 500 == 0 or i == total:
                el = time.time() - t0
                print(f"  {i}/{total}  {el:6.0f}s, {el/i*(total-i):6.0f}s left, {failed} failed",
                      flush=True)
                json.dump({"grid": G, "agt": A}, open(part, "w"), indent=0)
    whip_geom = {bid: {str(wf): whip_wires(984.0 / 4 / f * wf)[1] for wf in WHIP_FRACTIONS}
                 for bid, f in BANDS.items()}
    meta = {
        "engine": "NEC-2 via PyNEC, rebuilt from necpp HEAD (Sommerfeld GN2 fixes #130)",
        "ground": "Sommerfeld-Norton (GN 2), real soil",
        "allowed_use": "ELEVATED radial systems only. Validated 0.8 ohm mean against "
                       "N6LF QEX 2009 Pt3 Table 1. NEC-2 is excluded on the ground, where the "
                       "same comparison gives 21.1 ohm mean, 92.9 ohm worst.",
        "x_precision": "R is validated against measurement; X is not -- modelled X ran +27.9 "
                       "against a measured +6.4 at 6 in. Since 2026-10-19 the whip is the "
                       "owner's stepped whip, so X is no longer the 1 mm wire's; its NEC-2 "
                       "stepped-radius uncertainty is in tools/nec_grid.json (x_uncertainty).",
        "counts": list(counts), "len_lambda": list(LEN_LAMBDA), "h_lambda": list(H_LAMBDA),
        "whip_fractions": list(WHIP_FRACTIONS),
        "whip_note": "fraction of the FREE-SPACE quarter wave (984/4f). Key order: "
                     "band|soil|whip|count|len_lambda|h_lambda",
        "whip": "sweep/models.whip_sections: 14 sections, 20 -> 6 mm, 300/14 in each, collapsed "
                "from the top, 0.5 ft segments; nodes longer than the 25 ft whip are a uniform "
                "1 mm wire (whip_geometry)",
        "whip_geometry": whip_geom, "whip_seg_ft": WHIP_SEG_FT,
        "agt": "R x AGT is the corrected R (sweep/models.agt convention); agt[band|whip|count|"
               "len|h] is the lossless perfect-ground twin's hemisphere-integrated gain / 4π",
        "soils": {k: list(v) for k, v in SOILS.items()},
        "bands": BANDS, "wire_radius_m": WIRE_R_M, "segs_per_wire": SEGS_PER_WIRE,
        "points": len(G), "failed": failed, "quick": quick,
        "regenerated": {"date": "2026-10-19", "seconds": round(time.time() - t0),
                        "why": "designer round 4: the owner's stepped whip (diagnosis RC-1)"},
    }
    json.dump({"meta": meta, "grid": G, "agt": A}, open(OUT, "w"), indent=0)
    if os.path.exists(part):
        os.remove(part)
    print(f"\nwrote {OUT}  ({len(G)} points, {failed} failed, {time.time()-t0:.0f}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regen", action="store_true")
    ap.add_argument("--quick", action="store_true", help="coarse grid, for a smoke test")
    ap.add_argument("--stepped", action="store_true",
                    help="round 4: regenerate everything with the owner's stepped whip, plus AGT")
    ap.add_argument("--add-whips", action="store_true",
                    help="add the whip nodes in ADDED_WHIPS without touching existing points")
    a = ap.parse_args()
    if a.stepped:
        regen_stepped(quick=a.quick)
    elif a.add_whips:
        add_whips()
    elif a.regen:
        regen(a.quick)
    else:
        d = json.load(open(OUT))
        print(json.dumps(d["meta"], indent=2))
