#!/usr/bin/env python3
"""Gate stage: re-run every NEC model behind a published number, and compare the
model with the number AS PRINTED in the document and the station cut chart.

Why this exists. verify_tables.py recomputes arithmetic, and several of its
checks compare a model against a number typed into the checker itself -- which
certifies nothing about the document. And the elevated-radial NEC results (the
whip and radial lengths a reader actually cuts to) were not in the gate at all:
the claim was that they were "too slow". They are not -- one Sommerfeld run is
0.13 s. So every modelled table is re-modelled here on every gate run, and the
published value is PARSED out of the reader-facing file, so editing a printed
number without re-modelling fails the build.

    .venv/bin/python tools/verify_nec.py              # model + compare (~5 min)
    .venv/bin/python tools/verify_nec.py --self-test  # prove the comparisons bite

--self-test runs the models once, then corrupts the published text in memory
(one corruption per table) and requires every corruption to be caught.

Covered (document section -> model):
  §3.1, §6.13, §6.14, D   N6LF QEX 3/12 Fig 5 reproduced as the dipole it is
  §3.1                    17 ft whip R/X over perfect ground; resonance vs 234/f
  §3.1                    whip length over perfect ground vs over flat radials;
                          the 17 ft whip's resonance over flat radials
  §6.13 Case 2            flat radials at 5 ft: 1- and 2-radial lengths, k/f, R
  §6.13                   ground-plane detuning vs height and radial count
  §6.14                   fold-back kHz per inch
  §9.1                    whip / riser R_rad, base X, and efficiency ranges
  §1.1 (40 m)             wire-vs-vertical absolute gain by elevation
  §5.3                    coil-height benefit with a lossy coil
  PortVert_MO3JPC350.md   every modelled column of the cut table, and every number in
                          its notes and Build section (chart_extra); plus an
                          INDEPENDENT PyNEC builder (indep_station, no radial_flat or
                          sweep import) on the owner's tapered whip and UL 1015 radials:
                          the 20 m two-radial cut and its R x AGT, and (with the MO-3)
                          the 40 m Q 47 stack coil, R x AGT and stack-vs-full penalty;
                          radial_flat engine-path defects re-introduced in --self-test;
                          a ban on any thin- or bare-wire modelling in the chart
  sweep engine            N6LF QEX 3/2009 T4 cfg 1 and cfg 4 (measured Z, relative
                          gain), run through sweep/models.py; three fixed sweep
                          configurations (20 m station, 20 m sloped to 2 ft, 40 m
                          loaded) against the review's independent builder
                          (docs/audit/scripts/sweep-review/sw.py) and against the
                          values printed in docs/audit/2026-10-03-sweep-pilot.md;
                          and against the code reviewer's design-independent
                          builder (docs/audit/scripts/sweep-code-review/indep_nec.py)
"""
import argparse
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
DOC_PATH = os.path.join(ROOT, "portable-vertical-reference.md")
CHART_PATH = os.path.join(ROOT, "PortVert_MO3JPC350.md")
COIL_MEAS_PATH = os.path.join(ROOT, "research", "measurements", "2026-10-03-jpc350-coil-nanovna.md")
CALIBRATE_PATH = os.path.join(ROOT, "sweep", "calibrate.py")
N6LF_PATH = os.path.join(ROOT, "research", "sources", "n6lf-qex-2009-marapr-part3.txt")
PILOT_PATH = os.path.join(ROOT, "docs", "audit", "2026-10-03-sweep-pilot.md")
RESULTS_PATH = os.path.join(ROOT, "docs", "audit", "2026-10-04-sweep-results.md")
SWEEP_DIR = os.path.join(ROOT, "sweep")
REVIEW_DIR = os.path.join(ROOT, "docs", "audit", "scripts", "sweep-review")

try:
    from PyNEC import nec_context
except ImportError:                       # a gate that skips is a gate that lies
    print("FAIL: PyNEC not importable -- run with .venv/bin/python")
    sys.exit(2)

import coax_loss
import radial_flat as rf
import nec_model as nm

FT = 0.3048
R18 = rf.AWG["#18"]
AVG = rf.AVG
TOL_IN = 0.15 / 12          # published to 0.1 in


# ====================================================================== models
def bisect(fn, lo, hi, iters=40):
    flo = fn(lo)
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        fm = fn(mid)
        if (flo < 0) == (fm < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


def whip_res_freq_flat(whip_ft, radial_ft, n=2, lo=13.0, hi=16.0):
    """Frequency where a whip over n flat radials at 5 ft, average soil, has X = 0."""
    return bisect(lambda f: rf._z(f, n, radial_ft, whip_ft, R18, perfect=False,
                                  soil=AVG)[1], lo, hi, iters=30)


def coil_height_model():
    """Same geometry as docs/audit/scripts/coil_net.py: 17 ft whip, 7.15 MHz,
    r = 6 mm, perfect ground, lossy coil at the base / 3 ft / 4.5 ft, series
    ground loss. Returns {(Q, Rg): {3.0: dB, 4.5: dB}} and the R_rad values."""
    f, H, NS, r = 7.15, 17 * FT, 68, 0.006

    def run(hc_ft, L_uH, Q):
        c = nec_context(); g = c.get_geometry()
        g.wire(1, NS, 0, 0, 0, 0, 0, H, r, 1, 1); c.geometry_complete(1)
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
        seg = max(1, min(NS, int(round(hc_ft * FT / (H / NS) + 0.5))))
        X = 2 * math.pi * f * L_uH
        c.ld_card(0, 1, seg, seg, X / Q if Q else 0.0, L_uH * 1e-6, 0)
        c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0); c.fr_card(0, 1, f, 0); c.xq_card(0)
        return c.get_input_parameters(0).get_impedance()[0]

    def tune(hc, Q):
        return bisect(lambda L: run(hc, L, Q).imag, 0.1, 60.0, iters=40)

    out, rr = {}, {}
    for Q in (100, 300):
        base = {}
        for hc in (0.0, 3.0, 4.5):
            L0 = tune(hc, 0); Rr = run(hc, L0, 0).real
            L = tune(hc, Q); Rin = run(hc, L, Q).real
            base[hc] = (Rr, Rin); rr[hc] = Rr
        for rg in (0.0, 10.0, 25.0):
            e = {hc: 10 * math.log10(Rr / (Rin + rg)) for hc, (Rr, Rin) in base.items()}
            out[(Q, rg)] = {3.0: e[3.0] - e[0.0], 4.5: e[4.5] - e[0.0]}
    return out, rr


def wire_vs_vertical_model(f=7.15):
    """Absolute gain (dBi) by elevation, broadside to the wire, average soil.
    Half-wave wire at 25 ft vs a lambda/4 vertical with four radials at 5 ft,
    whip and radials both 246/f (doc §3.1, §6.13)."""
    soil = (0.005, 13.0)

    def gains(build):
        c = nec_context(); g = c.get_geometry(); ex = build(g); c.geometry_complete(0)
        c.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)
        c.ex_card(0, ex[0], ex[1], 0, 1.0, 0, 0, 0, 0, 0); c.fr_card(0, 1, f, 0)
        c.rp_card(0, 19, 1, 0, 0, 0, 0, 0.0, 0.0, 5.0, 0.0, 0.0, 0.0)
        gl = [float(x) for x in c.get_radiation_pattern(0).get_gain().flatten()]
        return {90 - 5 * i: v for i, v in enumerate(gl)}       # elevation -> dBi

    def wire(g):
        L = 0.48 * 984 / f * FT / 2
        g.wire(1, 41, 0, -L, 25 * FT, 0, L, 25 * FT, 0.001, 1, 1)
        return (1, 21)

    def vert(g):
        h, H, R = 5 * FT, 246 / f * FT, 246 / f * FT
        g.wire(1, 21, 0, 0, h, 0, 0, h + H, 0.005, 1, 1)
        for k in range(4):
            a = 2 * math.pi * k / 4 + math.pi / 4
            g.wire(2 + k, 21, 0, 0, h, R * math.cos(a), R * math.sin(a), h, 0.001, 1, 1)
        return (1, 1)
    return gains(wire), gains(vert)


# ------------------------------------------------------------ sweep engine
# The sweep engine (sweep/models.py) must (a) reproduce N6LF's measured T4 cfg 1 and
# cfg 4, and (b) build EXACTLY the geometry the review validated: its Z at a fixed
# operating point must equal the review's independent builder (sw.build) when both
# model the same thing (bare radials, coil without self-capacitance). (b) catches
# drift in the whip table, MO-3, coil placement or slope geometry; the insulation
# formula is checked against rl20_nec's independent W4RNL expression.
SWEEP_FIXED = {   # label -> (cfg overrides); all avg soil, eps_r 3.5, CW model frequency
    "20 m station": dict(band="20 m", f_mhz=14.075, seg_lo=14.0, seg_hi=14.15, loaded=False, n=2,
                         feed_ft=5.0, tip_ft=None, whip_mode="1/4", coil_Q=None),
    "20 m sloped to 2 ft": dict(band="20 m", f_mhz=14.075, seg_lo=14.0, seg_hi=14.15, loaded=False, n=2,
                                feed_ft=5.0, tip_ft=2.0, whip_mode="1/4", coil_Q=None),
    "40 m loaded": dict(band="40 m", f_mhz=7.0625, seg_lo=7.0, seg_hi=7.125, loaded=True, n=2,
                        feed_ft=5.0, tip_ft=None, whip_mode="1/4", coil_Q=47.0, radial_ft=24.25),
    # round 2 (N13): the configuration EVERY grid row now is -- coax shield, K9YC choke, radio end grounded
    "80 m stack with coax and K9YC choke": dict(band="80 m", f_mhz=3.55, seg_lo=3.5, seg_hi=3.6, loaded=True, n=2,
                                                feed_ft=5.0, tip_ft=None, whip_mode="1/4", coil_Q=47.0,
                                                radial_ft=24.25, loading="mo3", choke_ohm="k9yc", coax_ft=25.0,
                                                radio_end="ground"),
}
SHIELDED = ("80 m stack with coax and K9YC choke",)
# 2026-10-19 (plan item 1.6): the coil-bearing fixed configurations moved with the engine's coil wire and
# segmentation rule. Their pins for the CURRENT engine are printed in the results report's GEN:gatepin
# (report_gen.block_gatepin, from sweep_engine_models); the pilot report's 2026-10-03 row for "40 m loaded"
# stays as printed and is checked against the LEGACY builder (models.build_legacy, rule 'legacy'), which
# must still reproduce it. Old -> new: docs/audit/2026-10-19-sweep-promotion.md section 5.
GATEPIN = ("40 m loaded", "80 m stack with coax and K9YC choke")
PILOT_LEGACY = ("40 m loaded",)


def sweep_engine_models(engine=None, rule=None, labels=None):
    """N6LF T4 cfg 1 / cfg 4 and the SWEEP_FIXED operating points through the engine. rule: run under
    another models.RULES rule (models.using); labels: only these fixed configurations (and no N6LF)."""
    if SWEEP_DIR not in sys.path:
        sys.path.insert(0, SWEEP_DIR)
    import contextlib
    import models as SM
    import compute as SC
    import calibrate as SCAL
    engine = engine or SM
    out = {}
    with (SM.using(rule) if rule is not None else contextlib.nullcontext()):
        return _sweep_engine_models(SM, SC, SCAL, out, labels)


def _sweep_engine_models(SM, SC, SCAL, out, labels):
    if labels is None:
        for k, kw in (("cfg1", dict(vert_ft=34, rad_ft=35, base_in=48)),
                      ("cfg4", dict(vert_ft=34, rad_ft=17.5, base_in=48, base_uH=2.2))):
            r = SCAL.g8(SCAL.n6lf(**kw))
            out[k] = (r["Z"], r["g8"])
    sym = SM.solve_symmetric(14.075, 2)
    for lab, kw in SWEEP_FIXED.items():
        if labels is not None and lab not in labels:
            continue
        cfg = dict(mode="CW", erp_cap_W=None, eps_r=3.5, soil_name="avg", soil=[0.005, 13.0],
                   radial_kind="sym", radial_factor=1.0, radial_length="1.00 x sym", offsets_pct=[],
                   radial_ft=sym)
        cfg.update(kw)
        r = SC.run_config(cfg, sweep=False)
        op = r["ops"][0]
        worst = SM.window(op["G"], 5, 20)[0]
        out[lab] = {"op": op["coil_uH"] if cfg["loaded"] else op["whip_ft"], "R_corr": op["R"] * op["agt"],
                    "agt_db": 10 * math.log10(op["agt"]), "g_dx": worst - 10 * math.log10(op["agt"]),
                    "cfg": cfg, "opv": op}
    return out


