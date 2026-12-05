#!/usr/bin/env python3
"""Feedline loss calculator for portable HF stations.

Answers "what does this cable, at this length, on this band, actually cost me?"
in dB, in percent of power, and in watts -- because a number in dB does not
make a tradeoff obvious and a number in watts does.

PRIMARY DATA
  ARRL Antenna Book for Radio Communications, Vol 3, Table 23.4, "Cable
  Attenuation (dB per 100 feet)", published by Frank Donovan W3LPL in 2008
  using a calculator by VK1OD. Values are tabulated directly at amateur band
  frequencies rather than interpolated from the 1/10/100/1000 MHz points most
  manufacturers publish.

INDEPENDENT CROSS-CHECK
  Fitting alpha = k1*sqrt(f) + k2*f to the RSGB Radio Data Reference Book
  (5th ed. 1985) RG-series table and evaluating on the bands reproduces the
  ARRL RG-58 figures to about 2 percent. Two sources, 23 years apart, agree.
  Run --cross-check to see it.

USAGE
  python3 tools/coax_loss.py                          # the standard chart
  python3 tools/coax_loss.py --feet 25 --power 5
  python3 tools/coax_loss.py --cable RG-58 --swr 3
  python3 tools/coax_loss.py --bands 20m --feet 100 --power 1500
  python3 tools/coax_loss.py --cross-check
"""
import argparse, math

# ---------------------------------------------------------------- data
# ARRL Vol 3 Table 23.4 -- dB per 100 ft. Ordered by loss, lowest first.
FREQS = [1.8, 3.6, 7.1, 14.2, 21.2, 28.4, 50.1]
CABLES = {
    "LMR-400": [0.16, 0.23, 0.32, 0.46, 0.56, 0.65, 0.87],
    "RG-213":  [0.25, 0.37, 0.55, 0.75, 1.00, 1.20, 1.60],
    "RG-8X":   [0.49, 0.68, 1.00, 1.40, 1.70, 1.90, 2.50],
    "RG-58":   [0.56, 0.82, 1.20, 1.70, 2.00, 2.40, 3.20],
    "RG-174":  [1.10, 1.50, 2.10, 3.10, 3.80, 4.40, 5.90],
}
BANDS = {"160m": 1.8, "80m": 3.6, "40m": 7.1, "20m": 14.2,
         "15m": 21.2, "10m": 28.4, "6m": 50.1}
DEFAULT_BANDS = ["80m", "40m", "20m", "15m", "10m"]

# RSGB Radio Data Reference Book, 5th ed. 1985 -- dB/100ft at 1, 10, 100 MHz
RSGB = {"RG-58C/U": (0.42, 1.4, 4.9), "RG-8A/U": (0.16, 0.55, 2.0)}

# ---------------------------------------------------------------- core
def matched_loss(cable, f_mhz, feet=100.0):
    """Matched (SWR = 1) loss in dB. Log-log interpolation between the
    tabulated band frequencies; exact at every tabulated point.
    RG-400 uses the AWC datasheet formula 0.37*sqrt(f) dB/100 ft (same as
    sweep/score.py and tools/export_designer_data.py)."""
    if cable == "RG-400":
        return 0.37 * math.sqrt(f_mhz) * feet / 100.0
    a = CABLES[cable]
    if f_mhz <= FREQS[0]:
        db100 = a[0]
    elif f_mhz >= FREQS[-1]:
        db100 = a[-1]
    else:
        i = max(j for j, fv in enumerate(FREQS) if fv <= f_mhz)
        if FREQS[i] == f_mhz:
            db100 = a[i]
        else:
            lo, hi = FREQS[i], FREQS[i + 1]
            t = (math.log(f_mhz) - math.log(lo)) / (math.log(hi) - math.log(lo))
            db100 = math.exp(math.log(a[i]) + t * (math.log(a[i+1]) - math.log(a[i])))
    return db100 * feet / 100.0

