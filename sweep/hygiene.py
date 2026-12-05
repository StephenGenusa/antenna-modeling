#!/usr/bin/env python3
"""Plan item 1.3, sweep hygiene: re-run the 12/10 m 5/8 lambda rows and their lambda/4 comparators under
the staged segmentation rule (sweep/segrule.py) and render the tables of
docs/audit/2026-10-19-sweep-hygiene.md.

    .venv/bin/python sweep/hygiene.py conv      # convergence, 4 levels x {legacy, v2}  -> hygiene_conv
    .venv/bin/python sweep/hygiene.py conv5     # fifth level, 0.03125 ft, v2, X0 point only      -> hygiene_conv
    .venv/bin/python sweep/hygiene.py conv_soils  # the two finest levels on good and poor soil         -> hygiene_conv
    .venv/bin/python sweep/hygiene.py rows      # the grid rows, v2 at 0.5 ft, scored     -> hygiene_rows
    .venv/bin/python sweep/hygiene.py report    # rewrite the GEN blocks of the hygiene report
    .venv/bin/python sweep/hygiene.py check     # exit 1 if a block differs from the tables

Writes ONLY its own tables (hygiene_conv, hygiene_rows) in results.sqlite. The grid, the scoring
passes, the convergence table and the 2026-10-04 report are read, never written. Rows re-run:
12 m and 10 m (CW and SSB centres), whip lambda/4 and 5/8 lambda, 1.00 x sym radials, flat, UL 1015
eps_r 3.5, K9YC choke, 25 ft coax, radio end grounded, every soil, as
  * 2 radials at a 5 ft feed, evenly spaced and at 90 deg (the GEN:conv rows and today's station), and
  * 3 radials at a 12 ft feed (the GEN:fiveeighths comparison).
Convergence: avg soil, CW, the X0 operating point, 0.5 / 0.25 / 0.125 / 0.0625 ft, plus the ideal
choke lambda/4 row at the 5 ft feed.
"""
import json
import math
import multiprocessing as mp
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import compute          # noqa: E402
import models as M      # noqa: E402
import score as SC      # noqa: E402
import segrule as SR    # noqa: E402
import store as S       # noqa: E402

REPORT = os.path.join(ROOT, "docs", "audit", "2026-10-19-sweep-hygiene.md")
PASS = 6                         # the scoring pass the 2026-10-04 report is generated from
LEVELS = (0.5, 0.25, 0.125, 0.0625)
ROW_LEVELS = (0.5, 0.0625)       # the grid's level, and the converged level (LEVEL5 agrees within 0.03 dB)
LEVEL5 = 0.03125                 # fifth level, v2 only, for rows still moving between 0.125 and 0.0625 ft
RULES = ("legacy", "v2")
BANDS = ("12 m", "10 m")
SOILS = ("good", "avg", "poor")
TOL_DB = 0.1                     # the task's criterion between the two finest levels

SCHEMA = """
CREATE TABLE IF NOT EXISTS hygiene_conv(band TEXT, label TEXT, rule TEXT, seg_ft REAL, status TEXT,
    whip_ft REAL, R REAL, X REAL, agt_dB REAL, G_mean REAL, G_worst REAL, Ga REAL, energy_ok INTEGER,
    PRIMARY KEY(band, label, rule, seg_ft));
CREATE TABLE IF NOT EXISTS hygiene_rows(config_id INTEGER, rule TEXT, seg_ft REAL, q REAL, az TEXT, status TEXT,
    op TEXT, rank REAL, G_corr REAL, agt_dB REAL, R REAL, X REAL, whip_ft REAL, match TEXT, base_coil_dB REAL,
    PRIMARY KEY(config_id, rule, seg_ft, q, az));
"""


def connect():
    con = S.connect()
    cols = [c[1] for c in con.execute("PRAGMA table_info(hygiene_rows)")]
    if cols and "az" not in cols:                  # first version had no azimuth rule column
        con.execute("DROP TABLE hygiene_rows")
    con.executescript(SCHEMA)
    return con


