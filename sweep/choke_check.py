#!/usr/bin/env python3
"""Choke-check subset (code review F3; options.xlsx Station 'choke_check').

The main grid already models the coax shield with the central K9YC choke (series R_S from K9YC
Table 2, 13 t RG-400 on #31 2.4 in; models.choke_z), 25 ft of coax, radio end grounded. This
subset re-runs a set of geometries with R_S = 1 kOhm, 2 kOhm, no choke (shield connected straight
to the radials), the IDEAL choke (no shield in the model, the pilot's assumption), the radio end
open and 66 ft of coax, so the grid row of the same geometry is the comparison point.

Subset (round 2): every radial length on 80/60/40 m (MO-3 and base loading, coil Q 47 / Q
scenarios); 20/17/15/10 m at 1.00 x sym (10 m also 5/8 wave); n = 2, 3 and 4; feed 5, 8 and 12 ft;
flat; three soils; CW (60 m: band rows); eps_r 3.5. Variants: R_S 1 and 2 kOhm, no choke and the
ideal choke at 25 ft grounded; the K9YC choke and no choke at 25 ft open and at 66 ft grounded and
open (66 ft ~ lambda/4 on 80 m). Stored as config kind 'choke_check', with choke dissipation and
common-mode current/voltage at 100 W into the feed.

    .venv/bin/python sweep/choke_check.py          # run (resumable), then: score.py, analyse
"""
import json
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import models as M
import options as O
import runner as RN
import store as S

# (choke R_S, coax length ft, radio end). None = ideal (no shield), 0 = no choke, 'k9yc' = Table 2.
# The grid itself is ('k9yc', 25, 'ground').
VARIANTS = ((None, 25.0, "ground"), (1000.0, 25.0, "ground"), (2000.0, 25.0, "ground"), (0.0, 25.0, "ground"),
            ("k9yc", 25.0, "open"), (0.0, 25.0, "open"),
            ("k9yc", 66.0, "ground"), (0.0, 66.0, "ground"), ("k9yc", 66.0, "open"), (0.0, 66.0, "open"))


def subset(opts, sym):
    # Every band in scope (2026-11-15: 30, 12 and 6 m added; the 13-turn choke is ASSUMED on 6 m), one radial and the
    # 90-degree pair as well as the even layouts: the choke matters most where the radials are lopsided.
    cfgs, _ = O.expand(opts, sym, None, ["CW", "band"], None)
    out = []
    for c in cfgs:
        if c["feed_ft"] not in (5.0, 8.0, 12.0) or c["tip_ft"] is not None:
            continue
        if c["eps_r"] != 3.5:
            continue
        if c["loaded"]:
            if c["coil_Q"] not in (47.0, None):
                continue
        elif c["radial_length"] != "1.00 x sym" or c["whip_mode"] not in ("1/4", "5/8"):
            continue
        out.append(c)
    return out


def main():
    canary = RN.pin_or_die()
    opts = O.read()
    offsets = [float(v) for v in O.values(opts, "whip_offset_pct", "20 m", False)]
    chash = S.code_hash()
    con = S.connect()
    t0 = time.time()
    with mp.Pool(int(os.environ.get("SWEEP_WORKERS", 22)), initializer=RN._worker_init) as pool:
        sym = RN.sym_lengths(con, pool, opts, [], [], RN.SEG_FT, chash)
        base = subset(opts, sym)
        jobs = []
        for c in base:
            for ch, cft, end in VARIANTS:
                cc = dict(c, choke_ohm=ch, coax_ft=cft, radio_end=end, kind="choke_check", offsets_pct=offsets,
                          agt_tol_db=float(opts["scoring"].get("agt_tolerance_dB", 1.0)))
                jobs.append((S.cache_key(cc, RN.SEG_FT, canary, chash, RN.whip_table(), M.TOL), cc, RN.SEG_FT))
        done = S.done_keys(con)
        import limit
        todo = limit.limited([j for j in jobs if j[0] not in done])
        print(f"choke check: {len(base)} geometries x {len(VARIANTS)} variants = {len(jobs)}; {len(todo)} to run")
        for k, (key, cfg, res) in enumerate(pool.imap_unordered(RN._cfg_job, todo), 1):
            S.write_result(con, key, cfg, RN.SEG_FT, chash, canary, res)
            if k % 50 == 0 or k == len(todo):
                con.commit()
                print(f"  {k}/{len(todo)}  {time.time() - t0:.0f} s", flush=True)
        con.commit()
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
