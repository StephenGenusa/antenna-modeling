#!/usr/bin/env python3
"""What a ground screen or conductive cloth actually buys, per band.

SOURCE
  ARRL Antenna Book for Radio Communications, Vol 1, Figures 3.18 and 3.19
  ("Variation in Rg with ground screen radius" / "Efficiency in dB as a function
  of ground screen radius"), 3.5 MHz over 0.005/13 ground, normalised to include
  losses out to r = 0.5 lambda.

  The DELTAS below are stated exactly in ARRL's body text for h = 0.25 lambda:
  "expanding the screen radius from 0.01 l to 0.125 l increases the signal by
  1.5 dB. If we further increase the radius to 0.250 l we pick up another 0.6 dB
  and if we go to a screen radius of 0.375 l the gain is an additional 0.4 dB."

  The ABSOLUTE values are read off Figure 3.19 and are approximate (+/- ~0.2 dB),
  but they are internally consistent with the exact deltas:
  -2.8 +1.5 = -1.3;  -1.3 +0.6 = -0.7;  -0.7 +0.4 = -0.3.

  [MODELLED] -- ARRL computed Fig 3.19 from Rg (Fig 3.18) and Rr (Table 3.2).
  It is not a measurement. See tools/screen_protocol.md for how to test it.

WHY THIS APPLIES TO FABRIC
  Fig 3.19 is for an IDEAL screen: solid, high conductivity. A real conductive
  cloth's own resistance is negligible by comparison -- see cloth_series_ohms()
  below, which puts it at 0.004-0.17 ohm against the ohms of ground loss it
  displaces. So a well-bonded cloth approaches the ideal-screen curve, and
  Fig 3.19 is a fair predictor for it. The limiter is FOOTPRINT, not material.
"""
import math

C_FT_MHZ = 983.6
# (radius in wavelengths, efficiency dB) for h = 0.25 lambda -- ARRL Fig 3.19
CURVE_QUARTER = [(0.01, -2.8), (0.125, -1.3), (0.25, -0.7), (0.375, -0.3), (0.5, 0.0)]
# h = 0.05 lambda -- a heavily loaded short vertical (Configuration B). Read off
# Fig 3.19 and APPROXIMATE (+/- ~0.5 dB); only the shape and the starting depth
# are relied on here, never a specific intermediate value.
CURVE_SHORT   = [(0.01, -8.5), (0.125, -3.0), (0.25, -1.5), (0.375, -0.6), (0.5, 0.0)]

def efficiency_db(r_lambda, curve=CURVE_QUARTER):
    """Efficiency in dB at screen radius r (wavelengths). Log-linear
    interpolation BETWEEN ARRL's points. Does not extrapolate below the first
    point -- outside the tabulated range it returns the endpoint and you should
    treat it as a bound, not a value."""
    if r_lambda <= curve[0][0]:  return curve[0][1]
    if r_lambda >= curve[-1][0]: return curve[-1][1]
    for (r0,d0),(r1,d1) in zip(curve, curve[1:]):
        if r0 <= r_lambda <= r1:
            t = (math.log(r_lambda)-math.log(r0))/(math.log(r1)-math.log(r0))
            return d0 + t*(d1-d0)

def gain_over(r_lambda, ref_lambda=0.01):
    """dB gained by going from a bare feedpoint (ARRL's 0.01 lambda) to radius r."""
    return efficiency_db(r_lambda) - efficiency_db(ref_lambda)

def radius_ft_for_area(area_sqft):
    """[MATH] a sheet of area A laid as a disc has radius sqrt(A/pi)."""
    return math.sqrt(area_sqft/math.pi)

def cloth_series_ohms(R_sheet, r_outer_ft, r_inner_ft=0.164, I=1.0):
    """[MATH] The cloth's OWN dissipation, from the same integral as Appendix A.5:
    P = (I^2 Rs / 2pi) ln(r_o/r_i), so R_equivalent = P/I^2. Independent of I."""
    return (R_sheet/(2*math.pi))*math.log(r_outer_ft/r_inner_ft)

BANDS = [("80 m",3.75),("40 m",7.15),("20 m",14.15),("15 m",21.2),("10 m",28.4)]
CLOTH_SQFT = 24.0          # one 4 x 6 ft panel

def main():
    print(__doc__.rstrip()); print()
    print("  What ARRL Fig 3.19 says a screen is worth (h = 0.25 λ):\n")
    print(f"    {'radius':>10}{'efficiency':>13}{'gain vs 0.01λ':>16}")
    for r,_ in CURVE_QUARTER:
        print(f"    {r:>9.3f}λ{efficiency_db(r):>11.1f} dB{gain_over(r):>13.1f} dB")

    print(f"\n  Now in 4x6 ft cloth panels ({CLOTH_SQFT:.0f} sq ft each), laid as a disc:\n")
    print(f"    {'Band':<7}{'1 panel':>18}{'4 panels':>18}{'panels for λ/8':>17}")
    for nm,f in BANDS:
        lam = C_FT_MHZ/f
        out=[]
        for n in (1,4):
            r_ft = radius_ft_for_area(CLOTH_SQFT*n)
            out.append(f"{r_ft/lam:.3f}λ {gain_over(r_ft/lam):+.1f} dB")
        need = math.pi*(0.125*lam)**2 / CLOTH_SQFT
        print(f"    {nm:<7}{out[0]:>18}{out[1]:>18}{need:>14.0f}")

    print(f"\n  The cloth's own resistance, for comparison (3 ft radius):\n")
    for nm,rs in (("Shieldex Nora Dell",0.009),("Chameleon CHA FSR",0.05),
                  ("Shieldex Nanking RS",0.3)):
        print(f"    {nm:<22}{cloth_series_ohms(rs,3.0):>8.4f} Ω")
    print(f"    {'ONE hook-and-loop closure':<22}{0.8:>8.4f} Ω  <- 35x the whole cloth")
    print(f"\n  => The fabric is never the limiter. The FOOTPRINT is, and on the")
    print(f"     low bands the footprint you would need is impractical.\n")
    tot_q = gain_over(0.5)
    tot_s = efficiency_db(0.5, CURVE_SHORT) - efficiency_db(0.01, CURVE_SHORT)
    print("  THE FOLKLORE CLAIM, TESTED")
    print("  N0AX (DX Engineering, 2023) reports mesh is 'said to increase")
    print("  transmitted signal strength by an S unit or even more'. One S-unit")
    print("  is 6 dB. The MOST any screen can return is the whole curve:\n")
    print(f"    Config A, full-size λ/4 (h=0.25λ):  {tot_q:.1f} dB maximum  "
          f"= {tot_q/6:.2f} S-units")
    print(f"    Config B, short loaded (h=0.05λ):   {tot_s:.1f} dB maximum  "
          f"= {tot_s/6:.2f} S-units  (approx)")
    print("\n  So an S-unit is IMPOSSIBLE on a quarter-wave whip -- it exceeds the")
    print("  entire theoretical range -- and PLAUSIBLE on a heavily loaded one.")
    print("  The claim is probably true for the antenna it was first observed on")
    print("  and false for the antenna it now gets repeated about.")

if __name__ == "__main__":
    main()
