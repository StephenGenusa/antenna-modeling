#!/usr/bin/env python3
"""NEC-2 models of the antenna side, via PyNEC.

WHAT THIS MAY AND MAY NOT BE USED FOR
  N6LF, QEX Mar/Apr 2012 Part 1, on his own elevated-radial work:

      "The use of NEC4D over real soils gives the correct interaction between
       ground and the antenna. Excellent free programs based on NEC2 are
       available, but these do not properly model the ground-antenna
       interaction"

  He modelled with NEC-4D (EZNEC Pro4). NEC-4 is licensed and export-controlled;
  PyNEC is NEC-2. So:

    ALLOWED   antenna-side geometry over PERFECT ground -- whip length,
              resonance, feed-point R and X, loading position, current
              distribution. No soil model is involved, so the caveat does not
              apply.
    FORBIDDEN anything about real soil, radial counts, ground loss, or
              on-ground versus elevated performance. That is exactly what NEC-2
              gets wrong and exactly what section 6 of the reference document is
              about. Those numbers stay [MEASURED], from N6LF.

  Everything this module produces is tagged [MODELLED] in the document, with the
  engine and the ground assumption stated.

TAPERED ELEMENTS -- A REAL LIMITATION
  A telescoping whip is a stepped-diameter element, and NEC-2 is known to be
  weak with those. This module models a uniform radius. Sensitivity was tested
  by sweeping radius over 16:1 on a 17 ft whip:

      40 m R: 6.77 -> 6.73 ohm   (0.6% -- effectively radius-independent)
      40 m X: -466 -> -290 ohm   (60% -- NOT trustworthy as a magnitude)
      15 m R:  209 -> 265 ohm    (27%)

  So: quote R. Quote the SIGN of X. Never quote a magnitude of X from this
  module as a design value.

A SILENT FAILURE MODE, GUARDED HERE
  A monopole wire must begin at EXACTLY z = 0 to bond to the ground plane. At
  z = 1e-4 m NEC's tolerance accepted the connection at 41 segments and rejected
  it at 61 -- silently modelling a FLOATING monopole and returning X = -10,800 Ω
  for a quarter wave, with no warning. wire_z0 is asserted to be zero below, and
  every result is checked for the absurd-reactance signature.
"""
import math

try:
    from PyNEC import nec_context
except ImportError:                                       # pragma: no cover
    raise SystemExit("PyNEC not installed:  .venv/bin/pip install PyNEC")

FT = 0.3048
C_FT_MHZ = 983.6
R_QUARTER_REF = 36.6      # ARRL Vol 1, the value we validate against

def _impedance(f_mhz, h_ft, nseg, wire_r_m):
    z0 = 0.0                                              # MUST be exactly zero
    assert z0 == 0.0, "monopole must start at z=0 to bond to the ground plane"
    ctx = nec_context()
    ctx.get_geometry().wire(1, nseg, 0, 0, z0, 0, 0, h_ft*FT, wire_r_m, 1, 1)
    ctx.geometry_complete(1)
    ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)                   # perfectly conducting ground
    ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    ctx.fr_card(0, 1, f_mhz, 0)
    ctx.xq_card(0)
    z = ctx.get_input_parameters(0).get_impedance()[0]
    return z.real, z.imag

def whip_impedance(f_mhz, h_ft, wire_r_m=0.004, nseg=None, check=True):
    """Feed-point R + jX of a vertical whip over perfect ground. [MODELLED]

    Segment count defaults to roughly 12 per quarter wave, odd, so the source
    sits on a segment centre. With check=True the result is verified for
    segmentation convergence and for the floating-monopole signature."""
    if nseg is None:
        nseg = max(21, int(h_ft / (C_FT_MHZ/4/f_mhz) * 48) | 1)
    r, x = _impedance(f_mhz, h_ft, nseg, wire_r_m)
    if check:
        if abs(x) > 5000 and h_ft > 0.1 * C_FT_MHZ/f_mhz:
            raise RuntimeError(f"absurd reactance {x:.0f} Ω -- ground bond likely lost")
        r2, x2 = _impedance(f_mhz, h_ft, nseg + 20, wire_r_m)
        if abs(r2 - r) > max(0.05*abs(r), 2.0):
            raise RuntimeError(f"not converged: R={r:.1f} at {nseg} seg, "
                               f"{r2:.1f} at {nseg+20}")
    return r, x

def resonant_length_ft(f_mhz, wire_r_m=0.004, tol=1e-4):
    """Length where X crosses zero. [MODELLED]"""
    q = C_FT_MHZ/4/f_mhz
    lo, hi = q*0.80, q*1.05
    for _ in range(60):
        mid = (lo+hi)/2
        if whip_impedance(f_mhz, mid, wire_r_m, check=False)[1] > 0: hi = mid
        else: lo = mid
        if hi-lo < tol: break
    return (lo+hi)/2

def validate():
    """Reproduce the ARRL 36.6 Ω anchor. Run before trusting anything else."""
    f = 14.15
    L = resonant_length_ft(f)
    r, x = whip_impedance(f, L, check=False)
    q = C_FT_MHZ/4/f
    ok = abs(r - R_QUARTER_REF)/R_QUARTER_REF < 0.05
    print(f"  VALIDATION at {f} MHz")
    print(f"    resonant length {L:.2f} ft = {L/q*100:.1f}% of λ/4 ({q:.2f} ft)")
    print(f"    R = {r:.1f} Ω, X = {x:+.1f} Ω   vs ARRL {R_QUARTER_REF} Ω  "
          f"-> {abs(r-R_QUARTER_REF)/R_QUARTER_REF*100:.1f}%  {'OK' if ok else 'FAIL'}")
    if not ok: raise SystemExit("NEC validation failed; do not use these results")
    return True

BANDS = [("40 m",7.15),("20 m",14.15),("15 m",21.2),("10 m",28.4)]

def main():
    print(__doc__.split("A SILENT FAILURE")[0].rstrip()); print()
    validate()
    print("\n  17 ft whip FULLY EXTENDED, perfect ground:\n")
    print(f"    {'Band':<7}{'l/λ':>8}{'R':>10}{'X':>11}   reading")
    for b,f in BANDS:
        r,x = whip_impedance(f, 17.0)
        note = ("capacitive, needs loading" if x < -50 else
                "near resonance"            if abs(x) <= 50 else
                "INDUCTIVE - collapse, do not load")
        print(f"    {b:<7}{17*f/C_FT_MHZ:>8.3f}{r:>10.1f}{x:>+11.1f}   {note}")
    print("\n  Resonant length per band:\n")
    for b,f in BANDS[1:]:
        L = resonant_length_ft(f); q = C_FT_MHZ/4/f
        r,_ = whip_impedance(f, L, check=False)
        print(f"    {b:<7}{L:>6.2f} ft  ({L/q*100:.1f}% of λ/4)   R = {r:.1f} Ω")

if __name__ == "__main__":
    main()