def total_loss(cable, f_mhz, feet, swr=1.0):
    """Loss including the extra dissipation caused by standing waves.
    Total = 10*log10[(a^2 - p^2) / (a*(1 - p^2))], a = 10^(ML/10)."""
    ml = matched_loss(cable, f_mhz, feet)
    if swr <= 1.0:
        return ml
    p = (swr - 1) / (swr + 1)
    a = 10 ** (ml / 10.0)
    return 10 * math.log10((a * a - p * p) / (a * (1 - p * p)))

def pct_lost(db):        return 100.0 * (1 - 10 ** (-db / 10.0))
def watts_lost(db, pwr): return pwr * (1 - 10 ** (-db / 10.0))
def watts_out(db, pwr):  return pwr * 10 ** (-db / 10.0)

def swr_at_radio(swr_load, cable, f_mhz, feet):
    """A lossy line attenuates the reflected wave twice, so the SWR read at the
    radio is always BETTER than the SWR at the antenna.

    THE FACTOR THAT IS EASY TO GET WRONG. The round trip costs 2*ML decibels,
    but that is 2*ML dB of RETURN LOSS, and return loss is 20*log10|gamma|, not
    10*log10. So

        -20log|g_in| = -20log|g_L| + 2*ML   =>   |g_in| = |g_L| * 10**(-ML/10)

    Writing 10**(-2*ML/10) applies the round trip a second time -- it squares the
    correction and reports a far flatter SWR than the line can produce. Checked
    against the full lossy-line solution
    Z_in = Z0 (Z_L + Z0 tanh(gamma l)) / (Z0 + Z_L tanh(gamma l))
    in verify_tables.py, which derives this independently rather than comparing
    the formula with itself.
    """
    g = (swr_load - 1) / (swr_load + 1)
    g_in = g * 10 ** (-matched_loss(cable, f_mhz, feet) / 10.0)
    return (1 + g_in) / (1 - g_in)

# ---------------------------------------------------------------- common mode
def cm_hazards(bands=None, max_ft=140):
    """Half-wave multiples of the COMMON-MODE path length.

    The common-mode current rides the OUTSIDE of the shield, which is in air --
    so this uses free-space wavelength and NOT the cable's velocity factor.
    (The inside of the coax, where velocity factor applies, is a separate
    conductor; see the reference doc appendix on the two surfaces of a shield.)

    ARRL Antenna Book Vol 3: "The worst-case common-mode impedance occurs when
    the overall effective path length to ground is a multiple of lambda/2,
    making this path half-wave resonant."
    """
    out = []
    for b in (bands or DEFAULT_BANDS):
        lam = 983.6 / BANDS[b]
        k = 1
        while lam / 2 * k <= max_ft:
            out.append((b, lam / 2 * k)); k += 1
    return out

def cm_margin(feet, bands=None):
    """Closest approach to any half-wave resonance, in percent."""
    h = cm_hazards(bands)
    return min(abs(feet - m) / m * 100 for _, m in h)

def cm_nearest(feet, bands=None):
    return min(cm_hazards(bands), key=lambda t: abs(feet - t[1]))

def best_lengths(lo, hi, bands=None, n=6, step=0.5):
    xs = [lo + i * step for i in range(int((hi - lo) / step) + 1)]
    return sorted(((cm_margin(x, bands), x) for x in xs), reverse=True)[:n]

def rsgb_alpha(cable, f_mhz):
    """RSGB cross-check: alpha = k1*sqrt(f) + k2*f fitted on 10 and 100 MHz."""
    _, a10, a100 = RSGB[cable]
    s10, s100 = math.sqrt(10), 10.0
    det = s10 * 100 - s100 * 10
    k1 = (a10 * 100 - a100 * 10) / det
    k2 = (s10 * a100 - s100 * a10) / det
    return k1 * math.sqrt(f_mhz) + k2 * f_mhz

