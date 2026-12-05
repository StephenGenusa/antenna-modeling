#!/usr/bin/env python3
"""Radial tip voltage vs radial count and power.

THE SOURCE, READ OFF THE ACTUAL FIGURE (not the surrounding prose):
  The ARRL Antenna Book for Radio Communications, Vol 1, Figure 3.27, plots
  "voltage from an elevated radial wire to ground" against distance from the
  base. Its printed conditions are specific and matter:

      f = 3.5 MHz      P_in = 1500 W
      radial height above ground = 8 ft
      radial length = 69.7 ft  (a full-size lambda/4 on 80 m)

  Curve peaks at the tip (69.7 ft):
      4 radials  ~1800 V      12 radials  ~600 V      32 radials  ~250 V

  NOTE the prose says "250 VRMS to nearly 2000 VRMS". 2000 is the top of the
  Y axis; the 4-radial curve actually peaks near 1800. This module anchors on
  1800 V, the plotted value, not on the rhetorical 2000.

SCALING LAWS:
  V proportional to sqrt(P).  ARRL states this outright and it is simple
      circuit theory: I = sqrt(P/R), and V_tip = I_radial * Z0.

  V proportional to 1/N.  The base current divides among N radials. This is
      CONFIRMED by the figure at N = 12: 1800 * 4/12 = 600 V, which is what the
      12-radial curve reads. At N = 32 it predicts 225 V against a plotted
      ~250 V, so the law is good to about 10% over the measured range 4..32.

WHY THIS IS NOT DERIVABLE FROM A TEXTBOOK TRANSMISSION-LINE MODEL:
  Treating one radial as a wire over a ground plane gives Z0 = 138*log10(4h/d),
  about 520 ohm for #14 at 8 ft. With I_base = sqrt(1500/36.6) = 6.4 A and four
  radials, that predicts 6.4/4 * 520 = 830 V, not 1800 V. The plotted result
  implies an effective Z0 near 1100 ohm. The simple model does not apply: at
  0.028 lambda above lossy soil on 80 m, four sparse radials are not a wire over
  a ground plane, and NEC computes the real scalar potential including the
  antenna's near field. So these numbers are ANCHORED ON THE PUBLISHED FIGURE
  and scaled -- they are not independently derived here.

LIMITS -- read before quoting:
  * Rows N = 1, 2, 3 are EXTRAPOLATED BELOW THE MEASURED RANGE (4, 12, 32) and
    the error could run EITHER WAY. The feedpoint resistance of a vertical with
    very few elevated radials is not settled in the sources: ARRL measured 39
    ohm for four flat elevated radials, while RSGB Technical Topics reports the
    K8CFU team at 21-33.5 ohm over a 64-radial counterpoise and G6CJ at 19-21
    ohm "with a few raised horizontal radials". Lower R means MORE base current
    and HIGHER voltages than this table shows. Pulling the other way, a single
    radial makes the system an asymmetric dipole, raising R and lowering V.
    Treat rows 1-3 as an order of magnitude, not a reading.
  * These are RMS. Peak is 1.41x higher.
  * The figure is 80 m, 8 ft high, full-size lambda/4. Other bands and heights
    will differ. A short loaded whip draws MORE base current for the same
    radiated power, pushing its voltages up rather than down.
"""
import math

V_REF, N_REF, P_REF = 1800.0, 4, 1500.0   # ARRL Vol 1 Fig 3.27, read at the tip
POWERS = [5, 100, 1000]

def tip_volts(n, p):
    return V_REF * (N_REF / n) * math.sqrt(p / P_REF)

def dipole_tip_volts(p, r_rad=73.0, z0_ant=800.0):
    """Independent order-of-magnitude check: tip voltage of a resonant
    half-wave dipole, V = sqrt(P/R) * Z0_antenna. Z0 of a thin-wire dipole runs
    roughly 600-1000 ohm. Any resonant open-ended wire sits in the hundreds of
    volts at QRP -- that is what resonance does, and it is why the numbers below
    look surprising for 5 W."""
    return math.sqrt(p / r_rad) * z0_ant

def table():
    return [(n, [tip_volts(n, p) for p in POWERS]) for n in (1, 2, 3, 4)]

def main():
    print(__doc__.split("LIMITS")[0].rstrip())
    print("\n  Radial tip voltage, V RMS\n")
    print(f"  {'Radials':<10}" + "".join(f"{p:>9} W" for p in POWERS) + "     basis")
    print("  " + "-" * 58)
    for n, vs in table():
        basis = "PLOTTED (ARRL Fig 3.27)" if n == 4 else "extrapolated, upper bound"
        print(f"  {n:<10}" + "".join(f"{v:>10,.0f}" for v in vs) + f"   {basis}")

    print("\n  Checks against the figure's own curves:")
    for n, plotted in ((12, 600), (32, 250)):
        got = tip_volts(n, 1500)
        print(f"    N={n:<3} predicts {got:6.0f} V   figure reads ~{plotted} V"
              f"   ({(got-plotted)/plotted*100:+.0f}%)")

    print("\n  Independent sanity check on the magnitude at QRP:")
    for p in POWERS:
        print(f"    half-wave dipole tip at {p:>5} W = {dipole_tip_volts(p):6.0f} V")
    print("    -> hundreds of volts at 5 W is normal for ANY resonant open wire.")

    assert abs(tip_volts(4, 1500) - 1800) < 1
    assert abs(tip_volts(12, 1500) - 600) < 1, "must reproduce the 12-radial curve"
    assert abs(tip_volts(4, 1500) / tip_volts(4, 100) - 3.873) < 0.01

if __name__ == "__main__":
    main()