def sweep_reference_diffs(S_out):
    """|Z_engine - Z_reference| / |Z_reference| at each fixed operating point, both
    built bare with a self-capacitance-free coil; plus the insulation L' check."""
    import importlib
    if SWEEP_DIR not in sys.path:
        sys.path.insert(0, SWEEP_DIR)
    if REVIEW_DIR not in sys.path:
        sys.path.insert(0, REVIEW_DIR)
    import models as SM
    sw = importlib.import_module("sw")
    sys.path.insert(0, os.path.join(ROOT, "docs", "audit", "scripts"))
    import rl20_nec
    from dataclasses import replace
    d = {}
    with SM.features(loss=False, choke=False, mount=False, cm_rms=False):
        for lab in SWEEP_FIXED:
            if lab in SHIELDED:            # sw.py has no coax; checked by sweep_independent_shielded
                continue
            cfg, op = S_out[lab]["cfg"], S_out[lab]["opv"]
            a = SM.Antenna(cfg["f_mhz"], cfg["n"], cfg["feed_ft"], cfg["radial_ft"], tip_ft=cfg["tip_ft"],
                           whip_ft=op["whip_ft"], insul=None, loaded=cfg["loaded"], coil_uH=op["coil_uH"] or 0.0,
                           coil_Q=cfg["coil_Q"] or 0.0, coil_C_pF=0.0, soil=(0.005, 13.0))
            # sw.py draws the coil as a 0.8 in radius wire, the engine's choice until 2026-10-19 (plan item 1.6).
            # The engine's own rule is used with only that radius set to sw.py's, so every other part of the
            # geometry (whip table, MO-3, coil placement, slope, segmentation) is still compared exactly.
            with SM.using({**SM.rule_of(), "coil_r": SM.COIL_R_LEGACY}):
                ze = SM.zin(a)
            c = sw.build(cfg["f_mhz"], cfg["n"], cfg["radial_ft"], op["whip_ft"], feed_ft=cfg["feed_ft"],
                         tip_ft=cfg["tip_ft"], soil="avg", mo3=cfg["loaded"], coil_uH=op["coil_uH"] or 0.0,
                         Q=cfg["coil_Q"] or 0.0)
            zr = sw.zin(c)
            d[lab] = abs(ze - zr) / abs(zr)
    ba, er = 0.110 / 0.048, 3.5          # UL 1015, independent of sweep/models.py
    lp_ref = rl20_nec.MU0 / (2 * math.pi) * (1 - 1 / er) * math.log(ba)
    d["insulation L'"] = abs(SM.insul_Lp(SM.UL1015) - lp_ref) / lp_ref
    return d


def sweep_independent(S_out):
    """Code review F9(e): a DESIGN-independent builder (the code reviewer's
    docs/audit/scripts/sweep-code-review/indep_nec.py, written from the physical description,
    different segmentation and integration) against the engine, 20 m station, at the engine's
    operating whip, both with #18-radius insulated radials and no coax. Returns
    (relative difference of R x AGT, difference of corrected 5-20 deg worst gain in dB)."""
    import importlib
    from dataclasses import replace
    rv = os.path.join(ROOT, "docs", "audit", "scripts", "sweep-code-review")
    if rv not in sys.path:
        sys.path.insert(0, rv)
    I = importlib.import_module("indep_nec")
    import models as SM
    cfg, op = S_out["20 m station"]["cfg"], S_out["20 m station"]["opv"]
    with SM.features(loss=False, choke=False, mount=False, cm_rms=False):
        a = SM.Antenna(cfg["f_mhz"], 2, 5.0, cfg["radial_ft"], whip_ft=op["whip_ft"], radial_r=SM.R18,
                       soil=(0.005, 13.0))
        r = SM.solve(a)
        agt = SM.agt(a)
    ge = SM.window(r["G"], 5, 20)[0] - 10 * math.log10(agt)
    G, zi, _ = I.pattern(I.model(cfg["f_mhz"], 2, 5.0, cfg["radial_ft"], None, op["whip_ft"] * FT, (0.005, 13.0)))
    Gp, _, _ = I.pattern(I.model(cfg["f_mhz"], 2, 5.0, cfg["radial_ft"], None, op["whip_ft"] * FT, None))
    agti = I.agt_simpson(Gp)
    gi = I.window(G, 5, 20)[0] - 10 * math.log10(agti)
    return abs(r["Z"].real * agt - zi.real * agti) / (zi.real * agti), ge - gi


def sweep_independent_shielded(S_out):
    """Round 2 (N13): the coax shield + choke that every grid row carries, against the results
    reviewer's design-independent model (docs/audit/scripts/sweep-results-review/rev_nec.py: its own
    segmentation, 0.5 x 2.5 deg pattern, its own AGT and choke-power bookkeeping), radio end grounded,
    at the engine's coil L. Returns (relative difference of R x AGT, difference of corrected G dB)."""
    import importlib
    rv = os.path.join(ROOT, "docs", "audit", "scripts", "sweep-results-review")
    if rv not in sys.path:
        sys.path.insert(0, rv)
    R = importlib.import_module("rev_nec")
    import models as SM
    lab = SHIELDED[0]
    cfg, v = S_out[lab]["cfg"], S_out[lab]
    import compute as SC
    import models as SM2
    with SM.features(loss=False, choke=False, mount=False, cm_rms=False):
        # Independent K9YC series choke impedance for rev_nec (5 kOhm series at 3.55 MHz,
        # f0 = 7 MHz, Q = 0.4), NOT read from SM.choke_z so engine choke bugs are caught.
        f0_ref, q_ref, rs_ref = 7.0, 0.4, 5000.0
        y_ref = q_ref * (cfg["f_mhz"] / f0_ref - f0_ref / cfg["f_mhz"])
        zc = complex(rs_ref, -y_ref * rs_ref)
        k = dict(f=cfg["f_mhz"], n=2, feed_ft=5.0, rad_ft=cfg["radial_ft"], whip_ft=25.0, loaded=True,
                 Q=cfg["coil_Q"], soil="avg", choke=zc, coax_ft=cfg["coax_ft"] - 0.5, gnd_R=0.0)
        with SM2.using({**SM2.rule_of(), "choke_at": "junction"}):
            op = SC.run_config(cfg, sweep=False)["ops"][0]
    a = 10 * math.log10(op["agt_twin"])
    rc_e, g_e = op["R"] * op["agt_twin"], SM2.window(op["G"], 5, 20)[0] - a
    Lr = R.solve_coil(0.63 * op["coil_uH"], **k)
    e = R.evaluate(L=Lr, **k)
    if not (5.0 < e["Z"].real < 200.0 and abs(e["Z"].imag) < 1.0):
        return float("inf"), float("inf")         # not a series root: fail, never pass silently
    return abs(rc_e - e["Rc"]) / e["Rc"], g_e - e["Gw"]


# ------------------------------------------------- independent station builder
# Written from the chart's physical description, NOT from tools/radial_flat.py or
# sweep/models.py (neither is imported here). Differences from radial_flat, on
# purpose: uniform 0.25 ft segmentation everywhere; the vertical is three wires
# with the coil on its own 0.5 ft wire centred at the MO-3 top (4.5 ft), loaded
# as an LD type 4 impedance R + jX rather than LD type 0 series R-L; the
# insulation L' is written out here. Shared on purpose: the geometry (feed and
# flat radials at 5 ft, #18 whip, UL 1015 radials b/a 0.110/0.048 eps_r 3.5,
# average soil), because that is what the chart describes.
IND_SEG_FT = 0.25
IND_R18 = 0.0403 * 0.0254 / 2
IND_RUL = 0.048 * 0.0254 / 2
IND_LP = 4e-7 * math.pi / (2 * math.pi) * (1 - 1 / 3.5) * math.log(0.110 / 0.048)


def _ind_ns(L_ft):
    return max(1, int(round(L_ft / IND_SEG_FT)))


def _ind_z(f, vert, rad_ft, insul, coil_uH=0.0, Q=None, soil=(0.005, 13.0)):
    """vert: [(length_ft, is_coil)] from the feed up. Two flat radials at 5 ft."""
    ctx = nec_context()
    g = ctx.get_geometry()
    h = 5.0 * FT
    z, tag, coil_tag = h, 1, None
    for L, is_coil in vert:
        g.wire(tag, 1 if is_coil else _ind_ns(L), 0, 0, z, 0, 0, z + L * FT, IND_R18, 1, 1)
        if is_coil:
            coil_tag = tag
        z += L * FT
        tag += 1
    rad = []
    for k in range(2):
        sgn = 1 if k == 0 else -1
        g.wire(tag, _ind_ns(rad_ft), 0, 0, h, sgn * rad_ft * FT, 0, h,
               IND_RUL if insul else IND_R18, 1, 1)
        rad.append(tag)
        tag += 1
    ctx.geometry_complete(0)
    ctx.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)
    if insul:
        for t in rad:
            ctx.ld_card(2, t, 0, 0, 0, IND_LP, 0)
    if coil_tag is not None:
        x = 2 * math.pi * f * coil_uH
        ctx.ld_card(4, coil_tag, 1, 1, x / Q, x, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f, 0)
    ctx.xq_card(0)
    zz = ctx.get_input_parameters(0).get_impedance()[0]
    return complex(zz)


# The 60/40 m rows are the owner's hardware (radial_flat.engine_loaded_op, which
# imports sweep/models.py). This builder writes that hardware out again from its
# physical description, importing neither: 25 ft whip in 14 equal sections
# tapering linearly 20 -> 6 mm (owner-measured ends), MO-3 54 in x 0.500 in OD
# (DX Engineering catalogue), coil 4.5 in on a 1.6 in form with its measured 1 pF
# (research/measurements/2026-10-03-jpc350-coil-nanovna.md). Different on purpose:
# segments matched to the coil's 0.375 ft everywhere (the engine uses 0.5 ft and a
# single 0.375 ft coil segment); the coil impedance written out here; a
# plain-bisection root inside a bracket that excludes the coil-whip parallel
# resonance, with R checked; and the AGT from NEC's own hemisphere average on a
# 2 x 5 deg grid (the engine integrates a 1 x 5 deg grid itself).
IND_TAP_SEG_FT = 0.375
IND_TAP_NSEC, IND_TAP_D_MM = 14, (20.0, 6.0)
# Rev-4 measured owner hardware stack (docs/project-mandate.md §6.3):
# 1 in mount stub under bare whip; 56.25 in bracket-to-coil with MO-3; 8.0 in coil assembly (2 segments);
# conductor conductivity on real-ground runs (stainless whip 1.4e6, alu MO-3 2.5e7, copper radials 5.8e7 S/m).
IND_MOUNT_FT = 1.0 / 12
IND_MO3_FT, IND_MO3_R = 56.25 / 12, 0.500 * 0.0254 / 2
IND_COIL_FT, IND_COIL_R, IND_COIL_PF = 8.0 / 12, 0.25 * 0.0254, 1.0
IND_SIGMA_WHIP, IND_SIGMA_MO3, IND_SIGMA_RAD = 1.4e6, 2.5e7, 5.8e7


def _ind_coil_z(f, L_uH, Q):
    w = 2 * math.pi * f * 1e6
    zl = complex(w * L_uH * 1e-6 / Q if Q else 0.0, w * L_uH * 1e-6)
    return 1 / (1 / zl + 1j * w * IND_COIL_PF * 1e-12)


def _ind_tapered(f, rad_ft, coil_uH, Q, soil=(0.005, 13.0), pattern=False):
    """Z, and (pattern=True) NEC's hemisphere-average gain on a 4-pi basis, dB."""
    ctx = nec_context()
    g = ctx.get_geometry()
    z = 5.0 * FT
    parts = [(IND_MO3_FT, IND_MO3_R), (IND_COIL_FT, IND_COIL_R)]
    d0, d1 = IND_TAP_D_MM
    parts += [(25.0 / IND_TAP_NSEC, (d0 + (d1 - d0) * i / (IND_TAP_NSEC - 1)) / 2000)
              for i in range(IND_TAP_NSEC)]
    coil_nseg = 2
    for tag, (L, r) in enumerate(parts, start=1):
        ns = coil_nseg if tag == 2 else max(1, round(L / IND_TAP_SEG_FT))
        g.wire(tag, ns, 0, 0, z, 0, 0, z + L * FT, r, 1, 1)
        z += L * FT
    rad = []
    for k in range(2):
        t = len(parts) + 1 + k
        g.wire(t, max(3, round(rad_ft / IND_TAP_SEG_FT)), 0, 0, 5.0 * FT,
               (1 if k == 0 else -1) * rad_ft * FT, 0, 5.0 * FT, IND_RUL, 1, 1)
        rad.append(t)
    ctx.geometry_complete(0)
    if soil is None:
        ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        ctx.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)
        ctx.ld_card(5, 1, 0, 0, IND_SIGMA_MO3, 0, 0)
        for wt in range(3, len(parts) + 1):
            ctx.ld_card(5, wt, 0, 0, IND_SIGMA_WHIP, 0, 0)
        for t in rad:
            ctx.ld_card(5, t, 0, 0, IND_SIGMA_RAD, 0, 0)
    for t in rad:
        ctx.ld_card(2, t, 0, 0, 0, IND_LP, 0)
    zc = _ind_coil_z(f, coil_uH, Q) / coil_nseg
    ctx.ld_card(4, 2, 1, coil_nseg, zc.real, zc.imag, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f, 0)
    if pattern:
        ctx.rp_card(0, 46, 72, 0, 0, 0, 1, 0.0, 0.0, 2.0, 5.0, 0, 0)
    else:
        ctx.xq_card(0)
    zz = complex(ctx.get_input_parameters(0).get_impedance()[0])
    if pattern:
        return zz, 10 * math.log10(ctx.get_radiation_pattern(0).get_average_power_gain() / 2)
    return zz


