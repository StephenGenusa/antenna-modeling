#!/usr/bin/env python3
"""The two antenna configurations in this package, and where every number comes from.

CONFIGURATION A -- the primary one. A telescoping whip set to a FULL QUARTER WAVE
on 20, 15 and 10 m. No loading coil. On 20 m a 17 ft whip is within inches of lambda/4;
on 15 and 10 m you collapse it. This is a full-size quarter-wave monopole, which
matters enormously for sourcing: it is the SAME antenna class as almost all of
the published ground-system research, so that data applies directly with no
transfer argument required.

CONFIGURATION B -- 40 and 80 m, where a portable whip cannot be a quarter wave
(about 34 ft and 66 ft respectively) and loading becomes unavoidable. Different
numbers, different tradeoffs, and the published data needs a transfer argument.

PROVENANCE TAGS used throughout:
  [MATH]     Closed form. Reproducible from first principles with no empirical
             input beyond physical constants and standard definitions.
  [MEASURED] A published measurement. Cited. Not derivable.
  [MODELLED] A published NEC/simulation result. Cited. Not derivable.
  [STANDARD] A published specification or standard (thread pitch, datasheet).
  [DERIVED]  Arithmetic performed here ON a cited measured value -- the input is
             [MEASURED], the manipulation is [MATH]. Flagged separately because
             the result inherits the source's uncertainty.
"""
import math

# Two conventional figures, both standard amateur practice:
# Whip (and radial) starting length for THIS package's antenna: flat elevated
# radials at 5 ft. NEC-2 (Sommerfeld, tools/radial_flat.py) puts the whip at
# 246.3-246.6/f on 20/15/10 m and the symmetric cut at 243-247/f: the free-space
# quarter wave, 984/4f. NOT 234/f -- that is the traditional 5%-short rule (half
# of the dipole 468/f), which fits only a whip over a LARGE ground plane (car
# body, dense radial field), where NEC over perfect ground gives ~101% of 234/f
# (~236/f). docs/audit/scripts/whip_elevated_vs_perfect.py.
QUARTER_FT_MHZ = 246.0    # whip / radial quarter wave over FLAT ELEVATED radials, ft x MHz
LARGE_GROUND_PLANE_FT_MHZ = 234.0   # traditional rule; whip over a large ground plane
LAMBDA_FT_MHZ  = 984.0    # wavelength in feet, for DISTANCES in wavelengths
R_QUARTER = 36.6          # ohms, lambda/4 monopole over perfect ground  [MEASURED/theory, ARRL Vol 1]

BANDS_A = [("20 m", 14.15), ("15 m", 21.2), ("10 m", 28.4)]
BANDS_B = [("40 m", 7.15), ("80 m", 3.75)]

# ---------------------------------------------------------------- [MATH]
def quarter_wave_ft(f_mhz):
    """Whip / radial starting length over flat elevated radials, 246/f (the
    free-space quarter wave; NEC-2 over real soil agrees to 0.3%). Over a large
    ground plane the whip resonates ~4% shorter (~236/f). Use wavelength_ft()
    for distances."""
    return QUARTER_FT_MHZ / f_mhz

def wavelength_ft(f_mhz):
    """[MATH] Wavelength in feet, 984/f. For expressing a DISTANCE as a fraction
    of a wavelength (screen radius, radial height, common-mode path) -- never for
    cutting an element."""
    return LAMBDA_FT_MHZ / f_mhz

def electrical_length(phys_ft, f_mhz):
    """[MATH] physical length as a fraction of a wavelength."""
    return phys_ft * f_mhz / LAMBDA_FT_MHZ

def rrad_short(h_ft, f_mhz):
    """[MEASURED-fit] ARRL Antenna Book Vol 1: Rr = 273 (l*f)^2 * 1e-8, l in
    INCHES. An empirical fit published by ARRL, stated for l < 0.1 lambda.
    Not derivable from first principles here."""
    return 273 * (h_ft * 12 * f_mhz) ** 2 * 1e-8

def efficiency_db(r_rad, r_loss):
    """[MATH] 10 log10(Rr / (Rr + Rloss)). Pure circuit theory."""
    return 10 * math.log10(r_rad / (r_rad + r_loss))

def coil_loss_ohms(x_l, q):
    """[MATH] R = X_L / Q, the definition of Q."""
    return x_l / q

def s_units(db):
    """[MATH] one S-unit = 6 dB by the IARU Region 1 Technical Recommendation
    R.1 definition. Reporting a dB figure in S-units is division."""
    return db / 6.0

def slope_angle_deg(rise_in, run_ft):
    """[MATH] geometry only."""
    return math.degrees(math.asin(rise_in / (run_ft * 12)))

# ---------------------------------------------------------------- report
def hdr(t): print(f"\n{'='*74}\n{t}\n{'='*74}")

