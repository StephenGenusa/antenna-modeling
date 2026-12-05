#!/usr/bin/env python3
"""D1 (docs/project-mandate.md): the designer's data layer for the end-fed half wave.

Extracts, from sweep/efhw_matrix.sqlite, one row per modelled set-up of the main matrix (the base feed model, no
numerical companion variants) exactly as sweep/efhw_report.py quotes it: its printed segment grid, its gain rule (AGT,
flux-twin budget correction, raw gain for NO-AGT rows, null where not quotable) and its convergence test. Refuses if any
stored row is stale. Writes tools/efhw_table.json (committed).

    .venv/bin/python tools/efhw_table.py            # write tools/efhw_table.json
    .venv/bin/python tools/efhw_table.py --check    # exit 1 if the file is not what the database gives

Unlike the verticals, the EFHW matrix is a set of discrete set-ups (geometry x return path), crossed with coax length
(15, 25, 35 ft) and soil (four). Columns (one list per column, rows aligned):
  axes     band, f_mhz, geometry, wire_ft, ret (R1..R6), cp_ft, cp_route, choke_rs, choke_at_ft, coax_ft, soil,
           seg_ft (the printed grid)
  results  R, X           feed impedance, ohm (R_corr = R after the average-gain-test correction)
           dx_mean, dx_worst, reg_mean, reg_worst    gain, dBi, as the report quotes it; null = not quotable
           eff          10 log10 of the share of input power radiated to the sky
           cp_share, sh_share   share of the return current on the counterpoise / on the coax shield
           gain_rule    the report's rule for this row: ok | agt | raw | fail | none
           not_conv     quantities that change between the segment grids by more than the report allows (blank = none;
                        gains at 0.05 dB)
           conv_dB      largest move of a raw gain between the two finest grids, to hold against the mandate's 0.25 dB
           flags        the row's flags, abbreviated as sweep/efhw_report.py does (RR = resonant return path,
                        NA = no average-gain test, so gains are not quotable, CS / CPS = coax / counterpoise short,
                        HT = feed above the calibrated height); AGT-FALLBACK and voltage-path flags are left out
The impedance sweeps across the band (the imp table, 76 MB) are not in this file.
"""
import argparse, json, math, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "efhw_table.json")
DB = os.path.join(ROOT, "sweep", "efhw_matrix.sqlite")
ORDER = ["80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"]
AX = ("band", "f_mhz", "geometry", "wire_ft", "ret", "cp_ft", "cp_route", "choke_rs", "choke_at_ft", "coax_ft", "soil", "seg_ft")
RES = ("R", "X", "R_corr", "dx_mean", "dx_worst", "reg_mean", "reg_worst", "eff", "cp_share", "sh_share", "gain_rule", "not_conv", "conv_dB", "flags")
ND = {"f_mhz": 4, "wire_ft": 3, "R": 1, "X": 1, "R_corr": 1, "dx_mean": 3, "dx_worst": 3, "reg_mean": 3, "reg_worst": 3,
      "eff": 3, "cp_share": 4, "sh_share": 4, "conv_dB": 3}
GAINS = ("dx_mean", "dx_worst", "reg_mean", "reg_worst")
CONV_TOL_DB = 0.50                # mandate §4.1: rows still diverging > 0.50 dB are marked n/q (null gains)


def conv_db(by):
    """Largest move of a raw gain (dB) between the two finest segment grids; None with one grid. The report's own test
    (efhw_run.conv_flags) is at 0.05 dB; this is the figure to hold against the mandate's 0.25 dB."""
    g = sorted(by)
    if len(g) < 2:
        return None
    a, b = by[g[0]], by[g[1]]
    m = [abs(a[q] - b[q]) for q in GAINS if a.get(q) is not None and b.get(q) is not None]
    return max(m) if m else None