def grid_configs(con):
    """{config_id: cfg} for the rows this item re-runs, from the engine version scoring pass PASS used."""
    h = con.execute("SELECT c.code_hash FROM score s JOIN config c ON c.id=s.config_id WHERE s.pass_id=? LIMIT 1",
                    (PASS,)).fetchone()[0]
    out = {}
    for cid, js in con.execute(
            "SELECT id, inputs_json FROM config WHERE code_hash=? AND kind='grid' AND band IN ('12 m','10 m') "
            "AND tip_ft IS NULL AND radial_length='1.00 x sym' AND whip_mode IN ('1/4','5/8') AND eps_r=3.5 "
            "AND ((n=2 AND feed_ft=5) OR (n=3 AND feed_ft=12))", (h,)):
        c = json.loads(js)
        if c.get("choke_ohm") == "k9yc" and c.get("radio_end") == "ground" and float(c.get("coax_ft", 25)) == 25.0:
            out[cid] = c
    return out


def label(c, ideal=False):
    lay = " at 90°" if c.get("layout") == "pair90" else ""
    w = {"1/4": "λ/4", "5/8": "5/8 λ"}[c["whip_mode"]]
    return f"{c['n']} × sym{lay}, {c['feed_ft']:g} ft flat, {w}" + (", ideal choke" if ideal else "")


def conv_cases(con):
    """(band, label, cfg) for the convergence test: avg soil, CW, even layout."""
    out = []
    for cid, c in sorted(grid_configs(con).items()):
        if c["soil_name"] != "avg" or c["mode"] != "CW" or c.get("layout", "even") != "even":
            continue
        out.append((c["band"], label(c), c))
        if c["n"] == 2 and c["whip_mode"] == "1/4":
            out.append((c["band"], label(c, True), {**c, "choke_ohm": None}))
    return out


def _conv_job(args):
    band, lab, cfg, rule, seg = args
    from runner import pin_or_die
    pin_or_die()
    with SR.active(rule):
        r = compute.run_config(cfg, seg_ft=seg, sweep=False)
    if r["status"] != "ok":
        return args, {"status": r["status"]}
    op = r["ops"][0]
    worst, mean, _, _ = M.window(op["G"], 5, 20)
    a = 10 * math.log10(op["agt"])
    return args, {"status": "ok", "whip_ft": op["whip_ft"], "R": op["R"], "X": op["X"], "agt_dB": a,
                  "G_mean": mean - a, "G_worst": worst - a, "Ga": 10 * math.log10(op["sky"] / op["agt"]),
                  "energy_ok": op["energy_ok"]}


def _x0_job(args):
    """The X0 operating point alone (compute.run_config's first op for an unloaded lambda/4 or 5/8 row,
    without its min-SWR search), for the fifth level where a full run_config costs ~20 min."""
    band, lab, cfg, rule, seg = args
    from runner import pin_or_die
    from dataclasses import replace
    pin_or_die()
    a = compute.antenna_of(cfg, seg)
    lam = M.LAMBDA_FT / cfg["f_mhz"]
    with SR.active(rule):
        if cfg["whip_mode"] == "5/8":
            w = 0.625 * lam
        else:
            w, st = M.solve_whip(a, 0.15 * lam, 0.34 * lam)
            if w is None:
                return args, {"status": st}
        a = replace(a, whip_ft=w)
        r = M.solve(a, pattern=True)
        g = M.agt(a)
    worst, mean, _, _ = M.window(r["G"], 5, 20)
    A = 10 * math.log10(g)
    eok = int(r.get("lumped_frac") is None or r["lumped_frac"] <= M.ENERGY_MAX)
    return args, {"status": "ok", "whip_ft": w, "R": r["Z"].real, "X": r["Z"].imag, "agt_dB": A,
                  "G_mean": mean - A, "G_worst": worst - A, "Ga": 10 * math.log10(r["sky"] / g), "energy_ok": eok}


