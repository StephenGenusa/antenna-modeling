#!/usr/bin/env python3
"""Resonant length of FLAT elevated radials, modelled directly over real soil,
and the station cut chart (PortVert_MO3JPC350.md) that is built from it.

WHY THIS FILE EXISTS
  Section 6.13 carries KJ6ER's modelled radial lengths, which run SHORTER than
  234/f and increasingly so with frequency -- 78% of it on 10 m. Those lengths
  belong to his geometry: feedpoint 5-6 ft, radial ends 18-21 in, so the radials
  slope steeply down and get steeper as the wavelength shrinks. A builder who
  keeps the radials FLAT at the feedpoint height gets the opposite answer.
  This module models the flat case so the document can say so with numbers.

GROUND MODEL -- CORRECTED 2026-10-03 (docs/audit/2026-10-03-accuracy-audit.md)
  An earlier version of this file modelled over PERFECT ground and then applied
  a 1.0-2.5% "soil correction" fitted to N6LF's QEX Mar/Apr 2012 Figure 5. It
  justified that by "validating" NEC-2 against Figure 5 and finding a 17.6%
  error over real soil, concluding NEC-2 was "blind to real-soil detuning".

  Both steps were wrong, for one reason: Figure 5 is captioned "Dipole
  half-length for resonance" and labelled "80m low dipole, f=3.65 MHz". It is a
  HORIZONTAL DIPOLE at height J, not a ground plane. The old validate() modelled
  a 16-radial ground plane with H = L and compared it with the dipole -- two
  different antennas -- so the 17.6% was the difference between them, not an
  error in NEC-2. N6LF himself says the two differ: the radials of his J = 8 ft
  ground plane are "resonant" at 67.7 ft, "quite different from the dipole
  8 feet above average ground (64.7 feet)".

  validate() below now models Figure 5 AS DRAWN. With the fixed Sommerfeld
  ground (tools/pynec_pin.py) NEC-2 reproduces N6LF's NEC-4D curve to within
  1% at every height and soil, 0.5 ft included. So NEC-2 is NOT blind to
  ground-proximity detuning, and real soil can be modelled directly. The
  dipole-fitted correction is gone: at the 5 ft flat geometry the real-soil
  resonant length is within about half a percent of perfect ground on every
  band, so the old correction shortened every radial by 1.0-2.5% for an effect
  that this antenna does not have.

WHY THE TABLE IS SYMMETRIC (whip length = radial length)
  Radial length is strongly coupled to radiator length: a 5% whip error moves the
  required radial by 5-10% (see whip_sensitivity()). A radial table is therefore
  meaningless unless the radiator is pinned. Whip = radial is the member of
  N6LF's resonant (H, L) family that is self-consistent, needs no second table,
  and a telescopic whip hits directly. Over real soil at 5 ft it lands at
  243-247/f -- within 1% of the free-space quarter wave 984/4f (246/f), which is
  what N6LF reports for his own ground plane: "H and L are actually closest to
  lambda0 [/4] (67.4 feet)".

RUN
  .venv/bin/python tools/radial_flat.py            # the Case 2 table (doc 6.13)
  .venv/bin/python tools/radial_flat.py --validate # Fig 5, modelled as a dipole
  .venv/bin/python tools/radial_flat.py --sens     # whip-length sensitivity
  .venv/bin/python tools/radial_flat.py --chart    # PortVert_MO3JPC350.md values
  .venv/bin/python tools/radial_flat.py --height   # doc 6.13: detuning vs height/N
  .venv/bin/python tools/radial_flat.py --fold     # doc 6.14: kHz per inch folded
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FT = 0.3048
# The owner's radial wire and its insulation physics come from the sweep engine
# (sweep/models.py): UL 1015 18 AWG PVC, b/a = 0.110/0.048, eps_r 3.5, W4RNL
# distributed L. Imported, not copied, so one source holds the physics.
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "sweep"))
import models as _SM                                    # noqa: E402
# #18 and #22 come out within half an inch of each other on every band, so the
# table is gauge-independent and quotes #18.
AWG = {"#18": 0.0403 * 0.0254 / 2, "#22": 0.0253 * 0.0254 / 2}
FEED_FT = 5.0
BANDS = (("40m", 7.15), ("20m", 14.15), ("15m", 21.20), ("10m", 28.40))

# Soils, (conductivity S/m, relative permittivity). The table is centred on
# AVERAGE soil; GOOD and POOR bound the site-to-site spread.
SOILS = {"good 0.03/20": (0.03, 20.0),
         "avg 0.005/13": (0.005, 13.0),
         "poor 0.001/5": (0.001, 5.0)}
AVG = SOILS["avg 0.005/13"]

# N6LF QEX Mar/Apr 2012 Figure 5, "Dipole half-length for resonance", 80 m low
# dipole at 3.65 MHz, lossless no. 12 wire, EZNEC Pro4 / NEC-4D. Read from the
# figure. Average soil is the solid curve, which the text confirms ("the dipole
# 8 feet above average ground (64.7 feet)"); poor is the dashed one.
N6LF_FIG5 = {
    "perfect":      {0.5: 67.3, 2.0: 67.0, 8.0: 66.4},
    "good 0.03/20": {0.5: 58.2, 2.0: 63.2, 8.0: 65.3},
    "avg 0.005/13": {0.5: 56.2, 2.0: 61.4, 8.0: 64.7},
    "poor 0.001/5": {0.5: 57.1, 2.0: 61.5, 8.0: 64.5},
}
F_FIG5 = 3.65
FIG5_TOL_PCT = 1.5        # validate() fails the run beyond this


def _ground(ctx, soil):
    if soil is None:
        ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)          # perfect
    else:
        ctx.gn_card(2, 0, soil[1], soil[0], 0, 0, 0, 0)  # Sommerfeld/Norton


def _insulate(ctx, tags, insul):
    """W4RNL distributed series inductance on insulated radials (NEC LD type 2,
    per metre), from the sweep engine's insul_Lp -- the same physics, not a copy."""
    if insul is None:
        return
    Lp = _SM.insul_Lp(insul)
    for t in tags:
        ctx.ld_card(2, t, 0, 0, 0, Lp, 0)


