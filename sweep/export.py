#!/usr/bin/env python3
"""Export sweep/results.xlsx from the latest scoring pass (PLAN 'Storage', 'Reporting').

    .venv/bin/python sweep/export.py [--pass N]

Sheets: README (generated from the run metadata, code review F14), Summary (one row per band x mode
x soil x coil Q: best, most practical tied, robust choice, station, recommendation, regional and NVIS
alongside), Best (the tied set, practicality-ranked, with flags), Classes, Robust, Choke (the
choke-check sensitivity, F3), EpsR, Full (one row per configuration x Q scenario at its better tuning,
every window x azimuth rule, for pivots), Skipped, Calibration, Convergence.
dB is DISPLAYED to the workbook's display_decimals_dB; cells and the database keep full precision.
'aimed' is labelled 'best az' (the best azimuth, F16).
"""
import argparse
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import analyse as A
import options as O
import score as SC
import store as S

OUT = os.path.join(HERE, "results.xlsx")
HEAD, FILL = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="44546A")
SWR_FMT, FT_FMT = "0.00", "0.0"
WINDOWS = (("DX", "worst"), ("DX", "mean"), ("DX", "aimed"), ("regional", "worst"), ("regional", "mean"),
           ("regional", "aimed"), ("NVIS", "mean"))


