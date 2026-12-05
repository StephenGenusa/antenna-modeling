#!/usr/bin/env python3
"""Radial LENGTH and HEIGHT vs efficiency, from N6LF (Severns) QEX Mar/Apr 2012 Pt 1.

WHY THIS EXISTS
  The designer treated radial length as very nearly inert. It is not. Severns
  measures/models a NOTCH of up to -7 dB for radials longer than the optimum, and
  that is larger than any other effect the tool models. The package cited this
  paper for a single quotation about NEC-2 and used none of its data.

SEVERNS' QUANTITY
  Ga = 10 log(Pr / Pin) -- radiated power over input power, in dB. It IS radiation
  efficiency expressed in dB: "All of the power dissipated in the earth, including
  the near-field losses and reflections in the far-field, are subtracted from the
  input power."  Note Ga is NEGATIVE here: -5 dB means about 32% of the input
  power is radiated. It is an absolute efficiency, not a relative figure.

  Variables:  H = vertical height,  J = radial height above ground,
              N = number of radials, L = radial length, in free-space wavelengths.

TWO KINDS OF NUMBER IN HERE, AND THEY ARE NOT EQUAL
  STATED  values Severns writes in the text. Quoted verbatim in the notes.
  READ    values I read off the plotted curves at 600 dpi. Reading precision is
          about +/-0.2 dB in Ga and +/-0.01 in L. Never present these as though
          they were printed table entries -- for that class of evidence see
          ground_resistance.py, which uses his Table 1.

RUN
  .venv/bin/python tools/radial_geometry.py
"""
import math

SRC_2012 = ("N6LF (Severns), QEX Mar/Apr 2012 Part 1, Figures 12 and 17 "
            "(Ga from NEC modelling after Burke & Miller; Fig 17 is measured)")

# ---------------------------------------------------------------- Figure 12
# Ga vs radial length and number.  H = 68 ft (~lambda0/4), J = 8 ft,
# f = 3.650 MHz, soil 0.005 S/m / er 13.
FIG12_CONDITIONS = dict(H_ft=68.0, J_ft=8.0, f_mhz=3.650, sigma=0.005, er=13.0)

# STATED by Severns in the text:
FIG12_STATED = {
    "peak_L_by_N": {4: 0.28, 16: 0.35},          # "about 0.28 ... about 0.35"
    "max_is_broad": True,                         # "the maximum is very broad"
    "short_is_cheap": ("using radials somewhat shorter than lambda/4 does not "
                       "seriously reduce the efficiency"),
    "dip_worst_db": -7.0,                         # "as much as -7 dB"
    "N_above_4": ("increasing N doesn't make much difference in Ga as long as you "
                  "have four or more radials, but increasing N does push the dip "
                  "towards longer radial lengths and reduces the depth of the dip"),
}

# READ off the curves. (L in lambda0, Ga in dB).  +/-0.2 dB, +/-0.01 L.
FIG12_READ = {
    # N: (L_at_peak, Ga_at_peak, L_at_dip, Ga_at_dip)
    16: (0.35, -4.95, 0.48, -5.6),
    8:  (0.32, -5.00, 0.47, -7.2),
    4:  (0.28, -5.10, 0.46, -9.3),
    2:  (0.25, -5.35, 0.46, -10.9),
    1:  (0.15, -5.85, None, None),   # barely rises; falls away from ~0.18 wl
}

# AVERAGE GAIN by radial count, at each curve's own best length, relative to
# four radials.  THIS IS NOT PATTERN ASYMMETRY -- see the note below.
FIG12_COUNT_REL_DB = {n: round(FIG12_READ[n][1] - FIG12_READ[4][1], 2)
                      for n in FIG12_READ}

COUNT_VS_PATTERN = (
    "Two different quantities get confused here, and the designer confused them. "
    "AVERAGE GAIN (Ga) barely moves with radial count once the radials are a "
    "sensible length: across 1 to 16 radials at each curve's best length, Figure "
    "12 spans only about 0.9 dB. PATTERN ASYMMETRY is separate and much larger: "
    "N6LF's Table 3 gives a single elevated radial -0.77 dB toward the radial, "
    "-1.51 dB broadside and -3.34 dB away from it, while the PEAK gain barely "
    "moves. Charging that -3.34 dB as though it were an average-gain penalty -- "
    "and charging it to two and three radials as well -- overstates the loss and "
    "makes 1, 2 and 3 radials indistinguishable.")
