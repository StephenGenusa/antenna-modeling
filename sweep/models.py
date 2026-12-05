#!/usr/bin/env python3
"""NEC-2 geometry, solvers and pattern integration for the modelling sweep.

ONE builder serves the sweep, its calibration (N6LF QEX 3/2009) and the gate
(tools/verify_nec.py), so calibrating it calibrates the engine. Geometry is
copied from the review's validated scratch model
(docs/audit/scripts/sweep-review/sw.py) and from the insulated-wire model in
docs/audit/scripts/rl20_nec.py; differences are listed where they occur.

Conventions
  feet for geometry inputs, metres inside NEC; MHz; uH; ohms.
  soil = (sigma S/m, eps_r) -> Sommerfeld/Norton (GN 2, FIXED PyNEC);
  soil = None -> perfect ground (GN 1), used for the Average Gain Test.
  Everything is a perfect conductor. Loss comes only from the soil and the
  coil's series R = X_L / Q (stainless whip loss is NOT modelled; see the
  pilot report for its size).

Whip (owner-measured SS25 class): 14 sections, 20 -> 6 mm in linear steps,
300/14 in exposed each, collapsed FROM THE TOP (thick sections stay out; owner
default 2026-10-03). A top partial section shorter than half a segment is
merged into the section below it, so no segment is shorter than its own
radius (sw.py could emit a 0.1 in, 3 mm-radius segment at some lengths).

Radial wire: UL 1015 18 AWG PVC, W4RNL distributed inductance (NEC LD type 2,
L' = (mu0/2pi)(1 - 1/eps_r) ln(b/a)) on the 0.048 in stranded conductor radius,
the same radius as the b/a ratio uses (review F15; the pilot used solid #18,
0.0403 in, as rl20_nec.gp_z and ul1015_radials.py do: ~0.3 % in radial length). ARRL Vol 1 5.4.1:
absolute accuracy "has not been established".

Loaded bands: Hustler MO-3, 0.500 in x 54 in, from the feedpoint; the JPC-350
as a 4.5 in wire at the MO-3's 0.25 in radius carrying an LD type 4 impedance
(R + jwL) || 1/(jwC) with R = wL/Q and the measured 1 pF self-capacitance; then
the 25 ft stepped whip. One segment at the grid's 0.5 ft; at finer grids the coil
wire is segmented by the same rule as every wire and the impedance is spread
equally over its segments (Z/n each; the loss is summed over them).
Until 2026-10-19 the coil wire had a 0.8 in radius (sw.py's 1.6 in form drawn as
a solid wire, delta/a = 5.6): NEC-2's power budget then failed even over perfect
ground (coil I^2R 0.49 of P_in where the pattern says 0.76) and the solved
inductance read 37 % low (23.6 uH for 36.4 on the 80 m stack). R, the pattern
and the radiated fraction were unaffected (docs/audit/2026-10-19-sweep-promotion.md
section 1). build_legacy() keeps that builder, verbatim, for regression.

Segmentation rule v2 (promoted 2026-10-19 from sweep/segrule.py, plan item 1.6;
RULES below): the K9YC choke on the coax stub's OUTER segment, not beside the
source junction; every wire floored at KERNEL_K = 8 x its radius; the coil wire
as above; and the shield's grounded drop at the radio end segmented at that floor
(7 segments on its 0.5 ft) at every grid, because the resonant grounded shield of
the 12 ft three-radial rows otherwise needs a grid of 0.0625 ft to converge
(docs/audit/2026-10-19-sweep-promotion.md section 2).

Rule v3 (2026-10-19, plan item 1.9, docs/audit/2026-10-19-choke-load-fix.md): v2 with the
K9YC choke moved off the stub's corner. Under v2 the choke was the stub's outer segment,
beside the 90 deg bend into the drop; NEC-2 books a load beside a bend high by 2.8 / 3.7 /
4.7 % at 0.5 / 0.25 / 0.125 ft (a clean-fed test structure; on a straight run with matched
neighbours the same load books within 0.2 % at every grid). v3 draws the stub 0.75 m long in
an odd number (>= 5) of equal segments and puts the choke on the centre one, so at least two
equal segments of the same wire lie between it and each corner (choke centre 0.375 m from the
feed; the reviewer measured the choke's position along the first 0.6 m worth <= 0.015 dB).

THE AGT OF A ROW WITH A LOSSY SHIELD LOAD (rule v3, agt_parts). The AGT twin keeps the
choke's real impedance and adds back its booked dissipation. Over perfect ground the twin's
(sky + choke) / P_in grows linearly with the choke's share c: T(c) = T(0) (1 + eps c), with
eps 0.065-0.069 on the 80 m stack at every grid (0.10-0.11 with the v2 placement). The
cause is not the choke's booking but the feed junction, where the MO-3's 0.25 in radius
meets the 0.0975 in shield and the radials: power that flows from the junction into the
shield is mis-booked in P_in (a clean-fed shield with the same choke closes to 0.01 dB; add
an MO-3-radius wire at the junction and the excess appears). A real-ground row puts about
half the twin's share into the choke (0.40 against 0.78 on the 80 m stack), so the twin at
its own share over-corrects. agt_parts runs two more twins (the choke's R x 4 and x 16) and,
where T(c) is linear and the row's share lies in the measured span, evaluates it there. On the 80 m gate pin that makes the
corrected gain, R x AGT and choke watts grid-independent (0.05 dB, 0.1 %, 0.1 W from 0.5 to
0.125 ft). 'agt_twin' keeps the old single-twin value.

AGT: every geometry is re-run over perfect ground, lossless (coil R = 0,
same L and C, same segmentation). AGT = integral G dOmega / 4pi over the upper
hemisphere, computed HERE from a 1 deg x 5 deg pattern (PyNEC's averaged-gain
call is not used: it returns garbage unless its averaging flag is set).
"""
import contextlib
import math
from dataclasses import dataclass, replace, asdict

import numpy as np

FT = 0.3048
IN = 0.0254
MU0 = 4e-7 * math.pi
C0 = 299.792458                       # m/us -> lambda[m] = C0 / f[MHz]
LAMBDA_FT = C0 / FT                   # 983.57 ft MHz

