#!/usr/bin/env python3
"""Runner for the EFHW pilot (and later the matrix): jobs -> sweep/efhw.sqlite (its own schema; never
sweep/results.sqlite). Refuses to run unless tools/pynec_pin.py reports the FIXED Sommerfeld ground, in
the parent and in every worker (runner.pin_or_die). Workers: at most 4 while .git/index.lock exists (the
pre-commit gate is running), else at most 16; checked before each batch.

    .venv/bin/python sweep/efhw_run.py pilot            # the pilot rows, flux runs and placement checks
    .venv/bin/python sweep/efhw_run.py table            # distilled pilot table (text)
"""
import hashlib
import json
import math
import multiprocessing as mp
import os
import sqlite3
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import efhw_models as E   # noqa: E402
import models as M        # noqa: E402

DB = os.path.join(HERE, "efhw.sqlite")
LOCK = os.path.join(ROOT, ".git", "index.lock")
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS run(id INTEGER PRIMARY KEY, key TEXT UNIQUE, kind TEXT, label TEXT, band TEXT,
    shape TEXT, ret TEXT, soil TEXT, seg_ft REAL, feed TEXT, inputs_json TEXT, out_json TEXT, status TEXT,
    code_hash TEXT, canary_R REAL, runtime_s REAL, created TEXT);
CREATE TABLE IF NOT EXISTS flux(id INTEGER PRIMARY KEY, key TEXT UNIQUE, label TEXT, band TEXT, shape TEXT,
    ret TEXT, soil TEXT, seg_ft REAL, inputs_json TEXT, out_json TEXT, residual_tool REAL, residual_agt REAL,
    status TEXT, code_hash TEXT, runtime_s REAL, created TEXT);