FIG12_CONVERGE_L = 0.05      # all curves bunch near here
FIG12_CONVERGE_GA = -5.8     # ... at about this Ga

# ---------------------------------------------------------------- Figure 17
# MEASURED change in gain as four radials are elevated.
# Caption block: "17 April 08, h=33.5', radial length = 33', no ground stakes,
# choke isolated."  X axis is height in FEET, 0 to 4.
FIG17_CONDITIONS = dict(h_ft=33.5, radial_ft=33.0, N=4,
                        note="no ground stakes, choke isolated, 17 April 2008")
FIG17_READ = {0.0: 0.0, 0.5: 5.0, 1.0: 5.2, 4.0: 5.9}     # ft -> dB vs on-ground


def dip_depth_below_peak(n):
    """How far the notch falls below that curve's own peak, in dB.

    None where the curve has no dip within the plotted range -- N=1 falls away
    from about 0.18 wl and does not recover."""
    _, peak, _, dip = FIG12_READ[n]
    return None if dip is None else dip - peak


def ga_penalty_for_length(n, L):
    """VERY COARSE guide, and deliberately not an interpolation of the curve.

    Returns one of three verdicts for a radial length in wavelengths, because
    that is all a four-point curve reading supports:
        'safe'    at or below the peak -- Severns: shorter costs little
        'notch'   within the measured dip
        'beyond'  past the dip, where Ga rises again
    """
    Lp, _, Ld, _ = FIG12_READ[n]
    if L <= Lp + 0.02:
        return "safe"
    if abs(L - Ld) <= 0.05:
        return "notch"
    return "beyond" if L > Ld else "rising-into-notch"


# ---------------------------------------------------------------- QST 2010 T1
# PRINTED TABLE, not a curve reading. N6LF, QST Mar 2010, Table 1:
# "Relative Signal Strengths for 4, 8, 16 and 32 Radials, Comparing Lengths of
#  33' and 21'".  All on the ground, 7.2 MHz. 0 dB = four 33 ft radials.
SRC_QST2010_T1 = "N6LF, QST Mar 2010, Table 1 (measured, on-ground, 7.2 MHz)"

QST2010_T1 = {           # radials: (dB with 33 ft, dB with 21 ft, gain change)
    4:  (0.00, 3.08, +3.08),
    8:  (2.26, 3.68, +1.42),
    16: (3.76, 3.95, +0.19),
    32: (4.16, 4.04, -0.12),
}

QST2010_ADVICE = (
    "The results in Table 1 indicate that the excess loss due to radial resonance "
    "has pretty much disappeared by the time you reach 16 radials. This leads to "
    "some advice -- rather than trying to determine the optimum radial length, "
    "which will vary with every installation due to soil differences, just use at "
    "least 16 radials. If you are limited by the total amount of wire available, "
    "you're better off to use a larger number of shorter radials rather than a "
    "few long ones.")


def qst2010_report():
    print(f"\n{SRC_QST2010_T1}")
    print("  0 dB = four 33 ft radials on the ground.\n")
    print(f"  {'radials':>8} {'33 ft':>8} {'21 ft':>8} {'21 ft advantage':>17}")
    for n in sorted(QST2010_T1):
        a, b, d = QST2010_T1[n]
        print(f"  {n:>8} {a:8.2f} {b:8.2f} {d:+16.2f} dB")
    print("\n  SHORTER radials WIN at low counts: at four radials, 21 ft beats")
    print("  33 ft by 3.08 dB. The advantage vanishes by 16 and reverses slightly")
    print("  at 32. This is the radial-resonance notch of Figure 12 showing up in")
    print("  a field measurement: at 7.2 MHz a 33 ft on-ground radial sits near")
    print("  resonance, and a few resonant radials are worse than more short ones.")


# ======================================================= QEX 2009 PART 2
# All PRINTED TABLES. 7.2 MHz unless stated, soil sigma=0.015 S/m / er=30
# ("quite a bit better than average"), vertical 34 ft, radials ON GROUND.
SRC_P2 = "N6LF, QEX Jan/Feb 2009 Part 2 (measured)"

# Table 2 -- feed-point Z as FOUR radials are shortened. Vertical fixed at 34 ft.
P2_T2_LENGTH = {33: (135, 28), 30: (108, 55), 27: (83, 51),
                24: (67, 37),  21: (60, 22),  18: (57, 8)}