def _ind_tapered_op(f, rad_ft, Q, lo=0.6, hi=6.0):
    """Coil for X = 0 at Q, then R x AGT and AGT-corrected average gain."""
    xs = [_ind_tapered(f, rad_ft, L, Q) for L in (lo, hi)]
    if not (xs[0].imag < 0 < xs[1].imag):
        return None
    L = bisect(lambda L: _ind_tapered(f, rad_ft, L, Q).imag, lo, hi, iters=30)
    zz, gdb = _ind_tapered(f, rad_ft, L, Q, pattern=True)
    if not 5.0 < zz.real < 200.0:                      # a series root, not the parallel resonance
        return None
    _, adb = _ind_tapered(f, rad_ft, L, None, soil=None, pattern=True)
    return {"coil": L, "R": zz.real * 10 ** (adb / 10), "gain": gdb - adb, "agt_db": adb}


def _ind_whip_parts(whip_ft):
    """The owner's whip collapsed from the top: whole 25/14 ft sections from the base up,
    then the partial top section; a top piece under half a segment joins the one below."""
    d0, d1 = IND_TAP_D_MM
    sec = 25.0 / IND_TAP_NSEC
    parts, left = [], whip_ft
    for i in range(IND_TAP_NSEC):
        if left <= 1e-9:
            break
        L = min(sec, left)
        parts.append([L, (d0 + (d1 - d0) * i / (IND_TAP_NSEC - 1)) / 2000])
        left -= L
    if len(parts) > 1 and parts[-1][0] < 0.5 * IND_SEG_FT:
        parts[-2][0] += parts.pop()[0]
    return parts


def _ind_unloaded(f, rad_ft, whip_ft, soil=(0.005, 13.0), pattern=False):
    """The owner's tapered whip (no MO-3, with 1 in rev-4 mount extension) over two flat UL 1015
    radials at 5 ft, 0.25 ft segments. Z, and (pattern=True) NEC's hemisphere-average gain on a 4-pi basis, dB."""
    ctx = nec_context()
    g = ctx.get_geometry()
    h = 5.0 * FT
    z, tag = h, 1
    wparts = _ind_whip_parts(whip_ft)
    if wparts:
        wparts[0][0] += IND_MOUNT_FT
    whip_tags = []
    for L, r in wparts:
        g.wire(tag, _ind_ns(L), 0, 0, z, 0, 0, z + L * FT, r, 1, 1)
        whip_tags.append(tag)
        z += L * FT
        tag += 1
    rad = []
    for sgn in (1, -1):
        g.wire(tag, max(3, _ind_ns(rad_ft)), 0, 0, h, sgn * rad_ft * FT, 0, h, IND_RUL, 1, 1)
        rad.append(tag)
        tag += 1
    ctx.geometry_complete(0)
    if soil is None:
        ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        ctx.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)
        for wt in whip_tags:
            ctx.ld_card(5, wt, 0, 0, IND_SIGMA_WHIP, 0, 0)
        for t in rad:
            ctx.ld_card(5, t, 0, 0, IND_SIGMA_RAD, 0, 0)
    for t in rad:
        ctx.ld_card(2, t, 0, 0, 0, IND_LP, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f, 0)
    if pattern:
        ctx.rp_card(0, 46, 72, 0, 0, 0, 1, 0.0, 0.0, 2.0, 5.0, 0, 0)
    else:
        ctx.xq_card(0)
    zz = complex(ctx.get_input_parameters(0).get_impedance()[0])
    if pattern:
        return zz, 10 * math.log10(ctx.get_radiation_pattern(0).get_average_power_gain() / 2)
    return zz


def indep_station(stack_ft, full40_ft):
    """(20 m two-radial cut, whip = radial, on the owner's tapered whip over UL 1015
    radials, and its R x AGT; 40 m Q 47 coil, R x AGT and stack-vs-full penalty on the
    tapered whip and MO-3), computed without radial_flat or sweep. stack_ft is the
    chart's stack, rounded to the inch; full40_ft the 40 m full-length radial."""
    f20 = 14.15
    L20 = bisect(lambda L: _ind_unloaded(f20, L, L).imag, 15.0, 19.0, iters=30)
    w20 = bisect(lambda w: _ind_unloaded(f20, L20, w).imag, 0.9 * L20, 1.1 * L20, iters=30)
    z, _ = _ind_unloaded(f20, L20, w20, pattern=True)
    _, adb = _ind_unloaded(f20, L20, w20, soil=None, pattern=True)
    out = {"L20": L20, "R20": z.real * 10 ** (adb / 10), "agt20": adb, "X20": z.imag,
           "coil40": None, "R40": None, "pen40": None}
    st = _ind_tapered_op(7.15, stack_ft, 47)
    fu = _ind_tapered_op(7.15, full40_ft, 47)
    if st and fu:
        out.update(coil40=st["coil"], R40=st["R"], pen40=fu["gain"] - st["gain"], agt40=st["agt_db"])
    return out


def rf_targets_from_chart(rows):
    by = {r["band"]: r for r in rows}
    q = by["40 m"]["byQ"][rf.COIL_Q_CENTRAL]
    return {"L20": by["20 m"]["L2"], "R20": by["20 m"]["R"], "R40": by["40 m"]["R"],
            "coil40": by["40 m"]["coil"], "stack": by["40 m"]["stack"], "full40": by["40 m"]["L2"],
            "pen40": q["full"]["gain"] - q["stack"]["gain"]}


def rf_targets_recomputed(base):
    """The same targets re-run through radial_flat (used with a defect injected); the
    40 m figures through its engine path (engine_loaded_op), as the chart is built."""
    out = {"stack": base["stack"], "full40": base["full40"]}
    try:                                   # an engine-path refusal (insane root) leaves no target
        out["L20"] = rf.engine_cut(14.15, 2)
    except RuntimeError as e:
        print(f"    (20 m cut raised: {str(e)[:80]})"); out["L20"] = None
    try:
        out["R20"] = rf.engine_unloaded_op(14.15, 2, out["L20"], rf.engine_whip(14.15, 2, out["L20"]))["R"]
    except (RuntimeError, TypeError) as e:
        print(f"    (20 m R raised: {str(e)[:80]})"); out["R20"] = None
    try:
        c = rf.engine_loaded_op(7.15, base["stack"], rf.COIL_Q_CENTRAL)
        fu = rf.engine_loaded_op(7.15, base["full40"], rf.COIL_Q_CENTRAL)
        out.update(R40=c["R"], coil40=c["coil"], pen40=fu["gain"] - c["gain"])
    except RuntimeError as e:
        print(f"    (40 m engine path raised: {str(e)[:80]})")
        out.update(R40=None, coil40=None, pen40=None)
    return out


# radial_flat defects: each must make the independent comparison fail.
def _rf_ant(**over):
    """A radial_flat._engine_antenna defect: the chart's 60/40 m geometry with fields replaced."""
    from dataclasses import replace
    return lambda fn: (lambda *a, **k: replace(fn(*a, **k), **over))


RF_MUTATIONS = [
    # 60/40 m engine path: each defect must be caught by the tapered independent builder
    ("60/40 m: coil Q ignored (lossless coil)", "_engine_antenna", _rf_ant(coil_Q=0.0)),
    ("60/40 m: whip back to thin #18 wire (MO-3 kept)", "_engine_antenna", _rf_ant(whip="thin")),
    ("60/40 m: radial insulation dropped", "_engine_antenna", _rf_ant(insul=None)),
    ("60/40 m: perfect ground", "_engine_antenna", _rf_ant(soil=None)),
    # 30-10 m engine path: each defect must be caught by the tapered independent builder
    ("30-10 m cut back to the thin bare-wire symmetric model", "engine_cut",
     lambda fn: (lambda f, n, **k: rf.resonant_symmetric(f, n, R18))),
    ("30-10 m cut: radial insulation dropped (eps_r 1 -> L' = 0)", "engine_cut",
     lambda fn: (lambda f, n, eps_r=3.5, **k: fn(f, n, eps_r=1.0, **k))),
    ("30-10 m: whip back to thin #18 wire", "_engine_unloaded", _rf_ant(whip="thin")),
    ("30-10 m: radial insulation dropped in the R model", "_engine_unloaded", _rf_ant(insul=None)),
    ("30-10 m: perfect ground", "_engine_unloaded", _rf_ant(soil=None)),
    ("AGT correction dropped (raw R)", "_agt_fields",
     lambda fn: (lambda op: {**fn(op), "R": op["R"]})),
]


def eta_db(rr, x, q, rg):
    return 10 * math.log10(rr / (rr + abs(x) / q + rg))


def run_models(log=print):
    M = {}
    log("  Fig 5 (low dipole) validation ...")
    M["fig5_worst"] = rf.validate(verbose=False)

    log("  §3.1 perfect-ground whip ...")
    M["pg"] = {f: nm.whip_impedance(f, 17.0) for f in (7.15, 14.15, 21.2, 28.4)}
    M["pg_res"] = {f: nm.resonant_length_ft(f) for f in (14.15, 21.2, 28.4)}
    M["pg_res_R"] = nm.whip_impedance(14.15, M["pg_res"][14.15], check=False)[0]

    log("  §6.13 Case 2 flat radials ...")
    M["flat"] = {}
    for f in (7.15, 14.15, 21.2, 28.4):
        L1 = rf.resonant_symmetric(f, 1, R18)
        L2 = rf.resonant_symmetric(f, 2, R18)
        R1 = rf._z(f, 1, L1, L1, R18, perfect=False, soil=AVG)[0]
        R2 = rf._z(f, 2, L2, L2, R18, perfect=False, soil=AVG)[0]
        M["flat"][f] = (L1, L2, R1, R2)

    log("  §3.1 whip over flat radials ...")
    M["whip_flat"] = {f: rf.resonant_whip(f, 2, M["flat"][f][1], R18, AVG)
                      for f in (14.15, 21.2, 28.4)}
    M["f17"] = whip_res_freq_flat(17.0, M["flat"][14.15][1])

    log("  §6.13 height table ...")
    ht = rf.height_table()
    M["height"] = {k: 100 * (v["avg 0.005/13"] / v["perfect"] - 1) for k, v in ht.items()}

    log("  §6.14 fold-back ...")
    M["fold"] = {(f, n): rf.fold_rate(f, n) for f in (3.75, 7.15, 14.15) for n in (1, 2, 4)}

    log("  §9.1 whip / riser ...")
    M["riser"] = {L: nm.whip_impedance(7.15, L, check=False) for L in (17.0, 21.5, 25.0, 29.5)}

    log("  wire vs vertical ...")
    M["wv"] = wire_vs_vertical_model()

    log("  coil height ...")
    M["coil"], M["coil_rr"] = coil_height_model()

    log("  station cut chart ...")
    M["chart"] = rf.chart()
    M["chart_x"] = rf.chart_extra(M["chart"])
    M["rf_targets"] = rf_targets_from_chart(M["chart"])
    log("  station cut chart: independent builder ...")
    M["indep_station"] = indep_station(M["rf_targets"]["stack"], M["rf_targets"]["full40"])

    log("  sweep engine: N6LF T4 cfg 1 / cfg 4 and independent reference cross-checks ...")
    M["sweep"] = sweep_engine_models()
    M["sweep_ref"] = sweep_reference_diffs(M["sweep"])
    M["sweep_indep"] = sweep_independent(M["sweep"])
    M["sweep_indep_sh"] = sweep_independent_shielded(M["sweep"])
    return M


# ================================================================== parsing
_SRC = {}


def _src(path):
    """A source file the chart quotes (not mutated by the self-test)."""
    if path not in _SRC:
        _SRC[path] = open(path, encoding="utf-8").read()
    return _SRC[path]


def ftin(s):
    """'17 ft 4.9 in' | '17 ft 5 in' | '17.4 ft' -> feet."""
    m = re.match(r"\s*(\d+)\s*ft\s*([\d.]+)\s*in", s)
    if m:
        return int(m.group(1)) + float(m.group(2)) / 12
    m = re.match(r"\s*([\d.]+)\s*ft", s)
    return float(m.group(1)) if m else None


def num(s):
    return float(s.replace("−", "-").replace("+", "").strip())


class Cmp:
    def __init__(self):
        self.fails, self.n = [], 0

    def check(self, label, model, pub, tol, unit=""):
        self.n += 1
        if type(model).__name__ in ("bool", "bool_"):     # numpy bools do not subtract
            model = int(model)
        ok = pub is not None and model is not None and abs(model - pub) <= tol
        tag = "ok  " if ok else "FAIL"
        ms = "None" if model is None else f"{model:.3f}"
        ps = "NOT FOUND" if pub is None else f"{pub:.3f}"
        line = f"  {tag} {label}: model {ms}{unit}  published {ps}{unit}  (tol {tol})"
        if not ok:
            self.fails.append(line)
        return line

    def row(self, text, pattern, label):
        m = re.search(pattern, text, re.M)
        if not m:
            self.n += 1
            self.fails.append(f"  FAIL {label}: published row not found (pattern {pattern!r})")
        return m


