#!/usr/bin/env python3
"""Ground-system loss from N6LF's MEASURED feed-point impedances.

WHY THIS EXISTS
  Three files in this package used to say "this package publishes no R_ground
  for a given radial count". That was false. N6LF, QEX Mar/Apr 2009 Part 3,
  Table 1 ("Experimental Values for Feed Point Impedance") measures Zi against
  radial count AND against radial height, on one antenna at one frequency over
  one soil. Ground loss follows from it.

THE THREE OUTPUTS, IN DESCENDING ORDER OF TRUSTWORTHINESS
  1. relative_db()   ASSUMPTION-FREE.  eta = R_rad/Re(Zi), so a RATIO of two
                     efficiencies is Re(Zi_b)/Re(Zi_a) and R_rad cancels
                     completely. Nothing is assumed about the antenna at all --
                     only that R_rad is the SAME in both configurations being
                     compared. True across the on-ground count series (one
                     antenna, only the ground system changes). NOT true across
                     the height series: raising the base changes the antenna.
  2. delta_ohms()    Difference of two R_ground values. R_rad cancels in the
                     subtraction, so this is also assumption-free, subject to
                     the same "same antenna" condition.
  3. r_ground()      Absolute, = Re(Zi) - R_rad. INDICATIVE ONLY. Every value
                     inherits the R_rad assumption, and the error is not
                     uniform: at 4 on-ground radials R_ground is ~100 ohm so a
                     3 ohm error in R_rad is 3%; at 48 in elevated the true loss
                     is a couple of ohms and the same 3 ohm error is larger than
                     the quantity. At 48 in it returns None, because the
                     subtraction yields -1.8 ohm -- physically impossible, and
                     proof that the method has run out of resolution rather than
                     evidence of negative loss.

WHAT THE NUMBERS DO NOT COVER
  One soil (0.015 S/m, er 30), one frequency (7.2 MHz), one antenna (34 ft
  vertical, i.e. full-size lambda/4), 35 ft radials. N6LF states elsewhere that
  a shorter, more heavily loaded antenna gains MORE from its ground system, so
  none of this transfers to a loaded whip without a stated transfer argument.
  The system is also not resonant at every point: Zi swings +j14.9 to -j9.7, so
  Re(Zi) is not purely R_rad + R_loss everywhere.

RUN
  .venv/bin/python tools/ground_resistance.py
"""
import math

SRC = ("N6LF, QEX Mar/Apr 2009 Part 3, Table 1 (measured feed-point impedance; "
       "34 ft vertical, 35 ft radials, 7.2 MHz, soil 0.015 S/m / er 30)")

R_RAD_ASSUMED = 36.6          # full-size lambda/4 monopole, ARRL Antenna Book Vol 1

# Table 1, verbatim. (radials, height_inches) -> (R, X) in ohms.
TABLE_1 = {
    (64, 0):  (39.7, -1.20),
    (32, 0):  (42.9,  2.10),
    (16, 0):  (56.1,  6.20),
    (8,  0):  (85.5,  8.00),
    (4,  0):  (137.0, 14.90),
    (4,  6):  (43.0,  6.40),
    (4, 12):  (40.6,  0.08),
    (4, 48):  (34.8, -9.70),
}

ON_GROUND_COUNTS = (4, 8, 16, 32, 64)      # one antenna, ground system varies
HEIGHT_SERIES_IN = (0, 6, 12, 48)          # antenna CHANGES between these

# 40 m: one foot as a fraction of a wavelength, for expressing height electrically.
LAMBDA_FT_7200 = 984.0 / 7.2


def re_zi(radials, height_in):
    return TABLE_1[(radials, height_in)][0]


def im_zi(radials, height_in):
    return TABLE_1[(radials, height_in)][1]


def height_lambda(height_in):
    return (height_in / 12.0) / LAMBDA_FT_7200


def relative_db(a, b):
    """Efficiency of config `a` relative to config `b`, in dB. ASSUMPTION-FREE.

    Each config is (radials, height_in). eta = R_rad/Re(Zi), so
    eta_a/eta_b = Re(Zi_b)/Re(Zi_a) and R_rad drops out. Valid only where the
    two configs share the same antenna -- see same_antenna().
    """
    return 10.0 * math.log10(re_zi(*b) / re_zi(*a))