# Table 3 -- GROUND STAKES instead of radials, vs the two radial references.
P2_T3_STAKES = {1: (77, 40, 2.67, -0.95),
                2: (69, 30, 3.09, -0.53),
                3: (66, 26, 3.25, -0.37)}   # Zi R, X, dB vs 4x33ft, dB vs 4x21ft

# Table 4 -- count x length WITH impedances. Same experiment as QST 2010 T1,
# but QEX prints the feed-point resistances too.
P2_T4 = {4:  (89.8, 52.5, 0.00, 3.08),
         8:  (51.8, 45.6, 2.26, 3.68),
         16: (40.5, 42.8, 3.76, 3.95),
         32: (37.7, 41.6, 4.16, 4.04)}      # R33, R21, dB33, dB21

# Table 5 -- the vertical's RESONANT height moves with the ground system.
P2_T5_HEIGHT_IN = {4: (357, 381), 8: (366, 382), 16: (374, 382), 32: (377, 382)}

# Tables 6-8 -- per-band radial length optimisation (Zi, |S21|, resonant h).
P2_BAND_OPT = {
    "30m": (24.3, {21: (44.4, -62.31, 260), 20: (41.6, -61.12, 261),
                   18: (41.0, -61.84, 264), 16: (42.6, -61.78, 267)}),
    "20m": (17.3, {16: (37.8, -62.03, 178), 15: (36.0, -61.84, 179),
                   14: (35.0, -61.91, 181)}),
    "15m": (11.6, {9: (27.3, -60.34, 60), 8: (30.0, -60.29, 60),
                   7: (34.3, -60.11, 60), 6: (41.0, -60.46, 60)}),
}

# Table 10 -- NEC: vertical height L and radial length M traded to hold resonance.
P2_T10_NEC = [(9.056, 10.00, 83.15, -4.41), (9.275, 9.45, 65.72, -3.22),
              (9.535, 8.84, 54.59, -2.12),  (9.757, 8.23, 49.83, -1.45),
              (9.955, 7.62, 48.23, -1.04),  (10.136, 7.01, 48.48, -0.81),
              (10.306, 6.40, 49.91, -0.70)]   # L m, M m, R ohm, max gain dB


def p2_report():
    import math
    RR = 36.6
    print(f"\n{SRC_P2}\n")
    print("TABLE 2  four radials on the ground, SHORTENED. Vertical fixed 34 ft.")
    print(f"  {'radial ft':>10} {'Zi':>13} {'R_ground':>10} {'vs 33 ft':>10}")
    base = P2_T2_LENGTH[33][0]
    for L in sorted(P2_T2_LENGTH, reverse=True):
        r, x = P2_T2_LENGTH[L]
        print(f"  {L:>10} {r:>7} +j{x:<4} {r-RR:9.1f} Ω {10*math.log10(base/r):+9.2f} dB")
    print("  Shortening 33 -> 18 ft cuts ground loss 98 -> 20 Ω. Radial length is")
    print("  the single largest lever in this dataset.\n")

    print("TABLE 3  GROUND STAKES, no radials at all")
    print(f"  {'stakes':>7} {'Zi':>13} {'vs 4x33ft':>11} {'vs 4x21ft':>11}")
    for n in sorted(P2_T3_STAKES):
        r, x, a, b = P2_T3_STAKES[n]
        print(f"  {n:>7} {r:>7} +j{x:<4} {a:+10.2f} {b:+10.2f} dB")
    print("  READ THE COLUMNS SEPARATELY -- they are easy to conflate:")
    print("    vs four 33 ft radials:  ONE stake +2.67 dB, THREE stakes +3.25 dB")
    print("                            (positive: the stakes BEAT the long radials)")
    print("    vs four 21 ft radials:  ONE stake -0.95 dB, THREE stakes -0.37 dB")
    print("                            (negative: short radials still win, but barely)")
    print("  Neither column is 'what a stake adds' -- both are comparisons against a")
    print("  radial system, on N6LF's good to very good soil. Stakes do far less on")
    print("  dry ground and he says so.\n")

    print("TABLE 4  count x length, with feed-point resistance")
    print(f"  {'N':>4} {'R 33ft':>8} {'R 21ft':>8} {'dB 33ft':>9} {'dB 21ft':>9} {'21ft wins by':>13}")
    for n in sorted(P2_T4):
        r33, r21, d33, d21 = P2_T4[n]
        print(f"  {n:>4} {r33:8.1f} {r21:8.1f} {d33:9.2f} {d21:9.2f} {d21-d33:+12.2f} dB")

    print("\nTABLE 5  the vertical's RESONANT height moves with the ground system")
    print(f"  {'N':>4} {'h, 33ft radials':>17} {'h, 21ft radials':>17}")
    for n in sorted(P2_T5_HEIGHT_IN):
        a, b = P2_T5_HEIGHT_IN[n]
        print(f"  {n:>4} {a:>14} in {b:>14} in")
    print("  With 33 ft radials the resonant height moves 20 inches between 4 and")
    print("  32 radials; with 21 ft radials it barely moves. Retune when you")
    print("  change a resonant ground system.\n")

    print("TABLES 6-8  best radial length per band (by |S21|)")
    for band, (qw, rows) in P2_BAND_OPT.items():
        best = max(rows, key=lambda L: rows[L][1])
        print(f"  {band}: free-space λ/4 = {qw} ft, best measured at {best} ft "
              f"({100*best/qw:.0f}% of λ/4)")
    print()

    print("TABLE 10  NEC: trade vertical height against radial length at resonance")
    print(f"  {'vert m':>8} {'radial m':>9} {'R':>8} {'max gain':>10}")
    for L, M, r, g in P2_T10_NEC:
        print(f"  {L:8.3f} {M:9.2f} {r:8.2f} {g:+9.2f} dB")
    print("  Radials 10 m -> 6.4 m is worth 3.71 dB -- the same swing the MEASURED")
    print("  Table 2 shows for 33 -> 18 ft. Model and field agree.\n")