R18 = 0.0403 * IN / 2                 # #18 AWG solid conductor radius (tools/radial_flat.py)
UL1015 = (0.110 / 0.048, 3.5)         # (b/a, eps_r): OD 0.110 in over 0.048 in conductor
R_UL1015 = 0.048 * IN / 2             # the SAME conductor radius as in b/a (review F15, 2026-10-04)
RG400_SHIELD_R = 0.0975 * IN          # RG-400 jacket OD 0.195 in (choke-check shield wire)
WHIP_NSEC = 14
WHIP_SEC_IN = 300.0 / WHIP_NSEC
WHIP_DIA_MM = tuple(20 - (20 - 6) * i / (WHIP_NSEC - 1) for i in range(WHIP_NSEC))
WHIP_MAX_FT = 25.0
MO3_IN, MO3_R = 54.0, 0.25 * IN
COIL_IN = 4.5
COIL_R = MO3_R                        # the coil wire: the MO-3's radius (2026-10-19, item 1.6)
COIL_R_LEGACY = 0.8 * IN              # until 2026-10-19: fails NEC-2's power budget (build_legacy)
COIL_C_PF = 1.0
COIL_L_RANGE = (0.6, 49.2)            # uH, owner NanoVNA (research/measurements/...)
KERNEL_K = 8.0                        # minimum segment length / wire radius (NEC-2 standard thin-wire kernel)
# Segmentation and coil-wire rules. build() reads RULES[ENGINE_RULE] unless told otherwise.
#   kernel_k  floor every wire's segment at kernel_k x radius (0 = no floor)
#   choke_at  'junction' (legacy: the stub's FIRST segment, beside the source) | 'stub_end'
#             (v2: its OUTER segment, beside the bend) | 'run' (v3: the centre of a 0.75 m stub)
#   coil_r    coil-wire radius in m; None = the MO-3's radius (tracks MO3_R)
#   coil_seg  'one' (legacy: always one segment) | 'grid' (the wire rule; load spread over the segments)
#   end_seg   'grid' (legacy: round(0.5 ft / seg)) | 'floor' (the grounded drop at the kernel floor)
RULES = {
    "legacy": {"kernel_k": 0.0, "choke_at": "junction", "coil_r": COIL_R_LEGACY, "coil_seg": "one",
               "end_seg": "grid"},
    "v2": {"kernel_k": KERNEL_K, "choke_at": "stub_end", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"},
    "v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"},
}
ENGINE_RULE = "v3"
STUB_M = 0.3                          # the shield's horizontal stub at feed height (rules legacy, v2)
STUB_RUN_M = 0.75                     # rule v3: the stub, choke on its centre segment (plan item 1.9)
SHIELD_R_SCALE = 4.0                  # agt_parts: the extra twins' choke resistance factors (x4, x16)
LINE_REL, LINE_ABS, LINE_REACH = 0.10, 0.005, 0.25   # agt_parts: linearity test and how far it may extrapolate
SOILS = {"good": (0.03, 20.0), "mid": (0.01225, 16.1), "avg": (0.005, 13.0), "poor": (0.001, 5.0)}   # mid: mandate 5c

# ---------------------------------------------------------------------------------------------------------------
# REVISION 4 (2026-11-14, docs/project-mandate.md section 7a). Four changes, ONE SWITCH EACH, so that the regression
# ladder (sweep/ladder.py) can prove that with every switch off this file reproduces the stored results, and that
# each switch alone moves them by the amount predicted for it (docs/audit/2026-11-14-run-kit-review.md).
#   loss     conductor loss (NEC LD 5) on the whip, the MO-3, the radials and the coax shield, on real-ground runs
#            only; the AGT twin stays lossless (Antenna.loss, cleared by perfect_lossless()).
#   choke    K9YC's SPREADSHEET values for the 13-turn choke, and the 16-turn choke on 80 m (section 5a).
#   mount    the owner's hardware between the bracket and the whip (section 5b): 1 in on the bare whip; with the
#            MO-3, 56.25 in from the bracket to the base of the coil and 8 in of coil, 64.25 in to the base of the
#            whip; with a base coil, the mount plus the coil's 8 in under the whip.
#   cm_rms   the common-mode current and voltage scaled to rms at 100 W correctly (they were sqrt(2) low).
FEATURES = {"loss": True, "choke": True, "mount": True, "cm_rms": True}
SIGMA = {"whip": 1.4e6, "mo3": 2.5e7, "radial": 5.8e7, "shield": 5.8e7}   # S/m: stainless, aluminium, copper, copper
MOUNT_IN = 1.0                        # bracket to the base of the whip (owner, 2026-11-14)
MO3_STACK_IN = 56.25                  # bracket to the base of the coil with the MO-3 fitted (owner, 2026-11-14)
COIL_STACK_IN = 8.0                   # coil with its adapters: 64.25 - 56.25 in (owner; measured alone, "about 8.125")


@contextlib.contextmanager
def features(**kw):
    """Run under other switch settings for one with-block: features(loss=False), features(**dict.fromkeys(FEATURES, False))."""
    keep = dict(FEATURES)
    FEATURES.update(kw)
    try:
        yield
    finally:
        FEATURES.clear(); FEATURES.update(keep)


def mo3_in():
    return MO3_STACK_IN if FEATURES["mount"] else MO3_IN


def coil_in():
    return COIL_STACK_IN if FEATURES["mount"] else COIL_IN

# Pattern grid (PLAN: 1 deg elevation x 5 deg azimuth)
D_TH, D_PH = 1.0, 5.0
N_TH, N_PH = 91, 72

# Solver tolerances (part of the cache key)
TOL = {"whip_xtol_ft": 1e-3, "coil_scan_n": 2000, "coil_bisect_iter": 60,
       "r_max_root": 500.0, "minswr_iter": 22, "whip_scan_n": 9}


@dataclass(frozen=True)
class Antenna:
    """One NEC geometry. Lengths in feet."""
    f_mhz: float
    n_radials: int
    feed_ft: float
    radial_ft: float
    tip_ft: float = None              # None = flat (tips at feed height)
    whip_ft: float = WHIP_MAX_FT
    whip: str = "stepped"             # stepped | thin | uniform<dia mm>
    insul: tuple = UL1015             # (b/a, eps_r) or None for bare wire
    radial_r: float = R18
    loaded: bool = False              # MO-3 + coil under the whip
    coil_uH: float = 0.0
    coil_Q: float = 0.0               # 0 = lossless
    coil_C_pF: float = COIL_C_PF
    base_uH: float = 0.0              # series inductor at the feed (N6LF cfg 4), lossless
    soil: tuple = SOILS["avg"]        # None = perfect ground
    seg_ft: float = 0.5
    rise_to_ft: float = None          # N6LF T4 cfg 3 (GULLWING): rise at 45 deg to this height, then flat
    az0_deg: float = 0.0
    coax_choke: complex = None        # None: ideal choke, no coax in the model. Else the RG-400 shield
                                      # is modelled with this choke impedance on the centre segment of a
                                      # 0.75 m stub (rule v3; v2: a 0.3 m stub's outer segment; legacy:
                                      # its first, at the feed); 0 = no choke.
    coax_ft: float = 25.0             # total shield length (feed to radio), ft
    radio_end: str = "ground"         # ground: shield's radio end connected to the soil (K9YC's NEC
                                      # modelling advice; central case). open: to ground through a
                                      # 100 kOhm probe (effectively open; gives the radio-end voltage).
    layout: str = "even"              # even (360/n) | pair90 (two radials 90 deg apart; n = 2)
    loss: bool = True                 # conductor loss (FEATURES["loss"]); False in the AGT twin
    base_coil: bool = False           # a coil physically at the base (base loading, 5/8 wave): its length is under the whip

    def perfect_lossless(self):
        """The AGT twin: same geometry and segmentation, perfect ground, lossless coil. The
        choke keeps its REAL impedance and agt() adds back the power it dissipates (energy
        balance). Replacing it by a lossless reactance of the same magnitude (as first tried,
        after the review's indep_choke.py) resonates with the shield where the shield is near
        lambda/2 -- 15 m, 25 ft -- and gave AGT from 1e-101 to 591."""
        return replace(self, soil=None, coil_Q=0.0, loss=False)