def config_a():
    hdr("CONFIGURATION A -- unloaded whip at lambda/4 on 20 / 15 / 10 m")
    print("  Set the telescoping whip to a quarter wave. No coil. No coil loss.\n")
    print(f"  {'Band':<7}{'whip length':>13}{'R_rad':>9}{'coil':>8}   basis")
    print("  " + "-"*56)
    for nm, f in BANDS_A:
        print(f"  {nm:<7}{quarter_wave_ft(f):>10.1f} ft{R_QUARTER:>8.1f} Ω{'none':>8}   "
              f"[MATH] length, [MEASURED] R_rad")
    print(f"\n  A 17 ft whip is lambda/4 at {QUARTER_FT_MHZ/17:.2f} MHz over flat elevated radials "
          f"(NEC: 14.38), ~{1.01*LARGE_GROUND_PLANE_FT_MHZ/17:.1f} MHz over a large ground plane")
    print(f"  -> on 20 m it is within inches of a quarter wave; on 15 and 10 m, collapse it.")
    print(f"  17 ft on 10 m unadjusted = {electrical_length(17,28.4):.3f} lambda -- near a")
    print(f"     half wave, a very high feedpoint impedance. Collapse, do not load.  [MATH]")

    print("\n  What ground loss costs this antenna:  [MATH on a MEASURED R_rad]\n")
    print(f"    {'R_ground':>10}{'efficiency':>12}{'loss':>10}{'S-units':>10}")
    for rg in (2, 5, 10, 25):
        d = efficiency_db(R_QUARTER, rg)
        print(f"    {rg:>8} Ω{100*R_QUARTER/(R_QUARTER+rg):>10.0f} %{d:>9.2f} dB{s_units(d):>9.2f}")

def config_b():
    hdr("CONFIGURATION B -- loaded whip on 40 / 80 m")
    print("  A quarter wave is out of reach, so the whip is short and must be loaded.\n")
    print(f"  {'Band':<7}{'lambda/4':>11}{'17 ft is':>11}{'R_rad':>9}   basis")
    print("  " + "-"*54)
    for nm, f in BANDS_B:
        print(f"  {nm:<7}{quarter_wave_ft(f):>8.1f} ft{electrical_length(17,f):>10.3f} λ"
              f"{rrad_short(17,f):>8.2f} Ω   [MATH] / [MEASURED-fit]")
    print("\n  Base-loading coil on 40 m, and what its Q costs:  [MATH]\n")
    x_l = 400.0
    print(f"    X_L = {x_l:.0f} Ω assumed for a 17 ft whip on 40 m")
    print(f"    {'Q':>5}{'R_coil':>10}{'total loss vs R_rad':>22}")
    r = rrad_short(17, 7.15)
    for q in (100, 200, 300):
        rc = coil_loss_ohms(x_l, q)
        print(f"    {q:>5}{rc:>8.2f} Ω{efficiency_db(r, rc):>18.2f} dB")
    print(f"\n  Cost of 10 Ω of ground loss, both configurations:  [MATH]\n")
    for label, rr in (("A: lambda/4, 36.6 Ω", R_QUARTER),
                      ("B: 17 ft loaded on 40 m", rrad_short(17, 7.15))):
        d = efficiency_db(rr, 10)
        print(f"    {label:<26}{d:>7.2f} dB   ({s_units(d):+.2f} S-units)")

def slope():
    hdr("RADIAL SLOPE -- what the published data actually supports")
    # N6LF Pt 3: "All the experimental runs were done with four 35 foot radials
    # (except as noted)". An earlier edition used 33 ft (his on-ground radials
    # elsewhere) and got 7.0 deg; corrected 2026-10-03.
    run = 35.0
    a = slope_angle_deg(48, run)
    print(f"  N6LF QEX Mar/Apr 2009 Pt 3 Table 4. Radial length {run:.1f} ft (his figure).\n")
    print(f"    flat at 48 in                       0 deg     0.00 dB  [MEASURED, reference]")
    print(f"    base at ground, tips at 48 in     {a:>5.1f} deg    -0.47 dB  [MEASURED]")
    print(f"                                      ^ angle [DERIVED] from the stated geometry")
    print(f"    gullwing (ARRL Vol 1 Fig 3.28C)    45   deg    -0.65 dB  [MEASURED]")
    print(f"    base at 4 ft, tips at 3 ft (droop) {-slope_angle_deg(12, run):>4.1f} deg    +0.10 dB  [MEASURED, ARRL Vol 1 Table 3.4 (E)]")
    print(f"\n  Rising slopes from a ground-level base cost 0.47-0.65 dB. Mild droop from an")
    print(f"  elevated base cost nothing measurable. No published optimum angle exists.")

if __name__ == "__main__":
    print(__doc__.rstrip())
    config_a(); config_b(); slope()
