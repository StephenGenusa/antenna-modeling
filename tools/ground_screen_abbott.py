#!/usr/bin/env python3
"""Abbott current divider -- how much return current a ground screen keeps out
of the soil.

SOURCE
  Frank Abbott, "Design of Optimum Buried-Conductor RF Ground System",
  IRE Proceedings, July 1952, pp. 846-852, as set out by N6LF in
  research/sources/n6lf-ground-system-wire-spacing.txt.

WHY IT IS HERE
  NEC-2 cannot model wires on or in the ground -- measured against N6LF QEX 2009
  Pt3 Table 1 it errs by 21.1 ohm mean and 92.9 ohm worst, against 0.8 ohm for
  the same antenna elevated. So on-ground ground systems need a different
  mechanism, and this is the one the literature actually uses.

  It is PARAMETER-FREE. Nothing is fitted.

THE MECHANISM, WHICH IS THE POINT
  Screen and soil are parallel impedances at the return path:

      Zs = 376.7 / sqrt(er - j*sigma/(w*eps0))      soil surface impedance   (2)
      Zg = j*f*mu0*d*ln(d/(2*pi*a))                 screen/grid impedance    (3)
      Is/It = Zg / (Zg + Zs)                        current left in the soil (4)

  Ground loss is I^2 R, so cutting the soil current by 10 cuts the loss to 1%.
  It also explains the KNEE that a smooth transmission-line loss term cannot:
  lifting the radials off the soil breaks the Zs shunt path entirely.

  For a radial fan rather than a rectangular grid, Abbott's d is the local wire
  spacing -- which grows with radius, so a radial system's screening falls off
  with distance from the base. N6LF: with 60 radials the spacing reaches 2 ft at
  a radius of 19.1 ft.

VALIDATED, AND ITS LIMIT RECORDED
  The self-test below reproduces N6LF's worked example exactly. Against his
  MEASURED on-ground series (7.2 MHz, 0.015/30, 33 ft radials), normalised to
  the four-radial case:

      radials      measured      Abbott
          4          1.000        1.000
          8          0.487        0.893
         16          0.194        0.699
         32          0.063        0.426
         64          0.031        0.175

  The SHAPE is right -- monotonic, converging -- but Abbott is optimistic about
  sparse fans by roughly 5x at 64 radials. It assumes a uniform infinite screen;
  a radial fan is dense at the base and sparse at the rim, and the area weighting
  used here is a guess at the current distribution rather than a derivation.

  So: Abbott supplies the MECHANISM and the qualitative behaviour, including the
  knee that a smooth transmission-line loss term cannot produce. It does NOT
  replace the measured tables. On-ground stays measurement-primary, with Abbott
  interpolating between measured points and never extrapolating past them.

RUN
  .venv/bin/python tools/ground_screen_abbott.py
"""
import cmath
import math

EPS0 = 8.8541878128e-12
MU0 = 4e-7 * math.pi
Z_SPACE = 376.7            # Abbott eq 1, as printed


def soil_impedance(f_mhz, sigma, er):
    """Abbott eq 2. Complex."""
    w = 2 * math.pi * f_mhz * 1e6
    return Z_SPACE / cmath.sqrt(er - 1j * sigma / (w * EPS0))


def grid_impedance(f_mhz, spacing_m, wire_radius_m):
    """Abbott eq 3. d in metres; d/a is a ratio so its units cancel."""
    return 1j * (f_mhz * 1e6) * MU0 * spacing_m * math.log(
        spacing_m / (2 * math.pi * wire_radius_m))


def soil_current_fraction(f_mhz, sigma, er, spacing_m, wire_radius_m):
    """Abbott eq 4: the fraction of return current still flowing in the soil."""
    zs = soil_impedance(f_mhz, sigma, er)
    zg = grid_impedance(f_mhz, spacing_m, wire_radius_m)
    return abs(zg / (zg + zs))


def loss_fraction(f_mhz, sigma, er, spacing_m, wire_radius_m):
    """Ground loss relative to no screen at all. I^2 R, so the current ratio squared."""
    return soil_current_fraction(f_mhz, sigma, er, spacing_m, wire_radius_m) ** 2


def radial_spacing_m(n_radials, radius_m):
    """Local spacing between adjacent radials at a given radius."""
    return 2 * math.pi * radius_m / n_radials


def radial_loss_fraction(n_radials, radial_len_m, f_mhz, sigma, er,
                         wire_radius_m, n_steps=200):
    """Screen effectiveness for a RADIAL fan, averaged over its area.

    Spacing grows with radius, so screening degrades outward. Weighted by area
    (2*pi*r*dr), which is where the return current density actually is.
    """
    tot = wsum = 0.0
    for i in range(1, n_steps + 1):
        r = radial_len_m * i / n_steps
        d = radial_spacing_m(n_radials, r)
        w = r
        tot += loss_fraction(f_mhz, sigma, er, d, wire_radius_m) * w
        wsum += w
    return tot / wsum


AWG12_RADIUS_M = 0.002053 / 2 * 2  # #12 = 2.053 mm diameter -> radius in m
AWG12_RADIUS_M = 0.002053 / 2


def _selftest():
    """N6LF's worked example: average ground at 1.83 MHz, er=15, sigma=0.005,
    #12 wire at 24 in spacing.  He prints Zs = 42.2+j31.28, Zg = j6.41,
    Is = 0.113 It."""
    zs = soil_impedance(1.83, 0.005, 15.0)
    zg = grid_impedance(1.83, 24 * 0.0254, AWG12_RADIUS_M)
    frac = soil_current_fraction(1.83, 0.005, 15.0, 24 * 0.0254, AWG12_RADIUS_M)
    print("SELF-TEST against N6LF's worked example (1.83 MHz, er 15, sigma 0.005,")
    print("                                        #12 wire at 24 in spacing)\n")
    print(f"  Zs  computed {zs.real:7.2f} {zs.imag:+7.2f}j    published  42.20 +31.28j")
    print(f"  Zg  computed {zg.real:7.2f} {zg.imag:+7.2f}j    published   0.00  +6.41j")
    print(f"  Is/It        {frac:7.3f}              published   0.113")
    print(f"  ground loss  {100*frac**2:7.2f}%             published  'about 1%'")
    ok = (abs(zs.real - 42.2) < 0.3 and abs(zs.imag - 31.28) < 0.3
          and abs(zg.imag - 6.41) < 0.1 and abs(frac - 0.113) < 0.005)
    print("\n  " + ("PASS -- parameter-free, reproduces the source" if ok else "FAIL"))
    return ok


if __name__ == "__main__":
    print()
    ok = _selftest()
    print("\n\nRadial fans: fraction of the ground loss that survives the screen")
    print("(#12 wire, average soil 0.005/13, area-weighted over the fan)\n")
    print(f"  {'radials':>8} " + "".join(f"{f'{f} MHz':>10}" for f in (3.75, 7.15, 14.15, 28.4)))
    for n in (4, 8, 16, 32, 64, 120):
        row = []
        for f in (3.75, 7.15, 14.15, 28.4):
            lam_m = 299.792458 / f
            L = 0.25 * lam_m
            row.append(f"{100*radial_loss_fraction(n, L, f, 0.005, 13.0, AWG12_RADIUS_M):9.1f}%")
        print(f"  {n:>8} " + "".join(row))
    print("\n  Falling with radial count, and with frequency -- both as measured.")
    raise SystemExit(0 if ok else 1)
