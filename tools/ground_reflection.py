#!/usr/bin/env python3
"""Far-field ground reflection loss -- the floor no radial system can fix.

WHY THIS IS SEPARATE FROM RADIAL LOSS
  Severns' average gain Ga = 10 log(Pr/Pin) includes power lost to reflection off
  the soil in the FAR field. His best case is -4.95 dB with a GOOD ground system,
  so most of that is not the radials at all. Reporting it as ground-system loss
  tells a builder to fix something they cannot fix; hiding it tells them their
  antenna is better than it is. So this package reports two numbers and never
  adds them into one verdict:

      radial-system loss   what your ground system costs -- fixable
      reflection floor     what the planet costs at your soil and band

WHY COMPUTED, NOT READ OFF A FIGURE
  An earlier design took the floor from Severns Figure 12's peak values. Two
  problems: it is an UPPER BOUND, not a floor (his Ga is still falling from N=8
  to N=16, so the peak still contains radial loss), and Fig 12 is one band --
  while the true spread is about 1.3 dB across HF at one soil and 2.5-3 dB across
  soils. Computing it gets band and soil dependence honestly, and lets Figs 12
  and 15 become validation instead of source.

METHOD
  Vertical polarisation, Fresnel reflection off a homogeneous half-space:

      eps_r_complex = er - j*sigma/(omega*eps0)
      Gv(theta) = (eps*sin(th) - sqrt(eps - cos^2 th)) /
                  (eps*sin(th) + sqrt(eps - cos^2 th))

  A monopole over the interface radiates direct + reflected. Integrating the
  resulting pattern over the upper hemisphere against the same pattern over a
  PERFECT ground gives the loss the soil imposes.

  This is a standard two-ray treatment. It ignores surface-wave (Norton) terms,
  which matter at very low angles, so it is a bound at grazing incidence -- the
  module says so rather than pretending otherwise.

RUN
  .venv/bin/python tools/ground_reflection.py
"""
import cmath
import math

EPS0 = 8.8541878128e-12
SOILS = {"very poor": (0.001, 5.0), "poor": (0.002, 8.0), "average": (0.005, 13.0),
         "good": (0.010, 20.0), "very good": (0.015, 30.0), "salt water": (5.0, 80.0)}


def eps_complex(f_mhz, sigma, er):
    w = 2 * math.pi * f_mhz * 1e6
    return complex(er, -sigma / (w * EPS0))


def gamma_v(theta_rad, f_mhz, sigma, er):
    """Fresnel reflection coefficient, vertical polarisation. theta from horizon."""
    e = eps_complex(f_mhz, sigma, er)
    s, c = math.sin(theta_rad), math.cos(theta_rad)
    root = cmath.sqrt(e - c * c)
    return (e * s - root) / (e * s + root)


def _monopole_pattern(theta_rad):
    """Short-monopole element factor, |cos(theta)| against the horizon."""
    return math.cos(theta_rad)


def reflection_loss_db(f_mhz, sigma, er, n_theta=901):
    """Hemisphere-integrated loss vs the same antenna over a PERFECT ground.

    Returns a NEGATIVE number of dB: what the soil costs.
    """
    p_real = p_perfect = 0.0
    for i in range(1, n_theta):
        th = (math.pi / 2) * i / n_theta
        el = _monopole_pattern(th)
        g = gamma_v(th, f_mhz, sigma, er)
        # direct + reflected, phase difference collapses for a base-fed monopole
        # at the interface, so the amplitudes add coherently
        f_real = abs(1.0 + g) * el
        f_perf = 2.0 * el                       # perfect ground: gamma = +1
        w = math.cos(th)                        # solid-angle weight
        p_real += f_real * f_real * w
        p_perfect += f_perf * f_perf * w
    return 10.0 * math.log10(p_real / p_perfect)


def floor_table(bands=(3.75, 7.15, 14.15, 21.2, 28.4)):
    return {f: {s: round(reflection_loss_db(f, *v), 2) for s, v in SOILS.items()}
            for f in bands}


if __name__ == "__main__":
    print("\nFar-field ground reflection loss, dB vs a perfect ground")
    print("(vertical polarisation, two-ray Fresnel, hemisphere integrated)\n")
    soils = list(SOILS)
    print(f"  {'MHz':>6} " + "".join(f"{s:>12}" for s in soils))
    for f, row in floor_table().items():
        print(f"  {f:6.2f} " + "".join(f"{row[s]:12.2f}" for s in soils))
    print("\n  This is the floor. No radial system changes it.")
    print("  Salt water is the sanity check: it should approach 0 dB.\n")
    print("  Severns Fig 12 peaks at -4.95 dB at 0.005/13, 3.65 MHz, WITH a good")
    print(f"  ground system. This model gives {reflection_loss_db(3.65,0.005,13.0):.2f} dB")
    print("  for the reflection alone -- the difference is his residual radial loss.")
    print("  Surface-wave terms are omitted, so treat grazing angles as a bound.\n")