def whip_sections(length_ft, kind="stepped", seg_ft=0.5):
    """[(length_m, radius_m)] from the base up. Stepped: collapse from the top."""
    if kind.startswith("uniform"):
        return [(length_ft * FT, float(kind[7:]) / 2000)]
    if kind == "thin":
        return [(length_ft * FT, R18)]
    out, left = [], length_ft * 12.0
    for d in WHIP_DIA_MM:
        L = min(WHIP_SEC_IN, left)
        if L <= 1e-9:
            break
        out.append([L * IN, d / 2000])
        left -= L
    if len(out) > 1 and out[-1][0] < 0.5 * seg_ft * FT:      # merge a sliver
        out[-2][0] += out[-1][0]
        out.pop()
    return [tuple(s) for s in out]


def coil_z(f_mhz, L_uH, Q=0.0, C_pF=COIL_C_PF):
    """(R + jwL) || 1/(jwC), R = wL/Q (Q = 0: lossless)."""
    w = 2 * math.pi * f_mhz * 1e6
    zl = complex(w * L_uH * 1e-6 / Q if Q else 0.0, w * L_uH * 1e-6)
    if not C_pF:
        return zl
    yc = 1j * w * C_pF * 1e-12
    return zl / (1 + zl * yc)


def insul_Lp(insul):
    b_over_a, er = insul
    return MU0 / (2 * math.pi) * (1 - 1 / er) * math.log(b_over_a)


def radial_azimuths(a):
    """Radial azimuths in radians."""
    a0 = math.radians(a.az0_deg)
    if a.layout == "pair90":
        if a.n_radials != 2:
            raise ValueError("layout pair90 needs exactly 2 radials")
        return [a0, a0 + math.pi / 2]
    return [a0 + 2 * math.pi * k / a.n_radials for k in range(a.n_radials)]


def shield_azimuth(a):
    """The coax runs away along the bisector of the largest gap between radials."""
    az = sorted(x % (2 * math.pi) for x in radial_azimuths(a))
    gaps = [((az[(i + 1) % len(az)] - az[i]) % (2 * math.pi) or 2 * math.pi, az[i]) for i in range(len(az))]
    g, start = max(gaps)
    return start + g / 2


# K9YC choke model (research/sources/k9yc-2018-choke-cookbook.txt). The cookbook tabulates R_S,
# the SERIES-equivalent resistance ("an RS value of 5KOhm or more"). Table 2 (single #31 2.4 in
# toroid), RG-400, 13 turns -- the owner's choke as built per the package -- gives:
#   "80-20M: 13 turns (5KOhm all four bands)"; "40-15M: 13 turns (4.8KOhm 40-30M, 5KOhm 20M,
#   4.8KOhm 15M)". 60 m lies between 80 and 40 m (5 kOhm); 17 m between 20 and 15 m (4.9 kOhm).
# 12/10/6 m are NOT tabulated for 13 turns. Table 2's 10 m line lists fewer-turn chokes (10 t 4.4,
# 9 t 3.8, 11 t 3.5 kOhm); a 13-turn choke is further above its resonance there, so 12 m 4.2,
# 10 m 3.5 and 6 m 2.0 kOhm are ASSUMPTIONS (flag them; the 1/2 kOhm brackets cover them).
# Reactance is not tabulated. X_S = -y R_S with y = Q (f/f0 - f0/f), the series form of a
# parallel resonance (K9YC Fig 1), f0 = 7 MHz, Q = 0.4 -- an ASSUMPTION, inductive below 7 MHz,
# capacitive above (X_S/R_S = +0.59 at 3.55 MHz, -0.60 at 14 MHz, -1.5 at 28 MHz).
# The pilot/first full grid used 5 kOhm as the PARALLEL R_C (code review round 2, N3): R_S was then
# 3.7 kOhm at 80/20 m and 2.3 kOhm at 15 m.
CHOKE_F0_MHZ, CHOKE_Q = 7.0, 0.4
K9YC_13T_RS = ((3.5, 5000.0), (5.36, 5000.0), (7.0, 4800.0), (10.1, 4800.0), (14.0, 5000.0),
               (18.1, 4900.0), (21.0, 4800.0), (24.9, 4200.0), (28.0, 3500.0), (50.0, 2000.0))
# K9YC's spreadsheet "RG400 on a Single 2.4-in o.d. #31 Toroid" (research/sources/k9yc-chokes-2r4in-rg400.png, .csv),
# R_S in ohm. The 16-turn row has no entry above 14 MHz and is used on 80 m only. Neither row reaches 50 MHz: the
# 13-turn choke on 6 m is ASSUMED 500 ohm, the 21-28 MHz slope carried on (1759 x (50.1/28)^-2.2 = 489).
K9YC_RS = {13: ((1.8, 2129.0), (2.0, 2585.0), (3.5, 4924.0), (4.0, 5142.0), (7.0, 5132.0), (7.3, 5165.0), (10.0, 5501.0),
                (14.0, 5379.0), (21.0, 3311.0), (28.0, 1759.0), (50.0, 500.0)),
           16: ((1.8, 4226.0), (2.0, 5420.0), (3.5, 8087.0), (4.0, 7831.0), (7.0, 2432.0), (7.3, 2202.0), (10.0, 906.0), (14.0, 232.0))}
CHOKE_16T_BELOW_MHZ = 4.5             # the 16-turn choke on 80 m, the 13-turn choke above (mandate section 5a)
# The reactance model's f0 is where R_S peaks (a parallel resonance in series form: R_S = R_p / (1 + y^2), X_S = -y R_S).
# A parabola through the three highest points of each spreadsheet row puts the peak at 3.4-3.5 MHz for 16 turns and
# 10.8-11.5 MHz for 13 turns (14 turns: 9 MHz; 12 turns: 15 MHz; it rises as turns come off, as it should). The 7 MHz
# used until revision 4 came from the cookbook's text table, which the spreadsheet row does not bear out. CHOKE_Q stays
# 0.4, ASSUMED: the rows imply 0.13-0.6 for 13 turns and 0.7-1.5 for 16 (not one resonance). What the choice is worth:
# docs/audit/2026-11-14-builder-revision-4.md section 3 (0.05 dB or less, except rows where the choke takes over 20 %).
CHOKE_F0 = {13: 11.0, 16: 3.5}        # MHz, from the spreadsheet rows
CM_PROBE_OHM = 100e3


def choke_turns(f_mhz):
    return 16 if f_mhz < CHOKE_16T_BELOW_MHZ else 13


def _interp(t, f_mhz):
    if f_mhz <= t[0][0]:
        return t[0][1]
    for (f0, r0), (f1, r1) in zip(t, t[1:]):
        if f_mhz <= f1:
            return r0 + (r1 - r0) * (f_mhz - f0) / (f1 - f0)
    return t[-1][1]


def k9yc_rs(f_mhz):
    """Tabulated R_S of the RG-400 choke used at f (choke_turns), linear between table points."""
    if FEATURES["choke"]:
        return _interp(K9YC_RS[choke_turns(f_mhz)], f_mhz)
    t = K9YC_13T_RS
    if f_mhz <= t[0][0]:
        return t[0][1]
    for (f0, r0), (f1, r1) in zip(t, t[1:]):
        if f_mhz <= f1:
            return r0 + (r1 - r0) * (f_mhz - f0) / (f1 - f0)
    return t[-1][1]


