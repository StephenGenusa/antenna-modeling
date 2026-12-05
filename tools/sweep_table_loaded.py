#!/usr/bin/env python3
"""D1 (docs/project-mandate.md): the designer's data layer for the LOADED quarter-wave vertical (80, 60, 40 m) and,
with --kind 5/8, for the 5/8-wave vertical (12, 10, 6 m).

Extracts, from sweep/results.sqlite, one row per modelled grid antenna of the CURRENT engine code and the latest scoring
pass, and writes tools/sweep_table_loaded.json or tools/sweep_table_58.json (committed). Companion of
tools/sweep_table.py (full-size quarter-wave whips).

    .venv/bin/python tools/sweep_table_loaded.py [--kind loaded|5/8]            # write the table
    .venv/bin/python tools/sweep_table_loaded.py [--kind loaded|5/8] --check    # exit 1 if it is not what the database gives

5/8 wave (sweep/compute.py): the whip is set at 0.625 wavelength (shortened only where the base coil would fall below its
minimum) and a series coil at the feed takes up the reactance, post-NEC, like base loading below. loading = "5/8".

Two loadings (sweep/compute.py):
  mo3   Hustler MO-3 with the JPC-350 coil above it and the whip at its maximum; the coil is solved for X = 0 inside NEC,
        with the coil's Q in the model (coil_Q of the row, 47). Gains include the coil loss.
  base  no MO-3; the JPC-350 as a series coil at the feed, post-NEC; the whip is solved so the coil needed is the
        coil's minimum. Gains here are at Q 47, coil loss subtracted (score.base_coil_dB).

Columns (one list per column, rows aligned):
  axes     band, f_mhz, loading, soil, n, layout, feed_ft, tip_ft (null = flat), radial_ft, eps_r
  results  whip_ft   whip length at the operating point
           coil_uH   coil inductance for X = 0 (mo3: solved in NEC; base: -X / (2 pi f) at the feed)
           R         feed resistance at resonance, AGT-corrected, ohm
           swr       SWR at the feed
           dx_mean, dx_worst, reg_mean, reg_worst    gain, dBi, as in sweep_table.py, net of coil loss
           eff       10 log10 of the share of input power radiated to the sky, AGT-corrected (before base-coil loss)
           coil_dB   base-coil loss at Q 47 (0 for mo3, whose loss is inside NEC)
           agt_dB    the average-gain-test correction applied (a quality figure)
Rows that fail the sweep's own checks (AGT outside tolerance, energy check) are left out and counted.
"""
import argparse, json, math, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = {"loaded": os.path.join(HERE, "sweep_table_loaded.json"), "5/8": os.path.join(HERE, "sweep_table_58.json")}
# 5/8-wave feed impedance is +4 ohm high at 0.5 ft segments (2026-11-15 rehearsal §3; mandate §6.4); take 5/8 from the
# 0.25 ft fine-segment database sweep/results_fine.sqlite.
DB = {"loaded": os.path.join(ROOT, "sweep", "results.sqlite"),
      "5/8": os.path.join(ROOT, "sweep", "results_fine.sqlite")}
Q_TABLE = 47.0
AX = ("band", "f_mhz", "loading", "soil", "n", "layout", "feed_ft", "tip_ft", "radial_factor", "radial_ft", "eps_r")
RES = ("whip_ft", "coil_uH", "R", "swr", "dx_mean", "dx_worst", "reg_mean", "reg_worst", "eff", "coil_dB", "agt_dB")
OPT_RES = ("coil_ir",)
ND = {"f_mhz": 4, "radial_ft": 3, "whip_ft": 3, "coil_uH": 3, "R": 2, "swr": 3, "dx_mean": 3, "dx_worst": 3,
      "reg_mean": 3, "reg_worst": 3, "eff": 3, "coil_dB": 3, "agt_dB": 3, "coil_ir": 3}
ORDER = ["80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"]
WHERE = {"loaded": "loaded=1 and whip_mode='1/4'", "5/8": "loaded=0 and whip_mode='5/8'"}
WHAT = {"loaded": "loaded quarter-wave vertical, 80/60/40 m, MO-3 and base loading, at X = 0",
        "5/8": "5/8-wave vertical, 12/10/6 m, base coil at the feed, at X = 0"}


