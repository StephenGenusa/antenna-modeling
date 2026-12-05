#!/usr/bin/env python3
"""Fill the radial anti-resonance on the loaded bands (owner, 2026-11-16; RF review in
docs/audit/2026-11-16-data-to-designer.md §5): with one or two radials the feed R climbs toward the radial's
anti-resonance and no interpolation over the main grid's 4 ft radial steps and four soils holds 3 ohm.

Adds, as ordinary grid rows of sweep/results.sqlite (same engine, same config fields as sweep/runner.py, so they join
the main grid and tools/sweep_table_loaded.py picks them up):
  40 m   n = 1, 2 even, 2 at 90 deg; radial 38 to 50 ft every 2 ft (new: 40, 44, 48 ft); the four main soils plus two
         between poor and average, at the thirds in log conductivity with permittivity in log too, as "mid" was placed
         between average and good: pa1 0.00171 S/m eps 6.88, pa2 0.00292 S/m eps 9.45
  60 m   n = 1, 2 even, 2 at 90 deg; radial 48 ft (between 46 and 50); the four main soils
Every feed height and tip height of the main grid, both loadings (MO-3 at coil Q 47, base), eps_r 3.5, both
frequencies of each band. options.py and options.xlsx are not changed (options.py is in the engine hash); the extra
values are added to the options in memory here.

Presets (--preset, PRESETS below): pole40 (the above, the default), soil (pa1/pa2 on the full-size quarter wave),
five8 (6 m 5/8 wave, n <= 2: radial factors and tips between the grid's), 2026-11-17, for D5 (owner's 99 % criterion),
and d5b (the second round where the left-out test still missed: see _d5b).

    .venv/bin/python sweep/pole_fill.py [--preset P] --dry-run     # count
    .venv/bin/python sweep/pole_fill.py [--preset P] --workers 2   # run (resumable); then sweep/score_fill.py
"""
import argparse
import copy
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import models as M          # noqa: E402
import options as O         # noqa: E402
import runner as RN         # noqa: E402
import store as S           # noqa: E402

MAIN_SOILS = ("poor", "avg", "mid", "good")
NEW_SOILS = ("pa1 0.00171/6.88", "pa2 0.00292/9.45")


def _add(o, variable, template, values):
    tmpl = next(r for r in o["geometry"] if r["variable"] == variable and str(r["value"]) == template)
    o["geometry"] += [dict(tmpl, value=v) for v in values]


def _pole40(c):
    if not c["loaded"] or c["eps_r"] != 3.5 or c["coil_Q"] not in (47.0, None) or c["n"] > 2:
        return False
    if c["radial_kind"] != "fixed":
        return False
    L = c["radial_factor"]
    if c["band"] == "40 m":
        return 38.0 <= L <= 50.0 and (L in (40.0, 44.0, 48.0) or c["soil_name"] not in MAIN_SOILS)
    if c["band"] == "60 m":
        return L == 48.0 and c["soil_name"] in MAIN_SOILS
    return False


def _soil(c):
    return not c["loaded"] and c["whip_mode"] == "1/4" and c["eps_r"] == 3.5 and c["soil_name"] not in MAIN_SOILS


NEW_FACTORS = ("0.8875 x sym", "0.9625 x sym", "1.0375 x sym", "1.1125 x sym")
NEW_TIPS = (2.5, 3.5, 4.5, 5.5)


def _five8(c):
    if c["loaded"] or c["whip_mode"] != "5/8" or c["band"] != "6 m" or c["n"] > 2 or c["eps_r"] != 3.5:
        return False
    if c["soil_name"] not in MAIN_SOILS:
        return False
    return c["radial_length"] in NEW_FACTORS or c["tip_ft"] in NEW_TIPS


# D5 second round (2026-11-17), after the first fills: where the left-out test still missed (audit note §6c).
MID_SOILS = ("am 0.00783/14.47", "mg 0.01917/17.94")     # avg-mid and mid-good midpoints, log sigma and log eps
QUARTER_FACTORS = ("0.86875 x sym", "0.90625 x sym", "0.94375 x sym", "0.98125 x sym",
                   "1.01875 x sym", "1.05625 x sym", "1.09375 x sym", "1.13125 x sym")