def compare(doc, chart_md, M, n6lf_txt=None, pilot_md=None):
    C = Cmp(); out = []
    p = out.append

    # ---- Fig 5 claim: "to within 0.4%"
    m = C.row(doc, r"reproduces every point of Figure 5 to within ([\d.]+)%", "Fig 5 claim")
    if m:
        p(C.check("Fig 5 worst |diff| <= published bound", max(M["fig5_worst"], num(m.group(1))),
                  num(m.group(1)), 0.05, " %"))

    # ---- §3.1 perfect-ground table
    for f, lbl, pat in ((7.15, "17 ft on 40 m R", r"\| 17 ft on 40 m \| \*\*R = ([\d.]+) Ω"),
                        (14.15, "17 ft on 20 m R", r"\| 17 ft on 20 m \| R = ([\d.]+) Ω")):
        m = C.row(doc, pat, lbl)
        if m: p(C.check(lbl, M["pg"][f][0], num(m.group(1)), 0.06, " Ω"))
    m = C.row(doc, r"\| 17 ft on 15 m \| R ≈ (\d+)–(\d+) Ω", "17 ft on 15 m R range")
    if m:
        p(C.check("17 ft on 15 m R within published range",
                  min(max(M["pg"][21.2][0], num(m.group(1))), num(m.group(2))), M["pg"][21.2][0], 0.01, " Ω"))
    m = C.row(doc, r"\| 17 ft on 10 m \| \*\*R ≈ (\d+) Ω", "17 ft on 10 m R")
    if m: p(C.check("17 ft on 10 m R", M["pg"][28.4][0], num(m.group(1)), 15, " Ω"))
    m = C.row(doc, r"\*\*(\d+)% of 234/f, R = ([\d.]+) Ω\*\*", "resonance % of 234/f")
    if m:
        p(C.check("perfect-ground resonance, % of 234/f", 100 * M["pg_res"][14.15] / (234 / 14.15),
                  num(m.group(1)), 0.6, " %"))
        p(C.check("perfect-ground resonant R", M["pg_res_R"], num(m.group(2)), 0.06, " Ω"))

    # ---- §3.1 whip-length comparison table: perfect vs flat radials
    for band, f in (("20 m", 14.15), ("15 m", 21.2), ("10 m", 28.4)):
        m = C.row(doc, rf"^\| {band} \| [\d.]+ ft \| ([\d.]+) ft \| \*\*([\d.]+) ft\*\* \| ([\d.]+) ft \|$",
                  f"§3.1 whip table {band}")
        if m:
            p(C.check(f"§3.1 {band} whip over perfect ground", M["pg_res"][f], num(m.group(1)), 0.06, " ft"))
            p(C.check(f"§3.1 {band} whip over flat radials", M["whip_flat"][f], num(m.group(2)), 0.06, " ft"))
            p(C.check(f"§3.1 {band} 246/f column agrees with the model to 0.5%",
                      M["whip_flat"][f], num(m.group(3)), 0.005 * num(m.group(3)), " ft"))
    m = C.row(doc, r"over this package's flat elevated radials it\s+resonates at about ([\d.]+) MHz",
              "§3.1 17 ft whip resonance")
    if m: p(C.check("17 ft whip resonance over flat radials", M["f17"], num(m.group(1)), 0.05, " MHz"))

    # ---- §6.13 Case 2 table
    for band, f in (("40 m", 7.15), ("20 m", 14.15), ("15 m", 21.2), ("10 m", 28.4)):
        m = C.row(doc, rf"^\| {band} \| (\d+ ft [\d.]+ in) \| (\d+ ft [\d.]+ in) \| [\d.]+ in \| "
                       rf"\*\*\d+ ft [\d.]+ in\*\* \| (\d+)–(\d+) \| (\d+)–(\d+) Ω \|$", f"§6.13 {band}")
        if not m:
            continue
        L1, L2, R1, R2 = M["flat"][f]
        p(C.check(f"§6.13 {band} 1 radial", L1, ftin(m.group(1)), TOL_IN, " ft"))
        p(C.check(f"§6.13 {band} 2 radials", L2, ftin(m.group(2)), TOL_IN, " ft"))
        p(C.check(f"§6.13 {band} k/f low", min(L1, L2) * f, num(m.group(3)), 0.6))
        p(C.check(f"§6.13 {band} k/f high", max(L1, L2) * f, num(m.group(4)), 0.6))
        p(C.check(f"§6.13 {band} R, 2 radials", R2, num(m.group(5)), 0.6, " Ω"))
        p(C.check(f"§6.13 {band} R, 1 radial", R1, num(m.group(6)), 0.6, " Ω"))

    # ---- §6.13 height table
    for n in (1, 2, 4):
        m = C.row(doc, rf"^\| {n} \| \**([−+]?[\d.]+)%\** \| ([−+]?[\d.]+)% \| ([−+]?[\d.]+)% \| ([−+]?[\d.]+)% \|$",
                  f"§6.13 height row n={n}")
        if m:
            for J, g in zip((0.5, 1.0, 2.0, 5.0), m.groups()):
                p(C.check(f"§6.13 height n={n} J={J}", M["height"][(n, J)], num(g), 0.06, " %"))

    # ---- §6.14 fold table
    for band, f, tol in (("80 m", 3.75, 0.06), ("40 m", 7.15, 0.06), ("20 m", 14.15, 0.6)):
        m = C.row(doc, rf"^\| {band} \| \**([\d.]+) kHz\** \| \**([\d.]+) kHz\** \| \**([\d.]+) kHz\** \|$",
                  f"§6.14 fold {band}")
        if m:
            for n, g in zip((1, 2, 4), m.groups()):
                p(C.check(f"§6.14 fold {band} n={n}", M["fold"][(f, n)], num(g), tol, " kHz/in"))

    # ---- §9.1 whip / riser table
    rows = (("17 ft whip, base coil", 17.0, None),
            ("17 ft whip on a 4.5 ft aluminium riser", 21.5, 17.0),
            (r"\*\*25 ft whip\*\* \(e\.g\. Chameleon CHA SS25\), base coil", 25.0, 17.0),
            (r"\*\*25 ft whip on a 4\.5 ft aluminium riser\*\*", 29.5, 17.0))
    for lbl, L, ref in rows:
        m = C.row(doc, rf"^\| {lbl} \| [\d.~]+ λ \| ([\d.]+) Ω \| ([−\-]\d+) Ω \| (.+?) \|$", f"§9.1 {L} ft")
        if not m:
            continue
        r, x = M["riser"][L]
        p(C.check(f"§9.1 {L} ft R_rad", r, num(m.group(1)), 0.06, " Ω"))
        p(C.check(f"§9.1 {L} ft base X", x, num(m.group(2)), 0.6, " Ω"))
        if ref:
            g = [eta_db(r, x, q, rg) - eta_db(*M["riser"][ref], q, rg)
                 for rg in (5, 10, 25) for q in (100, 300)]
            mm = re.search(r"\+([\d.]+) to \+([\d.]+) dB", m.group(3))
            p(C.check(f"§9.1 {L} ft dB low", min(g), num(mm.group(1)) if mm else None, 0.06, " dB"))
            p(C.check(f"§9.1 {L} ft dB high", max(g), num(mm.group(2)) if mm else None, 0.06, " dB"))

    # ---- wire vs vertical (40 m)
    gw, gv = M["wv"]
    for el in (5, 10, 20, 30, 45):
        m = C.row(doc, rf"^\| {el}° \| ([−+]?[\d.]+) dBi \| ([−+]?[\d.]+) dBi \|$", f"wire/vert {el}°")
        if m:
            p(C.check(f"wire at 25 ft, {el}°", gw[el], num(m.group(1)), 0.15, " dBi"))
            p(C.check(f"vertical, {el}°", gv[el], num(m.group(2)), 0.15, " dBi"))
    m = C.row(doc, r"^\| 90° \(overhead\) \| ([−+]?[\d.]+) dBi \| null \|$", "wire/vert 90°")
    if m:
        p(C.check("wire at 25 ft, overhead", gw[90], num(m.group(1)), 0.15, " dBi"))
        p(C.check("vertical overhead is a null (< -20 dBi)", max(gv[90], -20.0), -20.0, 0.0, " dBi"))

    # ---- coil height
    m = C.row(doc, r"raises\s+R_rad from ([\d.]+) to ([\d.]+) Ω", "coil R_rad")
    if m:
        p(C.check("coil at base, R_rad", M["coil_rr"][0.0], num(m.group(1)), 0.06, " Ω"))
        p(C.check("coil 3 ft up, R_rad", M["coil_rr"][3.0], num(m.group(2)), 0.06, " Ω"))
    for lbl, rg in (("10 Ω", 10.0), ("25 Ω", 25.0)):
        m = C.row(doc, rf"^\| {lbl} \| \+([\d.]+) dB \| \+([\d.]+) dB \|$", f"coil height {lbl}")
        if m:
            for hc, g in zip((3.0, 4.5), m.groups()):
                for Q in (100, 300):     # the doc says Q 100 and 300 agree to 0.1 dB here
                    p(C.check(f"coil {hc} ft up, Rg {lbl}, Q {Q}", M["coil"][(Q, rg)][hc], num(g), 0.1, " dB"))
    m = C.row(doc, r"^\| None \| \+([\d.]+) to \+([\d.]+) dB \| \+([\d.]+) to \+([\d.]+) dB \|$", "coil height none")
    if m:
        for hc, lo, hi in ((3.0, m.group(1), m.group(2)), (4.5, m.group(3), m.group(4))):
            v = [M["coil"][(Q, 0.0)][hc] for Q in (100, 300)]
            p(C.check(f"coil {hc} ft up, no ground loss, low", min(v), num(lo), 0.05, " dB"))
            p(C.check(f"coil {hc} ft up, no ground loss, high", max(v), num(hi), 0.05, " dB"))

    # ---- station cut chart
    for row in M["chart"]:
        band = row["band"]
        m = C.row(chart_md, rf"^\| {band} \| (\d+ ft \d+ in) \| \*\*(\d+ ft \d+ in)\*\* \| ([^|]+) \| "
                            rf"(yes|no) \| ([^|]+) \| ([\d.]+) Ω \| ([\d.]+) \|", f"chart {band}")
        if not m:
            continue
        p(C.check(f"chart {band} one radial", row["L1"], ftin(m.group(1)), 0.51 / 12, " ft"))
        p(C.check(f"chart {band} two radials", row["L2"], ftin(m.group(2)), 0.51 / 12, " ft"))
        whip_pub = 25.0 if "full" in m.group(3) else ftin(m.group(3))
        p(C.check(f"chart {band} whip start", row["whip"], whip_pub, 0.01, " ft"))
        cm = re.match(r"\s*≈?([\d.]+) µH", m.group(5))
        if row["loaded"]:
            p(C.check(f"chart {band} coil", row["coil"], num(cm.group(1)) if cm else None, 0.06, " µH"))
        p(C.check(f"chart {band} R", row["R"], num(m.group(6)), 0.06, " Ω"))
        p(C.check(f"chart {band} SWR", row["swr"], num(m.group(7)), 0.006))
        # extra line loss in 25 ft of RG-58 at the MODELLED SWR ([^8])
        lm = C.row(chart_md, rf"^\| {band} \|(?:[^|]*\|){{7}} ([\d.]+) dB", f"chart {band} line loss")
        if lm:
            xl = coax_loss.total_loss("RG-58", row["f"], 25.0, row["swr"]) - \
                coax_loss.matched_loss("RG-58", row["f"], 25.0)
            p(C.check(f"chart {band} extra line loss", xl, num(lm.group(1)), 0.0051, " dB"))
        # Soil -> whip ([^5]): the whip's travel between good and poor soil, 30-10 m
        sm = C.row(chart_md, rf"^\| {band} \|(?:[^|]*\|){{8}} ([^|]+?) \|$", f"chart {band} soil -> whip")
        if sm:
            if row["travel_in"] is None:
                p(C.check(f"chart {band} soil -> whip is a dash", sm.group(1).strip() == "—", True, 0))
            else:
                tm = re.match(r"([\d.]+) in", sm.group(1).strip())
                p(C.check(f"chart {band} soil -> whip", row["travel_in"], num(tm.group(1)) if tm else None, 0.051, " in"))

    # loaded bands at the coil-Q bracket: [^1] (R, SWR) and [^3] (stack penalty)
    lo = {r["band"]: r for r in M["chart"] if r["loaded"]}
    if lo:
        b60, b40 = lo["60 m"]["byQ"], lo["40 m"]["byQ"]
        for Q, lbl in ((25, "At Q 25"), (100, "At Q 100"), (None, "A lossless coil would give")):
            m = C.row(chart_md, rf"{lbl}:?(?:\s+60 m)?\s+([\d.]+) Ω\s+\(([\d.]+):1\),?\s+(?:40 m|and)\s+"
                                rf"([\d.]+) Ω\s+\(([\d.]+):1\)", f"chart [^1] {lbl}")
            if not m:
                continue
            for bq, i, band in ((b60, 1, "60 m"), (b40, 3, "40 m")):
                st = bq[Q]["stack"]
                p(C.check(f"chart [^1] {band} Q {Q} R", st["R"], num(m.group(i)), 0.06, " Ω"))
                p(C.check(f"chart [^1] {band} Q {Q} SWR", st["swr"], num(m.group(i + 1)), 0.006))
        for Q in (25, 47, 100):
            m = C.row(chart_md, rf"Q {Q}, (?:stack )?([\d.]+) / ([\d.]+) dB\s+worse", f"chart [^3] Q {Q}")
            if not m:
                continue
            for bq, i, band in ((b60, 1, "60 m"), (b40, 2, "40 m")):
                cost = bq[Q]["full"]["gain"] - bq[Q]["stack"]["gain"]
                p(C.check(f"chart [^3] {band} Q {Q} stack penalty", cost, num(m.group(i)), 0.0051, " dB"))

    # ---- station cut chart: notes, ladder and Build section (rf.chart_extra)
    if "chart_x" in M:
        X, rows = M["chart_x"], M["chart"]
        by = {r["band"]: r for r in rows}
        W = r"\s+"                                  # prose may wrap anywhere

        def ftin_r(x):                              # nearest inch, as printed
            n = round(x * 12)
            return n // 12 + (n % 12) / 12

        # one- against two-radial cut
        m = C.row(chart_md, rf"On{W}30–10{W}m{W}the{W}one-radial{W}cut{W}is{W}shorter:{W}the{W}two{W}differ{W}by{W}([\d.]+)–([\d.]+){W}in\.",
                  "chart d12 30-10 m")
        if m:
            d = [X["d12_in"][b] for b in ("30 m", "20 m", "17 m", "15 m", "12 m", "10 m")]
            p(C.check("chart d12 30-10 m min", min(d), num(m.group(1)), 0.051, " in"))
            p(C.check("chart d12 30-10 m max", max(d), num(m.group(2)), 0.051, " in"))
        C.row(chart_md, rf"On{W}60{W}and{W}40{W}m{W}both{W}columns{W}are{W}the{W}free-space{W}quarter{W}wave",
              "chart 60/40 m radial columns = free-space quarter wave")
        for b in ("60 m", "40 m"):
            q4 = rf._SM.LAMBDA_FT / (4 * by[b]["f"])
            p(C.check(f"chart {b} one radial = two = engine's lambda/4", max(abs(by[b]["L1"] - q4), abs(by[b]["L2"] - q4)),
                      0.0, 1e-9, " ft"))
        # item 9 on every 30-10 m row: sane root, |AGT| under the engine's tolerance, and
        # segmentation convergence of the cut, the whip and R x AGT
        cv = X.get("conv", {})
        for b in ("30 m", "20 m", "17 m", "15 m", "12 m", "10 m"):
            o = by[b]["op"]
            p(C.check(f"chart {b}: R sane, X = 0", (5.0 < o["R_raw"] < 200.0) and abs(o["X"]) < 1.0, True, 0))
            p(C.check(f"chart {b}: |AGT| < engine tolerance", abs(o["agt_db"]), 0.0, rf.ENGINE_AGT_TOL_DB, " dB"))
            p(C.check(f"chart {b}: whip start inside the 25 ft whip", by[b]["whip"] <= rf.WHIP_MAX_FT, True, 0))
            c = cv.get(b, {}).get(0.25)
            p(C.check(f"chart {b}: seg 0.25 ft present", c is not None, True, 0))
        m = C.row(chart_md, rf"on{W}30–10{W}m{W}the{W}AGT{W}reads{W}\+([\d.]+){W}to{W}\+([\d.]+){W}dB\.{W}Halving{W}the{W}segment"
                            rf"{W}length{W}moves{W}every{W}30–10{W}m{W}cut{W}by{W}under{W}([\d.]+){W}in{W}and{W}R{W}×{W}AGT{W}by"
                            rf"{W}under{W}([\d.]+)%", "chart [^6] AGT and convergence")
        if m and cv:
            un = [r for r in rows if not r["loaded"]]
            ag = [r["op"]["agt_db"] for r in un]
            p(C.check("chart [^6] 30-10 m AGT min", min(ag), num(m.group(1)), 0.0051, " dB"))
            p(C.check("chart [^6] 30-10 m AGT max", max(ag), num(m.group(2)), 0.0051, " dB"))
            dl = max(12 * abs(cv[r["band"]][0.25][k] - r[k]) for r in un for k in ("L1", "L2"))
            dr = max(100 * abs(cv[r["band"]][0.25]["op"]["R"] / r["R"] - 1) for r in un)
            p(C.check("chart [^6] cut convergence < printed", dl < num(m.group(3)), True, 0))
            p(C.check("chart [^6] cut convergence bound tight (within 0.1 in)", num(m.group(3)) - dl, 0.0, 0.1, " in"))
            p(C.check("chart [^6] R x AGT convergence < printed", dr < num(m.group(4)), True, 0))
        o = X["one10"]
        if "conv" in o:
            p(C.check("chart [^2] R converged (0.5 -> 0.25 ft, relative)", abs(o["conv"]["R"] / o["R"] - 1), 0.0, 0.01))
            p(C.check("chart [^2] gain one converged", o["conv"]["g1"], o["g1"], 0.03, " dB"))
            p(C.check("chart [^2] gain two converged", o["conv"]["g2"], o["g2"], 0.03, " dB"))
        # segment ladder
        prev = 0
        for b, add, tot, j in X["ladder"]:
            m = C.row(chart_md, rf"^\| \*\*\+?[A-F]\*\* \| (\d+ ft \d+ in) \| (\d+ ft \d+ in) \| {b} \| (\d+) \|$",
                      f"chart ladder {b}")
            if m:
                p(C.check(f"chart ladder {b} add", add / 12, ftin(m.group(1)), 0.01, " ft"))
                p(C.check(f"chart ladder {b} total", tot / 12, ftin(m.group(2)), 0.01, " ft"))
                p(C.check(f"chart ladder {b} joints", j, num(m.group(3)), 0))
        m = C.row(chart_md, r"^(\d+ ft \d+ in) per radial\. Two radials = two sets, about ([\d.]+) ft of wire",
                  "chart ladder total")
        if m:
            p(C.check("chart stack per radial", X["stack_in"] / 12, ftin(m.group(1)), 0.01, " ft"))
            p(C.check("chart wire for two sets", X["wire_two_sets_ft"], num(m.group(2)), 0.51, " ft"))
        stacks = re.findall(rf"full{W}(\d+{W}ft{W}\d+{W}in){W}stack", chart_md)
        if len(stacks) < 2:
            C.n += 1; C.fails.append("  FAIL chart 'full ... stack' mentions: fewer than 2 found")
        for k, st in enumerate(stacks):
            p(C.check(f"chart 'full stack' mention {k + 1}", X["stack_in"] / 12, ftin(re.sub(W, " ", st)), 0.01, " ft"))
        m = C.row(chart_md, rf"assembly{W}to{W}(\d+{W}ft{W}\d+{W}in)", "chart Build: assembly to")
        if m:
            p(C.check("chart Build: A+B", X["ladder"][1][2] / 12, ftin(re.sub(W, " ", m.group(1))), 0.01, " ft"))
        m = C.row(chart_md, r"at (\d+), (\d+) and (\d+) in they are easy to confuse", "chart Label B C D")
        if m:
            for k in range(3):
                p(C.check(f"chart Label {'BCD'[k]}", X["ladder"][k + 1][1], num(m.group(k + 1)), 0, " in"))

        # [^9] insulated radials
        ba, er = rf.CHART_INSUL
        m = C.row(chart_md, rf"b/a{W}([\d.]+)\){W}with{W}W4RNL's{W}distributed-inductance{W}model{W}at{W}PVC{W}εr{W}([\d.]+):",
                  "chart [^9] b/a, eps_r")
        if m:
            p(C.check("chart [^9] b/a", ba, num(m.group(1)), 0.006))
            p(C.check("chart [^9] eps_r", er, num(m.group(2)), 0.0))
        m = C.row(chart_md, rf"known{W}only{W}to{W}about{W}([\d.]+)–([\d.]+)\.", "chart [^9] eps bracket")
        if m:
            p(C.check("chart [^9] eps_r low", rf.EPS_BRACKET[0], num(m.group(1)), 0.0))
            p(C.check("chart [^9] eps_r high", rf.EPS_BRACKET[1], num(m.group(2)), 0.0))
        m = C.row(chart_md, rf"On{W}20{W}m,{W}εr{W}3\.0{W}lengthens{W}the{W}cut{W}by{W}([\d.]+){W}in{W}and{W}εr{W}4\.5{W}"
                            rf"shortens{W}it{W}by{W}([\d.]+){W}in{W}\(30{W}m:{W}\+([\d.]+){W}/{W}−([\d.]+){W}in\)",
                  "chart [^9] eps effect")
        if m:
            e = X["eps"]
            p(C.check("chart [^9] 20 m eps 3.0", e["20 m"][3.0], num(m.group(1)), 0.051, " in"))
            p(C.check("chart [^9] 20 m eps 4.5", -e["20 m"][4.5], num(m.group(2)), 0.051, " in"))
            p(C.check("chart [^9] 30 m eps 3.0", e["30 m"][3.0], num(m.group(3)), 0.051, " in"))
            p(C.check("chart [^9] 30 m eps 4.5", -e["30 m"][4.5], num(m.group(4)), 0.051, " in"))
        m = C.row(chart_md, rf"owner's{W}existing{W}20{W}m{W}cut,{W}(\d+{W}ft{W}[\d.]+{W}in){W}of{W}this{W}wire,{W}is{W}"
                            rf"([\d.]+){W}in{W}shorter{W}than{W}the{W}(\d+{W}ft{W}[\d.]+{W}in){W}modelled{W}here;{W}over{W}it"
                            rf"{W}the{W}whip{W}resonates{W}at{W}(\d+{W}ft{W}[\d.]+{W}in)", "chart [^9] owner's cut")
        if m:
            own = ftin(re.sub(W, " ", m.group(1)))
            cm = re.search(r"M\.Antenna\(14\.0, n, 5\.0, (\d+) \+ ([\d.]+) / 12", _src(CALIBRATE_PATH))
            src = int(cm.group(1)) + float(cm.group(2)) / 12 if cm else None
            p(C.check("chart [^9] owner's cut = sweep/calibrate.py C2", src, own, 0.001, " ft"))
            p(C.check("chart [^9] owner's cut = radial_flat.OWNER_20M_RADIAL_FT", rf.OWNER_20M_RADIAL_FT, own, 0.001, " ft"))
            p(C.check("chart [^9] modelled 20 m cut", by["20 m"]["L2"], ftin(re.sub(W, " ", m.group(3))), TOL_IN, " ft"))
            p(C.check("chart [^9] owner's cut shorter by", 12 * (by["20 m"]["L2"] - own), num(m.group(2)), 0.051, " in"))
            p(C.check("chart [^9] whip over the owner's cut", X["owner20_whip"], ftin(re.sub(W, " ", m.group(4))), TOL_IN, " ft"))
        if re.search(r"#18 or #22", chart_md):
            C.n += 1; C.fails.append("  FAIL chart: '#18 or #22' is back, but only UL 1015 #18 is modelled")
        # Owner's directive 2026-10-05: the chart describes the owner's hardware only. Any mention
        # of thin- or bare-wire modelling (or of another wire gauge as the model) fails.
        C.n += 1
        ban = re.search(r"\bthin\b|\bbare\b|#18\s+wire|#22|no\.?\s*18\s+wire|wire\s+model(?:led)?\s+as\s+#",
                        chart_md, re.I)
        if ban:
            C.fails.append(f"  FAIL chart: mentions thin- or bare-wire modelling ({ban.group(0)!r}); "
                           "the chart describes the owner's hardware only")

        # [^1] Q 47 provenance and the line-loss column reference
        meas = _src(COIL_MEAS_PATH)
        m = C.row(chart_md, rf"\*\*Q{W}47\*\*[^.]*\.{W}That{W}is{W}KA7OEI's{W}measured{W}HF{W}Q{W}of{W}the{W}\*sibling\*{W}"
                            rf"JPC-7/12{W}stainless{W}coil{W}\(about{W}([\d.]+){W}µH{W}at{W}([\d.]+){W}MHz\)",
                  "chart [^1] Q 47 provenance")
        if m:
            km = re.search(rf"slider{W}at{W}the{W}40{W}m{W}mark{W}\(~(\d+){W}µH\),{W}~([\d.]+){W}MHz", meas)
            qm = re.search(r"unloaded Qu: (\d+)", meas)
            p(C.check("chart [^1] KA7OEI Qu = COIL_Q_CENTRAL", num(qm.group(1)) if qm else None,
                      rf.COIL_Q_CENTRAL, 0))
            p(C.check("chart [^1] KA7OEI uH", num(km.group(1)) if km else None, num(m.group(1)), 0))
            p(C.check("chart [^1] KA7OEI MHz", num(km.group(2)) if km else None, num(m.group(2)), 0))
        m = C.row(chart_md, rf"JPC-350's{W}Q{W}is{W}unmeasured{W}above{W}([\d.]+){W}MHz:{W}its{W}only{W}readings,{W}"
                            rf"Q{W}(\d+)–(\d+){W}at{W}the{W}full{W}(\d+){W}µH{W}from{W}([\d.]+){W}to{W}([\d.]+){W}MHz",
                  "chart [^1] JPC-350 Q readings")
        if m:
            sec = meas.split("## Q at maximum setting", 1)[-1].split("\n## ", 1)[0]
            tab = [tuple(map(float, t)) for t in
                   re.findall(r"^\| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|$", sec, re.M)]
            um = re.search(r"Q above ([\d.]+) MHz is not measured", meas)
            lm = re.search(r"A fit\s+of L = ([\d.]+) µH", meas)
            p(C.check("chart [^1] unmeasured above (MHz)", num(um.group(1)) if um else None, num(m.group(1)), 0))
            p(C.check("chart [^1] JPC-350 Q min", min(t[3] for t in tab) if tab else None, num(m.group(2)), 0))
            p(C.check("chart [^1] JPC-350 Q max", max(t[3] for t in tab) if tab else None, num(m.group(3)), 0))
            p(C.check("chart [^1] JPC-350 full L", float(lm.group(1)) if lm else None, num(m.group(4)), 0.5, " µH"))
            p(C.check("chart [^1] JPC-350 f min", min(t[0] for t in tab) if tab else None, num(m.group(5)), 0))
            p(C.check("chart [^1] JPC-350 f max", max(t[0] for t in tab) if tab else None, num(m.group(6)), 0))
        C.row(chart_md, rf"real{W}cost{W}of{W}the{W}mismatch{W}is{W}the{W}\*\*Extra{W}line{W}loss\*\*{W}column",
              "chart [^1] names the Extra line loss column")
        if re.search(rf"last{W}column", chart_md):
            C.n += 1; C.fails.append("  FAIL chart: 'last column' -- Extra line loss is not the last column")

        # [^2] 10 m single radial
        o = X["one10"]
        m = C.row(chart_md, rf"\(the{W}one-radial{W}cut\):{W}([\d.]+){W}Ω{W}over{W}average{W}soil,{W}([\d.]+):1", "chart [^2] R")
        if m:
            p(C.check("chart [^2] 10 m one radial R", o["R"], num(m.group(1)), 0.06, " Ω"))
            p(C.check("chart [^2] 10 m one radial SWR", o["swr"], num(m.group(2)), 0.006))
        m = C.row(chart_md, rf"is{W}([−\d.]+){W}dB{W}with{W}one{W}radial{W}against{W}([−\d.]+){W}dB{W}with{W}two", "chart [^2] gain")
        if m:
            p(C.check("chart [^2] 10 m avg gain one", o["g1"], num(m.group(1)), 0.051, " dB"))
            p(C.check("chart [^2] 10 m avg gain two", o["g2"], num(m.group(2)), 0.051, " dB"))

        # [^3] loaded bands
        L = X["loaded"]
        m = C.row(chart_md, rf"full-length{W}radials{W}\((\d+{W}ft{W}\d+{W}in){W}and{W}(\d+{W}ft{W}\d+{W}in){W}take{W}"
                            rf"([\d.]+){W}and{W}([\d.]+){W}µH\):{W}([\d.]+)×{W}on{W}60{W}m{W}and{W}([\d.]+)×{W}on{W}40{W}m",
                  "chart [^3] full radials, coil, ratio")
        if m:
            p(C.check("chart [^3] 60 m full radial", by["60 m"]["L2"], ftin(re.sub(W, " ", m.group(1))), 0.51 / 12, " ft"))
            p(C.check("chart [^3] 40 m full radial", by["40 m"]["L2"], ftin(re.sub(W, " ", m.group(2))), 0.51 / 12, " ft"))
            p(C.check("chart [^3] 60 m full-radial coil", L["60 m"]["full_coil"], num(m.group(3)), 0.051, " µH"))
            p(C.check("chart [^3] 40 m full-radial coil", L["40 m"]["full_coil"], num(m.group(4)), 0.051, " µH"))
            p(C.check("chart [^3] 60 m inductance ratio", L["60 m"]["ratio"], num(m.group(5)), 0.051))
            p(C.check("chart [^3] 40 m inductance ratio", L["40 m"]["ratio"], num(m.group(6)), 0.051))
        # the 60/40 m rows are the sweep engine's hardware model, AGT-corrected (item 9)
        for b in ("60 m", "40 m"):
            for Q, pair in by[b]["byQ"].items():
                for k, o in pair.items():
                    lab = f"chart {b} Q {Q or 'lossless'} {k}"
                    p(C.check(f"{lab}: single series root, status ok", (o["status"], o["n_roots"]) == ("ok", 1), True, 0))
                    p(C.check(f"{lab}: R sane (not the parallel resonance)", 5.0 < o["R_raw"] < 200.0, True, 0))
                    p(C.check(f"{lab}: coil inside the JPC-350's measured range",
                              rf._SM.COIL_L_RANGE[0] <= o["coil"] <= rf._SM.COIL_L_RANGE[1], True, 0))
                    p(C.check(f"{lab}: surrogate root re-solved directly", o["surrogate_err"], 0.0, 0.05, " Ω"))
                    p(C.check(f"{lab}: |AGT| < 0.2 dB", abs(o["agt_db"]), 0.0, 0.2, " dB"))
        m = C.row(chart_md, rf"stack{W}geometries{W}read{W}([−\d.]+){W}dB{W}\(60{W}m\){W}and{W}([−\d.]+){W}dB{W}\(40{W}m\),"
                            rf"{W}so{W}uncorrected{W}R{W}would{W}be{W}about{W}([\d.]+)%{W}and{W}([\d.]+)%{W}high", "chart [^3] AGT")
        if m:
            for b, i in (("60 m", 1), ("40 m", 2)):
                a = L[b]["agt_db"]
                p(C.check(f"chart [^3] {b} stack AGT", a, num(m.group(i)), 0.0051, " dB"))
                p(C.check(f"chart [^3] {b} uncorrected R high by", 100 * (1 - 10 ** (a / 10)), num(m.group(2 + i)), 0.051, " %"))
        m = C.row(chart_md, rf"Halving{W}the{W}segment{W}length{W}leaves{W}it{W}at{W}([\d.]+){W}and{W}([\d.]+){W}µH,{W}while"
                            rf"{W}R{W}and{W}gain{W}move{W}by{W}under{W}(\d+)%{W}and{W}([\d.]+){W}dB", "chart [^3] convergence")
        if m:
            for b, i in (("60 m", 1), ("40 m", 2)):
                q = by[b]["byQ"][rf.COIL_Q_CENTRAL]
                for sg, c in L[b]["conv"].items():
                    p(C.check(f"chart [^3] {b} coil at {sg} ft segments", c["stack"]["coil"], num(m.group(i)), 0.051, " µH"))
                    p(C.check(f"chart [^3] {b} seg {sg} ft is half the engine's", sg, rf.ENGINE_SEG_FT / 2, 1e-9, " ft"))
                    for k in ("stack", "full"):
                        p(C.check(f"chart [^3] {b} {k} R x AGT converged (< printed %)",
                                  100 * abs(c[k]["R"] / q[k]["R"] - 1) < num(m.group(3)), True, 0))
                        p(C.check(f"chart [^3] {b} {k} AGT-corrected gain converged (< printed dB)",
                                  abs(c[k]["gain"] - q[k]["gain"]) < num(m.group(4)), True, 0))
        m = C.row(chart_md, rf"±(\d+){W}mm{W}in{W}every{W}whip{W}section,{W}or{W}±1/(\d+){W}in{W}in{W}the{W}MO-3,{W}moves{W}it"
                            rf"{W}by{W}under{W}([\d.]+){W}µH", "chart [^3] diameter bracket")
        if m:
            p(C.check("chart [^3] whip bracket mm (as modelled)", rf.DIAM_WHIP_MM, num(m.group(1)), 0))
            p(C.check("chart [^3] MO-3 bracket 1/n in (as modelled)", 1 / rf.DIAM_MO3_IN, num(m.group(2)), 1e-9))
            for b in ("60 m", "40 m"):
                c0 = by[b]["coil"]
                worst = max(abs(v["coil"] - c0) for v in L[b]["diam"].values())
                p(C.check(f"chart [^3] {b} diameter bracket moves coil < printed", worst < num(m.group(3)), True, 0))
        m = C.row(chart_md, rf"AGT{W}correction{W}moves{W}these{W}penalties{W}by{W}about{W}([\d.]+){W}dB", "chart [^3] AGT on penalty")
        if m:
            for b in ("60 m", "40 m"):
                p(C.check(f"chart [^3] {b} Q 47 penalty, uncorrected minus corrected",
                          abs(L[b]["penalty_raw"] - L[b]["penalty"]), num(m.group(1)), 0.0051, " dB"))
        for old in ("17.8 µH", "5.8 µH", "thin-wire", "not AGT-corrected", "probably pessimistic"):
            C.n += 1
            if old in chart_md:
                C.fails.append(f"  FAIL chart: '{old}' is back (thin-wire 60/40 m model, superseded)")
        m = C.row(chart_md, rf"lossless{W}coil{W}the{W}stack{W}is{W}within{W}([\d.]+){W}dB", "chart [^3] lossless")
        if m:
            worst = max(abs(by[b]["byQ"][None]["full"]["gain"] - by[b]["byQ"][None]["stack"]["gain"])
                        for b in ("60 m", "40 m"))
            p(C.check("chart [^3] lossless stack penalty bound", round(worst + 0.049, 1), num(m.group(1)), 0.001, " dB"))
        m = C.row(chart_md, rf"buy{W}back{W}([\d.]+)–([\d.]+){W}dB{W}at{W}Q{W}47{W}for{W}about{W}(\d+){W}ft{W}\(60{W}m\){W}"
                            rf"or{W}(\d+){W}ft{W}\(40{W}m\)", "chart [^3] dedicated radials")
        if m:
            pen = [L[b]["penalty"] for b in ("60 m", "40 m")]
            p(C.check("chart [^3] dedicated radials buy (min)", min(pen), num(m.group(1)), 0.0051, " dB"))
            p(C.check("chart [^3] dedicated radials buy (max)", max(pen), num(m.group(2)), 0.0051, " dB"))
            p(C.check("chart [^3] 60 m extra wire", L["60 m"]["extra_ft"], num(m.group(3)), 0.51, " ft"))
            p(C.check("chart [^3] 40 m extra wire", L["40 m"]["extra_ft"], num(m.group(4)), 0.51, " ft"))
        m = C.row(chart_md, rf"At{W}Q{W}47,{W}±(\d+)%{W}of{W}stack{W}length,{W}with{W}the{W}coil{W}retuned,{W}gives{W}SWR{W}"
                            rf"([\d.]+)–([\d.]+){W}on{W}60{W}m{W}and{W}([\d.]+)–([\d.]+){W}on{W}40{W}m", "chart [^3] tolerance")
        if m:
            p(C.check("chart [^3] tolerance %", 100 * (rf.STACK_TOL[1] - 1), num(m.group(1)), 1e-9, " %"))
            p(C.check("chart [^3] tolerance % (low side)", 100 * (1 - rf.STACK_TOL[0]), num(m.group(1)), 1e-9, " %"))
            for b, i in (("60 m", 2), ("40 m", 4)):
                ts = L[b]["tol_swr"]
                p(C.check(f"chart [^3] {b} SWR at -15%", min(ts.values()), num(m.group(i)), 0.006))
                p(C.check(f"chart [^3] {b} SWR at +15%", max(ts.values()), num(m.group(i + 1)), 0.006))

        # [^4] contact loss: 2 radials x j joints x Rc x (1/2)^2
        c10, c50 = X["contact"][rf.CONTACT_OHM[0]], X["contact"][rf.CONTACT_OHM[1]]
        m = C.row(chart_md, rf"Two{W}radials{W}×{W}(\d+){W}joints{W}×{W}(\d+){W}mΩ{W}×{W}\(½\)²{W}={W}(\d+){W}mΩ{W}in{W}series"
                            rf"[\s\S]*?\((\d+){W}m,{W}([\d.]+){W}Ω\):{W}10·log\(1{W}\+{W}([\d.]+)/([\d.]+)\){W}={W}([\d.]+){W}dB\."
                            rf"{W}At{W}(\d+){W}mΩ{W}per{W}joint,{W}(\d+){W}mΩ:{W}([\d.]+){W}dB", "chart [^4] contact loss")
        if m:
            _, b10, R10, j10 = c10
            p(C.check("chart [^4] joints", j10, num(m.group(1)), 0))
            p(C.check("chart [^4] mOhm per joint", 1000 * rf.CONTACT_OHM[0], num(m.group(2)), 0))
            p(C.check("chart [^4] series mOhm", 1000 * 2 * j10 * rf.CONTACT_OHM[0] * 0.25, num(m.group(3)), 0.001))
            p(C.check("chart [^4] worst band", float(b10.split()[0]), num(m.group(4)), 0))
            p(C.check("chart [^4] R", R10, num(m.group(5)), 0.06, " Ω"))
            p(C.check("chart [^4] arithmetic numerator", 2 * j10 * rf.CONTACT_OHM[0] * 0.25, num(m.group(6)), 1e-6))
            p(C.check("chart [^4] arithmetic denominator", R10, num(m.group(7)), 0.06))
            p(C.check("chart [^4] 10 mOhm dB", c10[0], num(m.group(8)), 0.00006, " dB"))
            p(C.check("chart [^4] second mOhm per joint", 1000 * rf.CONTACT_OHM[1], num(m.group(9)), 0))
            p(C.check("chart [^4] 50 mOhm series", 1000 * 2 * c50[3] * rf.CONTACT_OHM[1] * 0.25, num(m.group(10)), 0.001))
            p(C.check("chart [^4] 50 mOhm dB", c50[0], num(m.group(11)), 0.0006, " dB"))

        # Build: tension, sag, weight, strength
        m = C.row(chart_md, rf"UL{W}1015{W}#18{W}at{W}(\d+)–(\d+){W}lb{W}tension\*\*{W}→{W}about{W}([\d.]+)–([\d.]+){W}in{W}of{W}sag"
                            rf"{W}on{W}the{W}longest{W}run,{W}(\d+{W}ft{W}\d+{W}in)", "chart Build sag")
        if m:
            p(C.check("chart Build tension low", rf.TENSION_LB[0], num(m.group(1)), 0))
            p(C.check("chart Build tension high", rf.TENSION_LB[1], num(m.group(2)), 0))
            p(C.check("chart Build sag low", X["sag_in"][0], num(m.group(3)), 0.051, " in"))
            p(C.check("chart Build sag high", X["sag_in"][1], num(m.group(4)), 0.051, " in"))
            p(C.check("chart Build longest run", X["stack_in"] / 12, ftin(re.sub(W, " ", m.group(5))), 0.01, " ft"))
        m = C.row(chart_md, rf"w{W}={W}([\d.]+)–([\d.]+){W}lb{W}per{W}1000{W}ft,{W}DERIVED[\s\S]*?(\d+){W}×{W}(\d+){W}AWG{W}copper,"
                            rf"{W}PVC{W}([\d.]+){W}in{W}OD,{W}PVC{W}density{W}([\d.]+)–([\d.]+){W}g/cm³", "chart Build weight")
        if m:
            p(C.check("chart Build weight low", X["weight_lb_kft"][0], num(m.group(1)), 0.051, " lb/kft"))
            p(C.check("chart Build weight high", X["weight_lb_kft"][1], num(m.group(2)), 0.051, " lb/kft"))
            p(C.check("chart Build strands", rf.UL1015_STRANDS, num(m.group(3)), 0))
            p(C.check("chart Build strand AWG", rf.UL1015_STRAND_AWG, num(m.group(4)), 0))
            p(C.check("chart Build OD", rf.UL1015_OD_IN, num(m.group(5)), 0))
            p(C.check("chart Build PVC density low", rf.PVC_G_CC[0], num(m.group(6)), 0))
            p(C.check("chart Build PVC density high", rf.PVC_G_CC[1], num(m.group(7)), 0))
        m = C.row(chart_md, rf"copper{W}breaks{W}at{W}about{W}(\d+)–(\d+){W}lb{W}and{W}yields{W}near{W}(\d+){W}lb{W}\(annealed{W}"
                            rf"copper,{W}(\d+)–(\d+){W}ksi{W}and{W}(\d+){W}ksi{W}assumed\),{W}so{W}(\d+)–(\d+){W}lb{W}is{W}well{W}inside",
                  "chart Build strength")
        if m:
            p(C.check("chart Build break low", X["break_lb"][0], num(m.group(1)), 0.51, " lb"))
            p(C.check("chart Build break high", X["break_lb"][1], num(m.group(2)), 0.51, " lb"))
            p(C.check("chart Build yield", X["yield_lb"], num(m.group(3)), 0.51, " lb"))
            p(C.check("chart Build UTS low", rf.CU_UTS_KSI[0], num(m.group(4)), 0))
            p(C.check("chart Build UTS high", rf.CU_UTS_KSI[1], num(m.group(5)), 0))
            p(C.check("chart Build yield ksi", rf.CU_YIELD_KSI, num(m.group(6)), 0))
            p(C.check("chart Build tension inside yield", rf.TENSION_LB[1] < X["yield_lb"], True, 0))

        # [^7] KJ6ER 10 m radial, against the master's §6.13 Case 1 table
        m = C.row(chart_md, rf"10{W}m:{W}KJ6ER's{W}([\d.]+){W}ft{W}against{W}(\d+{W}ft{W}\d+{W}in){W}here,{W}(\d+)%{W}shorter",
                  "chart [^7]")
        if m:
            sec = doc.split("Radial ÷ whip", 1)[-1][:1500]
            dm = re.search(r"^\| 10 m \| [\d.]+ ft \| \*\*([\d.]+) ft\*\* \|", sec, re.M)
            kj = num(dm.group(1)) if dm else None
            p(C.check("chart [^7] KJ6ER 10 m = master §6.13 Case 1", kj, num(m.group(1)), 0, " ft"))
            here = ftin(re.sub(W, " ", m.group(2)))
            p(C.check("chart [^7] 10 m cut", ftin_r(by["10 m"]["L2"]), here, 0.001, " ft"))
            p(C.check("chart [^7] % shorter", 100 * (1 - kj / here) if kj else None, num(m.group(3)), 0.51, " %"))

        # [^6] Fig 5 figure as quoted in the chart
        m = C.row(chart_md, rf"Fig{W}5\){W}to{W}within{W}([\d.]+)%", "chart [^6] Fig 5")
        if m:
            p(C.check("chart [^6] Fig 5 worst %", M["fig5_worst"], num(m.group(1)), 0.051, " %"))

    # ---- station cut chart: independent builder (no radial_flat, no sweep import)
    if "indep_station" in M and "rf_targets" in M:
        I, T = M["indep_station"], M["rf_targets"]
        # 20 m: tapered whip = UL 1015 radial. The engine's own 0.5 -> 0.25 ft halving moves the
        # cut 0.15% and R x AGT 0.04%; this builder runs at 0.25 ft, hence 0.4% and 1.5%.
        p(C.check("indep builder (tapered): 20 m two-radial cut vs chart engine path (relative)",
                  None if None in (I["L20"], T["L20"]) else abs(I["L20"] / T["L20"] - 1), 0.0, 0.004))
        # 40 m: owner's tapered whip + MO-3, against the chart's engine path. Tolerances: the
        # coil is not segmentation-converged (0.5 -> 0.25 ft moves it 4%; this builder's
        # 0.375 ft sits between); R x AGT is (under 0.5% from 0.5 to 0.25 ft), hence 0.8%.
        p(C.check("indep builder (tapered): 40 m Q 47 stack coil vs chart engine path (relative)",
                  None if None in (I["coil40"], T["coil40"]) else abs(I["coil40"] / T["coil40"] - 1), 0.0, 0.04))
        p(C.check("indep builder (tapered): 40 m Q 47 stack R x AGT vs chart engine path (relative)",
                  None if None in (I["R40"], T["R40"]) else abs(I["R40"] / T["R40"] - 1), 0.0, 0.008))
        p(C.check("indep builder (tapered): 20 m R x AGT over the cut, whip resonated (relative)",
                  None if None in (I.get("R20"), T.get("R20")) else abs(I["R20"] / T["R20"] - 1), 0.0, 0.015))
        p(C.check("indep builder (tapered): 40 m Q 47 stack-vs-full penalty, AGT-corrected",
                  I["pen40"], T["pen40"], 0.03, " dB"))

    # ---- sweep engine vs N6LF QEX 3/2009 Table 4, parsed from the source text
    if n6lf_txt is not None and "sweep" in M:
        Sx = M["sweep"]
        meas = {}
        for cfg in ("1", "4"):
            m = C.row(n6lf_txt, rf"^{cfg}\s+([–-]?[\d.]+)\s+([\d.]+) \+ j ([\d.]+)", f"N6LF T4 cfg {cfg}")
            if m:
                meas[cfg] = (num(m.group(1).replace("–", "-")), num(m.group(2)))
        for cfg in ("1", "4"):
            if cfg in meas:
                p(C.check(f"sweep engine N6LF T4 cfg {cfg} R (+/-10%)", Sx["cfg" + cfg][0].real, meas[cfg][1],
                          0.10 * meas[cfg][1], " Ω"))
        if "1" in meas and "4" in meas:
            p(C.check("sweep engine N6LF T4 cfg 4 - cfg 1, gain at 8° (+/-0.15 dB)",
                      Sx["cfg4"][1] - Sx["cfg1"][1], meas["4"][0] - meas["1"][0], 0.15, " dB"))
        for lab, rel in M["sweep_ref"].items():
            p(C.check(f"sweep engine = validated builder, {lab} (relative |dZ|)", rel, 0.0, 1e-3))
        if "sweep_indep" in M:
            dr, dg = M["sweep_indep"]
            p(C.check("sweep engine vs design-independent builder, 20 m station R x AGT (relative)", dr, 0.0, 0.015))
            p(C.check("sweep engine vs design-independent builder, 20 m station G 5-20° worst (dB)", dg, 0.0, 0.10, " dB"))
        if "sweep_indep_sh" in M:
            dr, dg = M["sweep_indep_sh"]
            p(C.check("sweep engine vs independent shielded builder, 80 m stack + K9YC choke, R x AGT (relative)",
                      dr, 0.0, 0.05))
            p(C.check("sweep engine vs independent shielded builder, 80 m stack + K9YC choke, G worst (dB)",
                      dg, 0.0, 0.15, " dB"))

    # Frozen Oct-2026 pilot/results audit reports (2026-10-03-sweep-pilot.md,
    # 2026-10-04-sweep-results.md) are detached from live rev-4 engine checks per
    # docs/project-mandate.md §5.2.
    return C, out