CREATE INDEX IF NOT EXISTS run_label_seg ON run(label, seg_ft);
"""
VERT17_FT = 26.425                 # solved: X_f = 0 near antiresonance, R1 13 ft counterpoise, avg soil, 0.5 ft
VERT17_TOP_FT = 29.0               # the mast's usable height, ASSUMED


def code_hash():
    h = hashlib.sha256()
    for f in ("efhw_models.py", "efhw_run.py", "models.py"):
        with open(os.path.join(HERE, f), "rb") as fh:
            h.update(f.encode())
            h.update(fh.read())
    return h.hexdigest()[:16]


def connect(path=DB):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def workers():
    if os.environ.get("SWEEP_WORKERS"):          # the run kit sets this to the machine's worker count
        return int(os.environ["SWEEP_WORKERS"])
    return 4 if os.path.exists(LOCK) else 16


_CANARY = None


def _init():
    global _CANARY
    from runner import pin_or_die
    _CANARY = pin_or_die()


def key_of(kind, e):
    return kind + ":" + json.dumps(E.describe(e), sort_keys=True)


# ------------------------------------------------------------------ jobs
def efhw(band, shape, ret, soil, seg, coax=25.0, **kw):
    f = E.BANDS[band]
    if shape == "sloper29":
        e = E.EFHW(f, "sloper_low", feed_ft=5.0, end_ft=29.0)
    elif shape == "horiz25":
        e = E.EFHW(f, "horiz", feed_ft=25.0, top_ft=25.0, end_ft=25.0)
    elif shape == "feedhigh29":
        e = E.EFHW(f, "sloper_high", feed_ft=29.0, end_ft=5.0)
    elif shape == "vert17":
        e = E.EFHW(f, "vert", feed_ft=VERT17_TOP_FT - VERT17_FT, wire_ft=VERT17_FT)
    else:
        raise KeyError(shape)
    choke = {"R1": dict(cp_ft=13.0, cp_route="ground", choke_rs=5000.0), "R2": dict(cp_ft=13.0, cp_route="ground",
             choke_rs=5000.0, choke_at_ft=10.0), "R3": dict(cp_ft=13.0, cp_route="ground"), "R4": {},
             "R5": dict(choke_rs=5000.0), "R6": dict(choke_rs=5000.0, choke_at_ft=10.0)}[ret]
    return replace(e, ret=ret, soil=M.SOILS[soil], seg_ft=seg, coax_ft=coax, **{**choke, **kw})


PILOT_GEOMS = [(b, s) for b in ("40 m", "10 m") for s in ("sloper29", "horiz25")] + [("17 m", "vert17")]
RETS = ("R1", "R4", "R5", "R6")
GRIDS = {"40 m": (0.5, 0.25), "20 m": (0.5, 0.25), "17 m": (0.5, 0.25), "15 m": (0.5, 0.25, 0.125), "10 m": (0.5, 0.25, 0.125)}
FINE = ("15 m", "10 m")                      # D3: bracketed across P1 / P3 / EX 5 at 0.125 ft


def _dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        k = key_of(j[0], j[2])
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def repilot_cells():
    """(band, shape, ret, soil, coax) of the re-pilot (coordinator, 2026-10-19): the pilot's reference set, plus 40 m R3
    (13 ft counterpoise), 15 m R2, a COAX-SHORT row (the 29 ft feed-high sloper at 15 ft of coax) and the horizontal
    25 ft at coax 15 / 25 / 35 ft."""
    cells = [(b, s, r, soil, 25.0) for b, s in PILOT_GEOMS for r in RETS for soil in ("avg", "poor")]
    cells += [("40 m", "sloper29", "R3", soil, 25.0) for soil in ("avg", "poor")]
    cells += [("15 m", "sloper29", "R2", soil, 25.0) for soil in ("avg", "poor")]
    cells += [("40 m", "feedhigh29", "R4", "avg", 15.0)]
    cells += [(b, "horiz25", r, "avg", cx) for b in ("40 m", "10 m") for r in RETS for cx in (15.0, 35.0)]
    return cells


def label(b, s, r, soil, cx, extra=""):
    return f"{b} {s} {r} {soil} coax {cx:g}" + (f" {extra}" if extra else "")


def pilot_jobs():
    jobs = []
    for b, s, r, soil, cx in repilot_cells():
        for seg in GRIDS[b]:
            jobs.append(("row", label(b, s, r, soil, cx), efhw(b, s, r, soil, seg, cx)))
        if b in FINE:
            for v, kw in (("P3", dict(feed="P3")), ("EX5", dict(ex_type=5))):
                jobs.append(("row", label(b, s, r, soil, cx, v), efhw(b, s, r, soil, 0.125, cx, **kw)))
    for b, s, r in (("10 m", "sloper29", "R1"), ("10 m", "sloper29", "R4")):         # the slow-drift subset
        jobs.append(("row", label(b, s, r, "avg", 25.0), efhw(b, s, r, "avg", 0.0625)))
    for b in ("40 m", "10 m"):                    # choke brackets; insulation and length sensitivity (D1)
        sg = 0.5 if b == "40 m" else 0.125
        for r in ("R1", "R5", "R6"):
            for rs in (1000.0, 2000.0, "ideal"):
                jobs.append(("row", label(b, "sloper29", r, "avg", 25.0, f"Rc={rs}"), efhw(b, "sloper29", r, "avg", sg, choke_rs=rs)))
        for r in ("R1", "R4"):
            for nm, kw in (("bare", dict(insul=None, cp_insul=None)), ("OD 0.070", dict(insul=(0.070 / 0.0508, 2.3))),
                           ("OD 0.100", dict(insul=(0.100 / 0.0508, 2.3))), ("L -2 %", dict(wire_ft=63.0 * 0.98)),
                           ("L +2 %", dict(wire_ft=63.0 * 1.02))):
                jobs.append(("row", label(b, "sloper29", r, "avg", 25.0, nm), efhw(b, "sloper29", r, "avg", sg, **kw)))
    return _dedupe(jobs)


def flux_jobs():
    """The open-end twin of every row the report reads at its reporting grid (0.5 ft; 0.125 ft on 15 / 10 m): D2."""
    jobs = []
    for b, s, r, soil, cx in repilot_cells():
        for seg in ((0.5, 0.125) if b in FINE else (0.5,)):
            jobs.append(("flux", label(b, s, r, soil, cx) + " open", replace(efhw(b, s, r, soil, seg, cx), radio_end="open")))
    return _dedupe(jobs)


# ------------------------------------------------------------------ post-processing (B5, D2, D3)
CONV_DB, CONV_REL, CONV_ABS = 0.05, 0.05, {"cp_re": 0.02, "sh_re": 0.02, "choke_W": 0.5, "V_near_soil": 10.0,
                                           "V_far_soil": 10.0}
GAINS = ("Ga_dBi", "dx_mean", "reg_mean")
OTHERS = ("cp_re", "sh_re", "choke_W", "V_near_soil", "V_far_soil")


def conv_flags(by_grid):
    """B5: per-quantity convergence across the grids of one row ({seg: out}, finest last). A gain passes when its
    last move is <= 0.05 dB and, with three or more grids, at most half the move before it; a share, the choke watts or
    a voltage when its last move is <= 5 % (or the small absolute floor) and, likewise, shrinking. Returns flags."""
    segs = sorted(by_grid, reverse=True)
    if len(segs) < 2:
        return ["CONV-UNTESTED"]
    out = []
    for q in GAINS + OTHERS:
        v = [by_grid[g].get(q) for g in segs]
        if any(x is None for x in v):
            continue
        d = [b - a for a, b in zip(v, v[1:])]
        if q in GAINS:
            ok = abs(d[-1]) <= CONV_DB
        else:
            ok = abs(d[-1]) <= max(CONV_REL * abs(v[-1]), CONV_ABS[q])
        if ok and len(d) >= 2 and abs(d[-1]) > 0.5 * abs(d[-2]) + 1e-12 and abs(d[-1]) > 0.2 * (CONV_DB if q in GAINS else
                                                                                                  max(CONV_REL * abs(v[-1]), CONV_ABS[q])):
            ok = False                         # slow drift: not shrinking by half per halving
        if not ok:
            out.append(f"NOT-CONV:{q}")
    return out


def budget_correction(row, flux):
    """D2: the open-end twin's budget-normalisation CORRECTION (dB) for a grounded row, or None. Applied to the row's
    AGT-corrected gains where the open twin's residual exceeds 1 %; for a NO-AGT row, to its raw gains (no AGT)."""
    if flux is None or "error" in flux:
        return None
    tot = flux["sky"] + flux["flux_total"] + flux["lumped"]          # fractions of NEC's P_in (open twin)
    if "NO-AGT" in row["flags"]:
        return ("raw", -10 * math.log10(tot))     # the row's raw gains (AGT not applied) + this = budget-normalised
    if abs(flux["residual_agt"]) <= 0.01:
        return None
    return ("agt", flux["Ga_budget_dBi"] - flux["Ga_agt_dBi"])


