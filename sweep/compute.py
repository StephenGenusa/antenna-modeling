#!/usr/bin/env python3
"""One configuration -> raw NEC results. Pure function of the config dict, so it
runs in a worker process with its own nec_context per call.

Operating points (PLAN 'Solved, not swept'):
  X0      whip (unloaded) or coil (loaded) for X = 0 at the model frequency;
  minSWR  whip or coil for the lowest SWR at the feed, on R x AGT (the AGT of the
          X0 geometry is used inside the search; the point found gets its own AGT).
  5/8-wave rows: the whip is 0.625 lambda (shortened where the base coil would need
  less than its 0.6 uH minimum, review F5) and the base coil is post-NEC (score.py),
  so they have a single NEC operating point.
  X0_u6: cross-check point with a uniform 6 mm whip, only for unloaded geometries whose
  AGT fails the tolerance (review F6).
  cfg['choke_ohm'] (choke-check subset only): coax shield in the model (models.build).
Stored per configuration: both operating points with pattern + AGT; Z across the
segment (11 points) and at each whip (or coil) offset, at the X0 point.
"""
import math
import time
import zlib
from dataclasses import replace

import numpy as np

import models as M


def post_coil(cfg):
    """True where the coil is a series element AT THE FEED, computed post-NEC (score.py):
    5/8-wave whips, and base loading without the MO-3 on the loaded bands."""
    return (not cfg["loaded"] and cfg.get("whip_mode") == "5/8") or cfg.get("loading") == "base"


def antenna_of(cfg, seg_ft=0.5):
    return M.Antenna(
        f_mhz=cfg["f_mhz"], n_radials=cfg["n"], feed_ft=cfg["feed_ft"],
        radial_ft=cfg["radial_ft"], tip_ft=cfg["tip_ft"],
        insul=(M.UL1015[0], cfg["eps_r"]), radial_r=M.R_UL1015, soil=tuple(cfg["soil"]), seg_ft=seg_ft,
        loaded=cfg["loaded"] and cfg.get("loading", "mo3") == "mo3",
        coil_Q=(cfg["coil_Q"] or 0.0) if cfg.get("loading", "mo3") == "mo3" else 0.0,
        coax_choke=M.choke_z(cfg["f_mhz"], cfg.get("choke_ohm")),
        coax_ft=float(cfg.get("coax_ft", 25.0)), radio_end=cfg.get("radio_end", "ground"),
        layout=cfg.get("layout", "even"),
        base_coil=post_coil(cfg))


def _whip_for_coil_min(a, f, w_hi, w_lo, res, tag):
    """Post-NEC base coil: if the whip at w_hi already needs less than the coil's 0.6 uH
    minimum, shorten it (collapse from the top) until the coil at its minimum cancels X."""
    xmin = M.coil_z(f, M.COIL_L_RANGE[0], 0.0, M.COIL_C_PF).imag
    if M.zin(replace(a, whip_ft=w_hi)).imag <= -xmin:
        return w_hi
    w1, st = M.solve_whip(a, w_lo, w_hi, n_scan=9, x_target=-xmin)
    res["solver_status"] = f"{tag}_whip_shortened_base_coil_at_min" if w1 else f"{tag}_no_whip_for_coil_min"
    return w1


def pack(G):
    return zlib.compress(np.asarray(G, dtype=np.float32).tobytes(), 6)


OFFSETS_58_PCT = (-8.0, -6.0, -4.0, -3.0, 3.0, 4.0)     # extra whip-length offsets stored for every 5/8 wave row, %


def unpack(blob):
    return np.frombuffer(zlib.decompress(blob), dtype=np.float32).reshape(M.N_TH, M.N_PH)


def _oppoint(a, kind, extra=None):
    r = M.solve(a, pattern=True, currents=a.loaded)
    # rule v3 (plan item 1.9): with a lossy shield load the AGT is the twin line at this row's own
    # shield share (models.agt_parts); agt_twin keeps the single-twin value
    ap = M.agt_parts(a, r.get("shield_frac"))
    tw = ap["agt"]
    op = {"kind": kind, "whip_ft": a.whip_ft, "coil_uH": a.coil_uH if a.loaded else None,
          "R": r["Z"].real, "X": r["Z"].imag, "agt": tw, "sky": r["sky"], "agt_twin": ap["agt_twin"],
          "agt_slope": ap["slope"],
          "coil_I_ratio": r.get("coil_I_ratio"), "G": r["G"]}
    for k in ("choke_frac", "cm_I_foot_A", "cm_I_end_A", "cm_V_end", "lumped_frac"):
        op[k] = r.get(k)
    # Round 2 (N4): energy check. Lumped losses (choke, probe, coil) may not exceed the input
    # power on real ground; base-loaded short-radial choke rows did (102-122 %) and passed AGT.
    op["energy_ok"] = int(r.get("lumped_frac") is None or r["lumped_frac"] <= M.ENERGY_MAX)
    op.update(extra or {})
    return op