# ================================================================ self-test
MUTATIONS = [   # (file, old, new) -- each must turn the comparison red
    ("doc", "| 20 m | 16.5 ft | 16.7 ft | **17.4 ft** | 17.4 ft |", "| 20 m | 16.5 ft | 16.7 ft | **16.7 ft** | 17.4 ft |"),
    ("doc", "resonates at about 14.4 MHz", "resonates at about 13.8 MHz"),
    ("doc", "| 20 m | 17 ft 3.0 in | 17 ft 4.9 in |", "| 20 m | 17 ft 3.0 in | 16 ft 6.0 in |"),
    ("doc", "| 1 | **−4.5%** |", "| 1 | **−10.0%** |"),
    ("doc", "| 40 m | **8.8 kHz** |", "| 40 m | **17.3 kHz** |"),
    ("doc", "| 0.182 λ | 16.4 Ω |", "| 0.182 λ | 19.4 Ω |"),
    ("doc", "| 10° | −5.3 dBi |", "| 10° | −14.0 dBi |"),
    ("doc", "| 10 Ω | +0.7 dB |", "| 10 Ω | +2.4 dB |"),
    ("doc", "to within 0.4% when", "to within 0.1% when"),
    ("chart", "| **17 ft 2 in** |", "| **17 ft 5 in** |"),          # back to the bare-wire cut
    ("chart", "| **17 ft 2 in** |", "| **16 ft 9 in** |"),          # back to the thin-whip/insulated cut
    ("chart", "| 16 ft 11 in |", "| 16 ft 8 in |"),
    ("chart", "| 23 ft 8 in |", "| 23 ft 3 in |"),
    ("chart", "| 8 ft 4 in |", "| 8 ft 2 in |"),
    ("chart", "| **24 ft 1 in** |", "| **23 ft 5 in** |"),
    ("chart", "| **8 ft 6 in** |", "| **8 ft 4 in** |"),
    ("chart", "| **45 ft 11 in** |", "| **44 ft 1 in** |"),         # 60 m back to the bare symmetric cut
    ("chart", "| 34 ft 5 in | **34", "| 32 ft 10 in | **34"),
    ("chart", "| 17 ft 3 in | no |", "| 17 ft 5 in | no |"),        # whip start
    ("chart", "| 24 ft 1 in | no |", "| 24 ft 4 in | no |"),
    ("chart", "| 30.5 Ω | 1.64 |", "| 31.4 Ω | 1.59 |"),
    ("chart", "| 30.5 Ω | 1.64 |", "| 28.4 Ω | 1.64 |"),            # raw R, AGT correction dropped
    ("chart", "| 33.2 Ω | 1.51 |", "| 34.2 Ω | 1.46 |"),
    ("chart", "| 25.0 Ω | 2.00 |", "| 25.7 Ω | 1.95 |"),
    ("chart", "| 27.2 Ω | 1.84 |", "| 27.2 Ω | 1.79 |"),
    ("chart", "| 1.64 | 0.05 dB", "| 1.64 | 0.04 dB"),
    ("chart", "| 0.13 dB [^2] | 0.4 in |", "| 0.11 dB [^2] | 0.4 in |"),
    ("chart", "| 0.03 dB | 0.4 in |", "| 0.03 dB | 0.2 in |"),      # 30 m soil -> whip
    ("chart", "| 0.05 dB | 0.2 in |", "| 0.05 dB | 0.1 in |"),      # 20 m soil -> whip
    ("chart", "| 32.6 Ω | 1.53 |", "| 31.7 Ω | 1.58 |"),
    ("chart", "| ≈12.7 µH [^3] |", "| ≈13.0 µH [^3] |"),
    ("chart", "| ≈4.0 µH [^3] |", "| ≈4.3 µH [^3] |"),
    ("chart", "| ≈12.7 µH [^3] |", "| ≈17.8 µH [^3] |"),
    ("chart", "| 36.6 Ω | 1.37 | 0.01 dB", "| 35.4 Ω | 1.41 | 0.01 dB"),
    ("chart", "| 1.53 | 0.02 dB", "| 1.53 | 0.01 dB"),
    ("chart", "| 1.37 | 0.01 dB", "| 1.37 | 0.03 dB"),
    ("chart", "At Q 25: 60 m 42.1 Ω", "At Q 25: 60 m 41.5 Ω"),
    ("chart", "40 m 40.2 Ω (1.24:1)", "40 m 39.4 Ω (1.27:1)"),
    ("chart", "**Q 47, 0.57 / 0.31 dB", "**Q 47, 0.69 / 0.37 dB"),
    ("chart", "Q 25, stack 0.92 / 0.56 dB", "Q 25, stack 1.00 / 0.60 dB"),
    ("chart", "At Q 100: 26.8 Ω", "At Q 100: 25.8 Ω"),
    ("chart", "34.4 Ω (1.45:1)", "33.0 Ω (1.52:1)"),
    ("chart", "21.8 Ω (2.30:1)", "20.5 Ω (2.44:1)"),
    ("chart", "32.4 Ω (1.54:1)", "30.9 Ω (1.62:1)"),
    ("chart", "Q 100, 0.26 / 0.15 dB", "Q 100, 0.40 / 0.21 dB"),
    # notes, ladder and Build section
    ("chart", "differ by 1.7–4.5 in.", "differ by 1.1–2.2 in."),
    ("chart", "On 60 and 40 m both columns are the free-space quarter wave",
     "On 60 and 40 m both columns are the bare-wire quarter wave"),
    ("chart", "| **+B** | 1 ft 2 in |", "| **+B** | 1 ft 3 in |"),
    ("chart", "| **+C** | 1 ft 9 in |", "| **+C** | 1 ft 8 in |"),
    ("chart", "| 30 m | 5 |", "| 30 m | 4 |"),
    ("chart", "about 48 ft of wire", "about 47 ft of wire"),
    ("chart", "24 ft 1 in per radial", "23 ft 5 in per radial"),
    ("chart", "use the full 24 ft 1 in stack, tune", "use the full 23 ft 5 in stack, tune"),
    ("chart", "at 14, 21 and 24 in they", "at 14, 20 and 24 in they"),
    ("chart", "assembly to\n  9 ft 8 in", "assembly to\n  9 ft 6 in"),
    ("chart", "PVC εr 3.5: NEC", "PVC εr 4.5: NEC"),
    ("chart", "lengthens the cut by\n    0.2 in", "lengthens the cut by\n    0.5 in"),
    ("chart", "(30 m: +0.3 / −0.4 in)", "(30 m: +0.7 / −0.9 in)"),
    ("chart", "is 4.5 in shorter than the 17 ft 2.0 in", "is 0.2 in shorter than the 16 ft 9.3 in"),
    ("chart", "is 4.5 in shorter", "is 2.3 in shorter"),
    ("chart", "whip resonates at 17 ft 5.1 in", "whip resonates at 17 ft 4.9 in"),
    ("chart", "UL 1015 18 AWG PVC-insulated radial", "#18 or #22 wire"),
    ("chart", "(about 22 µH at 6.6 MHz)", "(about 12 µH at 6.6 MHz)"),
    ("chart", "Q 4–25 at the full", "Q 19–25 at the full"),
    ("chart", "the **Extra line loss** column", "the last column"),
    ("chart", "cut): 37.9 Ω over", "cut): 39.9 Ω over"),
    ("chart", "is −4.0 dB with one radial", "is −4.3 dB with one radial"),
    ("chart", "against −5.3 dB with two", "against −5.4 dB with two"),
    ("chart", "take 7.2 and 1.5 µH", "take 7.8 and 1.9 µH"),
    ("chart", "(45 ft 11 in and 34 ft 5 in take", "(44 ft 1 in and 33 ft 2 in take"),
    ("chart", "1.8× on 60 m", "1.6× on 60 m"),
    ("chart", "and 2.7× on 40 m", "and 2.2× on 40 m"),
    ("chart", "geometries read −0.02 dB (60 m)", "geometries read −0.12 dB (60 m)"),
    ("chart", "and −0.01 dB (40 m)", "and −0.03 dB (40 m)"),
    ("chart", "would be about\n      0.4% and 0.3%", "would be about\n      1.4% and 0.3%"),
    ("chart", "would be about\n      0.4% and 0.3%", "would be about\n      0.4% and 1.3%"),
    ("chart", "leaves it at 12.9 and 4.0 µH", "leaves it at 13.1 and 4.0 µH"),
    ("chart", "leaves it at 12.9 and 4.0 µH", "leaves it at 12.9 and 4.3 µH"),
    ("chart", "under 1% and 0.02 dB", "under 0.1% and 0.02 dB"),
    ("chart", "under 1% and 0.02 dB", "under 1% and 0.001 dB"),
    ("chart", "moves it by under 0.15 µH", "moves it by under 0.05 µH"),
    ("chart", "±1 mm in every whip section", "±2 mm in every whip section"),
    ("chart", "penalties by about 0.01 dB", "penalties by about 0.05 dB"),
    ("chart", "stack is within 0.2 dB", "stack is within 0.0 dB"),
    ("chart", "buy back 0.31–0.57 dB", "buy back 0.37–0.69 dB"),
    ("chart", "for about 22 ft (60 m)", "for about 21 ft (60 m)"),
    ("chart", "1.40–1.66 on 60 m", "1.43–1.70 on 60 m"),
    ("chart", "1.25–1.48 on 40 m", "1.29–1.53 on 40 m"),
    ("chart", "At Q 47, ±15% of stack", "At Q 47, ±10% of stack"),
    ("chart", "= 0.0033 dB", "= 0.003 dB"),
    ("chart", "(60 m, 32.6 Ω)", "(60 m, 31.7 Ω)"),
    ("chart", "125 mΩ: 0.017 dB", "125 mΩ: 0.016 dB"),
    ("chart", "= 25 mΩ in series", "= 50 mΩ in series"),
    ("chart", "about 1.6–2.1 in of sag", "about 1.5–2.0 in of sag"),
    ("chart", "longest run, 24 ft 1 in", "longest run, 23 ft 5 in"),
    ("chart", "w = 9.2–9.7 lb", "w = 4.9–5.2 lb"),
    ("chart", "breaks at about 38–44 lb", "breaks at about 16–18 lb"),
    ("chart", "yields near 13 lb", "yields near 5 lb"),
    ("chart", "KJ6ER's 6.4 ft", "KJ6ER's 6.6 ft"),
    ("chart", "8 ft 6 in here, 25% shorter", "8 ft 4 in here, 25% shorter"),
    ("chart", "here, 25% shorter", "here, 23% shorter"),
    ("chart", "AGT\n    reads +0.14 to +0.34 dB", "AGT\n    reads +0.14 to +0.54 dB"),
    ("chart", "cut by under 0.6 in", "cut by under 0.3 in"),
    ("chart", "cut by under 0.6 in", "cut by under 1.5 in"),
    ("chart", "R × AGT by under 0.2%", "R × AGT by under 0.01%"),
    # the owner's-hardware ban (2026-10-05): each phrasing variant must fail
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. Bare wire is a different cut."),
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. The thin-wire model needs more."),
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. Modelled as #18 wire it needs more."),
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. A THIN whip needs more."),
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. bare-wire radials are longer."),
    ("chart", "Start the slider low and tune.", "Start the slider low and tune. #22 is different again."),
    ("n6lf", "1                       0               39 + j 6.3", "1                       0               29 + j 6.3"),
    ("n6lf", "4                       –0.36           39 + j 0.9", "4                       –0.86           39 + j 0.9"),
    ("n6lf", "4                       –0.36           39 + j 0.9", "4                       –0.36           49 + j 0.9"),
]