def _row_job(args):
    cid, cfg, rule, seg, station, scoring = args
    from runner import pin_or_die
    pin_or_die()
    with SR.active(rule):
        r = compute.run_config(cfg, seg_ft=seg, sweep=False)
    if r["status"] != "ok":
        return args, [{"status": r["status"]}]
    out = []
    best = {}
    for op in r["ops"]:
        o = {"R": op["R"], "X": op["X"], "agt": op["agt"], "sky": op["sky"],
             "solver_status": r["solver_status"], "energy_ok": op["energy_ok"]}
        scen = list(SC.Q_SCENARIOS) if SC.needs_base_coil(cfg, o) else [None]
        for q in scen:
            for s in SC.score_op(cfg, o, op["G"], station, scoring, q=q):
                if s.get("status") != "ok" or s["window"] != "DX" or s["az_rule"] not in ("worst", "mean") \
                        or not s["agt_ok"]:
                    continue
                cand = {"op": op["kind"], "rank": s["rank_dBW"] - s["score_dBW"] + s["net_dB"],
                        "G_corr": s["G_corr"], "agt_dB": s["agt_dB"], "R": op["R"], "X": op["X"],
                        "whip_ft": op["whip_ft"], "match": s["match_class"], "base_coil_dB": s["base_coil_dB"],
                        "xck": op["kind"] == "X0_u6"}
                b = best.get((q, s["az_rule"]))
                if b is None or (b["xck"], -b["rank"]) > (cand["xck"], -cand["rank"]):
                    best[(q, s["az_rule"])] = cand
    for (q, az), b in best.items():
        out.append({"status": "ok", "q": q, "az": az, **b})
    return args, out or [{"status": "no_op_passes_agt"}]


def cmd_conv(workers):
    con = connect()
    jobs = [(b, l, c, rule, s) for b, l, c in conv_cases(con) for rule in RULES for s in LEVELS]
    with mp.Pool(min(workers, len(jobs))) as pool:
        res = pool.map(_conv_job, jobs, chunksize=1)
    con.execute("DELETE FROM hygiene_conv")
    for (b, l, c, rule, s), v in res:
        con.execute("INSERT INTO hygiene_conv VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (b, l, rule, s, v["status"], v.get("whip_ft"), v.get("R"), v.get("X"), v.get("agt_dB"),
                     v.get("G_mean"), v.get("G_worst"), v.get("Ga"), v.get("energy_ok")))
    con.commit()
    print(f"hygiene_conv: {len(res)} solves")


def cmd_conv5(workers):
    """Fifth level (v2) for every row of the convergence set; the 0.0625 ft level is re-solved on the
    same X0-only path and must reproduce the run_config value (printed), so the two paths agree."""
    con = connect()
    jobs = [(b, l, c, "v2", s) for b, l, c in conv_cases(con) for s in (LEVELS[-1], LEVEL5)]
    with mp.Pool(min(workers, len(jobs))) as pool:
        res = pool.map(_x0_job, jobs, chunksize=1)
    for (b, l, c, rule, s), v in res:
        if s == LEVELS[-1]:
            ref = con.execute("SELECT G_mean, R FROM hygiene_conv WHERE band=? AND label=? AND rule=? AND seg_ft=?",
                              (b, l, rule, s)).fetchone()
            print(f"  path check {b} {l}: run_config G {ref[0]:+.4f} R {ref[1]:.4f} | X0 path G {v['G_mean']:+.4f} "
                  f"R {v['R']:.4f}")
            continue
        con.execute("INSERT OR REPLACE INTO hygiene_conv VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (b, l, rule, s, v["status"], v.get("whip_ft"), v.get("R"), v.get("X"), v.get("agt_dB"),
                     v.get("G_mean"), v.get("G_worst"), v.get("Ga"), v.get("energy_ok")))
    con.commit()


