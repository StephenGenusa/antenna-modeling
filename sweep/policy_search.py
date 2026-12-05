#!/usr/bin/env python3
"""Station 'kit' search over one scoring pass: the fewest things to carry that stay tied with
the best on most bands.

A kit fixes what is CARRIED: the number of radials n (opposed / even layout), the radial wire
(segment stacks: any 0.85/1.00/1.15 x sym cut on 30-6 m, plus, on 80/60/40 m, one extension length:
stack / 35 / 50 ft, or 69.3 ft lambda/4 for 4 radials on 80 m), the loading hardware (MO-3 + coil,
or the coil alone at the feed), and whether the 5/8-wave feed coil is used on 12/10/6 m.
SETTINGS stay free per band (they cost nothing to carry): feed height (support permitting, capped
by --max-feed), tip height (flat only unless --slope), whip mode, and the 5/8 wave's feed height.

For each band the kit's best setting is the one with the smallest WORST shortfall from the band's
best over every mode x soil x coil-Q group (rank dB, DX 5-20 deg, worst azimuth).

    .venv/bin/python sweep/policy_search.py [--max-feed 8] [--slope]
"""
import argparse
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyse as A
import store as S

STACK = "24.25 ft (stack)"
EXT = {"stack": STACK, "35": "35 ft", "50": "50 ft", "q": "1.00 x sym (lambda/4)"}


def table(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["band"], r["mode"], r["soil"], r["q"])].append(r)
    best = {g: max(v, key=lambda r: r["rank"])["rank"] for g, v in groups.items()}
    by = defaultdict(dict)
    meta = {}
    for g, v in groups.items():
        for r in v:
            k = A.key(r)
            by[g[0]][(k,) + g[1:]] = best[g] - r["rank"]
            meta[(g[0], k)] = r
    scen = defaultdict(set)
    for g in groups:
        scen[g[0]].add(g[1:])
    return by, scen, meta


def band_choice(by, scen, band, ok):
    """Smallest worst-case shortfall among geometry keys accepted by ok(key)."""
    keys = {k for (k, m, s, q) in by[band] if ok(k)}
    best = None
    for k in keys:
        ds = [by[band].get((k,) + sc) for sc in scen[band]]
        if any(d is None for d in ds):
            continue
        w = max(ds)
        if best is None or w < best[0]:
            best = (w, k, sum(d <= 0.5 for d in ds), len(ds), sum(ds) / len(ds))
    return best


def kit(by, scen, n, ext, loading, five8, max_feed, slope):
    # key = (n, feed, tip, radial_length, whip_mode, eps_r, layout, loading)
    per = {}
    for band in sorted(by, key=A.BAND_ORDER.index):
        def ok(k, band=band):
            if k[0] != n or k[6] != "even" or k[1] > max_feed:
                return False
            if k[2] is not None and not slope:
                return False
            if band in A.LOADED:
                L = EXT[ext[band]] if isinstance(ext, dict) else EXT[ext]
                return k[3] == L and k[7] == loading
            # radials are segment stacks: any 0.85/1.00/1.15 x sym cut point is the same wire,
            # except 1.15 x sym on 30 m (27.9 ft), which needs the extension
            if band == "30 m" and k[3] == "1.15 x sym" and (ext if isinstance(ext, str) else "50") == "stack":
                return False
            if k[4] == "5/8" and not five8:
                return False
            return True
        per[band] = band_choice(by, scen, band, ok)
    return per


def wire(n, ext):
    lens = {"stack": 24.25, "35": 35.0, "50": 50.0, "q": 69.3}
    longest = max(lens[v] for v in (ext.values() if isinstance(ext, dict) else [ext]))
    return n * max(24.25, longest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-feed", type=float, default=12.0)
    ap.add_argument("--slope", action="store_true")
    ap.add_argument("--pass", dest="pid", type=int)
    a = ap.parse_args()
    con = S.connect()
    pid = a.pid or con.execute("SELECT MAX(id) FROM scoring_pass").fetchone()[0]
    rows = A.load(con, pid)
    by, scen, meta = table(rows)
    res = []
    for n in (2, 3, 4):
        for ext in ("stack", "35", "50", {"80 m": "q", "60 m": "50", "40 m": "50"}):
            if isinstance(ext, dict) and n != 4:
                continue
            for loading in ("mo3", "base"):
                for five8 in (False, True):
                    per = kit(by, scen, n, ext, loading, five8, a.max_feed, a.slope)
                    if any(v is None for v in per.values()):
                        continue
                    tied = sum(v[0] <= 0.5 for v in per.values())
                    res.append((-tied, wire(n, ext), max(v[0] for v in per.values()), n, ext, loading, five8, per))
    res.sort(key=lambda t: (t[0], t[1], t[2]))
    print(f"KIT SEARCH (pass {pid}): feed <= {a.max_feed:g} ft, {'sloped tips allowed' if a.slope else 'flat radials only'}")
    print("per band: worst shortfall over every mode x soil x Q (dB) [groups tied / all] at the best setting\n")
    for nt, w, worst, n, ext, loading, five8, per in res[:16]:
        e = ext if isinstance(ext, str) else "80 m lambda/4, 60/40 m 50 ft"
        print(f"n={n} loaded radials {e} ({'MO-3' if loading == 'mo3' else 'coil at feed'}), "
              f"{'5/8 wave on 12/10/6 m' if five8 else 'lambda/4 only'}: tied on {-nt}/{len(per)} bands, "
              f"worst {worst:.1f} dB, wire {w:.0f} ft")
        print("   " + " | ".join(f"{b}: {v[0]:.1f} fp{v[1][1]:g}{'' if v[1][2] is None else ' t%g' % v[1][2]}"
                                 f"{' 5/8' if v[1][4] == '5/8' else (' 3/4' if v[1][4] == '3/4' else '')} "
                                 f"({v[2]}/{v[3]})" for b, v in per.items()))


if __name__ == "__main__":
    main()
