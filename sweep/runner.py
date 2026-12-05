#!/usr/bin/env python3
"""Modelling sweep runner (sweep/PLAN.md, revision 2).

    .venv/bin/python sweep/runner.py --dry-run                     # expand + log skips only
    .venv/bin/python sweep/runner.py --bands "80 m,40 m,20 m,10 m,6 m" --modes CW \
        --soils avg,poor                                           # the pilot
    .venv/bin/python sweep/runner.py                               # full grid (NOT before review)

Refuses to run unless tools/pynec_pin.py reports the FIXED Sommerfeld ground, in
the parent AND in every worker. Resumable and idempotent: a configuration whose
cache key (store.cache_key) is already in results.sqlite is not re-run; Ctrl-C
loses at most the configurations in flight. Each worker builds one nec_context
per NEC call.
"""
import argparse
import json
import multiprocessing as mp
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import models as M          # noqa: E402
import options as O         # noqa: E402
import store as S           # noqa: E402

SEG_FT = 0.5
_CANARY = None


def pin_or_die():
    import pynec_pin
    r = pynec_pin.canary_resistance()
    if abs(r - pynec_pin.CANARY_FIXED) > pynec_pin.TOL:
        raise SystemExit(f"REFUSING to run: PyNEC canary R = {r:.4f}, not the FIXED "
                         f"{pynec_pin.CANARY_FIXED}. See tools/pynec_pin.py.")
    return r


def _worker_init():
    global _CANARY
    _CANARY = pin_or_die()


def _sym_job(args):
    f, n, seg = args
    return args, M.solve_symmetric(f, n, eps_r=O.BASE_EPS_R, seg_ft=seg)


def _cfg_job(args):
    key, cfg, seg = args
    import compute
    try:
        res = compute.run_config(cfg, seg_ft=seg)
    except Exception as e:                                   # recorded, never silent
        res = {"status": f"error: {type(e).__name__}: {e}", "solver_status": "error",
               "ops": [], "imp": [], "runtime_s": 0.0}
    return key, cfg, res


def whip_table():
    return {"dia_mm": list(M.WHIP_DIA_MM), "sec_in": M.WHIP_SEC_IN, "collapse": "from_top",
            "mo3": [M.MO3_IN, M.MO3_R], "coil": [M.COIL_IN, M.COIL_R, M.COIL_C_PF],
            "ul1015": list(M.UL1015), "r18": M.R18}