def _gamma(z):
    return abs((z - 50) / (z + 50))


def corr_gamma(z, agt):
    """|Gamma| at 50 ohm of the AGT-corrected feed Z (R x AGT + jX): the min-SWR objective."""
    return _gamma(complex(z.real * agt, z.imag))


def run_config(cfg, seg_ft=0.5, sweep=True):
    t0 = time.time()
    a = antenna_of(cfg, seg_ft)
    f = cfg["f_mhz"]
    lam = M.LAMBDA_FT / f
    res = {"status": "ok", "solver_status": "ok", "n_roots": None, "ops": [], "imp": []}
    surrogate = None

    # ---------------- X0 operating point
    if cfg.get("loading") == "base":
        # Base loading without the MO-3 (review F10a): 25 ft whip from the feed, the JPC-350 as a
        # series coil at the feed (post-NEC, Q scenarios in score.py). Its 4.5 in length is ignored.
        res["solver_status"] = "base_loaded_base_coil_post_NEC"
        w0 = _whip_for_coil_min(a, f, M.WHIP_MAX_FT, 3.0, res, "base_loaded")
        if w0 is None:
            res["status"] = "base_coil_out_of_range"
            res["runtime_s"] = time.time() - t0
            return res
        a0 = replace(a, whip_ft=w0)
        x0 = _oppoint(a0, "X0")
    elif cfg["loaded"]:
        a = replace(a, whip_ft=M.WHIP_MAX_FT)
        surrogate = M.CoilSurrogate(a)
        L0, st, nr, roots = M.scan_then_bisect(lambda L: surrogate.z_of_L(L), *M.COIL_L_RANGE,
                                               M.TOL["coil_scan_n"], M.TOL["r_max_root"],
                                               M.TOL["coil_bisect_iter"])
        res["solver_status"], res["n_roots"] = st, nr
        res["roots"] = roots
        coil_min = L0 is None and surrogate.z_of_L(M.COIL_L_RANGE[0]).imag > 0
        if coil_min:
            # Owner decision 2026-10-04: the antenna is already inductive at the coil's
            # 0.6 uH minimum (long radials on 40/60 m), so set the coil to its minimum and
            # shorten the whip (collapse from the top) to resonance, as in the field.
            am = replace(a, coil_uH=M.COIL_L_RANGE[0])
            w0, st = M.solve_whip(am, 3.0, M.WHIP_MAX_FT, n_scan=12)
            res["solver_status"] = "coil_at_min_whip_shortened" if w0 else "coil_at_min_no_whip_root"
            if w0 is None:
                res["status"] = "coil_out_of_range"
                res["runtime_s"] = time.time() - t0
                return res
            a0 = replace(am, whip_ft=w0)
            x0 = _oppoint(a0, "X0")
        elif L0 is None:
            res["status"] = "coil_out_of_range"
            res["runtime_s"] = time.time() - t0
            return res
        else:
            a0 = replace(a, coil_uH=L0)
            x0 = _oppoint(a0, "X0", {"surrogate_err_ohm": abs(surrogate.z_of_L(L0) - M.zin(a0))})
    else:
        if cfg["whip_mode"] == "5/8":
            # FEATURES["mount"]: 0.625 lambda is the RADIATOR, bracket to tip. The mount and the base coil's own length
            # are under the whip (models.build draws them as its first section), so the whip is that much shorter.
            under = (M.MOUNT_IN + M.COIL_STACK_IN) / 12.0 if M.FEATURES["mount"] else 0.0
            w0 = 0.625 * lam - under
            if w0 > M.WHIP_MAX_FT:
                res["status"] = "whip_exceeds_25ft"
                res["runtime_s"] = time.time() - t0
                return res
            res["solver_status"] = "fixed_5/8_base_coil_post_NEC"
            # Review F5: if 0.625 lambda needs less than the coil's minimum (6 m: -j115 against
            # +j200 at 0.6 uH), shorten the whip until the base coil at its minimum cancels X.
            w0 = _whip_for_coil_min(a, f, w0, 0.52 * lam - under, res, "5/8")
            if w0 is None:
                res["status"] = "base_coil_out_of_range"
                res["runtime_s"] = time.time() - t0
                return res
        else:
            lo, hi = ((0.15, 0.34) if cfg["whip_mode"] == "1/4" else (0.62, 0.85))
            w0, st = M.solve_whip(a, lo * lam, hi * lam)
            res["solver_status"] = st
            if w0 is None and cfg["whip_mode"] == "1/4" and hi * lam > M.WHIP_MAX_FT \
                    and M.zin(replace(a, whip_ft=M.WHIP_MAX_FT)).imag < 0:
                # Review F10e (30 m short radials): even 25 ft of whip is capacitive. The owner's
                # option is the JPC-350 at the feed: whip full out, base coil post-NEC.
                w0 = M.WHIP_MAX_FT
                res["solver_status"] = "whip_max_base_coil_post_NEC"
            if w0 is None:
                res["status"] = "whip_root_not_found"
                res["runtime_s"] = time.time() - t0
                return res
        a0 = replace(a, whip_ft=w0)
        x0 = _oppoint(a0, "X0")
    res["ops"].append(x0)
    agt0 = x0["agt"]
    # Review F6: a geometry failing the AGT tolerance is not dropped. The excess comes from the
    # 20 mm whip's junction with a 1 mm radial, so re-solve it with a uniform 6 mm whip and store
    # that as a cross-check operating point (scored, flagged 'AGT cross-checked').
    tol_db = cfg.get("agt_tol_db", 1.0)
    if not cfg["loaded"] and abs(10 * math.log10(agt0)) > tol_db:
        au = replace(a0, whip="uniform6")
        if cfg["whip_mode"] == "5/8" or "base_coil" in res["solver_status"]:
            wu = a0.whip_ft
        else:
            lo, hi = ((0.15, 0.34) if cfg["whip_mode"] == "1/4" else (0.62, 0.85))
            wu, _ = M.solve_whip(au, lo * lam, hi * lam)
        if wu is not None:
            res["ops"].append(_oppoint(replace(au, whip_ft=wu), "X0_u6"))

    # ---------------- min-SWR operating point
    whip_tuned = (not cfg["loaded"] or res["solver_status"].startswith("coil_at_min")
                  or cfg.get("loading") == "base")
    if not ("base_coil" in res["solver_status"] or post_coil(cfg)):
        if not whip_tuned:
            def obj(L):
                z = surrogate.z_of_L(L)
                return corr_gamma(z, agt0)
            lo, hi = max(M.COIL_L_RANGE[0], 0.85 * a0.coil_uH), min(M.COIL_L_RANGE[1], 1.15 * a0.coil_uH)
            Lm = M.golden_min(obj, lo, hi, M.TOL["minswr_iter"])
            am = replace(a0, coil_uH=Lm)
        else:
            def obj(w):
                z = M.zin(replace(a0, whip_ft=w))
                return corr_gamma(z, agt0)
            lo, hi = 0.96 * a0.whip_ft, min(M.WHIP_MAX_FT, 1.06 * a0.whip_ft)
            wm = M.golden_min(obj, lo, hi, M.TOL["minswr_iter"])
            am = replace(a0, whip_ft=wm)
        res["ops"].append(_oppoint(am, "minSWR"))

    # ---------------- impedances: the X0 point, the segment sweep and the offsets
    def imp(kind, ant):
        z = M.zin(ant)
        res["imp"].append({"kind": kind, "freq_mhz": ant.f_mhz, "whip_ft": ant.whip_ft,
                           "coil_uH": ant.coil_uH if ant.loaded else None,
                           "R": z.real, "X": z.imag, "R_corr": z.real * agt0})
    res["imp"].append({"kind": "operating", "freq_mhz": f, "whip_ft": a0.whip_ft,
                       "coil_uH": a0.coil_uH if a0.loaded else None,
                       "R": x0["R"], "X": x0["X"], "R_corr": x0["R"] * agt0})
    mins = [o for o in res["ops"] if o["kind"] == "minSWR"]
    if mins:
        m = mins[0]
        res["imp"].append({"kind": "min_SWR", "freq_mhz": f, "whip_ft": m["whip_ft"],
                           "coil_uH": m["coil_uH"], "R": m["R"], "X": m["X"],
                           "R_corr": m["R"] * m["agt"]})
    if sweep:
        for fs in np.linspace(cfg["seg_lo"], cfg["seg_hi"], 11):
            imp("sweep", replace(a0, f_mhz=float(fs)))
        # 5/8 wave: the whip is SET, not tuned (the base coil takes up the reactance), and feed R moves about 1.4 ohm per
        # inch of whip (docs/audit/2026-11-14-builder-revision-4.md 3c). So its length axis is wider than the grid's
        # +/-2 %: impedance from 8 % short to 4 % long (0.575 to 0.65 lambda of radiator; never past the 25 ft whip).
        wide = OFFSETS_58_PCT if cfg.get("whip_mode") == "5/8" and not cfg["loaded"] else ()
        for pct in tuple(cfg.get("offsets_pct", ())) + tuple(p for p in wide if p not in cfg.get("offsets_pct", ())):
            if not whip_tuned:
                L = a0.coil_uH * (1 + pct / 100)
                if M.COIL_L_RANGE[0] <= L <= M.COIL_L_RANGE[1]:
                    imp("offset", replace(a0, coil_uH=L))
            else:
                w = a0.whip_ft * (1 + pct / 100)
                if w <= M.WHIP_MAX_FT:
                    imp("offset", replace(a0, whip_ft=w))
    res["runtime_s"] = time.time() - t0
    return res
