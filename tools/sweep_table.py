#!/usr/bin/env python3
"""D1 (docs/project-mandate.md): the designer's data layer for the full-size quarter-wave vertical.

Extracts, from sweep/results.sqlite, one row per modelled antenna of the CURRENT engine code and the latest scoring pass
and writes tools/sweep_table.json, which is committed. Nothing downstream needs the 9.4 GB database.
tools/check_sweep_table.py tests interpolation over this file.

    .venv/bin/python tools/sweep_table.py            # write tools/sweep_table.json
    .venv/bin/python tools/sweep_table.py --check    # exit 1 if the file is not what the database gives

Columns (one list per column, rows aligned):
  axes     band, f_mhz, soil, n, layout, feed_ft, tip_ft (null = flat), radial_factor, radial_ft, eps_r
  results  whip_ft   resonant whip length (X = 0)
           R         feed resistance at resonance, AGT-corrected, ohm
           swr       SWR at the feed at resonance
           dx_mean, dx_worst, reg_mean, reg_worst
                     AGT-corrected gain, dBi, in the DX (5-20 deg) and regional (20-45 deg) elevation windows,
                     averaged over azimuth / in the weakest azimuth
           eff       10 log10 of the share of input power radiated to the sky, AGT-corrected
           agt_dB    the average-gain-test correction that was applied (a quality figure, not a result)
Rows that fail the sweep's own checks (AGT outside the scoring tolerance, energy check) are left out and counted.
"""
import argparse, json, math, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "sweep_table.json")
DB = os.path.join(ROOT, "sweep", "results.sqlite")
AX = ("band", "f_mhz", "soil", "n", "layout", "feed_ft", "tip_ft", "radial_factor", "radial_ft", "eps_r")
RES = ("whip_ft", "R", "swr", "dx_mean", "dx_worst", "reg_mean", "reg_worst", "eff", "agt_dB")
ND = {"f_mhz": 4, "radial_ft": 3, "whip_ft": 3, "R": 2, "swr": 3, "dx_mean": 3, "dx_worst": 3, "reg_mean": 3, "reg_worst": 3, "eff": 3, "agt_dB": 3}
ORDER = ["80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"]


def extract():
    sys.path.insert(0, os.path.join(ROOT, "sweep"))
    import store as S
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    pid = con.execute("select max(pass_id) from score").fetchone()[0]
    chash = S.code_hash()
    rows, dropped, soils = {}, {"not scored": 0, "AGT or energy check": 0}, {}
    for cid, js in con.execute("select id, inputs_json from config where kind='grid' and status='ok' and loaded=0 and whip_mode='1/4' and code_hash=?", (chash,)):
        j = json.loads(js)
        if soils.setdefault(j["soil_name"], list(j["soil"])) != list(j["soil"]):
            raise SystemExit(f"soil {j['soil_name']} has two definitions")
        rows[cid] = {"band": j["band"], "f_mhz": j["f_mhz"], "soil": j["soil_name"], "n": j["n"], "layout": j["layout"], "feed_ft": j["feed_ft"],
                     "tip_ft": j["tip_ft"], "radial_factor": j["radial_factor"], "radial_ft": j["radial_ft"], "eps_r": j["eps_r"]}
    if not rows:
        raise SystemExit("no rows: the database was not made by the current engine code (store.code_hash)")
    for cid, win, az, G, ok, eok, swr, sky in con.execute(
            "select config_id, window, az_rule, G_corr, agt_ok, energy_ok, swr_feed, sky_corr from score where pass_id=? and op='X0' and window in ('DX','regional') and az_rule in ('mean','worst')", (pid,)):
        r = rows.get(cid)
        if r is None:
            continue
        r[("dx_" if win == "DX" else "reg_") + az] = G
        r["swr"] = swr
        r["eff"] = 10 * math.log10(sky) if sky else None
        if not ok or eok == 0:
            r["bad"] = True
    for cid, w, R, agt in con.execute("select config_id, whip_ft, R_corr, agt from oppoint where kind='X0'"):
        if cid in rows:
            rows[cid].update(whip_ft=w, R=R, agt_dB=10 * math.log10(agt))
    keep = []
    for r in rows.values():
        if r.get("bad"):
            dropped["AGT or energy check"] += 1
        elif any(r.get(k) is None for k in RES):
            dropped["not scored"] += 1
        else:
            keep.append(r)
    keep.sort(key=lambda r: (ORDER.index(r["band"]), r["f_mhz"], r["soil"], r["n"], r["layout"], r["feed_ft"], -1.0 if r["tip_ft"] is None else r["tip_ft"],
                             r["radial_factor"], r["eps_r"]))
    cols = {k: [round(r[k], ND[k]) if k in ND else r[k] for r in keep] for k in AX + RES}
    return {"meta": {"what": "full-size quarter-wave vertical, unloaded bands, at resonance", "source": "sweep/results.sqlite", "scoring_pass": pid,
                     "engine_code_hash": chash, "rows": len(keep), "dropped": dropped,
                     "windows_deg": {"dx": [5, 20], "regional": [20, 45]}, "soils": {k: soils[k] for k in sorted(soils)}},
            "columns": cols}


def dump(t):
    return json.dumps(t, separators=(",", ":"), sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    s = dump(extract())
    if a.check:
        if not os.path.exists(OUT) or open(OUT).read() != s:
            raise SystemExit("tools/sweep_table.json is not what the database gives: run tools/sweep_table.py")
        print("tools/sweep_table.json matches the database"); return
    open(OUT, "w").write(s)
    m = json.loads(s)["meta"]
    print(f"{m['rows']} rows, pass {m['scoring_pass']}, {len(s) / 1024:.0f} kB; dropped {m['dropped']}")


if __name__ == "__main__":
    main()