# Engine mutations: each re-runs the sweep engine with one defect and requires the
# engine-vs-builder or engine-vs-N6LF comparison to fail.
# (Rule v3 coil/choke/AGT promotions are independently mutation-tested by sweep/tests/prove_bites.py.)
ENGINE_MUTATIONS = [
    ("whip collapses from the bottom", "WHIP_DIA_MM", lambda v: tuple(reversed(v))),
    ("MO-3 48 in instead of 54 in", "MO3_IN", lambda v: 48.0),
    ("insulated-wire L' dropped (bare radials)", "insul_Lp", lambda f: (lambda insul: 0.0)),
    # round 2 (N13): defects in the coax/choke model that every grid row carries
    ("choke as the pilot's PARALLEL R_C (K9YC misread)", "choke_z",
     lambda f: (lambda fm, rs: None if rs is None else (0j if rs == 0 else
                complex(5000.0 if rs == "k9yc" else float(rs)) /
                complex(1, 0.4 * (fm / 7.0 - 7.0 / fm))))),
    ("choke left out of the model (coax present, choke 0)", "choke_z",
     lambda f: (lambda fm, rs: None if rs is None else 0j)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    doc = open(DOC_PATH, encoding="utf-8").read()
    chart_md = open(CHART_PATH, encoding="utf-8").read()
    n6lf_txt = open(N6LF_PATH, encoding="utf-8").read()
    pilot_md = open(PILOT_PATH, encoding="utf-8").read() if os.path.exists(PILOT_PATH) else ""
    if os.path.exists(RESULTS_PATH):       # round 2: the shielded pin is printed in the results report
        pilot_md += "\n" + open(RESULTS_PATH, encoding="utf-8").read()
    print("verify_nec: re-running every model behind a published number")
    M = run_models(log=lambda s: print(s, flush=True))
    C, lines = compare(doc, chart_md, M, n6lf_txt, pilot_md)
    print("\n".join(lines))
    if C.fails:
        print(f"\n{len(C.fails)} of {C.n} NEC checks FAILED:")
        print("\n".join(C.fails))
    else:
        print(f"\nAll {C.n} NEC checks pass: the models reproduce every published modelled number.")
    if a.self_test:
        print("\nSelf-test: each corruption of the published text must be caught.")
        missed = 0
        muts = list(MUTATIONS)
        for which, old, new in muts:
            d, c, nt, pm = doc, chart_md, n6lf_txt, pilot_md
            if which in ("n6lf", "pilot"):
                src = nt if which == "n6lf" else pm
                if old not in src or old == new:
                    print(f"  SETUP FAIL: mutation source not found: {old!r}"); missed += 1; continue
                if which == "n6lf":
                    nt = nt.replace(old, new, 1)
                else:
                    pm = pm.replace(old, new, 1)
            elif which == "doc":
                if old not in d:
                    print(f"  SETUP FAIL: mutation source not found: {old!r}"); missed += 1; continue
                d = d.replace(old, new, 1)
            else:
                if old not in c:
                    print(f"  SETUP FAIL: mutation source not found: {old!r}"); missed += 1; continue
                c = c.replace(old, new, 1)
            Cm, _ = compare(d, c, M, nt, pm)
            caught = len(Cm.fails) > len(C.fails)
            missed += not caught
            print(f"  {'caught' if caught else 'MISSED'}: {which}: {old!r} -> {new!r}")
        print("Engine self-test: each defect re-introduced into the sweep engine must be caught.")
        import models as SM
        for lab, attr, fn in ENGINE_MUTATIONS:
            keep = getattr(SM, attr)
            setattr(SM, attr, fn(keep))
            try:
                Mm = dict(M)
                Mm["sweep"] = sweep_engine_models()
                Mm["sweep_ref"] = sweep_reference_diffs(Mm["sweep"])
                Mm["sweep_indep"] = sweep_independent(Mm["sweep"])
                Mm["sweep_indep_sh"] = sweep_independent_shielded(Mm["sweep"])
            finally:
                setattr(SM, attr, keep)
            Cm, _ = compare(doc, chart_md, Mm, n6lf_txt, pilot_md)
            caught = len(Cm.fails) > len(C.fails)
            missed += not caught
            print(f"  {'caught' if caught else 'MISSED'}: engine: {lab}")
        print("radial_flat self-test: each defect re-introduced into tools/radial_flat.py must "
              "be caught by the independent station builder.")
        for lab, attr, fn in RF_MUTATIONS:
            keep = getattr(rf, attr)
            setattr(rf, attr, fn(keep))
            Mm = dict(M)
            try:
                Mm["rf_targets"] = rf_targets_recomputed(M["rf_targets"])
            finally:
                setattr(rf, attr, keep)
            Cm, _ = compare(doc, chart_md, Mm, n6lf_txt, pilot_md)
            caught = len(Cm.fails) > len(C.fails)
            missed += not caught
            t = Mm["rf_targets"]
            print(f"  {'caught' if caught else 'MISSED'}: radial_flat: {lab} "
                  f"(20 m radial {t['L20'] or float('nan'):.3f} ft, 20 m R {t['R20'] or float('nan'):.2f} Ω, 40 m R {t['R40'] or float('nan'):.2f} Ω, "
                  f"coil {t['coil40'] or float('nan'):.2f} µH)")
        if missed:
            print(f"SELF-TEST FAILED: {missed} corruption(s) not caught")
            sys.exit(1)
        print("Self-test passed: every corruption turned the gate red.")
    sys.exit(1 if C.fails else 0)


if __name__ == "__main__":
    main()