def sheet(wb, title, header, rows, fmts=None, widths=None):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill = HEAD, FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(list(r))
    for col, f in (fmts or {}).items():
        if col not in header:
            continue
        j = header.index(col) + 1
        for row in ws.iter_rows(min_row=2, min_col=j, max_col=j):
            row[0].number_format = f
    for i, h in enumerate(header, 1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(h, max(9, min(28, len(h) + 2)))
    ws.freeze_panes = "A2"
    return ws


def bandwidth(con, cid, op_agt):
    """Share of the segment's 11 sweep points under 2:1 at the feed, and the SWR range (F8)."""
    pts = con.execute("SELECT freq_mhz, R_corr, X FROM impedance WHERE config_id=? AND kind='sweep' "
                      "ORDER BY freq_mhz", (cid,)).fetchall()
    if not pts:
        return None, None, None
    sw = [SC.M.swr(complex(r, x)) for _, r, x in pts]
    return sum(s < 2 for s in sw) / len(sw), min(sw), max(sw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pass", dest="pid", type=int)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    con = S.connect()
    pid = a.pid or con.execute("SELECT MAX(id) FROM scoring_pass").fetchone()[0]
    opts = O.read()
    sc = opts["scoring"]
    dec = int(sc.get("display_decimals_dB", 1))
    DB_FMT = "0" if dec == 0 else "0." + "0" * dec
    tie, marg = float(sc.get("tie_threshold_dB", 0.5)), float(sc.get("marginal_threshold_dB", 1.0))
    meta = dict(con.execute("SELECT key, value FROM meta"))
    ch = con.execute("SELECT c.code_hash FROM score s JOIN config c ON c.id=s.config_id WHERE s.pass_id=? LIMIT 1",
                     (pid,)).fetchone()[0]
    n_cfg, n_ok, cpu = con.execute("SELECT COUNT(*), SUM(status='ok'), SUM(runtime_s) FROM config WHERE code_hash=? "
                                   "AND COALESCE(kind,'grid')='grid'", (ch,)).fetchone()
    n_cc = con.execute("SELECT COUNT(*) FROM config WHERE code_hash=? AND kind='choke_check'", (ch,)).fetchone()[0]
    bands = [b for (b,) in con.execute("SELECT DISTINCT band FROM config WHERE code_hash=?", (ch,))]
    soils = [s for (s,) in con.execute("SELECT DISTINCT soil_name FROM config WHERE code_hash=?", (ch,))]
    runs = [json.loads(v) for k, v in meta.items() if k.startswith("run_")]
    wall = sum(r["wall_s"] for r in runs if not r.get("bands"))   # full-grid invocations
    sp = con.execute("SELECT created, score_code_hash FROM scoring_pass WHERE id=?", (pid,)).fetchone()
    station = opts["station"]

    rows = A.load(con, pid)
    choke_sens, choke_table = A.choke_sensitivity(con, pid, rows)
    for r in rows:
        r["flags"] = A.flags(r, choke_sens)
    A.set_recommended(rows, 12.0)
    rec = A.RECOMMENDED
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    lines = [
        "Portable vertical modelling sweep -- results (generated from the run metadata)",
        f"Bands: {', '.join(sorted(bands, key=lambda b: A.BAND_ORDER.index(b)))}; soils: {', '.join(sorted(soils))}.",
        f"Engine code hash {ch[:12]}; PyNEC canary {meta.get('canary_R')} ohm (FIXED). Scoring pass {pid} "
        f"({sp[0]}), scoring code hash {(sp[1] or '')[:12]}.",
        f"Grid configurations: {n_cfg} ({n_ok} solved; the rest are logged in 'Skipped' with the solver's reason); "
        f"choke-check configurations: {n_cc}. NEC CPU time in the database for this code: {(cpu or 0) / 3600:.1f} h.",
        "",
        "RANK (headline): window EIRP relative to 100 W in dB = AGT-corrected NEC gain (5-20 deg, WORST azimuth,",
        "  linear mean over elevation) minus RG-400 loss (25 ft, 0.37 sqrt(f) dB/100 ft EXTRAPOLATED, Maxwell extra",
        "  loss), internal-ATU L-network loss (Qu 50), the feed-network loss where SWR at the radio > 3:1 (computed,",
        "  flagged FEED-NET), and the series feed coil (5/8 wave, base loading, 30 m). On the 60 m BAND (9.15 W ERP)",
        "  rank = EIRP delivered with the TX power that reaches the cap (column 'TX for cap W'): efficiency cancels.",
        "CHOKE: every grid row models the coax shield (coax_length_ft, down the support then along the ground, radio",
        "  end GROUNDED per K9YC's NEC advice) with the choke as K9YC Table 2's R_S for 13 t RG-400 on a #31 2.4 in toroid",
        "  (5 / 4.8 kOhm on 80-15 m; 12-6 m assumed) plus an assumed reactance. Sheet 'Choke' brackets R_S at 1 and",
        "  2 kOhm, no choke and the ideal choke, 66 ft of coax and an open radio end, with choke watts and common-mode",
        "  current at 100 W. 'No choke' is a hazard row (RF on the coax and the radio), never an option.",
        f"Reporting rule: within {tie} dB of the best in a band x mode x soil x coil-Q group = TIED; {tie}-{marg} dB",
        f"  MARGINAL; > {marg} dB REAL only if the best beats it on every soil and Q scenario; otherwise 'large here,",
        "  sign not robust'. Tied rows are ranked by practicality: hardware not in the kit, wire carried, setup",
        "  steps, tip hazard, match class. Coil Q is a SCENARIO (25/47/100), never a choice.",
        "",
        "Uncertainty by geometry class (code review F12):",
        "  flat elevated radials: against measurement +/-0.15 dB (N6LF C3/C4 cfg 4/C6) at the heights calibrated;",
        "    NUMERICAL convergence is NOT uniform with the coax shield in the model: see table 'convergence' and",
        "    report section 3.2 (on 6 m the lambda/4 rows move by about 1 dB per segment halving);",
        "  sloped radials (flag SLOPE / NEAR-GND): corrected NEC UNDERSTATES the measured slope penalty (calibration",
        "    table, C4 cfg 2 and cfg 3);",
        "  loaded bands: coil Q is a scenario (25/47/100; several dB on 80 m); choke R_S 1-5 kOhm moves short loaded",
        "    radials by several dB (sheet Choke, generated from this pass);",
        "  5/8 wave (flag 5/8-COND): conditional on the coil at 25-50 MHz, unmeasured;",
        "  everything: things not modelled (operator, tripod, surroundings, terrain, the real coax route): NOT estimated.",
        "Flags: SLOPE, NEAR-GND, COIL-Q, 5/8-COND, CHOKE, FEED-NET, AGT-XCHK, CAP, COAX-AZ -- defined in sweep/analyse.py.",
        "AGT tolerance +/-1 dB AND an energy check (lumped losses <= input power); failing rows are excluded.",
        "'best az' = the best azimuth of the window (toward the radial for one radial at low angles).",
        "Reports: docs/audit/2026-10-04-sweep-results.md (read first), docs/audit/2026-10-04-sweep-code-review.md,",
        "  docs/audit/2026-10-03-sweep-pilot.md. Plan: sweep/PLAN.md. Inputs: sweep/options.xlsx.",
    ]
    if rec:
        lines += ["", f"Recommended station (columns 'recommended ...'): {rec}"]
    lines += [f"Station today (columns 'station ...'): {A.STATION_DESC}"]
    for line in lines:
        ws.append([line])
    ws.column_dimensions["A"].width = 125

    # ---- all windows per (config, Q), for Summary/Best/Full
    W = {}
    for win, az in WINDOWS:
        if win == "DX" and az == "worst":
            R = rows
        else:
            R = SC.headline_rows(con, pid, win, az, 3.5)
        for r in R:
            W[(r["config_id"], r["q"], win, az)] = r["rank"]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["band"], r["mode"], r["soil"], r["q"])].append(r)
    rob = SC.robust(rows)
    soil_order = {"good": 0, "avg": 1, "poor": 2}

    def gsort(kv):
        (b, m, s, q) = kv[0]
        return (A.BAND_ORDER.index(b), m, soil_order[s], q or 0)

    sm = []
    for (band, mode, soil, q), g in sorted(groups.items(), key=gsort):
        g = sorted(g, key=lambda r: -r["rank"])
        b = g[0]
        tied = sorted([r for r in g if r["cls"] == "tied"], key=lambda r: r["prac"])
        st = [r for r in g if A.is_station(r)]
        rc = [r for r in g if rec and A.is_recommended(r)]
        rg = rob.get((band, mode, q), [(None, None)])[0]
        best_reg = max(g, key=lambda r: W.get((r["config_id"], r["q"], "regional", "worst"), -99))
        nv = [r for r in g if (r["config_id"], r["q"], "NVIS", "mean") in W]
        best_nv = max(nv, key=lambda r: W[(r["config_id"], r["q"], "NVIS", "mean")]) if nv else None
        robust_desc = None
        if rg[1] is not None:
            any_r = next(r for r in g if r["gkey"] == rg[1]) if any(r["gkey"] == rg[1] for r in g) else None
            robust_desc = A.desc(any_r["cfg"]) if any_r else str(rg[1])
        sm.append([band, mode, soil, q, b["rank"], A.desc(b["cfg"]), " ".join(b["flags"]), b["match"], b["swr_radio"],
                   b["tx_for_cap_W"],
                   A.desc(tied[0]["cfg"]) if tied else None, " ".join(tied[0]["flags"]) if tied else None, len(tied),
                   robust_desc, rg[0],
                   st[0]["delta"] if st else None, st[0]["cls"] if st else None, st[0]["match"] if st else None,
                   st[0]["swr_radio"] if st else None,
                   rc[0]["delta"] if rc else None, rc[0]["cls"] if rc else None, rc[0]["match"] if rc else None,
                   rc[0]["swr_radio"] if rc else None,
                   W.get((best_reg["config_id"], best_reg["q"], "regional", "worst")), A.desc(best_reg["cfg"]),
                   W[(best_nv["config_id"], best_nv["q"], "NVIS", "mean")] if best_nv else None,
                   A.desc(best_nv["cfg"]) if best_nv else None])
    hdr = ["band", "mode", "soil", "coil Q", "best rank dB", "best configuration", "best flags", "best match",
           "best SWR radio", "TX for cap W", "most practical tied", "its flags", "n tied", "robust choice (all soils)",
           "robust max regret dB", "station behind dB", "station class", "station match", "station SWR radio",
           "recommended behind dB", "recommended class", "recommended match", "recommended SWR radio",
           "best regional (worst az) dB", "best regional configuration", "best NVIS (mean az) dB",
           "best NVIS configuration"]
    fm = {h: DB_FMT for h in hdr if h.endswith(" dB")}
    fm.update({h: SWR_FMT for h in hdr if "SWR" in h})
    fm["TX for cap W"] = "0"
    sheet(wb, "Summary", hdr, sm, fm, {"best configuration": 55, "most practical tied": 55,
                                        "robust choice (all soils)": 55, "best regional configuration": 45,
                                        "best NVIS configuration": 45})

    def line(r):
        c = r["cfg"]
        tipv = c["feed_ft"] if c["tip_ft"] is None else c["tip_ft"]
        return [c["band"], c["mode"], r["soil"], r["q"], r["cls"], r["delta"], r["rank"], r["net"], r["G_corr"],
                W.get((r["config_id"], r["q"], "regional", "worst")), W.get((r["config_id"], r["q"], "NVIS", "mean")),
                A.desc(c), " ".join(r["flags"]), c["n"], c.get("layout"), c["feed_ft"], A.tip(c), c["radial_ft"],
                c["radial_length"], c["whip_mode"], c.get("loading"), r["op"], r["whip"], r["coil"], r["match"],
                r["swr_feed"], r["swr_radio"], r["coax_dB"], r["atu_dB"], r["feed_match_dB"], r["base_coil_dB"],
                r["tx_for_cap_W"], c["n"] * c["radial_ft"], ["low", "medium", "high"][SC.HAZ(tipv)], r["config_id"]]
    hdr2 = ["band", "mode", "soil", "coil Q", "class", "behind best dB", "rank dB", "net dB", "G corr dBi",
            "regional rank dB", "NVIS rank dB", "configuration", "flags", "n", "layout", "feed ft", "tips",
            "radial ft", "radial option", "whip mode", "loading", "tuning", "whip ft", "coil uH", "match",
            "SWR feed", "SWR radio", "coax dB", "ATU dB", "feed network dB", "feed coil dB", "TX for cap W",
            "wire carried ft", "tip hazard", "config_id"]
    fm2 = {h: DB_FMT for h in hdr2 if h.endswith(" dB") or h.endswith("dBi")}
    fm2.update({"radial ft": FT_FMT, "whip ft": "0.00", "coil uH": "0.00", "SWR feed": SWR_FMT, "SWR radio": SWR_FMT,
                "wire carried ft": "0", "TX for cap W": "0"})
    order = lambda r: (A.BAND_ORDER.index(r["band"]), r["mode"], soil_order[r["soil"]], r["q"] or 0, r["prac"])
    sheet(wb, "Best", hdr2, [line(r) for r in sorted([r for r in rows if r["cls"] == "tied"], key=order)], fm2,
          {"configuration": 60, "flags": 22})
    sheet(wb, "Classes", hdr2, [line(r) for r in sorted(rows, key=lambda r: (A.BAND_ORDER.index(r["band"]), r["mode"],
                                                                            soil_order[r["soil"]], r["q"] or 0,
                                                                            r["delta"]))], fm2,
          {"configuration": 60, "flags": 22})
    # robust
    per = defaultdict(dict)
    for r in rows:
        per[(r["band"], r["mode"], r["q"], r["gkey"])][r["soil"]] = r
    rr = []
    for (band, mode, q), lst in sorted(rob.items(), key=lambda kv: (A.BAND_ORDER.index(kv[0][0]), kv[0][1], kv[0][2] or 0)):
        for reg, g in lst[:15]:
            d = per[(band, mode, q, g)]
            any_r = next(iter(d.values()))
            rr.append([band, mode, q, reg, "robust-tied" if reg <= tie else "", A.desc(any_r["cfg"]),
                       " ".join(any_r["flags"]), d.get("good", {}).get("rank"), d.get("avg", {}).get("rank"),
                       d.get("poor", {}).get("rank"), any_r["cfg"]["n"] * any_r["cfg"]["radial_ft"]])
    sheet(wb, "Robust", ["band", "mode", "coil Q", "max regret dB", "", "configuration", "flags", "rank good dB",
                         "rank avg dB", "rank poor dB", "wire carried ft"], rr,
          {"max regret dB": DB_FMT, "rank good dB": DB_FMT, "rank avg dB": DB_FMT, "rank poor dB": DB_FMT,
           "wire carried ft": "0"}, {"configuration": 60})
    sheet(wb, "Choke", ["band", "soil", "coil Q", "variant", "configuration", "rank, grid (K9YC, 25 ft, grounded) dB",
                        "rank, this variant dB", "change dB", "choke W at 100 W (variant)", "choke W at 100 W (grid)",
                        "CM current at the foot of the support A (variant)", "CM current into the radio end A",
                        "radio-end voltage V (open variants)"],
          [[t["band"], t["soil"], t["q"], t["variant"], t["desc"], t["grid_rank"], t["rank"], t["change"], t["choke_W"],
            t["grid_choke_W"], t["cm_foot_A"], t["cm_end_A"], t["v_end"]]
           for t in sorted(choke_table, key=lambda t: (A.BAND_ORDER.index(t["band"]), t["desc"], t["soil"], t["variant"]))],
          {"rank, grid (K9YC, 25 ft, grounded) dB": DB_FMT, "rank, this variant dB": DB_FMT, "change dB": "0.00",
           "choke W at 100 W (variant)": "0", "choke W at 100 W (grid)": "0",
           "CM current at the foot of the support A (variant)": "0.00", "CM current into the radio end A": "0.00",
           "radio-end voltage V (open variants)": "0"}, {"configuration": 60})
    # eps_r
    allr = SC.headline_rows(con, pid, "DX", "worst", None)
    idx = {(r["band"], r["mode"], r["soil"], r["q"], SC.geom_key(r["cfg"])[:5] + SC.geom_key(r["cfg"])[6:],
            r["cfg"]["eps_r"]): r for r in allr}
    er = []
    for k, r in idx.items():
        if k[-1] != 3.5 and k[:-1] + (3.5,) in idx:
            b = idx[k[:-1] + (3.5,)]
            er.append([k[0], k[1], k[2], k[3], k[-1], A.desc(r["cfg"]), r["rank"] - b["rank"],
                       r["swr_feed"] - b["swr_feed"]])
    sheet(wb, "EpsR", ["band", "mode", "soil", "coil Q", "eps_r", "configuration", "rank change vs 3.5 dB",
                       "SWR change"], er, {"rank change vs 3.5 dB": "0.00", "SWR change": "0.00"},
          {"configuration": 60})
    # full: one row per configuration x Q at its better tuning, every window
    sky = {(cid, k): s for cid, k, s in con.execute("SELECT config_id, kind, sky/agt FROM oppoint")}
    fr = []
    for r in sorted(allr, key=lambda r: (A.BAND_ORDER.index(r["band"]), r["mode"], soil_order[r["soil"]], r["q"] or 0)):
        c = r["cfg"]
        bw = bandwidth(con, r["config_id"], None) if not SC.needs_base_coil(c, {"solver_status": ""}) else (None,) * 3
        fr.append([c["band"], c["mode"], r["soil"], r["q"], c["n"], c.get("layout"), c["feed_ft"], A.tip(c),
                   c["radial_length"], c["radial_ft"], c["whip_mode"], c.get("loading"), c["eps_r"], r["op"]] +
                  [W.get((r["config_id"], r["q"], w, z)) if c["eps_r"] == 3.5 else None for w, z in WINDOWS] +
                  [r["rank"], r["net"], r["G_corr"], r["coax_dB"], r["atu_dB"], r["feed_match_dB"], r["base_coil_dB"],
                   r["swr_feed"], r["swr_radio"], r["match"], r["tx_for_cap_W"], sky.get((r["config_id"], r["op"])),
                   bw[0], bw[1], bw[2], " ".join(A.flags(r, choke_sens)), r["config_id"]])
    wh = [f"{w} {'best az' if z == 'aimed' else z} rank dB" for w, z in WINDOWS]
    hdrf = ["band", "mode", "soil", "coil Q", "n", "layout", "feed ft", "tips", "radial option", "radial ft",
            "whip mode", "loading", "eps_r", "tuning"] + wh + \
           ["rank dB (DX worst)", "net dB (DX worst)", "G corr dBi (DX worst)", "coax dB", "ATU dB", "feed network dB",
            "feed coil dB", "SWR feed", "SWR radio", "match", "TX for cap W", "sky-wave fraction (not efficiency)",
            "segment share under 2:1", "segment SWR min", "segment SWR max", "flags", "config_id"]
    fmf = {h: DB_FMT for h in hdrf if " dB" in h or "dBi" in h}
    fmf.update({"radial ft": FT_FMT, "SWR feed": SWR_FMT, "SWR radio": SWR_FMT, "TX for cap W": "0",
                "sky-wave fraction (not efficiency)": "0.000", "segment share under 2:1": "0%",
                "segment SWR min": SWR_FMT, "segment SWR max": SWR_FMT})
    sheet(wb, "Full", hdrf, fr, fmf)
    sk = con.execute("SELECT band, mode, reason, combo_json FROM skipped WHERE run_id IN (SELECT run_id FROM skipped "
                     "ORDER BY id DESC LIMIT 1)").fetchall()
    sheet(wb, "Skipped", ["band", "mode", "reason", "combination"], sk, widths={"reason": 60, "combination": 90})
    sheet(wb, "Calibration", ["id", "item", "condition", "quantity", "predicted", "pred_lo", "pred_hi", "measured",
                              "units", "tolerance", "verdict", "note"],
          con.execute("SELECT id, item, condition, quantity, predicted, pred_lo, pred_hi, measured, units, tolerance,"
                      " verdict, note FROM calibration ORDER BY id, item, condition, quantity").fetchall(),
          {"predicted": "0.000", "pred_lo": "0.000", "pred_hi": "0.000"}, {"note": 60, "condition": 26})
    sheet(wb, "Convergence", ["band", "configuration", "seg ft", "whip ft / coil uH", "R", "AGT", "R x AGT",
                              "G corr dBi", "G raw dBi"],
          con.execute("SELECT * FROM convergence ORDER BY band, label, seg_ft DESC").fetchall(),
          {"G corr dBi": "0.000", "G raw dBi": "0.000", "R": "0.00", "R x AGT": "0.00", "AGT": "0.0000"},
          {"configuration": 34})
    wb.save(a.out)
    print(f"wrote {a.out}: {len(rows)} headline rows, {len(fr)} full rows, pass {pid}, wall {wall:.0f} s")


if __name__ == "__main__":
    main()