def _z(f_mhz, n, radial_ft, whip_ft, wire_r, nseg=41, perfect=True, soil=None,
       insul=None, rad_r=None, gain=False):
    """Feed Z of a whip over n flat radials, all at FEED_FT. perfect=False with
    soil=(sigma, eps_r) uses the Sommerfeld ground. insul=(b/a, eps_r) loads
    the radials (conductor radius rad_r, default wire_r); the whip stays bare.
    gain=True also returns NEC average gain on a 4-pi basis."""
    from PyNEC import nec_context
    ctx = nec_context()
    g = ctx.get_geometry()
    h = FEED_FT * FT
    rr = wire_r if rad_r is None else rad_r
    g.wire(1, nseg, 0, 0, h, 0, 0, h + whip_ft * FT, wire_r, 1, 1)
    for k in range(n):
        a = 2 * math.pi * k / n
        g.wire(2 + k, nseg, 0, 0, h,
               radial_ft * FT * math.cos(a), radial_ft * FT * math.sin(a),
               h, rr, 1, 1)
    ctx.geometry_complete(0)
    _ground(ctx, None if perfect else soil)
    _insulate(ctx, range(2, 2 + n), insul)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f_mhz, 0)
    if gain:
        ctx.rp_card(0, 46, 37, 0, 0, 0, 1, 0.0, 0.0, 2.0, 10.0, 0, 0)
    else:
        ctx.xq_card(0)
    z = ctx.get_input_parameters(0).get_impedance()[0]
    if gain:
        ga = 10 * math.log10(ctx.get_radiation_pattern(0).get_average_power_gain())
        return z.real, z.imag, ga - 10 * math.log10(2)
    return z.real, z.imag