def cmd_conv_soils(workers):
    """The two finest levels (0.0625 / 0.03125 ft, v2, X0 point) on good and poor soil, so the converged
    rows of every soil carry their own check, not avg soil's."""
    con = connect()
    out = []
    for b, l, c in conv_cases(con):
        for soil in ("good", "poor"):
            twin = [cc for cc in grid_configs(con).values() if cc["soil_name"] == soil and all(
                cc.get(k) == c.get(k) for k in ("band", "mode", "n", "feed_ft", "whip_mode", "layout"))]
            cfg = {**twin[0], "choke_ohm": c.get("choke_ohm")}
            out += [(b, f"{l}, {soil} soil", cfg, "v2", s) for s in (LEVELS[-1], LEVEL5)]
    with mp.Pool(min(workers, len(out))) as pool:
        res = pool.map(_x0_job, out, chunksize=1)
    for (b, l, c, rule, s), v in res:
        con.execute("INSERT OR REPLACE INTO hygiene_conv VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (b, l, rule, s, v["status"], v.get("whip_ft"), v.get("R"), v.get("X"), v.get("agt_dB"),
                     v.get("G_mean"), v.get("G_worst"), v.get("Ga"), v.get("energy_ok")))
    con.commit()
    print(f"hygiene_conv: {len(res)} good/poor-soil solves")


def cmd_rows(workers):
    con = connect()
    sj, cj = con.execute("SELECT station_json, scoring_json FROM scoring_pass WHERE id=?", (PASS,)).fetchone()
    station, scoring = json.loads(sj), json.loads(cj)
    jobs = [(cid, c, "v2", seg, station, scoring) for cid, c in sorted(grid_configs(con).items())
            for seg in ROW_LEVELS]
    with mp.Pool(min(workers, len(jobs))) as pool:
        res = pool.map(_row_job, jobs, chunksize=1)
    con.execute("DELETE FROM hygiene_rows")
    for (cid, c, rule, seg, _, _), outs in res:
        for o in outs:
            con.execute("INSERT INTO hygiene_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (cid, rule, seg, o.get("q"), o.get("az"), o["status"], o.get("op"), o.get("rank"), o.get("G_corr"),
                         o.get("agt_dB"), o.get("R"), o.get("X"), o.get("whip_ft"), o.get("match"),
                         o.get("base_coil_dB")))
    con.commit()
    print(f"hygiene_rows: {len(res)} configurations")


# ------------------------------------------------------------------ report blocks
def s2(x):
    return "—" if x is None else f"{x:+.2f}".replace("-", "−")


def s1(x):
    return "—" if x is None else f"{x:+.1f}".replace("-", "−")


def _conv(con):
    by = defaultdict(dict)
    for b, l, rule, s, st, w, R, X, agt, gm, gw, ga, e in con.execute("SELECT * FROM hygiene_conv"):
        by[(b, l, rule)][s] = {"st": st, "w": w, "R": R, "X": X, "agt": agt, "gm": gm, "gw": gw, "ga": ga, "e": e}
    return by


def levels(v):
    """The levels solved for a row, coarse to fine (good/poor soil rows carry only the two finest)."""
    return tuple(sorted(v, reverse=True))


def verdict(v):
    """Converged when the window gain (mean and worst azimuth) and Ga move < TOL_DB between the two
    finest levels, the AGT stays within +/-1 dB at every level, and the energy check holds."""
    L = levels(v)
    lv = [s for s in L if s in v and v[s]["st"] == "ok"]
    if len(lv) < len(L):
        return "NOT SOLVED"
    a, b = v[L[-2]], v[L[-1]]
    d = max(abs(b[k] - a[k]) for k in ("gm", "gw", "ga"))
    agt_ok = all(abs(v[s]["agt"]) <= 1.0 for s in L)
    e_ok = all(v[s]["e"] for s in L)
    ok = d < TOL_DB and agt_ok and e_ok
    why = [] if ok else ([f"moves {d:.2f} dB"] if d >= TOL_DB else []) + ([] if agt_ok else ["AGT > 1 dB"]) + \
        ([] if e_ok else ["energy"])
    fin = f" ({L[-2]:g} → {L[-1]:g} ft)"
    return ("converged" + fin) if ok else "NOT converged (" + ", ".join(why) + ")" + fin


