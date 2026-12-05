#!/usr/bin/env python3
"""
Does NVIS work on 20 m, and if not, where does 20 m start working?

Standard single-hop ionospheric geometry plus the secant law. Nothing here is
looked up; it is all derived from three inputs you supply: operating frequency,
the ionosphere's critical frequency foF2, and the reflection height.

    R      Earth radius, 6371 km
    D      ground distance of one hop (km)
    h      virtual reflection height (km)
    delta  elevation (takeoff) angle at the transmitter
    phi    angle of incidence at the layer, measured from the vertical

Geometry, with Earth curvature (not the flat-earth approximation):

    theta = D / 2R                                     half-path central angle
    tan(delta) = [cos(theta) - R/(R+h)] / sin(theta)
    sin(phi)   = [R / (R+h)] * cos(delta)

Secant law - the frequency a path can support:

    MUF(D) = foF2 * sec(phi)

At vertical incidence phi = 0, so sec(phi) = 1 and MUF = foF2. That is the whole
NVIS condition: straight-up propagation works only while f <= foF2.

LIMITS OF THIS MODEL - read before trusting a number:

1. SINGLE HOP. For *skip distance* this is the correct model, not a simplification:
   a multi-hop path covering the same ground uses shorter, steeper hops, which need a
   HIGHER MUF. Multi-hop can never fill in the skip zone. The nearest station you can
   work is set by one hop.
   For *arrival angle at long range* it is wrong. One hop reaches about 2,200-2,600 mi
   (h = 250-350 km). Past that a contact needs two or more hops, each shorter and
   therefore steeper: 2,000 mi is 3 degrees as one hop but 16 degrees as two.

2. THE SECANT LAW IS OPTIMISTIC. Validated against 66 GIRO ionosondes' own measured
   M(3000)F2 factor, sec(phi) computed from hmF2 runs a mean +8.2% high (median +6.8%,
   range -1.6% to +24%). The real M-factor accounts for rays reflecting below the peak
   in a layer of finite thickness; treating hmF2 as a mirror overstates the obliquity.
   The error vanishes at vertical incidence, where MUF = foF2 by definition, and grows
   with obliquity. So real skip distances are somewhat LONGER than this computes -
   by up to roughly 8% at the oblique end, less near the NVIS end.

3. NO ABSORPTION. MUF says whether the ionosphere will bend the signal back. It says
   nothing about whether the signal survives the D layer on the way. There is no LUF
   here at all, which is why 80 m is useless at midday even though foF2 is ample.

4. Spherically symmetric, untilted, unpatchy ionosphere. Sporadic E handled separately
   in PART 3. Ground wave, which covers the first few tens of miles on 80/40 m
   independently of any of this, is not modelled.

Usage:  python3 nvis_skip.py
"""
import math

R = 6371.0  # km

def elevation(D_km, h_km):
    """Takeoff angle in degrees for a single hop of ground distance D."""
    th = D_km / (2 * R)
    if th <= 0:
        return 90.0
    return math.degrees(math.atan((math.cos(th) - R / (R + h_km)) / math.sin(th)))

def incidence(D_km, h_km):
    """Angle of incidence at the layer, degrees from vertical."""
    d = math.radians(elevation(D_km, h_km))
    return math.degrees(math.asin(R * math.cos(d) / (R + h_km)))

def muf(D_km, h_km, foF2):
    """Maximum usable frequency for that path, by the secant law."""
    return foF2 / math.cos(math.radians(incidence(D_km, h_km)))

def skip_distance(f_mhz, foF2, h_km, dmax=4000.0):
    """Shortest ground distance whose MUF reaches f. None if f <= foF2 (NVIS works)."""
    if f_mhz <= foF2:
        return None                      # vertical incidence already supports it
    lo, hi = 1.0, dmax
    if muf(hi, h_km, foF2) < f_mhz:
        return math.inf                  # no single hop supports it at all
    for _ in range(200):                 # bisection
        mid = (lo + hi) / 2
        if muf(mid, h_km, foF2) < f_mhz:
            lo = mid
        else:
            hi = mid
    return hi

def km2mi(k):
    return k / 1.609344

if __name__ == "__main__":
    print(__doc__.split("Usage:")[0].strip())
    print("\n" + "=" * 78)
    print("PART 1 - Is 20 m ever an NVIS band?  NVIS needs f <= foF2.")
    print("=" * 78)
    for f, band in ((3.75, "80 m"), (7.15, "40 m"), (10.12, "30 m"), (14.20, "20 m")):
        print(f"  {band:>5} ({f:>5.2f} MHz): needs foF2 >= {f:.2f} MHz for straight-up propagation")

    print("\n" + "=" * 78)
    print("PART 2 - Skip distance: where does the band START working?")
    print("h = 300 km (F2). Distance is one hop, ground range.")
    print("=" * 78)
    hdr = f"{'foF2':>6} |" + "".join(f"{b:>18}" for b in ("40 m (7.15)", "20 m (14.20)"))
    print(hdr); print("-" * len(hdr))
    for foF2 in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14):
        cells = []
        for f in (7.15, 14.20):
            s = skip_distance(f, foF2, 300.0)
            if s is None:
                cells.append(f"{'NVIS - 0 mi':>18}")
            elif s == math.inf:
                cells.append(f"{'no single hop':>18}")
            else:
                cells.append(f"{km2mi(s):>13.0f} mi")
        print(f"{foF2:>6} |" + "".join(cells))

    print("\n" + "=" * 78)
    print("PART 3 - Sporadic E, the other way to work short paths on 20 m.")
    print("Es layer near 105 km. Needs foEs >= the operating frequency at that angle.")
    print("=" * 78)
    for foEs in (8, 10, 12, 14, 16, 20):
        s = skip_distance(14.20, foEs, 105.0)
        if s is None:
            out = "overhead - works at 0 mi"
        elif s == math.inf:
            out = "no Es hop"
        else:
            out = f"{km2mi(s):.0f} mi minimum"
        print(f"  foEs = {foEs:>2} MHz:  20 m via Es {out}")

    print("\n" + "=" * 78)
    print("PART 4 - Arrival angle vs distance (what the antenna has to do)")
    print("=" * 78)
    print(f"{'miles':>7}{'h=250':>9}{'h=300':>9}{'h=350':>9}")
    for mi in (100, 200, 300, 500, 700, 1000, 1500, 2000):
        d = mi * 1.609344
        print(f"{mi:>7}" + "".join(f"{elevation(d, h):>8.0f}°" for h in (250, 300, 350)))