# ================================================== QEX 2010 PART 7: SECTORS
# What happens when you CANNOT lay a full circle -- the portable case.
# All on-ground, 33 ft radials, N6LF's "good to very good" soil.
SRC_P7 = "N6LF, QEX Jan/Feb 2010 Part 7, Tables 1 and 2 (measured)"

# Table 1 -- a 180 deg sector ground system, by direction, four bands.
P7_SECTOR_180 = {          # MHz: (toward RX, away from RX, left, right) in dB
    7.2:  (-0.42, -1.91, -0.82, -0.94),
    14.2: (-0.57, -2.42, -1.20, -1.24),
    21.2: (-0.69, -3.00, -1.24, -1.33),
    28.5: (-0.55, -3.23, -1.26, -1.58),
}

# Table 2 -- repairs to a blocked sector, 7.2 MHz, all referenced to the full
# 32-radial system C1 = 0 dB.
P7_REPAIRS = {
    "C6  90 deg sector missing (25 radials)":                 -0.44,
    "C3  180 deg sector missing (17 radials)":                -1.91,
    "C7  C3 + 16 more 33 ft radials on the REMAINING side":   -1.39,
    "C8  C3 + 15 x 8.5 ft (1/16 wl) into the missing sector": -1.52,
    "C9  C3 + 15 x 17 ft into the missing sector":            -0.34,
}

# ======================================= QEX 2012 PART 2: REAL-WORLD CURRENTS
# K5IU's measurements of current division in FOUR-ELEVATED-RADIAL systems at
# real stations. This is the evidence behind "four can work, and four are
# fragile": several systems put essentially ALL the base current in one radial.
SRC_P2_2012 = ("K5IU measurements, reproduced in N6LF QEX May/Jun 2012 Part 2, "
               "Table 2")
K5IU_CURRENTS = [
    ("antenna 1",                    "K5IU",  3.528, [1.00, 0.52, 0.27, 0.27]),
    ("antenna 1",                    "K5IU",  3.816, [0.96, 1.00, 0.51, 0.51]),
    ("antenna 1",                    "WX0B",  1.805, [1.00, 0.01, None, None]),
    ("antenna 1",                    "WX0B",  1.885, [1.00, 0.05, None, None]),
    ("antenna 2",                    "WX0B",  1.805, [1.00, 0.80, None, None]),
    ("antenna 2",                    "WX0B",  1.885, [1.00, 0.10, None, None]),
    ("0.125 wl radials + inductor",  "WX0B",  1.805, [1.00, 0.83, None, None]),
    ("0.125 wl radials + inductor",  "WX0B",  1.885, [1.00, 0.76, None, None]),
    ("antenna 1",                    "W7XU",  1.805, [1.00, 0.00, 0.00, 0.00]),
    ("first trim",                   "W7XU",  1.805, [0.03, 1.00, 0.10, 0.07]),
    ("last trim",                    "W7XU",  1.805, [1.00, 0.00, 0.00, 0.00]),
]