def block_conv(con):
    by = _conv(con)
    lines = ["| Band | Row | Rule | G 5–20° mean az (dB), 0.5 / 0.25 / 0.125 / 0.0625 [/ 0.03125] ft | G worst az | "
             "Ga (dB) | AGT (dB) | R (Ω) | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    order = lambda k: (BANDS.index(k[0]), k[1], RULES.index(k[2]))
    for k in sorted(by, key=order):
        v = by[k]
        L = levels(v)
        ok = lambda s: s in v and v[s]["st"] == "ok"
        f = lambda key: " / ".join(s2(v[s][key]) if ok(s) else "—" for s in L)
        lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {f('gm')} | {f('gw')} | {f('ga')} | {f('agt')} | "
                     f"{' / '.join(f'{v[s]["R"]:.1f}' if ok(s) else '—' for s in L)} | {verdict(v)} |")
    return "\n".join(lines)


def block_conv_diff(con):
    """5/8 lambda minus lambda/4 (same geometry, both with the choke), corrected window gain and Ga."""
    by = _conv(con)
    lines = ["| Band | Geometry | Rule | 5/8 λ − λ/4, G 5–20° mean az (dB), 0.5 / 0.25 / 0.125 / 0.0625 [/ 0.03125] ft | "
             "Same, worst az | Same, Ga | Change between the two finest levels (mean / worst / Ga) |",
             "|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for geo in ("2 × sym, 5 ft flat", "3 × sym, 12 ft flat"):
            for rule in RULES:
                a, b = by.get((band, f"{geo}, 5/8 λ", rule)), by.get((band, f"{geo}, λ/4", rule))
                if not a or not b:
                    continue
                L = tuple(s for s in levels(a) if s in levels(b))
                d = {s: {k: a[s][k] - b[s][k] for k in ("gm", "gw", "ga")} for s in L
                     if s in a and s in b and a[s]["st"] == b[s]["st"] == "ok"}
                f = lambda key: " / ".join(s2(d[s][key]) if s in d else "—" for s in L)
                fin = " / ".join(s2(d[L[-1]][k] - d[L[-2]][k]) if L[-1] in d and L[-2] in d
                                 else "—" for k in ("gm", "gw", "ga"))
                lines.append(f"| {band} | {geo} | {rule} | {f('gm')} | {f('gw')} | {f('ga')} | {fin} |")
    return "\n".join(lines)


def _rows(con, az="worst", seg=0.5):
    """cfgs, and {(config_id, q): row} from scoring pass PASS ('old', the legacy rule) and from the v2
    re-run ('new'), DX window, azimuth rule az."""
    cfgs = grid_configs(con)
    old = {(r["config_id"], r["q"]): r for r in SC.headline_rows(con, PASS, "DX", az) if r["config_id"] in cfgs}
    new = {}
    for cid, q, st, op, rank, gc, agt, R, X in con.execute(
            "SELECT config_id, q, status, op, rank, G_corr, agt_dB, R, X FROM hygiene_rows WHERE rule='v2' AND az=? "
            "AND seg_ft=?", (az, seg)):
        if st == "ok":
            new[(cid, q)] = {"rank": rank, "G_corr": gc, "agt": agt, "R": R, "X": X, "op": op}
    return cfgs, old, new


def _pair(src, cfgs, sel, q):
    """rank of the 5/8 and lambda/4 rows matching sel (a dict of cfg fields), Q q, from src."""
    ids = {c["whip_mode"]: cid for cid, c in cfgs.items() if all(c.get(k, "even" if k == "layout" else None) == v
                                                                for k, v in sel.items())}
    if "5/8" not in ids or "1/4" not in ids:
        return None
    a = src.get((ids["5/8"], q))
    b = src.get((ids["1/4"], q)) or src.get((ids["1/4"], None))
    return (a["rank"], b["rank"]) if a and b else None


def block_rows(con):
    """Per geometry, mode and Q: 5/8 lambda minus lambda/4 (rank = net dB, DX 5-20 deg, worst az), good / avg / poor:
    scoring pass PASS (legacy rule, 0.5 ft), v2 at 0.5 ft, v2 at 0.0625 ft (converged)."""
    cfgs, old, new5 = _rows(con)
    _, _, newc = _rows(con, seg=ROW_LEVELS[-1])
    lines = ["| Band | Geometry | Mode | Q | 5/8 λ − λ/4, good / avg / poor: pass 6 (legacy, 0.5 ft) | v2, 0.5 ft | "
             "v2, 0.0625 ft (converged) | λ/4 row, converged − pass 6 | 5/8 λ row, converged − pass 6 |",
             "|---|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for n, feed, lay in ((2, 5.0, "even"), (2, 5.0, "pair90"), (3, 12.0, "even")):
            for mode in ("CW", "SSB"):
                for q in SC.Q_SCENARIOS:
                    cells = {k: [] for k in ("old", "n5", "nc", "d14", "d58")}
                    for soil in SOILS:
                        sel = dict(band=band, n=n, feed_ft=feed, layout=lay, mode=mode, soil_name=soil)
                        o, a, c = (_pair(x, cfgs, sel, q) for x in (old, new5, newc))
                        cells["old"].append(s1(o[0] - o[1]) if o else "—")
                        cells["n5"].append(s1(a[0] - a[1]) if a else "—")
                        cells["nc"].append(s1(c[0] - c[1]) if c else "—")
                        cells["d14"].append(s2(c[1] - o[1]) if o and c else "—")
                        cells["d58"].append(s2(c[0] - o[0]) if o and c else "—")
                    geo = f"{n} × sym{' at 90°' if lay == 'pair90' else ''}, {feed:g} ft"
                    lines.append(f"| {band} | {geo} | {mode} | {q:g} | " + " | ".join(
                        " / ".join(cells[k]) for k in ("old", "n5", "nc", "d14", "d58")) + " |")
    return "\n".join(lines)


def block_58(con):
    """The 2026-10-04 report's GEN:fiveeighths quantity (3 radials, 12 ft, flat, 1.00 x sym, CW; the only
    other whip there is the lambda/4): 5/8 lambda minus lambda/4, worst az, pass 6 against v2."""
    cfgs, old, new5 = _rows(con)
    _, _, newc = _rows(con, seg=ROW_LEVELS[-1])
    lines = ["| Band | Q | GEN:fiveeighths as printed (pass 6), good / avg / poor | v2, 0.5 ft | v2, 0.0625 ft (converged) |",
             "|---|---|---|---|---|"]
    for band in BANDS:
        for q in SC.Q_SCENARIOS:
            cells = []
            for src in (old, new5, newc):
                v = []
                for soil in SOILS:
                    p = _pair(src, cfgs, dict(band=band, n=3, feed_ft=12.0, mode="CW", soil_name=soil), q)
                    v.append(s1(p[0] - p[1]) if p else "—")
                cells.append(" / ".join(v))
            lines.append(f"| {band} | {q:g} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block_unun(con):
    """The quantity quoted in docs/audit/2026-10-05-unun-analysis.md section 4.3: 5/8 lambda minus lambda/4 at two
    radials, 5 ft, avg soil, Q 47, CW, DX window, MEAN azimuth, opposed and at 90 deg."""
    cfgs, old, new5 = _rows(con, "mean")
    _, _, newc = _rows(con, "mean", ROW_LEVELS[-1])
    lines = ["| Band | Radials | 5/8 λ − λ/4, rank at mean az (dB): pass 6 (legacy, 0.5 ft) | v2, 0.5 ft | "
             "v2, 0.0625 ft (converged) |", "|---|---|---|---|---|"]
    for band in BANDS:
        for lay in ("even", "pair90"):
            sel = dict(band=band, n=2, feed_ft=5.0, layout=lay, mode="CW", soil_name="avg")
            cells = [(lambda p: s1(p[0] - p[1]) if p else "—")(_pair(src, cfgs, sel, 47.0)) for src in (old, new5, newc)]
            lines.append(f"| {band} | {'2, opposed' if lay == 'even' else '2, at 90°'} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block_station(con):
    """Today's station on 12/10 m (2 radials opposed, 5 ft, flat, lambda/4): rank (net dB, DX, worst az)."""
    cfgs, old, new5 = _rows(con)
    _, _, newc = _rows(con, seg=ROW_LEVELS[-1])
    lines = ["| Band | Mode | Rank good / avg / poor: pass 6 (legacy, 0.5 ft) | v2, 0.5 ft | v2, 0.0625 ft (converged) | "
             "R × AGT, X at avg, converged (Ω) |", "|---|---|---|---|---|---|"]
    for band in BANDS:
        for mode in ("CW", "SSB"):
            cells, z = [], "—"
            for src in (old, new5, newc):
                v = []
                for soil in SOILS:
                    ids = [cid for cid, c in cfgs.items() if c["band"] == band and c["mode"] == mode and c["n"] == 2
                           and c.get("layout", "even") == "even" and c["whip_mode"] == "1/4" and c["soil_name"] == soil]
                    r = (src.get((ids[0], 25.0)) or src.get((ids[0], None))) if ids else None
                    v.append(s1(r["rank"]) if r else "—")
                    if src is newc and soil == "avg" and r:
                        z = f"{r['R'] * 10 ** (r['agt'] / 10):.1f}, {r['X']:+.1f}".replace("-", "−")
                cells.append(" / ".join(v))
            lines.append(f"| {band} | {mode} | " + " | ".join(cells) + f" | {z} |")
    return "\n".join(lines)


def block_c8(con):
    rows = con.execute("SELECT item, condition, predicted, pred_lo, pred_hi, measured, note FROM calibration "
                       "WHERE id='C8' ORDER BY item, condition").fetchall()
    key = lambda r: (float(r[0].split()[0]), r[0], r[1])
    lines = ["| Frequency, radials | Soil | R × AGT, 0.5 ft (Ω) | Raw R (Ω) | R × AGT, 0.25 ft (Ω) | "
             "Measured, Table 8 (Ω) | Residual |", "|---|---|---|---|---|---|---|"]
    for item, cond, p, raw, p25, m, note in sorted(rows, key=key):
        lines.append(f"| {item} | {cond} | {p:.1f} | {raw:.1f} | {'—' if p25 is None else f'{p25:.1f}'} | {m:.1f} | "
                     f"{100 * (p / m - 1):+.1f} % |".replace("+-", "−").replace("| -", "| −"))
    return "\n".join(lines)


BLOCKS = {"h_conv": block_conv, "h_convdiff": block_conv_diff, "h_rows": block_rows, "h_58": block_58,
          "h_station": block_station, "h_unun": block_unun, "h_c8": block_c8}


def render(text, con):
    for name, fn in BLOCKS.items():
        pat = re.compile(rf"(<!-- GEN:{name} -->\n)(.*?)\n?(<!-- /GEN:{name} -->)", re.S)
        if pat.search(text):
            body = fn(con).rstrip("\n")
            text = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(3), text)
    return text


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    workers = 22
    if cmd in ("conv", "conv5", "conv_soils", "rows"):
        from runner import pin_or_die
        print(f"PyNEC FIXED (canary {pin_or_die():.4f})")
        {"conv": cmd_conv, "conv5": cmd_conv5, "conv_soils": cmd_conv_soils, "rows": cmd_rows}[cmd](workers)
        return
    if cmd in ("report", "check"):
        con = connect()
        text = open(REPORT, encoding="utf-8").read()
        new = render(text, con)
        missing = [b for b in BLOCKS if f"<!-- GEN:{b} -->" not in text]
        if cmd == "check":
            if missing or new != text:
                print("hygiene report: " + (f"missing blocks {missing}; " if missing else "")
                      + ("tables differ from the database" if new != text else ""))
                sys.exit(1)
            print(f"hygiene report tables match the database: {len(BLOCKS)} generated blocks")
            return
        open(REPORT, "w", encoding="utf-8").write(new)
        print(f"rewrote {len(BLOCKS) - len(missing)} blocks" + (f" (missing: {missing})" if missing else ""))
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