def do_job(job):
    kind, lab, e = job
    t0 = time.time()
    try:
        if kind == "row":
            out = E.run_row(e)
            out["canary_R"] = _CANARY
            return kind, lab, e, out, "ok", time.time() - t0
        import tools.flux_partition as FP
        p = FP.partition(E.flux_model(e), "avg" if e.soil == M.SOILS["avg"] else
                         [k for k, v in M.SOILS.items() if v == e.soil][0], enforce=False)
        row = E.run_row(e)
        tot = p["sky"] + p["flux_total"] + p["lumped"]
        p.update(agt_row=row["agt"], residual_agt=1 - tot / row["agt"], budget_sum=tot,
                 Ga_agt_dBi=row["Ga_dBi"], Ga_budget_dBi=10 * math.log10(p["sky"] / tot),
                 flux_annuli_budget={k: v / tot for k, v in p["flux_annuli"].items()},
                 choke_frac_budget=p["lumped"] / tot)
        return kind, lab, e, p, "ok", time.time() - t0
    except Exception as ex:          # recorded, never dropped
        return kind, lab, e, {"error": repr(ex)[:400]}, "error", time.time() - t0


def run(jobs, con):
    ch = code_hash()
    todo = []
    for j in jobs:
        tbl = "run" if j[0] == "row" else "flux"
        if con.execute(f"SELECT 1 FROM {tbl} WHERE key=? AND code_hash=? AND status='ok'",
                       (key_of(j[0], j[2]), ch)).fetchone() is None:
            todo.append(j)
    if not todo:
        return 0
    nw = workers()
    print(f"{len(todo)} jobs on {nw} workers (lock {'present' if os.path.exists(LOCK) else 'absent'})", flush=True)
    with mp.Pool(nw, initializer=_init) as pool:
        for kind, label, e, out, st, dt in pool.imap_unordered(do_job, todo):
            d = E.describe(e)
            band = [b for b, f in E.BANDS.items() if abs(f - e.f_mhz) < 1e-6][0]
            soil = [k for k, v in M.SOILS.items() if e.soil is not None and tuple(v) == tuple(e.soil)]
            soil = soil[0] if soil else "pg"
            js = json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o))
            if kind == "row":
                con.execute("INSERT OR REPLACE INTO run(key, kind, label, band, shape, ret, soil, seg_ft, feed, inputs_json,"
                            " out_json, status, code_hash, canary_R, runtime_s, created) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
                            "datetime('now'))", (key_of(kind, e), kind, label, band, e.shape, e.ret, soil, e.seg_ft, e.feed,
                                                 json.dumps(d), js, st, ch, out.get("canary_R"), dt))
            else:
                con.execute("INSERT OR REPLACE INTO flux(key, label, band, shape, ret, soil, seg_ft, inputs_json, out_json,"
                            " residual_tool, residual_agt, status, code_hash, runtime_s, created) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
                            "datetime('now'))", (key_of(kind, e), label, band, e.shape, e.ret, soil, e.seg_ft, json.dumps(d), js,
                                                 out.get("residual"), out.get("residual_agt"), st, ch, dt))
            con.commit()
            if st != "ok":
                print("ERROR", label, out, flush=True)
    return len(todo)


def main(argv):
    from runner import pin_or_die
    print(f"PyNEC canary {pin_or_die():.4f} ohm: FIXED Sommerfeld ground")
    con = connect()
    con.execute("INSERT OR REPLACE INTO meta VALUES ('code_hash', ?)", (code_hash(),))
    con.commit()
    if argv[:1] == ["pilot"]:
        t = time.time()
        import limit
        n1 = run(limit.limited(pilot_jobs()), con)
        t1 = time.time()
        n2 = run(limit.limited(flux_jobs()), con)
        t2 = time.time()
        con.execute("INSERT OR REPLACE INTO meta VALUES ('pilot_wall', ?)",
                    (json.dumps({"rows": n1, "rows_s": t1 - t, "flux": n2, "flux_s": t2 - t1, "workers": workers()}),))
        con.commit()
        print(f"rows {n1} in {t1 - t:.0f} s, flux {n2} in {t2 - t1:.0f} s")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