def p7_report():
    print(f"\n{SRC_P7}\n")
    print("TABLE 1  a 180 deg sector ground system, loss by direction")
    print(f"  {'MHz':>6} {'toward RX':>10} {'away':>8} {'left':>7} {'right':>7}")
    for f in sorted(P7_SECTOR_180):
        a, b, c, d = P7_SECTOR_180[f]
        print(f"  {f:6.1f} {a:+9.2f} {b:+8.2f} {c:+7.2f} {d:+7.2f} dB")
    print("  Losing the half of the fan AWAY from your correspondent costs the")
    print("  most, and it gets worse with frequency: -1.91 dB on 40 m, -3.23 on 10.\n")

    print("TABLE 2  repairing a blocked sector, 7.2 MHz, vs the full 32-radial fan")
    for k, v in P7_REPAIRS.items():
        print(f"  {v:+6.2f} dB   {k}")
    print("  A 90 deg gap costs almost nothing (-0.44 dB). A 180 deg gap costs")
    print("  -1.91 dB, and the cure is to put SOME radials back into the gap")
    print("  (-0.34 dB), not to add more on the side that already has them (-1.39).\n")


def k5iu_report():
    print(f"\n{SRC_P2_2012}")
    print("  Relative current in each of four elevated radials, real stations.\n")
    print(f"  {'antenna':>30} {'stn':>6} {'MHz':>7}   currents")
    for name, stn, f, cur in K5IU_CURRENTS:
        cs = " ".join("  -  " if c is None else f"{c:5.2f}" for c in cur)
        print(f"  {name:>30} {stn:>6} {f:7.3f}   {cs}")
    print("\n  W7XU's system put ALL the base current in ONE radial (1.00, 0, 0, 0):")
    print("  a four-radial ground plane behaving as a one-radial one. Note also that")
    print("  0.125 wl radials WITH an inductor divided current far better (1.00/0.83)")
    print("  than full-length ones on the same antenna (1.00/0.01).\n")


# ============================================ G6XN, via RSGB Technical Topics
# INDEPENDENT of N6LF, different experimenter, different band. His summary of
# conclusions on "unsymmetrical dipoles", quoted in the RSGB Technical Topics
# Scrapbook. Matters because it puts numbers on the SAME electrical heights
# N6LF used, at 14 MHz instead of 7.2 -- which is what makes height-in-
# wavelengths the right axis rather than height-in-inches.
SRC_G6XN = "G6XN, summary quoted in RSGB Technical Topics Scrapbook"

G6XN = {
    "ground_plane_is_a_dipole":
        "Ground plane antennas with radials at normal heights are dipoles not "
        "monopoles.",
    "short_loaded_radials_equal_quarter_wave":
        "Over a wide range there is virtually no difference between short radials "
        "with a shared loading coil and quarter-wave radials in respect of any "
        "aspect of performance. Bandwidth is reduced by excessive shortening, "
        "typically 30% reduction for two 0.08-wave radials or four 0.06-wave "
        "radials.",
    "height_at_14mhz":
        "Ground losses for quarter-wave vertical antennas operating with a set of "
        "radials and fed at the base are virtually zero at 14 MHz for heights more "
        "than 4 ft, and only just over 0.5 dB for a height of 2 ft.",
    "very_low_heights":
        "For a base-fed element the maximum loss resistance for very low radial "
        "heights is in the region of 35 ohms for two radials and can probably be "
        "halved with four radials. Comparable losses were observed with buried "
        "radials in poor soil.",
}

# The two independent datasets, converted to electrical height (lambda).
G6XN_VS_N6LF = [
    ("G6XN, >4 ft at 14 MHz",  0.0569, "ground loss virtually zero"),
    ("G6XN,  2 ft at 14 MHz",  0.0285, "just over 0.5 dB"),
    ("N6LF, 48 in at 7.2 MHz", 0.0293, "his elevated reference case"),
    ("N6LF, 12 in at 7.2 MHz", 0.0073, "5.28 dB above on-ground"),
    ("N6LF,  6 in at 7.2 MHz", 0.0037, "5.03 dB above on-ground"),
]