def sym_lengths(con, pool, opts, bands, modes, seg, chash):
    """Solve (or fetch) the symmetric length for every unloaded band x n needed."""
    need = []
    for b in opts["bands"]:
        if b["in_scope"] != "Y" or b["loaded"] == "Y":
            continue
        if bands and b["band"] not in bands:
            continue
        if modes and not any(b["mode"].startswith(m) for m in modes):
            continue
        for n in O.values(opts, "radial_count", b["band"], False):
            need.append((float(b["freq_mhz"]), int(n), seg))
    have = {}
    todo = []
    for f, n, s in need:
        k = f"{f}|{n}|{O.BASE_EPS_R}|{s}|{chash}"
        row = con.execute("SELECT length_ft FROM sym WHERE key=?", (k,)).fetchone()
        if row:
            have[(f, n)] = row[0]
        else:
            todo.append((f, n, s))
    for (f, n, s), L in pool.imap_unordered(_sym_job, todo):
        k = f"{f}|{n}|{O.BASE_EPS_R}|{s}|{chash}"
        con.execute("INSERT OR REPLACE INTO sym VALUES (?,?,?,?,?,?,?,?,?)",
                    (k, "", "", f, n, O.BASE_EPS_R, s, L, chash))
        have[(f, n)] = L
    con.commit()
    return lambda brow, n: have.get((float(brow["freq_mhz"]), int(n)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bands", default="")
    ap.add_argument("--modes", default="")
    ap.add_argument("--soils", default="")
    ap.add_argument("--workers", type=int, default=22)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--db", default=S.DB)
    a = ap.parse_args()
    bands = [s.strip() for s in a.bands.split(",") if s.strip()]
    modes = [s.strip() for s in a.modes.split(",") if s.strip()]
    soils = [s.strip() for s in a.soils.split(",") if s.strip()]

    canary = pin_or_die()
    print(f"PyNEC FIXED (canary {canary:.4f} ohm)")
    opts = O.read()
    offsets = [float(v) for v in O.values(opts, "whip_offset_pct", "20 m", False)]
    chash = S.code_hash()
    con = S.connect(a.db)
    con.execute("INSERT OR REPLACE INTO meta VALUES ('code_hash', ?)", (chash,))
    con.execute("INSERT OR REPLACE INTO meta VALUES ('canary_R', ?)", (f"{canary:.4f}",))
    con.commit()
    run_id = uuid.uuid4().hex[:8]
    t0 = time.time()
    with mp.Pool(a.workers, initializer=_worker_init) as pool:
        sym = sym_lengths(con, pool, opts, bands, modes, SEG_FT, chash)
        configs, skipped = O.expand(opts, sym, bands or None, modes or None, soils or None)
        con.executemany("INSERT INTO skipped(run_id, band, mode, combo_json, reason) VALUES (?,?,?,?,?)",
                        [(run_id, s["band"], s["mode"], json.dumps(s), s["reason"]) for s in skipped])
        con.commit()
        wt, tol = whip_table(), M.TOL
        jobs, seen = [], set()
        for cfg in configs:
            cfg["offsets_pct"] = offsets
            cfg["agt_tol_db"] = float(opts["scoring"].get("agt_tolerance_dB", 1.0))
            key = S.cache_key(cfg, SEG_FT, canary, chash, wt, tol)
            if key in seen:
                continue
            seen.add(key)
            jobs.append((key, cfg, SEG_FT))
        done = S.done_keys(con)
        todo = [j for j in jobs if j[0] not in done]
        if a.limit:
            todo = todo[:a.limit]
        print(f"expanded {len(configs)} configurations ({len(jobs)} unique), skipped {len(skipped)} "
              f"combinations (logged, run {run_id}); {len(jobs) - len(todo)} already in the database; "
              f"{len(todo)} to run. sym solve {time.time() - t0:.1f} s")
        if a.dry_run:
            from collections import Counter
            for (r, c) in Counter((s["reason"].split(" (")[0], s["band"]) for s in skipped).most_common():
                print(f"  skip {c:5d}  {r[1]:<6} {r[0]}")
            return
        t1, k = time.time(), 0
        for key, cfg, res in pool.imap_unordered(_cfg_job, todo, chunksize=1):
            S.write_result(con, key, cfg, SEG_FT, chash, canary, res)
            if res["status"] != "ok":        # unsolvable rows are logged with their reason too
                con.execute("INSERT INTO skipped(run_id, band, mode, combo_json, reason) VALUES (?,?,?,?,?)",
                            (run_id, cfg["band"], cfg["mode"], json.dumps(cfg),
                             f"solver: {res['status']} ({res['solver_status']})"))
            k += 1
            if k % 50 == 0 or k == len(todo):
                con.commit()
                el = time.time() - t1
                print(f"  {k}/{len(todo)}  {el:.0f} s  ({el / k * len(todo) - el:.0f} s to go)", flush=True)
        con.commit()
    wall = time.time() - t1
    cpu = con.execute("SELECT SUM(runtime_s) FROM config WHERE code_hash=?", (chash,)).fetchone()[0]
    con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)",
                (f"run_{run_id}", json.dumps({"wall_s": wall, "n": len(todo), "workers": a.workers,
                                              "bands": bands, "modes": modes, "soils": soils})))
    con.commit()
    print(f"done: {len(todo)} configurations in {wall:.0f} s wall; {cpu or 0:.0f} CPU-s in the database "
          f"for this code version")


if __name__ == "__main__":
    main()