# ---------------------------------------------------------------- output
def chart(cables, bands, feet, power, swr):
    swr_note = f", SWR {swr}:1 at the antenna" if swr > 1 else ""
    print(f"\n  {feet:g} ft feedline, {power:g} W in{swr_note}")
    print(f"  Ascending order of loss. ARRL Vol 3 Table 23.4.\n")
    w = 13
    print("  " + " " * 10 + "".join(f"{BANDS[b] and b:>{w}}" for b in bands))
    print("  " + "-" * (10 + w * len(bands)))
    for c in cables:
        for label, fn in (("dB", lambda d, p: f"{d:.2f} dB"),
                          ("lost", lambda d, p: f"{pct_lost(d):.1f}%"),
                          ("watts", lambda d, p: f"{watts_out(d,p):.0f} of {p:g} W")):
            cells = ""
            for b in bands:
                d = total_loss(c, BANDS[b], feet, swr)
                cells += f"{fn(d, power):>{w}}"
            name = c if label == "dB" else ""
            print(f"  {name:<10}{cells}" + (f"   <- {label}" if label != "dB" else ""))
        print()

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--feet", type=float, default=50, help="feedline length (default 50)")
    ap.add_argument("--power", type=float, default=100, help="transmitter output W (default 100)")
    ap.add_argument("--swr", type=float, default=1.0, help="SWR at the antenna (default 1.0)")
    ap.add_argument("--cable", action="append", choices=list(CABLES),
                    help="restrict to one cable; repeatable")
    ap.add_argument("--bands", nargs="+", choices=list(BANDS), default=DEFAULT_BANDS)
    ap.add_argument("--cross-check", action="store_true",
                    help="compare ARRL data against the RSGB fit")
    ap.add_argument("--length-advice", action="store_true",
                    help="common-mode resonance analysis of feedline length")
    a = ap.parse_args()

    if a.cross_check:
        print("\n  ARRL Vol 3 Table 23.4 vs a fit to the RSGB 1985 RG-series table")
        print("  (RSGB fitted on its own 10 and 100 MHz points only)\n")
        print(f"    {'Band':<7}{'ARRL RG-58':>12}{'RSGB fit':>11}{'diff':>8}")
        for b in DEFAULT_BANDS:
            f = BANDS[b]
            arrl = matched_loss("RG-58", f, 100)
            rsgb = rsgb_alpha("RG-58C/U", f)
            print(f"    {b:<7}{arrl:>9.2f} dB{rsgb:>9.2f} dB{(rsgb-arrl)/arrl*100:>7.1f}%")
        print()
        return

    if a.length_advice:
        print("\n  COMMON-MODE resonance. This is about the OUTSIDE of the shield,")
        print("  which is in air -- free-space wavelength, no velocity factor.\n")
        print(f"    {'Band':<7}" + "".join(f"{'λ/2 x'+str(k):>9}" for k in (1,2,3,4)))
        for b in a.bands:
            lam = 983.6 / BANDS[b]
            print(f"    {b:<7}" + "".join(f"{lam/2*k:>9.1f}" for k in (1,2,3,4)))
        print("\n  Common lengths:\n")
        for L in (10,15,20,25,30,35,40,45,50,55,60,75,100):
            m = cm_margin(L, a.bands); nb, nf = cm_nearest(L, a.bands)
            tag = "near resonance" if m < 10 else ("ok" if m < 20 else "clear")
            print(f"    {L:>4} ft   nearest {nb} {nf:6.1f} ft   {m:5.1f}% away   {tag}")
        print("\n  Best in 25-60 ft:\n")
        for m, L in best_lengths(25, 60, a.bands):
            print(f"    {L:5.1f} ft   worst case {m:4.1f}% from any λ/2 multiple")
        print("\n  NOTE: with an effective choke (K9YC's 5 kΩ) this is a third-order")
        print("  effect. Choke quality first, length-for-loss second, this third.\n")
        return

    chart(a.cable or list(CABLES), a.bands, a.feet, a.power, a.swr)
    print("  The cheapest fix is not a heavier cable. It is a shorter run:")
    for c in ("RG-58", "LMR-400"):
        d25 = matched_loss(c, BANDS["20m"], 25)
        d50 = matched_loss(c, BANDS["20m"], 50)
        print(f"    {c:<9} 25 ft on 20 m = {d25:.2f} dB   |   50 ft = {d50:.2f} dB")
    print()

if __name__ == "__main__":
    main()