def g6xn_report():
    print(f"\n{SRC_G6XN}\n")
    for k, v in G6XN.items():
        print(f"  * {v}")
    print("\n  WHY THIS MATTERS: convert both experimenters to electrical height")
    print(f"  {'source':>26} {'lambda':>9}   finding")
    for name, lam, note in G6XN_VS_N6LF:
        print(f"  {name:>26} {lam:9.4f}   {note}")
    print("\n  G6XN's 2 ft at 14 MHz (0.0285 wl) and N6LF's 48 in at 7.2 MHz")
    print("  (0.0293 wl) are the SAME electrical height, reached independently on")
    print("  different bands. That is the argument for making the designer's")
    print("  height control read in wavelengths rather than inches.\n")


if __name__ == "__main__":
    print(f"\n{SRC_2012}\n")
    c = FIG12_CONDITIONS
    print(f"FIGURE 12  H={c['H_ft']:.0f} ft, J={c['J_ft']:.0f} ft, "
          f"f={c['f_mhz']} MHz, soil {c['sigma']}/{c['er']:.0f}")
    print("  Ga = 10 log(Pr/Pin): an ABSOLUTE efficiency in dB, and negative.\n")
    print(f"  {'N':>4} {'L peak':>8} {'Ga peak':>9} {'L dip':>7} {'Ga dip':>8} "
          f"{'dip below peak':>15} {'% radiated at peak':>19}")
    for n in sorted(FIG12_READ, reverse=True):
        Lp, Gp, Ld, Gd = FIG12_READ[n]
        # N=1 has no dip: its curve falls away from about 0.18 wl and never
        # recovers within the plotted range, so Ld/Gd are None by design.
        if Ld is None:
            print(f"  {n:>4} {Lp:8.2f} {Gp:9.2f} {'  —':>7} {'  —':>8} "
                  f"{'no dip in range':>17} {100*10**(Gp/10):18.0f}%")
        else:
            print(f"  {n:>4} {Lp:8.2f} {Gp:9.2f} {Ld:7.2f} {Gd:8.2f} "
                  f"{dip_depth_below_peak(n):14.1f} dB {100*10**(Gp/10):18.0f}%")
    print(f"\n  Severns STATES the peak at L = 0.28 (N=4) and 0.35 (N=16), and that")
    print(f"  the maximum is very broad. He STATES the worst dip as -7 dB; the")
    print(f"  curves read deeper than that at N = 2 and 4, so -7 dB is his")
    print(f"  characterisation of the typical case, not the floor.")
    print(f"\n  THE PRACTICAL RULE: the notch sits at L = 0.46-0.48 lambda0 -- a")
    print(f"  half-wave radial. Stay at or below the peak. Going LONG is what")
    print(f"  hurts; going short is nearly free.\n")

    print("FIGURE 17  MEASURED gain change as four radials are elevated")
    print(f"  h={FIG17_CONDITIONS['h_ft']} ft vertical, "
          f"{FIG17_CONDITIONS['radial_ft']} ft radials, {FIG17_CONDITIONS['note']}\n")
    print(f"  {'height':>8} {'gain vs on-ground':>19}")
    for ft, db in sorted(FIG17_READ.items()):
        print(f"  {ft:6.1f} ft {db:18.1f} dB")
    print("\n  Nearly all of it is bought in the first six inches: 0 -> 0.5 ft is")
    print("  5.0 dB, and the remaining 3.5 ft adds only 0.9 dB.")
    qst2010_report()
    print()
    p2_report()
    p7_report()
    k5iu_report()
    g6xn_report()


# ============================================================== FITTED CURVE
# Radial length is the ONE axis where the data supports a curve rather than a
# staircase. Six points from one controlled experiment (Pt 2 Table 2, four
# radials on the ground, 34 ft vertical, 7.2 MHz, soil 0.015/30):
#
#     R_ground = 2.4 * exp(15.1 * L_lambda)     worst residual 4.3 ohm (4%)
#
# WHY NOT THE OTHER TWO AXES
#   COUNT   three independent datasets refuse a common shape. Normalised to
#           their own 16-radial value they give 5.15x (N6LF Pt3 T1), 13.64x
#           (N6LF Pt2 T4) and 1.85x (Sevick 1973) at four radials. N6LF's own
#           two runs differ by 2.7x at the same nominal configuration -- he
#           says why: "Measurements vary significantly with small variations in
#           radial layout, changes in soil moisture, placement of the feed line".
#           A curve through that would be fitting one afternoon's weather.
#   HEIGHT  only three usable points, and the steepest part (0 -> 6 in, 100 ohm
#           -> 6.4 ohm) is a cliff, not a curve. The 48 in point cannot be used
#           at all: Re(Zi) there is below the assumed R_rad.
L_FIT_A, L_FIT_B = 2.4, 15.1
L_FIT_RANGE = (0.132, 0.241)      # lambda, the measured span. DO NOT extrapolate.
L_FIT_RESIDUAL_OHM = 4.3


