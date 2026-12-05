#!/usr/bin/env python3
"""Assert we are running the FIXED PyNEC, not PyPI's 2.3.4.

WHY THIS FILE EXISTS
  necpp v2.3.5 fixed three defects in the Sommerfeld GN 2 ground path
  (upstream #130). PyPI's newest PyNEC is 2.3.4 and still carries all three:

    rom2 subdivision cap   small models over ground got the coarsest
                           integration, exactly where ground interaction is
                           strongest, and could exit on an exhausted counter
                           with an unconverged Richardson extrapolation
    c_ggrid::interpolate   guard inverted; the same (x,y) returned different
                           values depending on request order
    efld norm -> norm2     took the square root twice, placing the observation
                           point at the WRONG RADIUS on every thin-wire ground
                           evaluation

  Upstream: "feed impedances could be wrong by tens to hundreds of ohms; on low
  antennas the feed resistance even went negative".  Measured here, same model,
  before vs after the rebuild -- worst exactly where this package lives:

      0.5 in  48.95 -> 64.70 ohm   (+15.8)
        3 in  40.80 -> 43.62       (+2.8)
       12 in  37.93 -> 40.36       (+2.4)
       48 in  35.02 -> 35.77       (+0.7)
       96 in  31.79 -> 31.99       (+0.2)

  Version strings CANNOT distinguish the two: the Python wrapper reports 2.3.4
  either way, because its version comes from python-necpp, not from the C++
  source. So this pins by BEHAVIOUR -- a canary model whose answer differs
  between the fixed and unfixed libraries.

BUILD
  external/necpp            necpp at HEAD (contains 736c60b, a781f09, 92bd713)
  external/python-necpp     bindings; setup.py globs PyNEC_wrap.cxx, which is
                            NOT in the repo, so SWIG must be run by hand:
      cd external/python-necpp/PyNEC
      rm -f necpp_src && ln -s ../../necpp necpp_src
      swig -c++ -python -Inecpp_src/src -I. PyNEC.i
      cmake -B ../../necpp/build -DCMAKE_BUILD_TYPE=Release   # makes config.h
      .venv/bin/pip install --no-build-isolation --force-reinstall .
"""
import math
import sys

# Canary: four 35 ft radials at 3 inches over 0.015/30 soil, 34 ft vertical,
# 7.2 MHz. Low, thin-wire, small model, Sommerfeld ground -- every condition
# the three bugs need. The two libraries disagree by 2.8 ohm here.
CANARY_FIXED = 43.6172
CANARY_UNFIXED = 40.7996
TOL = 0.05


def canary_resistance():
    from PyNEC import nec_context
    FT = 0.3048
    H = 3 * 0.0254
    ctx = nec_context()
    g = ctx.get_geometry()
    g.wire(1, 25, 0, 0, H, 0, 0, H + 34.0 * FT, 0.001, 1, 1)
    for k in range(4):
        a = 2 * math.pi * k / 4
        g.wire(2 + k, 25, 0, 0, H,
               35.0 * FT * math.cos(a), 35.0 * FT * math.sin(a), H, 0.001, 1, 1)
    ctx.geometry_complete(0)
    ctx.gn_card(2, 0, 30.0, 0.015, 0, 0, 0, 0)
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, 7.2, 0)
    ctx.xq_card(0)
    return ctx.get_input_parameters(0).get_impedance()[0].real


def check(verbose=True):
    """True if the fixed library is installed. Raises if PyNEC is absent."""
    r = canary_resistance()
    fixed = abs(r - CANARY_FIXED) <= TOL
    unfixed = abs(r - CANARY_UNFIXED) <= TOL
    if verbose:
        print(f"  canary R = {r:.4f} Ω   (fixed {CANARY_FIXED}, unfixed {CANARY_UNFIXED})")
        if fixed:
            print("  PyNEC: FIXED Sommerfeld ground (necpp >= 2.3.5)")
        elif unfixed:
            print("  PyNEC: UNFIXED -- PyPI 2.3.4. Real-ground results are unreliable.")
            print("  Rebuild per the instructions at the top of tools/pynec_pin.py")
        else:
            print("  PyNEC: UNRECOGNISED build -- neither canary value matches.")
    return fixed


if __name__ == "__main__":
    print("\nPyNEC Sommerfeld ground pin\n")
    ok = check()
    print()
    sys.exit(0 if ok else 1)