def extract():
    sys.path.insert(0, os.path.join(ROOT, "sweep"))
    import efhw_run as R, efhw_matrix as M, efhw_report as ER
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    h = R.code_hash()
    stale = con.execute("select count(*) from run where code_hash not in (?, ?)",
                        (h, __import__("efhw_extra").code_hash())).fetchone()[0]
    if stale:
        raise SystemExit(f"{stale} rows were not made by the current producer code: the table would be stale")
    D = ER.Data(con)                      # the report's own reading: printed grid, gain rule, convergence
    inputs = {}
    for label, seg, inp in con.execute("select label, seg_ft, inputs_json from run where status='ok'"):
        p = [x.strip() for x in label.split("|")]
        if len(p) == 6:
            inputs[(" | ".join(p), seg)] = json.loads(inp)
    rows, dropped = [], {"no printed row": 0, "unconverged_nq": 0}
    for base in D.rows:
        o = D.prow(base)
        if o is None:
            dropped["no printed row"] += 1
            continue
        g = D.pgrid(base)
        i = inputs[(base, g)]
        _, band, geom, ret, coax, soil = [x.strip() for x in base.split("|")]
        st = D.state(base)
        fl = sorted({ER.ABBR.get(f, f) for f in o.get("flags") or [] if f in ER.ABBR})
        cd = conv_db(D.series(base))
        gains = {q: D.gain(base, q) for q in GAINS}
        grule = st[0]
        if cd is not None and cd > CONV_TOL_DB and any(v is not None for v in gains.values()):
            gains = {q: None for q in GAINS}
            grule = "unconv"
            dropped["unconverged_nq"] += 1
        rows.append({"band": band, "f_mhz": i["f_mhz"], "geometry": geom, "wire_ft": i["wire_ft"], "ret": i["ret"],
                     "cp_ft": i.get("cp_ft"), "cp_route": i.get("cp_route"),
                     "choke_rs": None if i.get("choke_rs") is None else str(i["choke_rs"]), "choke_at_ft": i.get("choke_at_ft"),
                     "coax_ft": i["coax_ft"], "soil": soil, "seg_ft": g,
                     "R": o["R"], "X": o["X"], "R_corr": o["R_corr"], **gains,
                     "eff": 10 * math.log10(o["sky"]) if o.get("sky") else None,
                     "cp_share": D.val(base, "cp_share"), "sh_share": D.val(base, "sh_share"),
                     "gain_rule": grule, "not_conv": " ".join(sorted(D.nc(base))), "conv_dB": cd,
                     "flags": " ".join(fl)})
    rows.sort(key=lambda r: (ORDER.index(r["band"]), r["geometry"], r["ret"], r["cp_ft"] or 0, r["cp_route"] or "",
                             r["choke_rs"] or "", r["choke_at_ft"] or 0, r["coax_ft"], r["soil"]))
    rnd = lambda k, v: round(v, ND[k]) if (k in ND and v is not None) else v
    cols = {k: [rnd(k, r[k]) for r in rows] for k in AX + RES}
    return {"meta": {"what": "end-fed half wave, main matrix, as sweep/efhw_report.py quotes it", "source": "sweep/efhw_matrix.sqlite",
                     "producer_code_hash": h, "rows": len(rows), "dropped": dropped, "report_grid_ft": ER.REPORT_GRID,
                     "finer_grid_ft": ER.FINER, "windows_deg": {"dx": [5, 20], "regional": [20, 45]}, "flag_abbr": ER.ABBR},
            "columns": cols}


def dump(t):
    return json.dumps(t, separators=(",", ":"), sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    s = dump(extract())
    if a.check:
        if not os.path.exists(OUT) or open(OUT).read() != s:
            raise SystemExit("tools/efhw_table.json is not what the database gives: run tools/efhw_table.py")
        print("tools/efhw_table.json matches the database"); return
    open(OUT, "w").write(s)
    m = json.loads(s)["meta"]
    print(f"{m['rows']} rows, {len(s) / 1024:.0f} kB; dropped {m['dropped']}")


if __name__ == "__main__":
    main()