def r_ground_for_length(L_lambda):
    """Ground resistance for four on-ground radials of this electrical length.

    Returns None outside the measured span. Extrapolation is refused because the
    fit is monotonic and the real curve is not: at 0.47 lambda the radials hit a
    resonance notch, and this exponential would claim ~2960 ohm there, which is
    nonsense. Outside the range, use the notch data instead.
    """
    lo, hi = L_FIT_RANGE
    if not (lo - 0.005 <= L_lambda <= hi + 0.005):
        return None
    return L_FIT_A * math.exp(L_FIT_B * L_lambda)


# ============================================ QEX 2009 PART 6: ELEVATED COUNTS
# MEASURED elevated radial counts at four bands -- the only such series here.
# Part 6: "With the exception of C1 and C3, I used the same configurations
# (C2, C4-C7) for the elevated tests."  C4 = 32 x 33 ft, C5 = 16 x 33 ft,
# C6 = 8 x 33 ft, C7 = 4 x 33 ft, all ELEVATED. Table 6 gives |S21| against C2
# (four quarter-wave radials per band); Table 8 the matching impedances.
SRC_P6_ELEV = "N6LF, QEX Nov/Dec 2009 Part 6, Tables 6 and 8 (measured, elevated)"

P6_ELEVATED_COUNT = {          # MHz: {radials of 33 ft: dB vs C2}
    7.2:  {4: 0.0, 8: -0.2, 16: -0.2, 32: -0.1},
    14.2: {4: None, 8: -4.0, 16: -0.8, 32: +0.2},
    21.2: {4: None, 8: +0.2, 16: +0.2, 32: +0.4},
    28.5: {4: None, 8: +0.7, 16: +1.8, 32: +1.1},
}
P6_ELEVATED_Z = {              # MHz: {radials: measured Re(Zi) in ohms}
    7.2:  {4: 43.0, 8: 42.1, 16: 41.0, 32: 42.0},
    14.2: {4: None, 8: 83.9, 16: 41.1, 32: 38.9},
    21.2: {4: None, 8: 48.4, 16: 49.5, 32: 52.3},
    28.5: {4: None, 8: 73.2, 16: 38.3, 32: 34.8},
}
P6_C7_NOTE = ("Four 33 ft radials elevated were left out of the table above 40 m: "
              "\"by the time we get to C7 (four 33 foot radials) the performance was "
              "so poor I haven't even entered the data. The four long radials don't "
              "even work well on 15 m, where they are close to 3/4 wavelength long.\" "
              "That is the radial-length notch, not a radial-count problem.")


def p6_elevated_report():
    print(f"\n{SRC_P6_ELEV}\n")
    print("  Elevated radials of 33 ft, |S21| against four quarter-wave radials per band")
    print(f"  {'MHz':>6} {'4':>8} {'8':>8} {'16':>8} {'32':>8}   33 ft is")
    for f in sorted(P6_ELEVATED_COUNT):
        row = P6_ELEVATED_COUNT[f]
        lam = 33.0 / (984.0 / f)
        cells = "".join(f"{'   —  ':>8}" if row[n] is None else f"{row[n]:+8.1f}"
                        for n in (4, 8, 16, 32))
        print(f"  {f:6.1f}{cells}   {lam:.2f} λ")
    print("\n  AT 40 m, GOING FROM FOUR ELEVATED RADIALS TO THIRTY-TWO IS WORTH")
    print("  NOTHING: 0.0, -0.2, -0.2, -0.1 dB. The spread is smaller than the")
    print("  measurement repeatability. Above 40 m the numbers move, but that is")
    print("  the 33 ft radials going resonant, not the count helping:")
    print(f"  {P6_C7_NOTE}\n")