def same_antenna(a, b):
    """True when R_rad may be taken as unchanged between two configs.

    Changing the radial COUNT at a fixed height leaves the radiator alone.
    Changing the HEIGHT lifts the whole antenna and alters R_rad, which is
    exactly why r_ground() collapses at 48 in.
    """
    return a[1] == b[1]


def delta_ohms(a, b):
    """R_ground(a) - R_ground(b). R_rad cancels in the subtraction."""
    return re_zi(*a) - re_zi(*b)


def r_ground(radials, height_in, r_rad=R_RAD_ASSUMED):
    """Absolute ground loss. INDICATIVE ONLY -- returns None where the method
    produces an impossible answer rather than reporting it."""
    v = re_zi(radials, height_in) - r_rad
    return None if v < 0 else v


def efficiency_pct(radials, height_in, r_rad=R_RAD_ASSUMED):
    """Absolute efficiency, inheriting the R_rad assumption.

    Returns None where the assumption produces an efficiency above 100%, which
    is the same failure r_ground() refuses one column to the left: at 48 in
    Re(Zi) has fallen BELOW the assumed R_rad, so the antenna is no longer the
    one R_rad describes. Printing 105.2% beside a refused R_ground would have
    been the same impossible number wearing different units."""
    v = 100.0 * r_rad / re_zi(radials, height_in)
    return None if v > 100.0 else v


def _fmt(v, unit="", nd=1):
    return "  refused" if v is None else f"{v:7.{nd}f}{unit}"


if __name__ == "__main__":
    print(f"\n{SRC}\n")

    print("1. RELATIVE efficiency across the on-ground count series -- assumption-free")
    print("   (R_rad cancels; nothing about the antenna is assumed)\n")
    print(f"   {'radials':>8} {'Re(Zi)':>9} {'vs 4 radials':>14}")
    for n in ON_GROUND_COUNTS:
        print(f"   {n:>8} {re_zi(n,0):9.1f} {relative_db((n,0),(4,0)):+13.2f} dB")
    print(f"\n   Cross-check: N6LF Fig 1 measures +5.8 dB for 64 vs 4 on the ground.")
    print(f"   This route gives {relative_db((64,0),(4,0)):+.2f} dB "
          f"-- a {abs(relative_db((64,0),(4,0)) - 5.8):.2f} dB disagreement between his own")
    print("   two instruments (gain vs impedance) on the same experiment.\n")

    print("2. DIFFERENCES in ground resistance -- assumption-free\n")
    for n in (8, 16, 32, 64):
        print(f"   4 -> {n:>2} on-ground radials removes {delta_ohms((4,0),(n,0)):6.1f} ohm of loss")

    print("\n3. ABSOLUTE ground resistance -- INDICATIVE, inherits R_rad = "
          f"{R_RAD_ASSUMED} ohm\n")
    print(f"   {'radials':>8} {'height':>9} {'R_ground':>10} {'eta':>7}   note")
    for n in ON_GROUND_COUNTS:
        print(f"   {n:>8} {'0 in':>9} {_fmt(r_ground(n,0),' Ω')} "
              f"{_fmt(efficiency_pct(n,0), chr(37)):>8}")
    for h in HEIGHT_SERIES_IN:
        note = ""
        if r_ground(4, h) is None:
            note = ("REFUSED: Re(Zi) - R_rad = "
                    f"{re_zi(4,h) - R_RAD_ASSUMED:+.1f} Ω, which is impossible. "
                    "The antenna changed with height, so R_rad is no longer 36.6.")
        print(f"   {4:>8} {str(h)+' in':>9} {_fmt(r_ground(4,h),' Ω')} "
              f"{_fmt(efficiency_pct(4,h), chr(37)):>8}   {note}")

    print("\n4. The height series is NOT assumption-free")
    print("   Raising the base changes the radiator, so R_rad does not cancel and")
    print("   these must not be read the way the count series can be:")
    for h in HEIGHT_SERIES_IN:
        ok = "same antenna" if same_antenna((4,h),(4,0)) else "DIFFERENT antenna"
        print(f"   4 radials at {h:>2} in ({height_lambda(h):.4f} λ): {ok}")
    print()