def extract(kind="loaded"):
    sys.path.insert(0, os.path.join(ROOT, "sweep"))
    import store as S
    db_path = DB[kind]
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    pid = con.execute("select max(pass_id) from score").fetchone()[0]
    chash = S.code_hash()
    rows, dropped, soils = {}, {"not scored": 0, "AGT or energy check": 0}, {}
    for cid, js in con.execute(f"select id, inputs_json from config where kind='grid' and status='ok' and {WHERE[kind]} "
                               "and code_hash=?", (chash,)):
        j = json.loads(js)
        if soils.setdefault(j["soil_name"], list(j["soil"])) != list(j["soil"]):
            raise SystemExit(f"soil {j['soil_name']} has two definitions")
        rows[cid] = {"band": j["band"], "f_mhz": j["f_mhz"], "loading": j["loading"] or kind, "soil": j["soil_name"], "n": j["n"],
                     "layout": j["layout"], "feed_ft": j["feed_ft"], "tip_ft": j["tip_ft"], "radial_factor": j["radial_factor"], "radial_ft": j["radial_ft"],
                     "eps_r": j["eps_r"], "_Q": j.get("coil_Q")}
    if not rows:
        raise SystemExit("no rows: the database was not made by the current engine code (store.code_hash)")
    for cid, w, L, R, X, agt, cir in con.execute("select config_id, whip_ft, coil_uH, R_corr, X, agt, coil_I_ratio from oppoint where kind='X0'"):
        r = rows.get(cid)
        if r is None:
            continue
        base = r["loading"] in ("base", "5/8")
        r.update(whip_ft=w, R=R, agt_dB=10 * math.log10(agt),
                 coil_uH=(-X / (2 * math.pi * r["f_mhz"]) if base else L),
                 coil_ir=(None if base else cir))
    for cid, qs, win, az, G, cdb, ok, eok, swr, sky in con.execute(
            "select config_id, q_scenario, window, az_rule, G_corr, base_coil_dB, agt_ok, energy_ok, swr_feed, sky_corr "
            "from score where pass_id=? and op='X0' and window in ('DX','regional') and az_rule in ('mean','worst')", (pid,)):
        r = rows.get(cid)
        if r is None:
            continue
        want = r["_Q"] if r["loading"] == "mo3" else Q_TABLE
        if qs is None or abs(qs - want) > 1e-9:
            continue
        cdb = cdb or 0.0
        r[("dx_" if win == "DX" else "reg_") + az] = G - cdb
        r["coil_dB"] = cdb
        r["swr"] = swr
        r["eff"] = 10 * math.log10(sky) if sky else None
        if not ok or eok == 0:
            r["bad"] = True
    keep = []
    for r in rows.values():
        if r.get("bad"):
            dropped["AGT or energy check"] += 1
        elif any(r.get(k) is None for k in RES):
            dropped["not scored"] += 1
        else:
            keep.append(r)
    keep.sort(key=lambda r: (ORDER.index(r["band"]), r["f_mhz"], r["loading"], r["soil"], r["n"], r["layout"], r["feed_ft"],
                             -1.0 if r["tip_ft"] is None else r["tip_ft"], r["radial_factor"], r["radial_ft"], r["eps_r"]))
    cols = {k: [round(r[k], ND[k]) if (k in ND and r.get(k) is not None) else r.get(k) for r in keep]
            for k in AX + RES + (OPT_RES if kind == "loaded" else ())}
    return {"meta": {"what": WHAT[kind], "source": os.path.relpath(db_path, ROOT),
                     "scoring_pass": pid, "engine_code_hash": chash, "coil_Q": Q_TABLE, "rows": len(keep), "dropped": dropped,
                     "windows_deg": {"dx": [5, 20], "regional": [20, 45]},
                     "soils": {k: soils[k] for k in sorted(soils)}},
            "columns": cols}


def dump(t):
    return json.dumps(t, separators=(",", ":"), sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    ap.add_argument("--kind", choices=sorted(OUT), default="loaded"); a = ap.parse_args()
    s = dump(extract(a.kind)); out = OUT[a.kind]; name = os.path.relpath(out, ROOT)
    if a.check:
        if not os.path.exists(out) or open(out).read() != s:
            raise SystemExit(f"{name} is not what the database gives: run tools/sweep_table_loaded.py --kind {a.kind}")
        print(f"{name} matches the database"); return
    open(out, "w").write(s)
    m = json.loads(s)["meta"]
    print(f"{m['rows']} rows, pass {m['scoring_pass']}, {len(s) / 1024:.0f} kB; dropped {m['dropped']}")


if __name__ == "__main__":
    main()
