#!/usr/bin/env python3
"""D1 / D5 (docs/project-mandate.md): does straight-line interpolation over tools/sweep_table.json hold the mandate's
tolerances? Reads only that file.

Method: along one axis at a time, every interior node is left out and predicted from its two neighbours (all other axes
equal), and the prediction is compared with the row that was left out. This DOUBLES the spacing the designer will
really interpolate over, so it is an upper bound on the error in use.

    .venv/bin/python tools/check_sweep_table.py            # report
    .venv/bin/python tools/check_sweep_table.py --strict   # exit 1 if any axis and quantity is outside tolerance

Not in the gate yet: on the present grid the radial-length axis is outside tolerance, which is the reason for the
re-run's extra lengths (mandate section 7a). It goes into the gate, with its proof of bite, when the re-run is in.
"""
import argparse, collections, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
TOL = {"dx_mean": (0.25, "dB"), "dx_worst": (0.25, "dB"), "reg_mean": (0.25, "dB"), "reg_worst": (0.25, "dB"),
       "whip_ft": (1.0, "%"), "R": (3.0, "ohm"), "swr": (0.2, "")}      # mandate section 2 (owner, 2026-11-14)
KEYS = ("band", "f_mhz", "soil", "n", "layout", "feed_ft", "tip_ft", "radial_factor", "eps_r")
LN_SIGMA = None


def load(path):
    t = json.load(open(path)); c = t["columns"]; n = t["meta"]["rows"]
    return t, [{k: c[k][i] for k in c} for i in range(n)]


def err(q, pred, truth):
    return 100.0 * (pred - truth) / truth if q == "whip_ft" else pred - truth


def loo(rows, axis, coord, where=lambda r: True):
    """{quantity: [errors]} for every interior node of `axis`, predicted from its neighbours along `coord`."""
    g = collections.defaultdict(list)
    for r in rows:
        if where(r):
            g[tuple(r[k] for k in KEYS if k != axis)].append(r)
    out = collections.defaultdict(list)
    for v in g.values():
        v = sorted(v, key=coord)
        for lo, mid, hi in zip(v, v[1:], v[2:]):
            x0, x1, x2 = coord(lo), coord(mid), coord(hi)
            if not x0 < x1 < x2:
                continue
            t = (x1 - x0) / (x2 - x0)
            for q in TOL:
                out[q].append(err(q, lo[q] + t * (hi[q] - lo[q]), mid[q]))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--strict", action="store_true")
    ap.add_argument("--table", default=os.path.join(HERE, "sweep_table.json")); a = ap.parse_args()
    t, rows = load(a.table)
    sig = {k: math.log(v[0]) for k, v in t["meta"]["soils"].items()}
    flat = lambda r: r["tip_ft"] is None
    tests = [("feed height, flat radials", "feed_ft", lambda r: r["feed_ft"], flat),
             ("radial length", "radial_factor", lambda r: r["radial_ft"], lambda r: True),
             ("radial tip height (slope)", "tip_ft", lambda r: r["feed_ft"] if r["tip_ft"] is None else r["tip_ft"], lambda r: True),
             ("soil, in log conductivity", "soil", lambda r: sig[r["soil"]], lambda r: True),
             ("insulation eps_r", "eps_r", lambda r: r["eps_r"], lambda r: True)]
    print(f"{t['meta']['rows']} rows, scoring pass {t['meta']['scoring_pass']}, engine {t['meta']['engine_code_hash'][:8]}")
    print("Left-out node predicted from its two neighbours (double the real spacing). rms / 95 % / max, and the share within tolerance.\n")
    bad = []
    for name, axis, coord, where in tests:
        e = loo(rows, axis, coord, where)
        n = len(next(iter(e.values()), []))
        print(f"{name}  ({n} left-out nodes)")
        for q, (tol, unit) in TOL.items():
            v = sorted(abs(x) for x in e[q])
            if not v:
                continue
            rms = math.sqrt(sum(x * x for x in v) / len(v)); p95 = v[min(len(v) - 1, int(0.95 * len(v)))]
            ok = sum(x <= tol for x in v)
            flag = "ok" if v[-1] <= tol else "OUTSIDE"
            if v[-1] > tol:
                bad.append((name, q))
            print(f"    {q:9} {rms:6.3f} / {p95:6.3f} / {v[-1]:6.3f} {unit:3}  tolerance {tol:g}: {ok} of {len(v)} within  {flag}")
        print()
    print("Soil has three nodes, so its one left-out node (average) is predicted across the whole poor-to-good span; the soil pilot")
    print("(docs/audit/2026-11-14-soil-pilot.md) is the test at real spacing.")
    if bad:
        print(f"\nOUTSIDE TOLERANCE on {len(bad)} axis-quantity pairs: " + "; ".join(f"{a} / {q}" for a, q in bad))
        if a.strict:
            raise SystemExit(1)
    else:
        print("\nEvery axis and quantity is within tolerance at double spacing.")


if __name__ == "__main__":
    main()