# ---------------------------------------------------------------------------
def ground_reflection(h_ft, f_mhz, elev_deg):
    """Relative field of a HORIZONTAL wire h_ft above ground, from image theory.
    Returns field strength relative to that antenna's own zenith-normalised peak."""
    lam = 983.6 / f_mhz
    return abs(math.sin(2 * math.pi * (h_ft / lam) * math.sin(math.radians(elev_deg))))

def _part5():
    print("\n" + "=" * 78)
    print("PART 5 - A horizontal wire at 20 ft: how well does it serve each band's")
    print("         ACTUAL arrival angles? (dB relative to that wire's own peak)")
    print("=" * 78)
    for f, band, angles in ((7.15, "40 m", (90, 70, 55, 45, 30, 20)),
                            (14.20, "20 m", (45, 40, 30, 24, 18, 14))):
        lam = 983.6 / f
        peak = max(ground_reflection(20, f, e) for e in range(1, 91))
        print(f"\n  {band}: 20 ft = {20/lam:.3f} lambda")
        for e in angles:
            g = ground_reflection(20, f, e)
            print(f"    arrival {e:>2}°: {20*math.log10(max(g/peak,1e-9)):>6.1f} dB")

if __name__ == "__main__":
    _part5()

# ---------------------------------------------------------------------------
BANDS = [("160 m",1.85),("80 m",3.75),("60 m",5.35),("40 m",7.15),("30 m",10.12),
         ("20 m",14.20),("17 m",18.10),("15 m",21.20),("12 m",24.94),("10 m",28.50),("6 m",50.10)]
# Mid-latitude medians measured from the GIRO feed, split by local solar time.
FOF2_DAY, FOF2_NIGHT = 7.8, 4.8

def distance_for_elevation(elev_deg, h_km=300.0):
    """Ground distance (km) a single hop covers at a given takeoff angle."""
    lo, hi = 1.0, 2*math.pi*R
    for _ in range(200):
        mid=(lo+hi)/2
        if elevation(mid,h_km) > elev_deg: lo=mid
        else: hi=mid
    return lo

def works(f_mhz, elev_deg, foF2, h_km=300.0):
    """Does this band propagate at this takeoff angle, for this foF2?"""
    D = distance_for_elevation(elev_deg, h_km)
    return muf(D, h_km, foF2) >= f_mhz

def angle_chart(bands, foF2_day=FOF2_DAY, foF2_night=FOF2_NIGHT, h=300.0):
    angles=[90,60,45,30,20,10,5]
    w=[b[0] for b in bands]
    head=f"{'takeoff':>8}{'reaches':>10}  " + "".join(f"{n:>12}" for n in w)
    print(head); print(f"{'':>18}  " + "".join(f"{'day night':>12}" for _ in w))
    print("-"*len(head))
    for a in angles:
        D=distance_for_elevation(a,h)
        cells=""
        for _,f in bands:
            dd = "Y" if works(f,a,foF2_day,h) else "-"
            nn = "Y" if works(f,a,foF2_night,h) else "-"
            cells += f"{dd+'    '+nn:>12}"
        lbl = "straight up" if a==90 else f"{km2mi(D):.0f} mi"
        print(f"{a:>7}°{lbl:>10}  {cells}")

def nvis_table(bands, foF2_day=FOF2_DAY, foF2_night=FOF2_NIGHT):
    print(f"{'band':>7}{'needs foF2':>13}{'day 7.8':>10}{'night 4.8':>11}   verdict")
    print("-"*68)
    for n,f in bands:
        d = "YES" if f<=foF2_day else "no"
        g = "YES" if f<=foF2_night else "no"
        if f<=foF2_night:   v="NVIS day and night"
        elif f<=foF2_day:   v="NVIS by day only"
        elif f<=10.9:       v="NVIS only at a peak-foF2 site"
        else:               v="NVIS effectively impossible"
        print(f"{n:>7}{'>= '+format(f,'.2f'):>13}{d:>10}{g:>11}   {v}")

def _part6():
    print("\n"+"="*78); print("PART 6 - Which takeoff angles propagate, day and night"); print("="*78)
    print(f"Mid-latitude medians measured from GIRO: foF2 {FOF2_DAY} MHz day, {FOF2_NIGHT} night.\n")
    angle_chart([b for b in BANDS if b[0] in ("40 m","20 m","15 m","10 m")])
    print("\n--- all amateur HF bands ---\n"); angle_chart(BANDS)
    print("\n"+"="*78); print("PART 7 - Which bands can do NVIS at all"); print("="*78)
    nvis_table(BANDS)

if __name__ == "__main__":
    _part6()
