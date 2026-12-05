#!/usr/bin/env python3
"""Precompute the NEC-2 whip grid and cache it, so a normal build needs no PyNEC.

WHAT IS IN THE CACHE, AND WHAT MAY BE DONE WITH IT
  Feed-point R and X of a vertical whip over PERFECTLY CONDUCTING GROUND, plus
  the resonant length per band. That is the entire allowed use of NEC-2 in this
  package (tools/nec_model.py, and Appendix D.3 of the reference document): no
  soil model is involved, so N6LF's objection -- that NEC-2 "do[es] not properly
  model the ground-antenna interaction" -- does not apply.

  Since 2026-10-19 (designer round 4) the whip is THE OWNER'S STEPPED WHIP
  (sweep/models.whip_sections: 14 sections, 20 -> 6 mm), the same whip the elevated
  grid models. Before, it was a uniform 4 mm wire, whose X magnitude moved 60% over
  a 16:1 radius sweep and so could only be quoted for its sign. R is stored
  AGT-corrected (R x AGT); X carries the stepped-radius uncertainty measured at
  regeneration (x_uncertainty, x_precision). Neither is validated against a
  measurement of the owner's whip.

  Nothing here may be attached to a ground-system quantity. That is enforced
  mechanically in tools/export_designer_data.py (guard_nec_boundary), not by
  this comment.

REGENERATE
  .venv/bin/python tools/nec_grid.py --regen        (needs PyNEC, a few minutes)
  The cache is tools/nec_grid.json and is committed so a normal build is offline.
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "nec_grid.json")
sys.path.insert(0, HERE)

import configurations as cfg

# Spec 3.2: 40/20/15/10 m, plus 80 m for Configuration B.
GRID_BANDS = [("80m", 3.75), ("40m", 7.15), ("20m", 14.15),
              ("15m", 21.2), ("10m", 28.4)]
L_MIN, L_MAX, L_STEP = 4.0, 25.0, 0.25   # 25 ft: the slider reaches it, so the grid must too


def lengths():
    n = int(round((L_MAX - L_MIN) / L_STEP))
    return [round(L_MIN + i * L_STEP, 4) for i in range(n + 1)]


def regenerate():
    """Run PyNEC over the grid with the OWNER'S STEPPED WHIP (round 4, 2026-10-19).

    Geometry: sweep/models.whip_sections -- 14 sections, 20 -> 6 mm, collapsed from the top
    -- at 0.5 ft segments, bonded at z = 0 to a perfectly conducting ground. This is the
    SAME whip, built by the same function (nec_radial_grid.whip_wires), as the elevated
    grid, so the designer's two impedance paths describe one antenna (diagnosis RC-1: the
    old tables were a 4 mm and a 1 mm uniform wire, and the coil reactance jumped 36 %
    between them).

    Per point, the three numerical checks of recurring mistake #9:
      AGT   the hemisphere integral of G/4π over perfect ground (lossless, so 1 for a
            sound model). R is stored raw AND corrected (R x AGT, the sweep convention);
            the corrected R is what the designer uses.
      SEGMENTATION  the same whip at 0.35 ft (thickest section: segment/radius 10.7, still
            inside the thin-wire kernel; finer than that the 10 mm section leaves it).
      CROSS-CHECK   a uniform wire of the whip's length-weighted geometric-mean radius
            (the equivalent-radius idea behind the Leeson correction, which NEC-2 does not
            apply), whose AGT is 1.000. NEC-2 against NEC-2: a consistency check (#10).
    The floating-monopole guard (|X| > 5000 Ω on a whip > 0.1 λ) is kept from nec_model."""
    import math
    import numpy as np
    import nec_model as nm
    import nec_radial_grid as nrg
    from PyNEC import nec_context
    SM = nrg.SM
    nm.validate()                       # the engine still reproduces the ARRL 36.6 anchor
    FT = 0.3048

    def wires(h_ft, seg_ft, equiv=False):
        secs = SM.whip_sections(h_ft, "stepped", seg_ft)
        if equiv:
            tot = sum(L for L, _ in secs)
            req = math.exp(sum(L * math.log(r) for L, r in secs) / tot)
            return [(tot, req, max(1, round(tot / (seg_ft * FT))))], req
        return [(L, r, max(1, round(L / (seg_ft * FT)))) for L, r in secs], None

    def run(f, h_ft, seg_ft=nrg.WHIP_SEG_FT, equiv=False, pattern=True):
        ws, req = wires(h_ft, seg_ft, equiv)
        assert sum(L for L, _, _ in ws) > 0
        c = nec_context(); g = c.get_geometry(); z = 0.0       # MUST start at exactly z = 0
        for t, (L, r, ns) in enumerate(ws, 1):
            g.wire(t, ns, 0, 0, z, 0, 0, z + L, r, 1, 1); z += L
        c.geometry_complete(1)
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
        c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
        c.fr_card(0, 1, f, 0)
        agt = None
        if pattern:
            c.rp_card(0, SM.N_TH, SM.N_PH, 0, 0, 0, 0, 0.0, 0.0, SM.D_TH, SM.D_PH, 0, 0)
            G = np.array(c.get_radiation_pattern(0).get_gain(), dtype=float)
            if G.shape == (SM.N_PH, SM.N_TH):
                G = G.T
            agt = float(SM.integrate_pattern(np.maximum(G, -999.0)))
        else:
            c.xq_card(0)
        zz = complex(c.get_input_parameters(0).get_impedance()[0])
        if abs(zz.imag) > 5000 and h_ft > 0.1 * 984.0 / f:
            raise RuntimeError(f"absurd reactance {zz.imag:.0f} Ω -- ground bond likely lost")
        return zz.real, zz.imag, agt, req

    out = {"lengths_ft": lengths(), "bands": {}}
    worst = {"x_seg": 0.0, "x_equiv": 0.0, "x_ohm_seg": 0.0, "x_ohm_equiv": 0.0,
             "rc_seg": 0.0, "rc_equiv": 0.0, "agt_lo": 9.0, "agt_hi": 0.0}
    for bid, f in GRID_BANDS:
        pts, chk, failures = [], [], 0
        for h in out["lengths_ft"]:
            try:
                r, x, agt, _ = run(f, h)
                r2, x2, agt2, _ = run(f, h, seg_ft=0.35)
                re_, xe, agte, req = run(f, h, equiv=True)
                rc, rc2, rce = r * agt, r2 * agt2, re_ * agte
                pts.append([round(rc, 4), round(x, 3)])
                d = {"R_raw": round(r, 4), "AGT": round(agt, 5),
                     "seg035": [round(rc2, 4), round(x2, 3)],
                     "equiv": [round(rce, 4), round(xe, 3), round(req * 1000, 3)]}
                chk.append(d)
                worst["agt_lo"] = min(worst["agt_lo"], agt); worst["agt_hi"] = max(worst["agt_hi"], agt)
                # The precision statement covers the span the designer reads (up to 1.1 x λ/4;
                # past that it refuses), and X is compared RELATIVE where |X| >= 50 Ω and in
                # OHMS nearer resonance, where a relative error of a near-zero X means nothing.
                if h <= 1.1 * cfg.quarter_wave_ft(f):
                    for key, xa in (("seg", x2), ("equiv", xe)):
                        if abs(x) >= 50.0:
                            worst["x_" + key] = max(worst["x_" + key], abs(xa - x) / abs(x))
                        else:
                            worst["x_ohm_" + key] = max(worst["x_ohm_" + key], abs(xa - x))
                    worst["rc_seg"] = max(worst["rc_seg"], abs(rc2 - rc) / rc)
                    worst["rc_equiv"] = max(worst["rc_equiv"], abs(rce - rc) / rc)
            except Exception as e:                      # keep the guard honest
                pts.append(None); chk.append(None); failures += 1
                print(f"    {bid} {h:5.2f} ft: {type(e).__name__}: {e}")
        q = cfg.quarter_wave_ft(f)
        res = res_r = None
        if L_MIN < q * 1.05 and q * 0.80 < L_MAX:
            lo, hi = q * 0.80, min(q * 1.05, L_MAX)
            xlo, xhi = run(f, lo, pattern=False)[1], run(f, hi, pattern=False)[1]
            assert xlo < 0 < xhi, f"{bid}: no X sign change in {lo:.2f}-{hi:.2f} ft"
            for _ in range(50):
                mid = (lo + hi) / 2
                if run(f, mid, pattern=False)[1] > 0: hi = mid
                else: lo = mid
                if hi - lo < 1e-4: break
            res = round((lo + hi) / 2, 4)
            rr, xr, ar, _ = run(f, res)
            res_r = round(rr * ar, 3)
            # A SANE ROOT (#9): the series resonance of a near-quarter-wave monopole, R in the
            # tens of ohms -- not the parallel (half-wave) resonance at kilo-ohms.
            assert 25.0 < res_r < 50.0 and abs(xr) < 1.0, f"{bid}: insane root R={res_r} X={xr}"
        out["bands"][bid] = {"f_mhz": f, "points": pts, "resonant_ft": res,
                             "resonant_r_corr": res_r, "checks": chk,
                             "quarter_wave_ft": round(q, 4)}
        print(f"  {bid:>4}  {len(pts)} points, {failures} guarded out, "
              f"resonant {res if res is not None else 'outside 4-25 ft'}"
              + (f" (R x AGT {res_r} Ω)" if res_r else ""))
    out["engine"] = "PyNEC / NEC-2"
    out["ground"] = "perfectly conducting"
    out["whip"] = ("the owner's stepped whip: sweep/models.whip_sections, 14 sections 20 -> 6 mm, "
                   "300/14 in each, collapsed from the top, 0.5 ft segments")
    out["wire_radius_m"] = None
    out["r_is"] = "R x AGT (the AGT-corrected feed resistance; raw R and AGT in checks)"
    out["numerical_checks"] = {k: round(v, 4) for k, v in worst.items()}
    out["x_uncertainty"] = round(max(worst["x_seg"], worst["x_equiv"]), 3)
    out["r_uncertainty"] = round(max(worst["rc_seg"], worst["rc_equiv"]), 3)
    out["x_precision"] = ("the owner's stepped whip itself, so X is no longer a uniform wire's "
                          "(whose magnitude moved 60 % over a 16:1 radius sweep). NEC-2's "
                          "stepped-radius error remains, over the span the page reads (up to "
                          "1.1 x λ/4): X moves up to "
                          f"{100 * worst['x_seg']:.1f} % from 0.5 to 0.35 ft segments and up to "
                          f"{100 * worst['x_equiv']:.1f} % against a uniform wire of the whip's "
                          "equivalent radius (within "
                          f"{max(worst['x_ohm_seg'], worst['x_ohm_equiv']):.0f} Ω where |X| < 50 Ω). "
                          "NEC-2 against NEC-2; X is not validated against a measurement.")
    out["allowed_use"] = ("antenna-side geometry over perfect ground only; "
                          "never a ground-system quantity (Appendix D.3)")
    return out


def load():
    if not os.path.exists(CACHE):
        raise SystemExit(f"NEC grid cache missing: {CACHE}\n"
                         f"  regenerate with:  .venv/bin/python tools/nec_grid.py --regen")
    with open(CACHE, encoding="utf-8") as fh:
        return json.load(fh)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--regen", action="store_true", help="rerun PyNEC and rewrite the cache")
    a = ap.parse_args()
    if a.regen:
        print(f"Regenerating {len(GRID_BANDS)} bands x {len(lengths())} lengths")
        g = regenerate()
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(g, fh, separators=(",", ":"), sort_keys=True)
        print(f"\nwrote {CACHE} ({os.path.getsize(CACHE)/1024:.0f} kB)")
    else:
        g = load()
        print(f"{CACHE}: {len(g['bands'])} bands, {len(g['lengths_ft'])} lengths, "
              f"{g['engine']}, {g['ground']} ground")
        for bid, b in sorted(g["bands"].items()):
            miss = sum(1 for p in b["points"] if p is None)
            print(f"  {bid:>4}  f={b['f_mhz']:>6} MHz  resonant={b['resonant_ft']}  "
                  f"missing={miss}")