def choke_z(f_mhz, rs):
    """Series choke impedance R_S + jX_S. rs: None = ideal choke (no shield modelled),
    0 = no choke (shield bonded at the feed), 'k9yc' = the tabulated choke (16 turns below 4.5 MHz,
    13 turns above), or a number = that R_S in ohm at every frequency (the 1 / 2 kOhm brackets)."""
    if rs is None:
        return None
    f0 = CHOKE_F0[choke_turns(f_mhz)] if FEATURES["choke"] else CHOKE_F0_MHZ   # the brackets take the same reactance shape
    if rs == "k9yc":
        rs = k9yc_rs(f_mhz)
    rs = float(rs)
    if rs == 0:
        return 0j
    y = CHOKE_Q * (f_mhz / f0 - f0 / f_mhz)
    return complex(rs, -y * rs)


def nseg(length_m, seg_ft, radius_m, kernel_k, n_min=1):
    """Segments for one wire: round(length / seg_ft), but never so many that a segment is shorter than
    kernel_k x radius (floor, not round: the floor is a limit). kernel_k = 0 is the legacy rule."""
    n = round(length_m / (seg_ft * FT))
    if kernel_k:
        n = min(n, max(1, math.floor(length_m / (kernel_k * radius_m))))
    return max(n_min, n)


def rule_of(rule=None):
    """The rule dict: a name in RULES, a dict, or None (the engine's, RULES[ENGINE_RULE])."""
    if rule is None:
        rule = ENGINE_RULE
    return dict(RULES[rule]) if isinstance(rule, str) else dict(rule)


@contextlib.contextmanager
def using(rule):
    """Run zin / solve / agt / CoilSurrogate / compute.run_config under another rule (a name in RULES
    or a dict) for one with-block; the engine's rule is restored on exit."""
    global ENGINE_RULE
    keep = ENGINE_RULE, RULES.get("_using")
    RULES["_using"] = rule_of(rule)
    ENGINE_RULE = "_using"
    try:
        yield
    finally:
        ENGINE_RULE = keep[0]
        if keep[1] is None:
            RULES.pop("_using", None)
        else:
            RULES["_using"] = keep[1]


