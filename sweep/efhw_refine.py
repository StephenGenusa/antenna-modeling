#!/usr/bin/env python3
"""EFHW segment refinement for D4 (docs/project-mandate.md; docs/audit/2026-11-16-data-to-designer.md §1): set-ups of
the main matrix whose quotable gain moves by more than the mandate's 0.25 dB between their two finest segment grids
(tools/efhw_table.py conv_dB) are run again at half the finest grid, and again, until the last two grids agree within
0.25 dB or the segment reaches FLOOR_FT.

Each new row is the stored row's own model (rebuilt from its inputs_json, checked against its stored key) with only
seg_ft changed, written by efhw_run.run into sweep/efhw_matrix.sqlite under the same label, so efhw_report.Data sees it
as one more grid of the series. No open-end twins are run: the gain rule takes its correction from the twin at the
reporting grid, as it already does for the finer printed grid.

    .venv/bin/python sweep/efhw_refine.py --dry-run
    SWEEP_WORKERS=2 .venv/bin/python sweep/efhw_refine.py        # resumable
"""
import argparse
import json
import os
import sqlite3
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import efhw_models as E      # noqa: E402
import efhw_report as ER     # noqa: E402
import efhw_run as R         # noqa: E402

DB = os.path.join(HERE, "efhw_matrix.sqlite")
TOL_DB = 0.50
FLOOR_FT = 1 / 32
GAINS = ("dx_mean", "dx_worst", "reg_mean", "reg_worst")


def rebuild(d):
    d = dict(d)
    for k in ("soil", "insul"):
        if d.get(k) is not None:
            d[k] = tuple(d[k])
    if isinstance(d.get("choke_rs"), list):
        d["choke_rs"] = tuple(d["choke_rs"])
    return E.EFHW(**d)


def move(by):
    g = sorted(by)
    if len(g) < 2:
        return None
    a, b = by[g[0]], by[g[1]]
    m = [abs(a[q] - b[q]) for q in GAINS if a.get(q) is not None and b.get(q) is not None]
    return max(m) if m else None


def todo(con):
    """[(label, finest grid, inputs_json at it, stored key)] still unconverged and quotable, above the floor."""
    D = ER.Data(con)
    out = []
    for base, by in D.rows.items():
        mv = move(by)
        if mv is None or mv <= TOL_DB:
            continue
        if all(D.gain(base, q) is None for q in GAINS):
            continue                                   # not quotable for another reason (AGT, budget): refining won't change it
        g = min(by)
        if g / 2 < FLOOR_FT - 1e-12:
            continue
        key, inp = con.execute("select key, inputs_json from run where label=? and seg_ft=? and status='ok'", (base, g)).fetchone()
        out.append((base, g, inp, key))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    con = sqlite3.connect(DB, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=60000")
    level = 0
    while True:
        level += 1
        t = todo(con)
        by_seg = {}
        for _, g, _, _ in t:
            by_seg[g / 2] = by_seg.get(g / 2, 0) + 1
        print(f"level {level}: {len(t)} set-ups to refine; new grids {dict(sorted(by_seg.items()))}", flush=True)
        if not t or a.dry_run:
            break
        jobs = []
        for base, g, inp, key in t:
            e = rebuild(json.loads(inp))
            if R.key_of("row", e) != key:
                raise SystemExit(f"{base}: the rebuilt model's key differs from the stored one; not refining")
            jobs.append(("row", base, replace(e, seg_ft=g / 2)))
        t0 = time.time()
        n = R.run(jobs, con)
        print(f"  level {level}: {n} rows in {time.time() - t0:.0f} s", flush=True)
        if n == 0:
            print("  nothing new was stored (every job failed or was already there); stopping", flush=True)
            break
    con.close()


if __name__ == "__main__":
    main()