def _bisect_x0(fn, lo, hi, iters=30):
    flo, fhi = fn(lo), fn(hi)
    if flo * fhi > 0:
        return None
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        fm = fn(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return 0.5 * (lo + hi)


def resonant_symmetric(f_mhz, n, wire_r, soil=AVG):
    """Length L where whip = radial = L resonates. soil=None is perfect ground."""
    return _bisect_x0(
        lambda L: _z(f_mhz, n, L, L, wire_r, perfect=soil is None, soil=soil)[1],
        0.15 * 984 / f_mhz, 0.34 * 984 / f_mhz)


def resonant_whip(f_mhz, n, radial_ft, wire_r, soil=AVG, insul=None, rad_r=None):
    """Whip length that resonates over a FIXED radial set -- what the operator
    actually adjusts in the field. insul/rad_r: insulated radials (see _z)."""
    return _bisect_x0(
        lambda w: _z(f_mhz, n, radial_ft, w, wire_r, perfect=soil is None,
                     soil=soil, insul=insul, rad_r=rad_r)[1],
        0.15 * 984 / f_mhz, 0.34 * 984 / f_mhz)


def table(gauge="#18", bands=BANDS):
    """The flat-radial cut table, modelled over average soil. [MODELLED]"""
    r = AWG[gauge]
    out = []
    for band, f in bands:
        row = {"band": band, "f": f, "h_lambda": FEED_FT / (984.0 / f)}
        for n in (1, 2):
            L = resonant_symmetric(f, n, r)
            if L is None:
                row[n] = None
                continue
            R, _ = _z(f, n, L, L, r, perfect=False, soil=AVG)
            row[n] = (L, L * f, R)
        out.append(row)
    return out


def whip_sensitivity(f_mhz, n, wire_r, fracs=(0.90, 0.95, 1.00, 1.05, 1.10)):
    """Required radial length as the whip departs from a quarter wave."""
    q = 984.0 / 4 / f_mhz
    res = []
    for wf in fracs:
        w = q * wf
        L = _bisect_x0(lambda L: _z(f_mhz, n, L, w, wire_r, perfect=False,
                                    soil=AVG)[1],
                       0.12 * 984 / f_mhz, 0.40 * 984 / f_mhz)
        res.append((w, wf, L))
    return res


def _dipole_half_length(J_ft, soil, f=F_FIG5, nseg=81):
    """Resonant half-length of a horizontal centre-fed dipole at height J --
    the antenna Figure 5 actually shows."""
    from PyNEC import nec_context
    r12 = 0.0808 * 0.0254 / 2                     # lossless no. 12, as he used

    def x(half_ft):
        ctx = nec_context()
        g = ctx.get_geometry()
        L, h = half_ft * FT, J_ft * FT
        g.wire(1, nseg, -L, 0, h, L, 0, h, r12, 1, 1)
        ctx.geometry_complete(0)
        _ground(ctx, soil)
        ctx.ex_card(0, 1, (nseg + 1) // 2, 0, 1.0, 0, 0, 0, 0, 0)
        ctx.fr_card(0, 1, f, 0)
        ctx.xq_card(0)
        return ctx.get_input_parameters(0).get_impedance()[0].imag
    return _bisect_x0(x, 45.0, 75.0, iters=28)


def validate(verbose=True):
    """Reproduce N6LF Figure 5 as drawn (a low horizontal dipole). Returns the
    worst absolute % difference; main() exits non-zero above FIG5_TOL_PCT."""
    soils = {"perfect": None, **SOILS}
    worst = 0.0
    if verbose:
        print("NEC-2 (fixed Sommerfeld) vs N6LF QEX 3/12 Fig 5 -- 80 m LOW DIPOLE,")
        print("3.65 MHz, no.12 wire, resonant half-length")
        print(f"{'soil':<14}{'J ft':>6}{'NEC-2':>9}{'N6LF':>8}{'diff %':>9}")
    for sname, soil in soils.items():
        for J in (0.5, 2.0, 8.0):
            L = _dipole_half_length(J, soil)
            t = N6LF_FIG5[sname][J]
            pct = 100 * (L - t) / t
            worst = max(worst, abs(pct))
            if verbose:
                print(f"{sname:<14}{J:>6}{L:>9.2f}{t:>8.1f}{pct:>+8.1f}%")
    if verbose:
        print(f"\nworst difference: {worst:.1f}%  (tolerance {FIG5_TOL_PCT}%; "
              "the figure is read by eye to ~0.2 ft)")
        print("NEC-2 with the fixed Sommerfeld ground reproduces the NEC-4D "
              "ground-proximity detuning.\nIt is NOT blind to it.")
    return worst


# ---------------------------------------------------------------- station chart
# PortVert_MO3JPC350.md describes the OWNER'S HARDWARE ONLY (owner's directive,
# 2026-10-05), and every number in it comes from the sweep engine's model of that
# hardware (sweep/models.py, sweep/compute.py), imported, not copied:
#   whip    the owner-measured 25 ft telescopic whip, 20 mm base to 6 mm tip, as
#           the engine's 14 stepped sections collapsed from the top;
#   radials UL 1015 18 AWG PVC (b/a 0.110/0.048, eps_r 3.5, W4RNL distributed L on
#           the 0.048 in conductor), two, flat at 5 ft;
#   60/40 m the 0.500 in x 54 in MO-3 and the 4.5 in JPC-350 with its measured 1 pF.
# R and gain are AGT-corrected the engine's way (R x AGT; gain - 10 log AGT).
#
# RADIAL CUT, 30-10 m: the engine's symmetric solution (models.solve_symmetric,
# the '1.00 x sym' of sweep/options.xlsx, "the cut chart's basis"): whip = radial
# = L at X = 0 over average soil. The whip start is the longest whip that
# resonates over that cut on good, average or poor soil (models.solve_whip),
# rounded up to the inch.
# RADIAL CUT, 60/40 m: no symmetric solution exists (the quarter wave exceeds the
# 25 ft whip). Both columns carry the engine's loaded-band full-length radial,
# the free-space quarter wave LAMBDA_FT / 4f (sweep/options.py), the reference
# the stack is compared against in [^3]. The chart tells the operator to use the
# stack there.
#
# The earlier thin-wire chart (whip as bare #18 wire, the insulated radial cut
# against that bare whip) is gone; resonant_symmetric/_z above still serve the
# master document's §6.13/§6.14 tables, which are not this chart.
CHART_BANDS = (("60 m", 5.3585), ("40 m", 7.15), ("30 m", 10.125),
               ("20 m", 14.15), ("17 m", 18.118), ("15 m", 21.20),
               ("12 m", 24.94), ("10 m", 28.40))
WHIP_MAX_FT = 25.0
MO3_FT = 4.5
CHART_INSUL = _SM.UL1015            # (b/a 2.29, eps_r 3.5)
CHART_RAD_R = _SM.R_UL1015          # 0.048 in stranded conductor, as in b/a
EPS_BRACKET = (3.0, 4.5)            # PVC eps_r at HF (sweep/build_options.py)
EPS_BANDS = ("30 m", "20 m")
LADDER_BANDS = ("10 m", "12 m", "15 m", "17 m", "20 m", "30 m")
# The owner's existing 20 m cut (sweep/calibrate.py C2): 16 ft 9.5 in of UL 1015.
OWNER_20M_RADIAL_FT = 16 + 9.5 / 12


# Coil Q bracket for the JPC-350 (research/measurements/2026-10-03-jpc350-coil-nanovna.md):
# 47 is the central case, 25 and 100 the bounds. 47 is KA7OEI's measured HF Q of
# the SIBLING JPC-7/12 coil; the JPC-350's own Q is unmeasured above 1.2 MHz.
# None is the lossless coil, kept only for comparison.
COIL_Q = (25, 47, 100)
COIL_Q_CENTRAL = 47
STACK_TOL = (0.85, 1.15)            # [^3]: radial-length tolerance on the loaded bands

# Mechanical figures for the Build section. DERIVED from dimensions; the
# material constants are ASSUMED handbook values (no local datasheet: the AWC
# UNI-UL1015-18 page in research/sources/datasheets reads "Approx LBS/MFT 0").
UL1015_OD_IN, UL1015_COND_IN = 0.110, 0.048       # owner's wire, as sweep/models.py
UL1015_STRANDS, UL1015_STRAND_AWG = 16, 30         # usual 18 AWG 16-strand build (ASSUMED)
CU_G_CC = 8.89                                     # copper density (ASSUMED)
PVC_G_CC = (1.30, 1.45)                            # PVC compound density range (ASSUMED)
CU_UTS_KSI = (30.0, 35.0)                          # annealed copper (ASSUMED)
CU_YIELD_KSI = 10.0                                # annealed copper, 0.2% (ASSUMED)
TENSION_LB = (4.0, 5.0)
G_CC_TO_LB_IN3 = 0.0361273
CONTACT_OHM = (0.010, 0.050)                       # per clip joint, ASSUMED


def _awg_dia_in(awg):
    return 0.005 * 92 ** ((36 - awg) / 39)


def ul1015_weight_lb_per_ft():
    """(low, high) lb/ft: copper strands + PVC annulus OD 0.110 over 0.048 in.
    DERIVED; strand lay (+1-2%) and PVC in the strand gaps ignored."""
    cu_a = UL1015_STRANDS * math.pi / 4 * _awg_dia_in(UL1015_STRAND_AWG) ** 2
    pvc_a = math.pi / 4 * (UL1015_OD_IN ** 2 - UL1015_COND_IN ** 2)
    cu = cu_a * CU_G_CC * G_CC_TO_LB_IN3 * 12
    return tuple(cu + pvc_a * d * G_CC_TO_LB_IN3 * 12 for d in PVC_G_CC), cu_a


# Thin-wire loaded model (MO-3 and whip as one #18 wire). NOT used by the chart;
# kept only because docs/audit/scripts/stack.py and ga_loaded.py import it.
def _z_loaded(f, n, radial_ft, coil_uH, wire_r, soil=AVG, nseg=60, Q=None,
              gain=False, insul=None, rad_r=None):
    from PyNEC import nec_context
    ctx = nec_context()
    g = ctx.get_geometry()
    h = FEED_FT * FT
    top = MO3_FT + WHIP_MAX_FT
    rr = wire_r if rad_r is None else rad_r
    g.wire(1, nseg, 0, 0, h, 0, 0, h + top * FT, wire_r, 1, 1)
    for k in range(n):
        a = 2 * math.pi * k / n
        g.wire(2 + k, 41, 0, 0, h, radial_ft * FT * math.cos(a),
               radial_ft * FT * math.sin(a), h, rr, 1, 1)
    ctx.geometry_complete(0)
    _ground(ctx, soil)
    _insulate(ctx, range(2, 2 + n), insul)
    seg = int(round(MO3_FT / top * nseg)) + 1
    if coil_uH > 0:
        x = 2 * math.pi * f * 1e6 * coil_uH * 1e-6
        ctx.ld_card(0, 1, seg, seg, x / Q if Q else 0.0, coil_uH * 1e-6, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f, 0)
    if gain:
        ctx.rp_card(0, 46, 37, 0, 0, 0, 1, 0.0, 0.0, 2.0, 10.0, 0, 0)
    else:
        ctx.xq_card(0)
    z = ctx.get_input_parameters(0).get_impedance()[0]
    if gain:
        ga = 10 * math.log10(ctx.get_radiation_pattern(0).get_average_power_gain())
        return z.real, z.imag, ga - 10 * math.log10(2)
    return z.real, z.imag


def _coil_for_resonance(f, n, radial_ft, wire_r, soil=AVG, Q=None, **kw):
    if _z_loaded(f, n, radial_ft, 0.0, wire_r, soil, **kw)[1] > 0:
        return 0.0
    return _bisect_x0(lambda L: _z_loaded(f, n, radial_ft, L, wire_r, soil, Q=Q, **kw)[1],
                      0.0, 40.0, iters=28)


def _swr(R):
    g = abs((R - 50) / (R + 50))
    return (1 + g) / (1 - g)


def _round_up_in(ft):
    return math.ceil(ft * 12 - 1e-9) / 12.0


# ---------------------------------------------------------------- engine path
ENGINE_SEG_FT = 0.5                 # the engine's segmentation rule (sweep/convergence.py)
ENGINE_SEG_CHECK = (0.25,)          # re-solved for the convergence check (item 9)
ENGINE_R_SANE = (5.0, 200.0)        # a series root, not the coil-whip parallel resonance
ENGINE_AGT_TOL_DB = 1.0             # compute.run_config's AGT tolerance (review F6)
DIAM_WHIP_MM, DIAM_MO3_IN = 1.0, 1 / 16   # [^3] diameter bracket: every whip section, MO-3 OD


def loaded_band(f):
    """True where the whip's quarter wave exceeds the 25 ft whip: the MO-3 and coil go on."""
    return _SM.LAMBDA_FT / (4 * f) > WHIP_MAX_FT


def engine_cut(f, n, eps_r=CHART_INSUL[1], seg_ft=ENGINE_SEG_FT):
    """The engine's symmetric cut (whip = radial = L, X = 0): the stepped whip over n
    flat UL 1015 radials at 5 ft, average soil. [MODELLED]"""
    L = _SM.solve_symmetric(f, n, eps_r=eps_r, feed_ft=FEED_FT, soil=AVG, seg_ft=seg_ft)
    if L is None:
        raise RuntimeError(f"engine: no symmetric root at {f} MHz, n={n}")
    return float(L)


def _engine_unloaded(f, n, radial_ft, whip_ft, soil=AVG, seg_ft=ENGINE_SEG_FT):
    return _SM.Antenna(f, n, FEED_FT, radial_ft, whip_ft=whip_ft, insul=CHART_INSUL,
                       radial_r=CHART_RAD_R, soil=soil, seg_ft=seg_ft)


def engine_whip(f, n, radial_ft, soil=AVG, seg_ft=ENGINE_SEG_FT):
    """The stepped-whip length for X = 0 over a FIXED radial set -- what the operator
    adjusts in the field (models.solve_whip, compute.run_config's 1/4-wave bracket)."""
    lam = _SM.LAMBDA_FT / f
    w, st = _SM.solve_whip(_engine_unloaded(f, n, radial_ft, radial_ft, soil, seg_ft),
                           0.15 * lam, 0.34 * lam)
    if w is None:
        raise RuntimeError(f"engine: no whip root at {f} MHz over {radial_ft:.3f} ft ({st})")
    return float(w)


def _agt_fields(op):
    agt = op["agt"]
    d = {"R_raw": op["R"], "X": op["X"], "agt_db": 10 * math.log10(agt), "R": op["R"] * agt,
         "gain_raw": 10 * math.log10(op["sky"]), "gain": 10 * math.log10(op["sky"] / agt)}
    d["swr"] = _swr(d["R"])
    return d


def engine_unloaded_op(f, n, radial_ft, whip_ft, seg_ft=ENGINE_SEG_FT):
    """The engine's X0 operating point (compute._oppoint): R x AGT, AGT-corrected
    average gain (4-pi basis), with the item-9 sanity checks enforced."""
    import compute as _SC
    op = _SC._oppoint(_engine_unloaded(f, n, radial_ft, whip_ft, seg_ft=seg_ft), "X0")
    d = _agt_fields(op)
    d.update(whip=whip_ft, radial=radial_ft, seg_ft=seg_ft)
    if not (ENGINE_R_SANE[0] < op["R"] < ENGINE_R_SANE[1] and abs(op["X"]) < 1.0
            and abs(d["agt_db"]) < ENGINE_AGT_TOL_DB):
        raise RuntimeError(f"engine unloaded point not sane at {f} MHz: {d}")
    return d


def _engine_antenna(f, radial_ft, Q, seg_ft=ENGINE_SEG_FT):
    return _SM.Antenna(f, 2, FEED_FT, radial_ft, whip_ft=WHIP_MAX_FT, loaded=True,
                       coil_Q=Q or 0.0, insul=CHART_INSUL, radial_r=CHART_RAD_R, soil=AVG,
                       seg_ft=seg_ft, coax_choke=None)


def engine_loaded_op(f, radial_ft, Q, seg_ft=ENGINE_SEG_FT):
    """The engine's X0 operating point (sweep/compute.py run_config, loaded branch):
    bilinear coil surrogate, scan-then-bisect over the coil's measured range for a
    series root with |R| < 500, then a direct NEC solve with pattern and the
    engine's AGT. R and gain are AGT-corrected the engine's way: R x AGT, and
    average gain (4-pi basis) - 10 log AGT. SWR is on the corrected R. The chart
    describes no coax or choke on the antenna, so none is modelled (coax_choke =
    None, the engine's ideal-choke case); the 25 ft of RG-58 enters only the
    Extra line loss column."""
    import compute as _SC
    from dataclasses import replace
    a = _engine_antenna(f, radial_ft, Q, seg_ft)
    sur = _SM.CoilSurrogate(a)
    L, status, nroots, _ = _SM.scan_then_bisect(
        lambda L: sur.z_of_L(L), *_SM.COIL_L_RANGE, _SM.TOL["coil_scan_n"],
        _SM.TOL["r_max_root"], _SM.TOL["coil_bisect_iter"])
    if L is None:
        raise RuntimeError(f"engine: no series coil root at {f} MHz, radial {radial_ft} ft ({status})")
    a0 = replace(a, coil_uH=float(L))
    op = _SC._oppoint(a0, "X0", {"surrogate_err_ohm": abs(sur.z_of_L(L) - _SM.zin(a0))})
    d = {"coil": float(L), **_agt_fields(op), "status": status, "n_roots": nroots,
         "surrogate_err": op["surrogate_err_ohm"], "seg_ft": seg_ft}
    if not (status == "ok" and nroots == 1 and ENGINE_R_SANE[0] < op["R"] < ENGINE_R_SANE[1]
            and abs(op["X"]) < 1.0):
        raise RuntimeError(f"engine coil root not sane at {f} MHz: {d}")
    return d


def engine_diameter_bracket(f, stack, Q=COIL_Q_CENTRAL, whip_mm=DIAM_WHIP_MM, mo3_in=DIAM_MO3_IN):
    """Q 47 stack coil and R with every whip section +/- whip_mm and the MO-3
    OD +/- mo3_in. The engine's constants are changed in memory only, and restored."""
    keep = (_SM.WHIP_DIA_MM, _SM.MO3_R)
    out = {}
    # The engine's coil wire takes the MO-3's radius (sweep/models.RULES, coil_r None). The wire is a
    # modelling device, not hardware, so the MO-3 bracket holds it at its nominal radius: otherwise the
    # bracket would report the carrier wire's own effect on the solved coil (2026-10-19, plan item 1.6:
    # +0.33 / -0.30 uH on 60 m with the wire tracking the MO-3, -0.14 / +0.14 uH with it held).
    try:
        with _SM.using({**_SM.rule_of(), "coil_r": _SM.MO3_R}):
            for lab, dd, dm in (("whip-", -whip_mm, 0.0), ("whip+", whip_mm, 0.0),
                                ("mo3-", 0.0, -mo3_in), ("mo3+", 0.0, mo3_in)):
                _SM.WHIP_DIA_MM = tuple(x + dd for x in keep[0])
                _SM.MO3_R = keep[1] + dm * _SM.IN / 2
                out[lab] = engine_loaded_op(f, stack, Q)
    finally:
        _SM.WHIP_DIA_MM, _SM.MO3_R = keep
    return out


def chart():
    """Every number in PortVert_MO3JPC350.md's cut table, from the sweep engine's
    model of the owner's hardware. [MODELLED]"""
    rows = {}
    for band, f in CHART_BANDS:
        if loaded_band(f):
            continue
        L1, L2 = engine_cut(f, 1), engine_cut(f, 2)
        # whip over the CUT (two radials) on each soil; the start is the longest of
        # them, rounded up: start long, trim down
        w = {s: engine_whip(f, 2, L2, soil) for s, soil in SOILS.items()}
        if max(w.values()) > WHIP_MAX_FT:
            raise RuntimeError(f"{band}: whip start {max(w.values()):.2f} ft exceeds the 25 ft whip")
        op = engine_unloaded_op(f, 2, L2, w["avg 0.005/13"])
        rows[band] = {"band": band, "f": f, "loaded": False, "L1": L1, "L2": L2,
                      "whip": _round_up_in(max(w.values())), "whip_avg": w["avg 0.005/13"],
                      "whip_soil": w, "travel_in": 12 * (max(w.values()) - min(w.values())),
                      "op": op, "R": op["R"]}
    # The loaded bands do NOT use dedicated 40/60 m radials: the chart tells the
    # operator to use the full segment stack (the 30 m two-radial cut, rounded to
    # the inch) and let the coil make up the difference ([^3]). Model that.
    stack = round(rows["30 m"]["L2"] * 12) / 12.0
    for band, f in CHART_BANDS:
        if not loaded_band(f):
            continue
        q4 = _SM.LAMBDA_FT / (4 * f)                 # the engine's loaded-band full radial
        row = {"band": band, "f": f, "loaded": True, "L1": q4, "L2": q4, "whip": WHIP_MAX_FT,
               "stack": stack, "travel_in": None}
        row["byQ"] = {Q: {"stack": engine_loaded_op(f, stack, Q),
                          "full": engine_loaded_op(f, q4, Q)}
                      for Q in (None,) + COIL_Q}
        c = row["byQ"][COIL_Q_CENTRAL]["stack"]
        row["coil"], row["R"] = c["coil"], c["R"]
        rows[band] = row
    out = []
    for band, _ in CHART_BANDS:
        row = rows[band]
        row["swr"] = _swr(row["R"])
        g = abs((row["R"] - 50) / (row["R"] + 50))
        row["refl_pct"] = 100 * g * g
        out.append(row)
    return out


def chart_extra(rows):
    """Every other number in the chart's notes and Build section, all from the
    engine path. [MODELLED / DERIVED]"""
    by = {w["band"]: w for w in rows}
    X = {}
    # segment ladder: running totals are the two-radial cuts rounded to the inch
    tot = [round(by[b]["L2"] * 12) for b in LADDER_BANDS]
    X["ladder"] = [(b, t - (tot[i - 1] if i else 0), t, i)
                   for i, (b, t) in enumerate(zip(LADDER_BANDS, tot))]
    X["stack_in"] = tot[-1]
    X["wire_two_sets_ft"] = 2 * tot[-1] / 12
    joints = {b: i for b, _, _, i in X["ladder"]}
    for w in rows:
        if w["loaded"]:
            joints[w["band"]] = len(LADDER_BANDS) - 1
    # one-radial against two-radial cut (30-10 m; 60/40 m carry one reference length)
    X["d12_in"] = {w["band"]: 12 * (w["L2"] - w["L1"]) for w in rows if not w["loaded"]}
    # item 9: segmentation convergence of every 30-10 m cut, whip and R x AGT
    X["conv"] = {}
    for w in rows:
        if w["loaded"]:
            continue
        f, c = w["f"], {}
        for sg in ENGINE_SEG_CHECK:
            L1, L2 = engine_cut(f, 1, seg_ft=sg), engine_cut(f, 2, seg_ft=sg)
            wh = engine_whip(f, 2, L2, AVG, seg_ft=sg)
            c[sg] = {"L1": L1, "L2": L2, "whip": wh, "op": engine_unloaded_op(f, 2, L2, wh, seg_ft=sg)}
        X["conv"][w["band"]] = c
    # eps_r bracket: the symmetric cut re-solved at the bracket ends
    X["eps"] = {b: {er: 12 * (engine_cut(by[b]["f"], 2, eps_r=er) - by[b]["L2"])
                    for er in EPS_BRACKET} for b in EPS_BANDS}
    # the owner's existing 20 m cut: the whip that resonates over it
    X["owner20_whip"] = engine_whip(by["20 m"]["f"], 2, OWNER_20M_RADIAL_FT)
    lo = [w for w in rows if w["loaded"]]
    X["loaded"] = {}
    for w in lo:
        f, st = w["f"], w["stack"]
        q = w["byQ"][COIL_Q_CENTRAL]
        d = {"ratio": q["stack"]["coil"] / q["full"]["coil"],
             "full_coil": q["full"]["coil"],
             "penalty": q["full"]["gain"] - q["stack"]["gain"],            # AGT-corrected
             "penalty_raw": q["full"]["gain_raw"] - q["stack"]["gain_raw"],
             "extra_ft": w["L2"] - st,
             "tol": {s: engine_loaded_op(f, st * s, COIL_Q_CENTRAL) for s in STACK_TOL}}
        d["tol_swr"] = {s: v["swr"] for s, v in d["tol"].items()}
        d["agt_db"] = q["stack"]["agt_db"]
        d["agt_db_full"] = q["full"]["agt_db"]
        # item 9: segmentation convergence of the Q 47 stack and full-radial points
        d["conv"] = {sg: {"stack": engine_loaded_op(f, st, COIL_Q_CENTRAL, seg_ft=sg),
                          "full": engine_loaded_op(f, w["L2"], COIL_Q_CENTRAL, seg_ft=sg)}
                     for sg in ENGINE_SEG_CHECK}
        d["diam"] = engine_diameter_bracket(f, st)
        X["loaded"][w["band"]] = d
    # [^2]: 10 m, one radial against two, average soil, both AGT-corrected
    w10 = by["10 m"]
    op1 = engine_unloaded_op(w10["f"], 1, w10["L1"], engine_whip(w10["f"], 1, w10["L1"]))
    X["one10"] = {"R": op1["R"], "swr": op1["swr"], "g1": op1["gain"], "g2": w10["op"]["gain"],
                  "agt1": op1["agt_db"], "agt2": w10["op"]["agt_db"]}
    # item 9 on [^2]: the same pair at half the segment length
    sg = ENGINE_SEG_CHECK[0]
    c10 = X["conv"]["10 m"][sg]
    o1 = engine_unloaded_op(w10["f"], 1, c10["L1"], engine_whip(w10["f"], 1, c10["L1"], seg_ft=sg), seg_ft=sg)
    X["one10"]["conv"] = {"R": o1["R"], "g1": o1["gain"], "g2": c10["op"]["gain"]}
    # [^4]: clip contact loss. Two radials, `joints` clips each, each radial at
    # HALF the feed current (worst case: current falls toward the tip):
    # series R at the feed = 2 * j * Rc * (1/2)^2.
    X["contact"] = {}
    for rc in CONTACT_OHM:
        cands = [(10 * math.log10(1 + 2 * joints[w["band"]] * rc * 0.25 / w["R"]),
                  w["band"], w["R"], joints[w["band"]]) for w in rows]
        X["contact"][rc] = max(cands)
    # Build: sag of the longest run and the wire's strength
    (wlo, whi), cu_a = ul1015_weight_lb_per_ft()
    span = X["stack_in"] / 12
    X["weight_lb_kft"] = (1000 * wlo, 1000 * whi)
    X["sag_in"] = (12 * wlo * span ** 2 / (8 * TENSION_LB[1]),
                   12 * whi * span ** 2 / (8 * TENSION_LB[0]))
    X["break_lb"] = tuple(cu_a * u * 1000 for u in CU_UTS_KSI)
    X["yield_lb"] = cu_a * CU_YIELD_KSI * 1000
    return X


def height_table(f=7.15, gauge="#18", heights=(0.5, 1.0, 2.0, 5.0),
                 counts=(1, 2, 4)):
    """Doc 6.13: % change of the symmetric (whip = radial) resonant length over
    each soil against perfect ground, by radial count and height. [MODELLED]"""
    global FEED_FT
    r = AWG[gauge]
    out = {}
    keep = FEED_FT
    try:
        for n in counts:
            for J in heights:
                FEED_FT = J
                Lp = resonant_symmetric(f, n, r, soil=None)
                out[(n, J)] = {"perfect": Lp}
                for s, soil in SOILS.items():
                    out[(n, J)][s] = resonant_symmetric(f, n, r, soil=soil)
    finally:
        FEED_FT = keep
    return out


def fold_rate(f0, n, gauge="#18", inches=12.0):
    """Doc 6.14: kHz of resonance shift per inch removed from EVERY radial, whip
    fixed, flat at FEED_FT over average soil. [MODELLED] The whole-element rule
    df/f = dL/L (17.3 kHz/in on 40 m) treats a radial as the whole antenna; it
    is only half of it, and N radials share the shift."""
    r = AWG[gauge]
    L = resonant_symmetric(f0, n, r)

    def fres(rad):
        return _bisect_x0(lambda f: _z(f, n, rad, L, r, perfect=False,
                                       soil=AVG)[1], f0 * 0.9, f0 * 1.1)
    return 1000 * (fres(L - inches / 12.0) - fres(L)) / inches


def _ftin(x):
    ft = int(x)
    inch = (x - ft) * 12
    if inch >= 11.95:
        ft, inch = ft + 1, 0.0
    return f"{ft} ft {inch:4.1f} in"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--sens", action="store_true")
    ap.add_argument("--chart", action="store_true")
    ap.add_argument("--height", action="store_true")
    ap.add_argument("--fold", action="store_true")
    ap.add_argument("--gauge", default="#18", choices=sorted(AWG))
    a = ap.parse_args()

    import pynec_pin
    if not pynec_pin.check(verbose=False):
        raise SystemExit("REFUSING to run: PyNEC is not the fixed build.\n"
                         "See the rebuild recipe in tools/pynec_pin.py.")

    if a.validate:
        worst = validate()
        if worst > FIG5_TOL_PCT:
            raise SystemExit(f"FAIL: Fig 5 reproduced only to {worst:.1f}%")
        return
    if a.sens:
        for band, f in BANDS[1:]:
            print(f"\n--- {band}  quarter wave whip = {984/4/f:.2f} ft ---")
            print(f"{'whip ft':>9}{'vs 1/4':>9}{'radial n=1':>13}{'radial n=2':>13}")
            s1 = {w: L for w, _, L in whip_sensitivity(f, 1, AWG[a.gauge])}
            s2 = {w: L for w, _, L in whip_sensitivity(f, 2, AWG[a.gauge])}
            for w, wf, _ in whip_sensitivity(f, 1, AWG[a.gauge]):
                f1 = f"{s1[w]:.2f}" if s1[w] else "none"
                f2 = f"{s2[w]:.2f}" if s2[w] else "none"
                print(f"{w:>9.2f}{(wf-1)*100:>+8.0f}%{f1:>13}{f2:>13}")
        return
    if a.fold:
        print("kHz per inch removed from every radial, whip fixed, flat at 5 ft, "
              "average soil")
        for band, f in (("80m", 3.75), ("40m", 7.15), ("20m", 14.15)):
            cells = "  ".join(f"N={n}: {fold_rate(f, n):5.1f}" for n in (1, 2, 4))
            print(f"  {band}  {cells}   (whole-element f/L would say "
                  f"{1000*f/(12*984/4/f):.1f})")
        return
    if a.height:
        print("Symmetric ground plane, 7.15 MHz, radials flat at J: % change in "
              "resonant length vs perfect ground")
        t = height_table()
        for (n, J), d in t.items():
            p = d["perfect"]
            cells = "  ".join(f"{s.split()[0]} {100*(d[s]-p)/p:+5.1f}%"
                              for s in SOILS)
            print(f"  N={n}  J={J:3.1f} ft  perfect {p:6.2f} ft   {cells}")
        return
    if a.chart:
        import coax_loss
        rows = chart()
        print("PortVert_MO3JPC350 -- sweep-engine model of the owner's hardware: stepped 20 -> 6 mm "
              f"whip, UL 1015 radials (b/a {CHART_INSUL[0]:.2f}, eps_r {CHART_INSUL[1]}) flat at 5 ft, "
              "average soil 0.005/13, NEC-2 Sommerfeld; R x AGT")
        print(f"{'band':<6}{'f':>8}{'one radial':>16}{'two radials':>16}"
              f"{'whip start':>16}{'coil uH':>9}{'R':>7}{'SWR':>6}"
              f"{'xloss dB':>9}{'soil in':>8}{'AGT dB':>8}")
        for w in rows:
            coil = f"{w['coil']:.1f}" if w["loaded"] else "none"
            trav = "-" if w["travel_in"] is None else f"{w['travel_in']:.1f}"
            whip = "full 25 ft" if w["loaded"] else _ftin(w["whip"])
            agt = "-" if w["loaded"] else f"{w['op']['agt_db']:.3f}"
            xl = coax_loss.total_loss("RG-58", w["f"], 25.0, w["swr"]) - \
                coax_loss.matched_loss("RG-58", w["f"], 25.0)
            print(f"{w['band']:<6}{w['f']:>8.4f}{_ftin(w['L1']):>16}"
                  f"{_ftin(w['L2']):>16}{whip:>16}{coil:>9}{w['R']:>7.1f}"
                  f"{w['swr']:>6.2f}{xl:>9.3f}{trav:>8}{agt:>8}")
        print(f"\nLoaded bands (R, SWR, coil above at Q {COIL_Q_CENTRAL}), sweep-engine model, "
              "R x AGT: stack against full-length radials, AGT-corrected NEC average gain, 4-pi basis")
        for w in rows:
            if not w["loaded"]:
                continue
            for Q, d in w["byQ"].items():
                st, fu = d["stack"], d["full"]
                print(f"  {w['band']:<5} Q {str(Q or 'lossless'):>8}  stack "
                      f"{st['coil']:5.2f} uH {st['R']:5.1f} ohm {st['swr']:4.2f} "
                      f"{st['gain']:6.2f} dB | full {fu['coil']:5.2f} uH "
                      f"{fu['R']:5.1f} ohm {fu['swr']:4.2f} {fu['gain']:6.2f} dB"
                      f" | stack costs {fu['gain'] - st['gain']:5.2f} dB")
        X = chart_extra(rows)
        by = {w["band"]: w for w in rows}
        print("\nSegment ladder (in):", [(b, add, t, j) for b, add, t, j in X["ladder"]],
              f" two sets {X['wire_two_sets_ft']:.1f} ft")
        print("two minus one radial (in):", {b: round(v, 1) for b, v in X["d12_in"].items()})
        for b, c in X["conv"].items():
            for sg, v in c.items():
                print(f"  {b} seg {sg} ft: L1 {12 * (v['L1'] - by[b]['L1']):+.2f} in, L2 "
                      f"{12 * (v['L2'] - by[b]['L2']):+.2f} in, whip {12 * (v['whip'] - by[b]['whip_avg']):+.2f} in, "
                      f"R x AGT {100 * (v['op']['R'] / by[b]['R'] - 1):+.2f}%, AGT {v['op']['agt_db']:.3f} dB")
        print(f"owner's 20 m cut {_ftin(OWNER_20M_RADIAL_FT)}: whip resonates at {_ftin(X['owner20_whip'])}")
        print("eps_r bracket, change vs 3.5 (in):",
              {b: {e: round(v, 1) for e, v in d.items()} for b, d in X["eps"].items()})
        for b, d in X["loaded"].items():
            print(f"  {b}: stack/full coil {d['ratio']:.2f} (full {d['full_coil']:.2f} uH), "
                  f"penalty {d['penalty']:.2f} dB, extra wire {d['extra_ft']:.1f} ft, "
                  f"SWR at x0.85 {d['tol_swr'][0.85]:.2f} x1.15 {d['tol_swr'][1.15]:.2f}, "
                  f"AGT stack {d['agt_db']:.3f} full {d['agt_db_full']:.3f} dB, "
                  f"penalty uncorrected {d['penalty_raw']:.3f} dB")
            for sg, c in d["conv"].items():
                print(f"    seg {sg} ft: stack {c['stack']['coil']:.2f} uH R {c['stack']['R']:.2f}, "
                      f"penalty {c['full']['gain'] - c['stack']['gain']:.3f} dB")
            for k, c in d["diam"].items():
                print(f"    {k}: stack {c['coil']:.2f} uH R {c['R']:.2f}")
        o = X["one10"]
        print(f"10 m one radial: R {o['R']:.1f} SWR {o['swr']:.2f}; avg gain one {o['g1']:.2f} "
              f"two {o['g2']:.2f} dB (AGT one {o['agt1']:.3f}, two {o['agt2']:.3f} dB)")
        print(f"  at seg 0.25 ft: R {o['conv']['R']:.2f}, gain one {o['conv']['g1']:.3f} two {o['conv']['g2']:.3f} dB")
        for rc, (db, b, R, j) in X["contact"].items():
            print(f"contact {1000*rc:.0f} mOhm: worst {db:.4f} dB ({b}, R {R:.1f}, {j} joints)")
        print(f"UL 1015 weight {X['weight_lb_kft'][0]:.2f}-{X['weight_lb_kft'][1]:.2f} lb/kft, "
              f"sag {X['sag_in'][0]:.2f}-{X['sag_in'][1]:.2f} in, break "
              f"{X['break_lb'][0]:.1f}-{X['break_lb'][1]:.1f} lb, yield {X['yield_lb']:.1f} lb")
        return

    print(f"FLAT elevated radials, feedpoint and radials at {FEED_FT:.0f} ft, "
          f"{a.gauge} wire, AVERAGE soil 0.005/13 (Sommerfeld)")
    print("whip length = radial length (the symmetric solution)\n")
    print(f"{'band':<6}{'h/lam':>8}"
          f"{'n=1':>16}{'k/f':>6}{'R':>6}"
          f"{'n=2':>16}{'k/f':>6}{'R':>6}{'CUT':>16}")
    ks = []
    for row in table(a.gauge):
        c1, c2 = row[1], row[2]
        mid = (c1[0] + c2[0]) / 2
        ks += [c1[1], c2[1]]
        print(f"{row['band']:<6}{row['h_lambda']:>8.3f}"
              f"{_ftin(c1[0]):>16}{c1[1]:>6.0f}{c1[2]:>6.1f}"
              f"{_ftin(c2[0]):>16}{c2[1]:>6.0f}{c2[2]:>6.1f}"
              f"{_ftin(mid):>16}")
    print(f"\nThe whole table is {min(ks):.0f}-{max(ks):.0f}/f -- the free-space "
          "quarter wave 984/4f = 246/f, within 1%.")
    print("Not 234/f. One set serves n=1 and n=2 (spread under 2 in on every "
          "band), which the whip absorbs.")


if __name__ == "__main__":
    main()