def build(a: Antenna, coil_load=None, rule=None):
    """Return (ctx, info). The source is segment 1 of tag 1 (the feed). coil_load overrides the
    coil impedance (used by the coil surrogate). rule: see RULES (default the engine's, v2)."""
    from PyNEC import nec_context
    r = rule_of(rule)
    kk = r["kernel_k"]
    c = nec_context()
    g = c.get_geometry()
    h = a.feed_ft * FT
    z = h
    tag = 1
    info = {"coil_tag": None, "coil_nseg": 0, "radial_tags": [], "rule": r, "mo3_tag": None, "whip_tags": [], "shield_tags": []}
    if a.loaded:
        m3, cl = mo3_in(), coil_in()                 # FEATURES["mount"]: the owner's measured stack
        g.wire(tag, nseg(m3 * IN, a.seg_ft, MO3_R, kk), 0, 0, z, 0, 0, z + m3 * IN, MO3_R, 1, 1)
        info["mo3_tag"] = tag
        z += m3 * IN
        tag += 1
        cr = MO3_R if r["coil_r"] is None else r["coil_r"]
        # FEATURES["mount"]: the 8 in coil wire in at least two segments. As ONE segment between the MO-3's 6.25 in and
        # the whip's 5.4 in segments it books the coil's loss 7.5 % high and solves the inductance 4 % high (38.94 uH on
        # the 80 m stack where a 0.125 ft grid gives 37.50); as two 4 in segments, 2.2 % and 37.19 uH. Gain and R do not
        # move (0.01 dB, 0.05 ohm). docs/audit/2026-11-14-builder-revision-4.md section 2.
        nc = 1 if r["coil_seg"] == "one" else nseg(cl * IN, a.seg_ft, cr, kk, 2 if FEATURES["mount"] else 1)
        g.wire(tag, nc, 0, 0, z, 0, 0, z + cl * IN, cr, 1, 1)
        info["coil_tag"], info["coil_nseg"], info["coil_r"] = tag, nc, cr
        z += cl * IN
        tag += 1
    secs = whip_sections(a.whip_ft, a.whip, a.seg_ft)
    if FEATURES["mount"] and not a.loaded and secs:
        # The mount is drawn as extra length of the whip's FIRST section, not as a wire of its own: a short source
        # segment of another radius moves the AGT by -0.70 to +0.35 dB, the extension by 0.03 (run-kit review).
        ext = (MOUNT_IN + (COIL_STACK_IN if a.base_coil else 0.0)) * IN
        secs = [(secs[0][0] + ext, secs[0][1])] + list(secs[1:])
    for L, rad in secs:
        g.wire(tag, nseg(L, a.seg_ft, rad, kk), 0, 0, z, 0, 0, z + L, rad, 1, 1)
        info["whip_tags"].append(tag)
        z += L
        tag += 1
    tip = a.feed_ft if a.tip_ft is None else a.tip_ft
    for az in radial_azimuths(a):
        cx, sy = math.cos(az), math.sin(az)
        if a.rise_to_ft is not None:
            # N6LF T4 cfg 3, the GULLWING: rise at 45 deg from the base to rise_to_ft, then flat.
            dz = (a.rise_to_ft - a.feed_ft) * FT
            l1 = abs(dz) * math.sqrt(2)
            g.wire(tag, nseg(l1, a.seg_ft, a.radial_r, kk, 2), 0, 0, h, abs(dz) * cx, abs(dz) * sy, h + dz,
                   a.radial_r, 1, 1)
            info["radial_tags"].append(tag)
            tag += 1
            l2 = a.radial_ft * FT - l1
            x0 = abs(dz)
            g.wire(tag, nseg(l2, a.seg_ft, a.radial_r, kk, 3), x0 * cx, x0 * sy, h + dz, (x0 + l2) * cx,
                   (x0 + l2) * sy, h + dz, a.radial_r, 1, 1)
        else:
            drop = (a.feed_ft - tip) * FT
            horiz = math.sqrt((a.radial_ft * FT) ** 2 - drop ** 2)
            g.wire(tag, nseg(a.radial_ft * FT, a.seg_ft, a.radial_r, kk, 3), 0, 0, h, horiz * cx, horiz * sy,
                   h - drop, a.radial_r, 1, 1)
        info["radial_tags"].append(tag)
        tag += 1
    info.update(shield_tag=None, stub_tags=[], probe_tag=None, foot_tag=None, end_tag=None, choke_xyz=None)
    shield_first = tag
    if a.coax_choke is not None:
        # The coax shield: leaves the feed sideways 0.3 m along the bisector of the largest radial gap,
        # drops to 0.5 ft, runs along the ground at 0.5 ft, then drops 0.5 ft to the soil at the radio
        # end, total length coax_ft. Radio end GROUNDED (central), or to ground through a 100 kOhm probe
        # ('open'). ASSUMED route.
        ph = shield_azimuth(a)
        zl = 0.5 * FT
        stub = STUB_RUN_M if r["choke_at"] == "run" else STUB_M
        x1, y1 = stub * math.cos(ph), stub * math.sin(ph)
        ns = nseg(stub, a.seg_ft, RG400_SHIELD_R, kk, 2)
        if r["choke_at"] == "run":
            # rule v3: an odd number (>= 5) of equal segments, the choke alone on the centre one (its own tag,
            # which lumped_losses reads), so two or more equal segments separate it from each corner
            ns = nseg(stub, a.seg_ft, RG400_SHIELD_R, kk, 5)
            if ns % 2 == 0:
                ns -= 1                                # down, never below the thin-wire floor
            nh = (ns - 1) // 2
            f0, f1 = nh / ns, (nh + 1) / ns
            g.wire(tag, nh, 0, 0, h, f0 * x1, f0 * y1, h, RG400_SHIELD_R, 1, 1)
            g.wire(tag + 1, 1, f0 * x1, f0 * y1, h, f1 * x1, f1 * y1, h, RG400_SHIELD_R, 1, 1)
            g.wire(tag + 2, nh, f1 * x1, f1 * y1, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
            info["stub_tags"] = [tag, tag + 1, tag + 2]
            info["shield_tag"] = tag + 1
            info["choke_xyz"] = (0.5 * x1, 0.5 * y1, h)
            info["stub_nseg"] = ns
            tag += 3
        elif r["choke_at"] == "junction":
            g.wire(tag, ns, 0, 0, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
            info["shield_tag"] = tag
            info["stub_tags"] = [tag]
            info["choke_xyz"] = (0.5 * x1 / ns, 0.5 * y1 / ns, h)
            tag += 1
        elif r["choke_at"] == "stub_end":
            # the same ns equal segments, split so that the OUTER one is its own tag carrying the choke
            # (lumped_losses reads the first segment of info['shield_tag'], so it reads the choke)
            f = (ns - 1) / ns
            g.wire(tag, ns - 1, 0, 0, h, f * x1, f * y1, h, RG400_SHIELD_R, 1, 1)
            g.wire(tag + 1, 1, f * x1, f * y1, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
            info["stub_tags"] = [tag, tag + 1]
            info["shield_tag"] = tag + 1
            fc = (ns - 0.5) / ns
            info["choke_xyz"] = (fc * x1, fc * y1, h)
            tag += 2
        else:
            raise ValueError(f"choke_at {r['choke_at']!r}")
        g.wire(tag, nseg(h - zl, a.seg_ft, RG400_SHIELD_R, kk, 2), x1, y1, h, x1, y1, zl, RG400_SHIELD_R, 1, 1)
        tag += 1
        L2 = max(1.0, a.coax_ft * FT - stub - (h - zl) - zl)
        xe, ye = x1 + L2 * math.cos(ph), y1 + L2 * math.sin(ph)
        g.wire(tag, nseg(L2, a.seg_ft, RG400_SHIELD_R, kk, 3), x1, y1, zl, xe, ye, zl, RG400_SHIELD_R, 1, 1)
        info["foot_tag"] = tag
        tag += 1
        if r["end_seg"] == "floor":
            # the drop that carries the shield's current into the soil, at the thin-wire floor at every grid
            n_end = max(2, math.floor(zl / (KERNEL_K * RG400_SHIELD_R)))
        elif r["end_seg"] == "grid":
            n_end = nseg(zl, a.seg_ft, RG400_SHIELD_R, kk, 2)
        else:
            raise ValueError(f"end_seg {r['end_seg']!r}")
        g.wire(tag, n_end, xe, ye, zl, xe, ye, 0.0, RG400_SHIELD_R, 1, 1)
        info["end_tag"] = tag
        info["end_nseg"] = n_end
        if a.radio_end == "open":
            info["probe_tag"] = tag
        tag += 1
    info["shield_tags"] = list(range(shield_first, tag))
    c.geometry_complete(1 if a.coax_choke is not None else 0)
    if a.soil is None:
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        c.gn_card(2, 0, a.soil[1], a.soil[0], 0, 0, 0, 0)
    if FEATURES["loss"] and a.loss and a.soil is not None:
        # Conductor loss, real-ground runs only. The choke's own segment and the coil wire carry their LD 4 load
        # instead; the 100 kOhm probe's segment is left alone.
        for t in info["whip_tags"]:
            c.ld_card(5, t, 0, 0, SIGMA["whip"], 0, 0)
        if info["mo3_tag"] is not None:
            c.ld_card(5, info["mo3_tag"], 0, 0, SIGMA["mo3"], 0, 0)
        for t in info["radial_tags"]:
            c.ld_card(5, t, 0, 0, SIGMA["radial"], 0, 0)
        for t in info["shield_tags"]:
            if t != info["shield_tag"] and t != info["probe_tag"]:
                c.ld_card(5, t, 0, 0, SIGMA["shield"], 0, 0)
    if a.insul is not None:
        Lp = insul_Lp(a.insul)
        for t in info["radial_tags"]:
            c.ld_card(2, t, 0, 0, 0, Lp, 0)
    if a.loaded:
        zc = coil_load if coil_load is not None else coil_z(a.f_mhz, a.coil_uH, a.coil_Q, a.coil_C_pF)
        nc = info["coil_nseg"]
        zc = zc / nc                                    # spread equally: Z/n on each of the n segments
        c.ld_card(4, info["coil_tag"], 1, nc, zc.real, zc.imag, 0)
    if info["shield_tag"] is not None and a.coax_choke != 0:
        zc = complex(a.coax_choke)
        c.ld_card(4, info["shield_tag"], 1, 1, zc.real, zc.imag, 0)
    if info["probe_tag"] is not None:
        ne = info["end_nseg"]                          # the probe sits on the LAST segment (lumped_losses reads it)
        c.ld_card(4, info["probe_tag"], ne, ne, CM_PROBE_OHM, 0.0, 0)
    if a.base_uH:
        c.ld_card(0, 1, 1, 1, 0.0, a.base_uH * 1e-6, 0)   # on the source segment: in series
    c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, a.f_mhz, 0)
    return c, info


def build_legacy(a: Antenna, coil_load=None):
    """The engine's builder as it stood until 2026-10-19, VERBATIM except the coil radius constant's
    name (COIL_R_LEGACY, 0.8 in): choke on the stub segment at the feed junction, no thin-wire floor,
    the one-segment fat coil wire. Kept for regression (build(a, rule='legacy') must equal it) and
    so the pilot's printed values can be reproduced. Never used by the sweep."""
    from PyNEC import nec_context
    c = nec_context()
    g = c.get_geometry()
    h = a.feed_ft * FT
    z = h
    tag = 1
    info = {"coil_tag": None, "radial_tags": []}
    if a.loaded:
        ns = max(1, round(MO3_IN / 12 / a.seg_ft))
        g.wire(tag, ns, 0, 0, z, 0, 0, z + MO3_IN * IN, MO3_R, 1, 1)
        z += MO3_IN * IN
        tag += 1
        g.wire(tag, 1, 0, 0, z, 0, 0, z + COIL_IN * IN, COIL_R_LEGACY, 1, 1)
        info["coil_tag"] = tag
        z += COIL_IN * IN
        tag += 1
    for L, r in whip_sections(a.whip_ft, a.whip, a.seg_ft):
        ns = max(1, round(L / (a.seg_ft * FT)))
        g.wire(tag, ns, 0, 0, z, 0, 0, z + L, r, 1, 1)
        z += L
        tag += 1
    tip = a.feed_ft if a.tip_ft is None else a.tip_ft
    for k, az in enumerate(radial_azimuths(a)):
        cx, sy = math.cos(az), math.sin(az)
        if a.rise_to_ft is not None:
            # N6LF T4 cfg 3, the GULLWING: rise at 45 deg from the base to rise_to_ft, then flat.
            # (The pilot mislabelled this as cfg 2; cfg 2 is a straight slope -- review F2.)
            dz = (a.rise_to_ft - a.feed_ft) * FT
            l1 = abs(dz) * math.sqrt(2)
            n1 = max(2, round(l1 / FT / a.seg_ft))
            g.wire(tag, n1, 0, 0, h, abs(dz) * cx, abs(dz) * sy, h + dz, a.radial_r, 1, 1)
            info["radial_tags"].append(tag)
            tag += 1
            l2 = a.radial_ft * FT - l1
            n2 = max(3, round(l2 / FT / a.seg_ft))
            x0 = abs(dz)
            g.wire(tag, n2, x0 * cx, x0 * sy, h + dz, (x0 + l2) * cx, (x0 + l2) * sy, h + dz,
                   a.radial_r, 1, 1)
        else:
            drop = (a.feed_ft - tip) * FT
            horiz = math.sqrt((a.radial_ft * FT) ** 2 - drop ** 2)
            nr = max(3, round(a.radial_ft / a.seg_ft))
            g.wire(tag, nr, 0, 0, h, horiz * cx, horiz * sy, h - drop, a.radial_r, 1, 1)
        info["radial_tags"].append(tag)
        tag += 1
    info["shield_tag"] = None
    info["probe_tag"] = None
    info["foot_tag"] = None
    info["end_tag"] = None
    if a.coax_choke is not None:
        # The coax shield (code review F3; round 2 N2/N4/N6): leaves the feed sideways 0.3 m along the
        # bisector of the largest radial gap, drops to 0.5 ft, runs along the ground at 0.5 ft, then
        # drops 0.5 ft to the soil at the radio end, total length coax_ft. Radio end GROUNDED (central),
        # or to ground through a 100 kOhm probe ('open'). The stub is segmented like every other wire
        # (it was fixed at 2 segments, which made the choke rows look unconverged). ASSUMED route.
        ph = shield_azimuth(a)
        zl = 0.5 * FT
        stub = 0.3
        x1, y1 = stub * math.cos(ph), stub * math.sin(ph)
        g.wire(tag, max(2, round(stub / FT / a.seg_ft)), 0, 0, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
        info["shield_tag"] = tag
        tag += 1
        g.wire(tag, max(2, round((h - zl) / FT / a.seg_ft)), x1, y1, h, x1, y1, zl, RG400_SHIELD_R, 1, 1)
        tag += 1
        L2 = max(1.0, a.coax_ft * FT - stub - (h - zl) - zl)
        xe, ye = x1 + L2 * math.cos(ph), y1 + L2 * math.sin(ph)
        g.wire(tag, max(3, round(L2 / FT / a.seg_ft)), x1, y1, zl, xe, ye, zl, RG400_SHIELD_R, 1, 1)
        info["foot_tag"] = tag
        tag += 1
        n_end = max(2, round(0.5 / a.seg_ft))         # refined with everything else (round 2, N4)
        g.wire(tag, n_end, xe, ye, zl, xe, ye, 0.0, RG400_SHIELD_R, 1, 1)
        info["end_tag"] = tag
        info["end_nseg"] = n_end
        if a.radio_end == "open":
            info["probe_tag"] = tag
        tag += 1
    c.geometry_complete(1 if a.coax_choke is not None else 0)
    if a.soil is None:
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        c.gn_card(2, 0, a.soil[1], a.soil[0], 0, 0, 0, 0)
    if a.insul is not None:
        Lp = insul_Lp(a.insul)
        for t in info["radial_tags"]:
            c.ld_card(2, t, 0, 0, 0, Lp, 0)
    if a.loaded:
        zc = coil_load if coil_load is not None else coil_z(a.f_mhz, a.coil_uH, a.coil_Q, a.coil_C_pF)
        c.ld_card(4, info["coil_tag"], 1, 1, zc.real, zc.imag, 0)
    if info["shield_tag"] is not None and a.coax_choke != 0:
        zc = complex(a.coax_choke)
        c.ld_card(4, info["shield_tag"], 1, 1, zc.real, zc.imag, 0)
    if info["probe_tag"] is not None:
        ne = info["end_nseg"]                          # the probe sits on the LAST segment (lumped_losses reads it)
        c.ld_card(4, info["probe_tag"], ne, ne, CM_PROBE_OHM, 0.0, 0)
    if a.base_uH:
        c.ld_card(0, 1, 1, 1, 0.0, a.base_uH * 1e-6, 0)   # on the source segment: in series
    c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, a.f_mhz, 0)
    return c, info


def zin(a: Antenna, coil_load=None):
    c, _ = build(a, coil_load)
    c.xq_card(0)
    return complex(c.get_input_parameters(0).get_impedance()[0])


def integrate_pattern(G_dbi):
    """integral G dOmega / 4pi over the upper hemisphere, from a [theta 0..90, phi]
    dBi grid at D_TH x D_PH. Trapezoid in theta, rectangle (periodic) in phi."""
    G = np.asarray(G_dbi, dtype=float)
    nth = G.shape[0]
    th = np.radians(np.arange(nth) * D_TH)
    wt = np.ones(nth)
    wt[0] = wt[-1] = 0.5
    lin = 10 ** (G / 10)
    tot = (lin * (np.sin(th) * wt)[:, None]).sum() * math.radians(D_TH) * math.radians(D_PH)
    return tot / (4 * math.pi)


def solve(a: Antenna, pattern=True, currents=False):
    """One NEC run: Z, and optionally the gain grid G[elev 0..90, az 0..355] (dBi)
    and the coil/feed current ratio."""
    c, info = build(a)
    out = {}
    if pattern:
        c.rp_card(0, N_TH, N_PH, 0, 0, 0, 0, 0.0, 0.0, D_TH, D_PH, 0, 0)
        rp = c.get_radiation_pattern(0)
        G = np.array(rp.get_gain(), dtype=float)
        if G.shape == (N_PH, N_TH):
            G = G.T
        G = np.maximum(G, -999.0)
        out["G_theta"] = G                          # [theta, phi]
        out["G"] = G[::-1, :]                       # [elevation 0..90, phi]
        out["sky"] = integrate_pattern(G)
    else:
        c.xq_card(0)
    out["Z"] = complex(c.get_input_parameters(0).get_impedance()[0])
    if currents or info["shield_tag"] is not None:
        sc = c.get_structure_currents(0)
        I = np.array(sc.get_current())
        tags = np.array(sc.get_current_segment_tag())
        if info["coil_tag"] is not None:
            out["coil_I_ratio"] = abs(I[np.where(tags == info["coil_tag"])[0][0]]) / abs(I[0])
        out.update(lumped_losses(a, info, I, tags, out["Z"]))
    return out


def lumped_losses(a, info, I, tags, z_in):
    """Energy bookkeeping for lumped loads, per watt into the feed (NEC's I is peak, V = 1):
    P_in = |I_feed|^2 Re Z_in; choke, probe and coil I^2 R against it; and the common-mode
    current at the foot of the support and at the radio end, plus the radio-end voltage
    (open case, across the probe), scaled to 100 W into the feed."""
    p_in = abs(I[0]) ** 2 * z_in.real
    out = {"p_in": p_in}
    # p_in as written is twice the real power (I is peak), so the rms current at 100 W into the feed is
    # |I| sqrt(100 / p_in). The old factor divided by sqrt(2) again: sqrt(2) low (EFHW pilot 6.1; plan item 1.10).
    k = (math.sqrt(100.0 / p_in) / (1.0 if FEATURES["cm_rms"] else math.sqrt(2))) if p_in > 0 else float("nan")
    loss = 0.0
    if info.get("shield_tag") is not None:
        i_ch = I[np.where(tags == info["shield_tag"])[0][0]]
        pc = abs(i_ch) ** 2 * (complex(a.coax_choke).real if a.coax_choke else 0.0)
        out["choke_frac"] = pc / p_in
        out["shield_frac"] = pc / p_in               # choke + probe: the loads on the shield (agt_parts)
        loss += pc
        out["cm_I_foot_A"] = abs(I[np.where(tags == info["foot_tag"])[0][0]]) * k
        i_end = I[np.where(tags == info["end_tag"])[0][-1]]
        out["cm_I_end_A"] = abs(i_end) * k
        if info.get("probe_tag") is not None:
            pp = abs(i_end) ** 2 * CM_PROBE_OHM
            loss += pp
            out["shield_frac"] += pp / p_in
            out["cm_V_end"] = abs(i_end) * CM_PROBE_OHM * k
    if info.get("coil_tag") is not None and a.loaded and a.coil_Q:
        # the coil's impedance is spread over its n segments (Z/n each): sum |I_k|^2 Re(Z)/n
        idx = np.where(tags == info["coil_tag"])[0]
        rc = coil_z(a.f_mhz, a.coil_uH, a.coil_Q, a.coil_C_pF).real / len(idx)
        loss += float(np.sum(np.abs(I[idx]) ** 2)) * rc
    out["lumped_frac"] = loss / p_in if p_in > 0 else float("inf")
    return out


ENERGY_MAX = 1.0       # lumped losses may not exceed the input power (round 2, N4)


def agt(a: Antenna, shield_frac=None):
    """The AGT the engine applies: agt_parts(a, shield_frac)["agt"]. Without shield_frac (or without a
    lossy shield load) it is the single twin, as before rule v3."""
    return agt_parts(a, shield_frac)["agt"]


def agt_parts(a: Antenna, shield_frac=None):
    """Rule v3 (plan item 1.9). The twin's AGT T at the choke's own impedance and, when the model has a
    lossy shield load and the real-ground row's shield share (choke + probe, of P_in) is given, two more
    twins with the choke's R x SHIELD_R_SCALE and x SHIELD_R_SCALE^2. If T(c) through the three is linear
    (the two slopes agree within LINE_REL, or LINE_ABS absolute) and the row's share lies within the
    measured span (widened by LINE_REACH of it on each side), the AGT applied is T(c) at the row's share
    (piecewise-linear through the three); otherwise the single twin, as before v3 (the line is not
    assumed where it was not measured: on 6 m the shield resonates and slopes reach -4 to +2).
    Returns {'agt': applied, 'agt_twin': T at the choke's impedance, 'slope': dT/dc used (None: not
    applied), 'c_twin': the twin's shield share}."""
    t1 = agt_twin(a)
    out = {"agt": t1[0], "agt_twin": t1[0], "slope": None, "c_twin": t1[1]}
    zc = complex(a.coax_choke) if a.coax_choke else 0j
    if shield_frac is None or zc.real <= 0 or t1[1] is None:
        return out
    pts = [(t1[1], t1[0])]
    for s in (SHIELD_R_SCALE, SHIELD_R_SCALE ** 2):
        T, c = agt_twin(replace(a, coax_choke=complex(zc.real * s, zc.imag)))
        pts.append((c, T))
    pts.sort()
    (c0, T0), (c1, T1), (c2, T2) = pts
    if c1 - c0 < 1e-4 or c2 - c1 < 1e-4:           # the choke's share hardly moves: nothing to measure
        return out
    s01, s12 = (T1 - T0) / (c1 - c0), (T2 - T1) / (c2 - c1)
    reach = LINE_REACH * (c2 - c0)
    if abs(s01 - s12) > max(LINE_ABS, LINE_REL * abs(s12)) or not (c0 - reach <= shield_frac <= c2 + reach):
        return out
    s = s01 if shield_frac <= c1 else s12
    out.update(agt=T1 + s * (shield_frac - c1), slope=s)
    return out


def agt_twin(a: Antenna):
    """Average Gain Test: (radiated + dissipated-in-the-choke-and-probe power) / input power over
    perfect ground, coil lossless. Radiated from the 1 x 5 deg pattern integral (gain is per watt IN);
    the choke's I^2 R from NEC's segment current, against P_in = |I_feed|^2 Re(Z_in).
    Returns (AGT, shield share of P_in in the twin or None)."""
    t = a.perfect_lossless()
    c, info = build(t)
    c.rp_card(0, N_TH, N_PH, 0, 0, 0, 0, 0.0, 0.0, D_TH, D_PH, 0, 0)
    G = np.array(c.get_radiation_pattern(0).get_gain(), dtype=float)
    if G.shape == (N_PH, N_TH):
        G = G.T
    sky = integrate_pattern(np.maximum(G, -999.0))
    if info["shield_tag"] is None:
        return sky, None
    zin_ = complex(c.get_input_parameters(0).get_impedance()[0])
    sc = c.get_structure_currents(0)
    L = lumped_losses(t, info, np.array(sc.get_current()), np.array(sc.get_current_segment_tag()), zin_)
    return sky + L["lumped_frac"], L["shield_frac"]


def window(G_elev_az, lo, hi):
    """Linear-power mean over elevations lo..hi (1 deg, inclusive, equal weight),
    per azimuth; returns (worst, mean, aimed, aimed_az_index) in dB."""
    G = np.asarray(G_elev_az)
    el = np.arange(G.shape[0]) * D_TH
    m = (el >= lo - 1e-9) & (el <= hi + 1e-9)
    per_az = (10 ** (G[m, :] / 10)).mean(axis=0)
    return (10 * math.log10(per_az.min()), 10 * math.log10(per_az.mean()),
            10 * math.log10(per_az.max()), int(per_az.argmax()))


def swr(z, z0=50.0):
    g = abs((z - z0) / (z + z0))
    return (1 + g) / (1 - g) if g < 1 else float("inf")


# ------------------------------------------------------------------ solvers
def root_bracketed(fn, lo, hi, flo=None, fhi=None, xtol=1e-3, maxit=60):
    """Illinois false position on a sign change, bisection-safeguarded."""
    flo = fn(lo) if flo is None else flo
    fhi = fn(hi) if fhi is None else fhi
    if flo == 0:
        return lo
    if (flo < 0) == (fhi < 0):
        return None
    side = 0
    for _ in range(maxit):
        if hi - lo < xtol:
            break
        x = hi - fhi * (hi - lo) / (fhi - flo)
        if not (lo < x < hi) or (hi - lo) < 4 * xtol:
            x = 0.5 * (lo + hi)
        fx = fn(x)
        if (fx < 0) == (flo < 0):
            lo, flo = x, fx
            if side == -1:
                fhi /= 2
            side = -1
        else:
            hi, fhi = x, fx
            if side == 1:
                flo /= 2
            side = 1
    return 0.5 * (lo + hi)


def scan_then_bisect(zfun, lo, hi, n_scan, r_max=500.0, iters=60, xtol=None):
    """Scan zfun (-> complex Z) on [lo, hi]; accept ONLY -X -> +X crossings whose
    bracket ends both have |R| < r_max; bisect each; reject a root whose |R| >= r_max.
    Plain bisection of X over a wide bracket lands on the coil-whip PARALLEL
    resonance (review E4: Z ~ 64-130 kOhm); this cannot.
    Returns (root or None, status, n_valid_roots, all_valid_roots)."""
    xs = np.linspace(lo, hi, n_scan)
    zs = [zfun(x) for x in xs]
    roots = []
    for i in range(len(xs) - 1):
        z0, z1 = zs[i], zs[i + 1]
        if z0.imag < 0 <= z1.imag and abs(z0.real) < r_max and abs(z1.real) < r_max:
            a, b = xs[i], xs[i + 1]
            for _ in range(iters):
                m = 0.5 * (a + b)
                if zfun(m).imag < 0:
                    a = m
                else:
                    b = m
                if xtol and b - a < xtol:
                    break
            r = 0.5 * (a + b)
            if abs(zfun(r).real) < r_max:
                roots.append(r)
    if not roots:
        return None, "no_series_root_in_range", 0, []
    return roots[0], ("ok" if len(roots) == 1 else "ok_multiple_roots"), len(roots), roots


def plain_bisect(xfun, lo, hi, iters=60):
    """What NOT to do on loaded bands (kept for the test that proves the hazard)."""
    flo = xfun(lo)
    for _ in range(iters):
        m = 0.5 * (lo + hi)
        fm = xfun(m)
        if (fm < 0) == (flo < 0):
            lo, flo = m, fm
        else:
            hi = m
    return 0.5 * (lo + hi)


def golden_min(fn, lo, hi, iters=22):
    g = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = fn(c), fn(d)
    for _ in range(iters):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = fn(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = fn(d)
    return 0.5 * (a + b)


class CoilSurrogate:
    """Z_in as an exact function of the coil's lumped impedance Z_L. With the load on ONE segment it
    is bilinear (Sherman-Morrison): Z_in = (p + q Z_L) / (1 + r Z_L), fixed by three NEC solves. With
    Z_L spread over n segments (Z_L/n each; finer grids, rule v2) it is the ratio of two polynomials
    of degree n in Z_L (Cramer: both determinants are degree n in the load), fixed by 2n + 1 solves.
    The coil scan then costs nothing. Every operating point is re-solved directly in NEC and the
    discrepancy stored (surrogate_err_ohm)."""

    LOADS = [complex(0, 50), complex(5, 400), complex(20, 1500), complex(2, 150), complex(50, 3000),
             complex(1, 800), complex(10, 2200), complex(30, 600), complex(3, 2600)]
    SCALE = 1000.0

    def __init__(self, a: Antenna):
        _, info = build(a)
        self.n = n = max(1, int(info.get("coil_nseg") or 1))
        if 2 * n + 1 > len(self.LOADS):
            raise ValueError(f"coil spread over {n} segments: the surrogate needs {2 * n + 1} loads")
        loads = self.LOADS[:2 * n + 1]
        zs = [zin(a, coil_load=zl) for zl in loads]
        if n == 1:
            A = np.array([[1, zl, -zl * z] for zl, z in zip(loads, zs)], dtype=complex)
            self.p, self.q, self.r = np.linalg.solve(A, np.array(zs, dtype=complex))
            self.num = self.den = None
        else:
            u = [zl / self.SCALE for zl in loads]
            A = np.array([[x ** k for k in range(n + 1)] + [-z * x ** k for k in range(1, n + 1)]
                          for x, z in zip(u, zs)], dtype=complex)
            c = np.linalg.solve(A, np.array(zs, dtype=complex))
            self.num, self.den = c[:n + 1], np.r_[1.0, c[n + 1:]]
        self.a = a

    def z(self, zl):
        if self.num is None:
            return complex((self.p + self.q * zl) / (1 + self.r * zl))
        x = zl / self.SCALE
        return complex(np.polyval(self.num[::-1], x) / np.polyval(self.den[::-1], x))

    def z_of_L(self, L_uH, Q=None):
        a = self.a
        return self.z(coil_z(a.f_mhz, L_uH, a.coil_Q if Q is None else Q, a.coil_C_pF))


def solve_whip(a: Antenna, lo_ft, hi_ft, n_scan=TOL["whip_scan_n"], x_target=0.0):
    """Whip length for X = 0 (series resonance, |R| < 500) in [lo, hi] ft."""
    hi_ft = min(hi_ft, WHIP_MAX_FT)
    xs = np.linspace(lo_ft, hi_ft, n_scan)
    zs = [zin(replace(a, whip_ft=float(x))) - complex(0, x_target) for x in xs]
    for i in range(n_scan - 1):
        if zs[i].imag < 0 <= zs[i + 1].imag and abs(zs[i].real) < 500 and abs(zs[i + 1].real) < 500:
            w = root_bracketed(lambda x: zin(replace(a, whip_ft=x)).imag - x_target, xs[i], xs[i + 1],
                               zs[i].imag, zs[i + 1].imag, xtol=TOL["whip_xtol_ft"])
            return w, "ok"
    return None, "no_whip_root_in_bracket"


def solve_symmetric(f, n, eps_r=UL1015[1], feed_ft=5.0, soil=SOILS["avg"], seg_ft=0.5):
    """Radial length L with whip = radial = L at X = 0 (stepped whip, UL 1015 radials),
    flat at feed_ft. The 'sym' of options.xlsx."""
    lam = LAMBDA_FT / f
    base = Antenna(f, n, feed_ft, 0.25 * lam, insul=(UL1015[0], eps_r), radial_r=R_UL1015, soil=soil,
                   seg_ft=seg_ft)
    fn = lambda L: zin(replace(base, radial_ft=L, whip_ft=L)).imag
    lo, hi = 0.18 * lam, min(0.30 * lam, WHIP_MAX_FT)
    xs = np.linspace(lo, hi, 7)
    vs = [fn(x) for x in xs]
    for i in range(6):
        if vs[i] < 0 <= vs[i + 1]:
            return root_bracketed(fn, xs[i], xs[i + 1], vs[i], vs[i + 1], xtol=1e-3)
    return None


def asdict_antenna(a):
    d = asdict(a)
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in d.items()}