def _d5b(c):
    if c["loaded"] or c["eps_r"] != 3.5:
        return False
    rl, b, n = c["radial_length"], c["band"], c["n"]
    if c["whip_mode"] == "1/4":
        if c["soil_name"] in ("am", "mg"):
            return rl not in NEW_FACTORS + QUARTER_FACTORS    # the full-size soil axis, main-grid radials only
        if b == "30 m" and n <= 2:
            return rl in NEW_FACTORS                          # the radial's own resonance, one or two radials
        if b == "17 m" and n in (3, 4):
            return rl in NEW_FACTORS
        return False
    if c["whip_mode"] == "5/8" and c["soil_name"] in MAIN_SOILS:
        if b == "6 m" and n <= 2:
            return rl in QUARTER_FACTORS
        if b in ("12 m", "10 m") and n == 4:
            return rl in NEW_FACTORS
    return False


# preset: (bands, options added in memory, which expanded configurations to run)
PRESETS = {
    # 40 m n <= 2 radial anti-resonance (2026-11-16): 38-50 ft every 2 ft, two soils between poor and average; 60 m 48 ft
    "pole40": (["40 m", "60 m"],
               lambda o: (_add(o, "radial_length", "38 ft", ("40 ft", "44 ft", "48 ft")),
                          _add(o, "soil", "poor 0.001/5", NEW_SOILS)), _pole40),
    # full-size quarter wave (2026-11-17): the same two soils on every row at eps_r 3.5 (soil at real spacing, D5)
    "soil": (["30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"],
             lambda o: _add(o, "soil", "poor 0.001/5", NEW_SOILS), _soil),
    # 5/8 wave on 6 m, n <= 2 (2026-11-17): radial factors halfway between the five, tips at the half feet (D5)
    "five8": (["6 m"],
              lambda o: (_add(o, "radial_length", "1.00 x sym", NEW_FACTORS),
                         _add(o, "radial_tip_height_ft", "2", NEW_TIPS)), _five8),
    # second round (2026-11-17): soils between avg/mid/good on the full-size quarter wave; radial factors halfway on
    # full-size 30 m n <= 2 and 17 m n 3-4, and on 5/8 wave 12/10 m n 4; quarter steps on 5/8 wave 6 m n <= 2
    "d5b": (["30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"],
            lambda o: (_add(o, "soil", "poor 0.001/5", MID_SOILS),
                       _add(o, "radial_length", "1.00 x sym", NEW_FACTORS + QUARTER_FACTORS)), _d5b),
}


def opts_with_fill(opts, preset):
    o = copy.deepcopy(opts)
    PRESETS[preset][1](o)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="pole40")
    a = ap.parse_args()
    bands, _, wanted = PRESETS[a.preset]
    canary = RN.pin_or_die()
    opts = O.read()
    fill = opts_with_fill(opts, a.preset)
    offsets = [float(v) for v in O.values(opts, "whip_offset_pct", "20 m", False)]
    chash = S.code_hash()
    con = S.connect()
    t0 = time.time()
    with mp.Pool(a.workers, initializer=RN._worker_init) as pool:
        sym = RN.sym_lengths(con, pool, opts, bands, [], RN.SEG_FT, chash)
        configs, _ = O.expand(fill, sym, bands, None, None)
        wt, tol = RN.whip_table(), M.TOL
        jobs, seen = [], set()
        for cfg in configs:
            if not wanted(cfg):
                continue
            cfg["offsets_pct"] = offsets
            cfg["agt_tol_db"] = float(opts["scoring"].get("agt_tolerance_dB", 1.0))
            key = S.cache_key(cfg, RN.SEG_FT, canary, chash, wt, tol)
            if key not in seen:
                seen.add(key)
                jobs.append((key, cfg, RN.SEG_FT))
        done = S.done_keys(con)
        todo = [j for j in jobs if j[0] not in done]
        from collections import Counter
        print(f"{a.preset} fill: {len(jobs)} configurations, {len(jobs) - len(todo)} already stored, {len(todo)} to run")
        print("  by band/loading:", dict(Counter((j[1]["band"], j[1]["loading"]) for j in todo)))
        if a.dry_run:
            return
        t1 = time.time()
        for k, (key, cfg, res) in enumerate(pool.imap_unordered(RN._cfg_job, todo, chunksize=1), 1):
            S.write_result(con, key, cfg, RN.SEG_FT, chash, canary, res)
            if k % 25 == 0 or k == len(todo):
                con.commit()
                el = time.time() - t1
                print(f"  {k}/{len(todo)}  {el:.0f} s  ({el / k * len(todo) - el:.0f} s to go)", flush=True)
        con.commit()
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
