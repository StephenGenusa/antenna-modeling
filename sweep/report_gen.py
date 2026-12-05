#!/usr/bin/env python3
"""Generate every table in docs/audit/2026-10-04-sweep-results.md from the FINAL scoring pass
(round 2, N1: hand-copied choke figures had drifted from the database).

Each table lives between markers in the report:
    <!-- GEN:name -->  ...generated...  <!-- /GEN:name -->
and is rewritten in place. Prose around them is hand-written and must not quote numbers that
are not in a generated block.

    .venv/bin/python sweep/report_gen.py            # rewrite the blocks
    .venv/bin/python sweep/report_gen.py --check    # exit 1 if any block differs from the data
"""
import argparse
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import analyse as A
import models as M
import score as SC
import store as S

REPORT = os.path.join(ROOT, "docs", "audit", "2026-10-04-sweep-results.md")
SOILS = ("good", "avg", "poor")
UNLOADED = ("30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m")


HT_NOTE = ("HT-UNCAL, ‡: feed above 4 ft. No measurement with a stated geometry covers a feed above 48 in: "
           "C7 ends there and its 48 in point fails, and N6LF's only higher point (QEX Nov/Dec 2009, base 6 ft) "
           "leaves its radial slope unstated, so it is a bracket, not a calibration (C8, "
           "`docs/audit/2026-10-19-sweep-hygiene.md` §3). These rows' errors are unknown in size and sign.")


def ht(feed_ft):
    """The column-header mark for a feed height no calibration covers (analyse.HT_CAL_MAX_FT)."""
    return " ‡" if feed_ft > A.HT_CAL_MAX_FT else ""


def d1(x):
    return "—" if x is None else f"{x:.1f}"


def sgn(x):
    return "—" if x is None else f"{x:+.1f}".replace("-", "−")


def sgn2(x):
    return "—" if x is None else f"{x:+.2f}".replace("-", "−")


def rng(v):
    v = [x for x in v if x is not None]
    if not v:
        return "—"
    a, b = min(v), max(v)
    return sgn(a) if sgn(a) == sgn(b) else f"{sgn(a)} to {sgn(b)}"


def cls_of(worst):
    return "tied" if worst <= 0.5 else ("marginal" if worst <= 1.0 else "real")


class Data:
    def __init__(self, con, pid):
        self.con, self.pid = con, pid
        self.rows = A.load(con, pid)
        self.cs, self.choke = A.choke_sensitivity(con, pid, self.rows)
        for r in self.rows:
            r["flags"] = A.flags(r, self.cs)
        self.groups = defaultdict(list)
        for r in self.rows:
            self.groups[(r["band"], r["mode"], r["soil"], r["q"])].append(r)
        self.best = {g: max(v, key=lambda r: r["rank"]) for g, v in self.groups.items()}
        self.by = defaultdict(dict)                   # band -> {(key, mode, soil, q): row}
        for g, v in self.groups.items():
            for r in v:
                self.by[g[0]][(A.key(r),) + g[1:]] = r
        self.scen = defaultdict(set)
        for g in self.groups:
            self.scen[g[0]].add(g[1:])
        self.reg = {(r["config_id"], r["q"]): r["rank"] for r in SC.headline_rows(con, pid, "regional", "worst")}
        self.nvis = {(r["config_id"], r["q"]): r["rank"] for r in SC.headline_rows(con, pid, "NVIS", "mean")}
        # the engine hash of THIS pass's rows (not meta's, which names the latest run started)
        h = con.execute("SELECT c.code_hash FROM score s JOIN config c ON c.id=s.config_id WHERE s.pass_id=? LIMIT 1",
                        (pid,)).fetchone()[0]
        self.sym = {(f, n): L for f, n, L in con.execute("SELECT f_mhz, n, length_ft FROM sym WHERE code_hash=?", (h,))}
        self.code_hash = h

    def bands(self):
        return [b for b in A.BAND_ORDER if b in self.by]

    def shortfalls(self, band, k):
        """[(mode, soil, q, behind best, row)] for geometry key k over every group of the band."""
        out = []
        for (mode, soil, q) in sorted(self.scen[band], key=lambda t: (t[0], SOILS.index(t[1]), t[2] or 0)):
            r = self.by[band].get((k, mode, soil, q))
            if r is not None:
                out.append((mode, soil, q, self.best[(band, mode, soil, q)]["rank"] - r["rank"], r))
        return out

    def complete(self, band, k, mode=None):
        sf = self.shortfalls(band, k)
        if mode is not None:
            sf = [t for t in sf if t[0] == mode]
            need = len([x for x in self.scen[band] if x[0] == mode])
        else:
            need = len(self.scen[band])
        return sf if len(sf) == need else None

    def rows_of(self, band):
        """60 m is two different rules (9.15 W ERP band, 100 W ERP channels): report them apart."""
        if band == "60 m":
            return [("60 m band (9.15 W ERP)", "band (CW/USB/data)"), ("60 m channels", "channels (CW/USB/data)")]
        return [(band, None)]


# ------------------------------------------------------------------ blocks
def kit_rows(D, feed):
    spec = A.rec_spec(D.rows, feed)
    return spec


def whip_tip_ft(c, whip):
    base = c["feed_ft"] + ((M.MO3_IN + M.COIL_IN) / 12 if c.get("loading") == "mo3" else 0.0)
    return base + (whip or 0.0)


def central(sf, mode_pref=("CW", "band (CW/USB/data)")):
    """The avg-soil, Q 47 (or Q-free) CW row of a shortfall list."""
    for m in mode_pref:
        for mode, soil, q, d, r in sf:
            if mode == m and soil == "avg" and q in (47.0, None):
                return r
    return sf[0][4]


def block_rec(D, feed):
    spec = A.rec_spec(D.rows, feed)
    lines = ["| Band | Radials (3 ×, UL 1015) | Feed | Whip / coil (avg soil) | Whip tip above ground | "
             "Tip supports | Match, SWR at radio (avg) | Behind best, CW, Q 47: good / avg / poor | "
             "Worst over every mode × soil × Q | Class | Flags |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for band0 in D.bands():
      for band, mode in D.rows_of(band0):
        k = spec.get(band0)
        sf = D.complete(band0, k, mode) if k else None
        if not sf:
            lines.append(f"| {band} | — | — | — | — | — | — | — | not in the grid at this height | — | — |")
            continue
        r = central(sf)
        c = r["cfg"]
        cut = c["radial_length"].replace(" (stack)", "")
        cut = f"{A.ftin(c['radial_ft'])} ({cut})"
        wm = {"1/4": "λ/4", "5/8": "5/8 λ + JPC-350 at the feed", "3/4": "3/4 λ"}[c["whip_mode"]]
        coil = f", MO-3 + {r['coil']:.2f} µH" if r.get("coil") else ""
        whip = f"{wm}: {A.ftin(r['whip'])}{coil}" if r.get("whip") else wm
        tipft = whip_tip_ft(c, r.get("whip"))
        n_sup, h_sup = SC.tip_supports(c)
        soils = []
        for s in SOILS:
            v = [d for (mode, soil, q, d, rr) in sf if soil == s and q in (47.0, None) and mode == r["mode"]]
            soils.append(d1(v[0]) if v else "—")
        worst = max(d for (_, _, _, d, _) in sf)
        fl = sorted({f for (_, _, _, _, rr) in sf for f in rr["flags"]})
        lines.append(f"| {band} | {cut} | {c['feed_ft']:g} ft | {whip} | {tipft:.0f} ft | {n_sup} × {h_sup:g} ft | "
                     f"{r['match']} {r['swr_radio']:.1f} | {' / '.join(soils)} | {d1(worst)} | {cls_of(worst)} | "
                     f"{', '.join(fl) or '—'} |")
    if feed > A.HT_CAL_MAX_FT:
        lines += ["", HT_NOTE]
    return "\n".join(lines)


def block_sloped(D):
    lines = ["| Band | Flat at 8 ft | Flat at 12 ft | 12 ft, tips 5 ft | 12 ft, tips 4 ft | 12 ft, tips 3 ft | "
             "12 ft, tips 2 ft |", "|---|---|---|---|---|---|---|"]
    spec12 = A.rec_spec(D.rows, 12.0)
    for band0 in D.bands():
      for band, mode in D.rows_of(band0):
        cells = []
        for feed, tip in ((8.0, None), (12.0, None), (12.0, 5.0), (12.0, 4.0), (12.0, 3.0), (12.0, 2.0)):
            spec = spec12.get(band0)
            if spec is None:
                cells.append("—")
                continue
            k = (spec[0], feed, tip) + spec[3:]
            sf = D.complete(band0, k, mode)
            cells.append(d1(max(d for (_, _, _, d, _) in sf)) if sf else "—")
        lines.append(f"| {band} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block_station(D):
    lines = ["| Band | Behind best, CW, Q 47: good / avg / poor | Worst over every group | Class (worst) | "
             "Match, SWR at radio (avg) | Flags |", "|---|---|---|---|---|---|"]
    for band0 in D.bands():
      for band, mode in D.rows_of(band0):
        st = [r for r in D.rows if r["band"] == band0 and A.is_station(r)]
        if not st:
            continue
        k = A.key(st[0])
        sf = D.complete(band0, k, mode)
        if not sf:
            continue
        r = central(sf)
        soils = []
        for s in SOILS:
            v = [d for (mode, soil, q, d, rr) in sf if soil == s and q in (47.0, None) and mode == r["mode"]]
            soils.append(d1(v[0]) if v else "—")
        worst = max(d for (_, _, _, d, _) in sf)
        fl = sorted({f for (_, _, _, _, rr) in sf for f in rr["flags"]})
        lines.append(f"| {band} | {' / '.join(soils)} | {d1(worst)} | {cls_of(worst)} | {r['match']} "
                     f"{r['swr_radio']:.1f} | {', '.join(fl) or '—'} |")
    lines += ["", HT_NOTE]
    return "\n".join(lines)


def block_bands(D):
    lines = ["| Band, mode | Best (avg soil, Q 47) | Its rank dB | Flags | Robust across soils (Q 47): max regret | "
             "Best regional (avg) | Best NVIS (avg) |", "|---|---|---|---|---|---|---|"]
    rob = SC.robust(D.rows)
    for band in D.bands():
        for mode in sorted({m for (m, s, q) in D.scen[band]}):
            q = 47.0 if (mode, "avg", 47.0) in D.scen[band] else None
            g = D.groups.get((band, mode, "avg", q))
            if not g:
                continue
            b = D.best[(band, mode, "avg", q)]
            rg = rob.get((band, mode, q), [(None, None)])[0]
            rr = next((r for r in g if r["gkey"] == rg[1]), None)
            breg = max(g, key=lambda r: D.reg.get((r["config_id"], r["q"]), -99))
            nv = [r for r in g if (r["config_id"], r["q"]) in D.nvis]
            bn = max(nv, key=lambda r: D.nvis[(r["config_id"], r["q"])]) if nv else None
            lines.append(f"| {band} {mode.split(' ')[0]} | {A.desc(b['cfg'])} | {sgn(b['rank'])} | "
                         f"{', '.join(b['flags']) or '—'} | "
                         f"{A.desc(rr['cfg']) + ': ' + d1(rg[0]) if rr else '—'} | "
                         f"{sgn(D.reg[(breg['config_id'], breg['q'])])}: {A.desc(breg['cfg'])} | "
                         + (f"{sgn(D.nvis[(bn['config_id'], bn['q'])])}: {A.desc(bn['cfg'])}" if bn else "—") + " |")
    lines += ["", HT_NOTE]
    return "\n".join(lines)


def _choke_agg(D):
    """Per (band, radials) and variant: the change from the grid row (K9YC choke, 25 ft, radio end
    grounded), min..max over soils and feed heights 5/8/12 ft, Q 47 or Q-free; plus choke watts and
    CM current / radio-end voltage at 100 W into the feed."""
    agg = defaultdict(lambda: defaultdict(list))
    for t in D.choke:
        c = t["cfg"]
        if t["q"] not in (47.0, None):
            continue
        ld = {"mo3": "MO-3", "base": "base coil"}.get(c.get("loading"), "")
        wm = " 5/8 λ" if c["whip_mode"] == "5/8" else ""
        k = (t["band"], f"{c['n']} × {c['radial_length'].replace(' (stack)', '').replace(' (lambda/4)', '')}"
             f"{' ' + ld if ld else ''}{wm}")
        a = agg[k]
        a[t["variant"]].append(t["change"])
        a["_gridW"].append(t["grid_choke_W"])
        a["_gridI"].append(t["grid_cm_foot_A"])
        if t["variant"] == "R_S 1 kOhm":
            a["_1kW"].append(t["choke_W"])
        if t["variant"] == "no choke":
            a["_cmI"].append(t["cm_foot_A"])
            a["_cmE"].append(t["cm_end_A"])
        if t["variant"] == "no choke, radio end open":
            a["_V"].append(t["v_end"])
        if t["variant"] == "K9YC, radio end open":
            a["_Vk"].append(t["v_end"])
    return agg


def _span(v, fmt):
    v = [x for x in v if x is not None]
    if not v:
        return "—"
    a, b = fmt.format(min(v)), fmt.format(max(v))
    return a if a == b else f"{a}–{b}"


def _choke_keys(agg):
    return sorted(agg, key=lambda k: (A.BAND_ORDER.index(k[0]), k[1]))


def block_choke(D):
    """The choke's resistance: change from the grid row, choke watts and CM current at 100 W."""
    agg = _choke_agg(D)
    cols = ["ideal choke", "R_S 2 kOhm", "R_S 1 kOhm"]
    lines = ["| Band | Radials | Ideal choke | R_S 2 kΩ | R_S 1 kΩ | Choke W at 100 W delivered (AGT-corrected): K9YC / 1 kΩ | "
             "CM A at the support foot, K9YC | No choke: CM A at the support foot / into the ground at the radio |",
             "|---|---|---|---|---|---|---|---|"]
    for k in _choke_keys(agg):
        a = agg[k]
        lines.append(f"| {k[0]} | {k[1]} | " + " | ".join(rng(a[c]) for c in cols)
                     + f" | {_span(a['_gridW'], '{:.0f}')} / {_span(a['_1kW'], '{:.0f}')} | {_span(a['_gridI'], '{:.2f}')} | "
                     f"{_span(a['_cmI'], '{:.2f}')} / {_span(a['_cmE'], '{:.2f}')} |")
    return "\n".join(lines)


def block_chokebc(D):
    """Boundary conditions (review N2): no choke, radio end open or grounded, 25 or 66 ft of coax."""
    agg = _choke_agg(D)
    cols = ["no choke", "K9YC, radio end open", "no choke, radio end open", "K9YC, 66 ft coax",
            "no choke, 66 ft coax", "K9YC, 66 ft, open", "no choke, 66 ft, open"]
    lines = ["| Band | Radials | No choke, 25 ft, grounded | K9YC, 25 ft, open | No choke, 25 ft, open | "
             "K9YC, 66 ft, grounded | No choke, 66 ft, grounded | K9YC, 66 ft, open | No choke, 66 ft, open | "
             "V at the radio, 25 ft open: K9YC / no choke |", "|---|---|" + "---|" * (len(cols) + 1)]
    for k in _choke_keys(agg):
        a = agg[k]
        lines.append(f"| {k[0]} | {k[1]} | " + " | ".join(rng(a[c]) for c in cols)
                     + f" | {_span(a['_Vk'], '{:.0f}')} / {_span(a['_V'], '{:.0f}')} |")
    return "\n".join(lines)


def block_58(D):
    lines = ["| Band | Q | 5/8 λ over the best other whip, good / avg / poor (dB) |", "|---|---|---|"]
    spec = A.rec_spec(D.rows, 12.0)
    for band in ("12 m", "10 m", "6 m"):
        for q in (25.0, 47.0, 100.0):
            cells = []
            for s in SOILS:
                g = D.groups.get((band, "CW", s, q), [])
                five = [r for r in g if r["cfg"]["whip_mode"] == "5/8" and r["cfg"]["n"] == 3 and r["cfg"]["tip_ft"] is None
                        and r["cfg"]["feed_ft"] == 12.0 and r["cfg"]["radial_length"] == "1.00 x sym"]
                other = [r for r in g if r["cfg"]["whip_mode"] != "5/8" and r["cfg"]["n"] == 3 and r["cfg"]["tip_ft"] is None
                         and r["cfg"]["feed_ft"] == 12.0 and r["cfg"]["radial_length"] == "1.00 x sym"]
                cells.append(sgn(max(r["rank"] for r in five) - max(r["rank"] for r in other)) if five and other else "—")
            lines.append(f"| {band} | {q:g} | {' / '.join(cells)} |")
    return "\n".join(lines)


def block_height(D):
    feeds = (3.0, 5.0, 8.0, 10.0, 12.0, 16.0, 20.0)
    lines = ["| Band (3 radials, flat, 1.00 × sym; avg soil, CW) | " + " | ".join(f"{f:g} ft{ht(f)}" for f in feeds)
             + " | 12 → 20 ft ‡ |", "|---|" + "---|" * (len(feeds) + 1)]
    spec = A.rec_spec(D.rows, 12.0)
    for band in UNLOADED:
        if band not in spec:
            continue
        k12 = spec[band]
        vals = []
        for f in feeds:
            # a band is scored per coil-Q scenario when ANY of its rows carries a coil (30 m: the
            # JPC-350 at the feed on long whips), so key the lookup on the band's scenarios, not the whip
            q = 47.0 if ("CW", "avg", 47.0) in D.scen[band] else None
            r = D.by[band].get(((k12[0], f, None) + k12[3:], "CW", "avg", q))
            vals.append(r["rank"] if r else None)
        dv = (vals[-1] - vals[4]) if vals[-1] is not None and vals[4] is not None else None
        wm = {"1/4": "λ/4", "5/8": "5/8 λ", "3/4": "3/4 λ"}[k12[4]]
        lines.append(f"| {band} ({wm}) | " + " | ".join(sgn(v) for v in vals) + f" | {sgn(dv)} |")
    lines += ["", HT_NOTE]
    return "\n".join(lines)


def block_excl(D):
    con = D.con
    rows = con.execute(
        "SELECT c.band, SUM(ABS(10*log10(o.agt)) > 1.0), SUM(COALESCE(o.energy_ok, 1) = 0), COUNT(*) "
        "FROM config c JOIN oppoint o ON o.config_id=c.id WHERE c.code_hash=? AND c.kind='grid' GROUP BY 1",
        (D.code_hash,)).fetchall()
    coax = defaultdict(int)
    for r in D.rows:
        if "COAX-AZ" in r["flags"]:
            coax[r["band"]] += 1
    lines = ["| Band | Operating points | Outside AGT ±1 dB | Failing the energy check | Headline rows flagged COAX-AZ |",
             "|---|---|---|---|---|"]
    for b, na, ne, n in sorted(rows, key=lambda t: A.BAND_ORDER.index(t[0])):
        lines.append(f"| {b} | {n} | {na} | {ne} | {coax[b]} |")
    return "\n".join(lines)


def block_c2(D):
    rows = D.con.execute("SELECT item, condition, quantity, predicted, pred_lo, pred_hi FROM calibration WHERE id='C2' "
                         "ORDER BY item, quantity").fetchall()
    lines = ["| Item | Condition | Quantity | Prediction | Spread |", "|---|---|---|---|---|"]
    for item, cond, q, p, lo, hi in rows:
        sp = f"{lo:.3f}–{hi:.3f}" if lo is not None and hi is not None and (lo or hi) else "—"
        lines.append(f"| {item} | {cond} | {q} | {p:.3f} | {sp} |")
    return "\n".join(lines)


def block_cal(D):
    rows = D.con.execute("SELECT id, item, condition, predicted, pred_lo, measured, verdict FROM calibration "
                         "WHERE id IN ('C4','C6','C7') ORDER BY id, item, condition").fetchall()
    lines = ["| Point | Item | Radials | Engine, AGT-corrected (dB) | Engine, raw (dB) | Measured (dB) | Verdict |",
             "|---|---|---|---|---|---|---|"]
    for cid, item, cond, p, raw, meas, v in rows:
        lines.append(f"| {cid} | {item} | {cond} | {sgn2(p)} | {sgn2(raw)} | {sgn2(meas)} | {v} |")
    return "\n".join(lines)


def block_conv(D):
    rows = D.con.execute("SELECT band, label, seg_ft, R_corr, G_dx_corr, G_dx_worst, energy_ok FROM convergence "
                         "ORDER BY band, label, seg_ft DESC").fetchall()
    by = defaultdict(dict)
    for b, l, s, R, G, Gw, e in rows:
        by[(b, l)][s] = (R, G, Gw, e)
    lines = ["| Band | Configuration | G mean az 0.5 → 0.25 ft (dB) | R × AGT 0.5 → 0.25 ft | G mean az at 0.125 ft | "
             "G worst az 0.5 / 0.25 / 0.125 ft | Energy check | Verdict |",
             "|---|---|---|---|---|---|---|---|"]
    for (b, l), v in sorted(by.items(), key=lambda kv: (A.BAND_ORDER.index(kv[0][0]), kv[0][1])):
        if 0.5 not in v or 0.25 not in v:
            continue
        dG = v[0.25][1] - v[0.5][1]
        dR = 100 * (v[0.25][0] / v[0.5][0] - 1)
        g1 = sgn(v[0.125][1]) if 0.125 in v else "—"
        gw = " / ".join(sgn(v[x][2]) if x in v else "—" for x in (0.5, 0.25, 0.125))
        en = "ok" if all(v[x][3] for x in v) else "FAILS"
        ok = abs(dG) < 0.05 and abs(dR) < 2
        lines.append(f"| {b} | {l} | {sgn(v[0.5][1])} → {sgn(v[0.25][1])} ({dG:+.2f}) | {dR:+.1f} % | {g1} | {gw} | {en} | "
                     f"{'converged' if ok else 'NOT converged'} |".replace("(-", "(−"))
    return "\n".join(lines)


def block_gatepin(D):
    """The engine's pins for tools/verify_nec.py: its fixed configurations that carry the coil (and the
    80 m one the coax and choke), from the CURRENT engine (verify_nec.GATEPIN; since 2026-10-19, plan
    item 1.6, the 40 m loaded row too: the pilot report's 40 m row is the legacy builder's)."""
    import verify_nec as V
    out = V.sweep_engine_models(labels=V.GATEPIN)
    lines = ["| Gate configuration | Whip / coil | R × AGT | AGT | G 5–20° worst |", "|---|---|---|---|---|"]
    for lab in V.GATEPIN:
        v = out[lab]
        lines.append(f"| {lab} | {v['op']:.2f} µH | {v['R_corr']:.1f} Ω | {v['agt_db']:+.2f} dB | {v['g_dx']:+.2f} dBi |")
    return "\n".join(lines)


def block_levers(D):
    """The kit at a 12 ft feed with one element changed: worst shortfall over every group (dB)."""
    spec = A.rec_spec(D.rows, 12.0)
    lines = ["| Band | Kit (3 radials) | 2 radials | 4 radials | Base coil instead of the MO-3 | 24.25 ft stack instead of 35 ft | 50 ft instead of 35 ft |",
             "|---|---|---|---|---|---|---|"]
    def worst(band0, k, mode):
        sf = D.complete(band0, k, mode)
        return d1(max(d for (_, _, _, d, _) in sf)) if sf else "—"
    for band0 in D.bands():
        k = spec.get(band0)
        if not k:
            continue
        for band, mode in D.rows_of(band0):
            cells = [worst(band0, k, mode), worst(band0, (2,) + k[1:], mode), worst(band0, (4,) + k[1:], mode)]
            if band0 in A.LOADED:
                cells.append(worst(band0, k[:7] + ("base",), mode))
                cells.append(worst(band0, k[:3] + ("24.25 ft (stack)",) + k[4:], mode))
                cells.append(worst(band0, k[:3] + ("50 ft",) + k[4:], mode))
            else:
                cells += ["—", "—", "—"]
            lines.append(f"| {band} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block_levers_d(D):
    """The same changes as block_levers, per group (same mode, soil, Q): the changed row's rank minus
    the kit's, min to max. Positive means the change is better. The tie rule needs this: a change
    above 1 dB counts only if its sign holds in every group."""
    spec = A.rec_spec(D.rows, 12.0)
    lines = ["| Band | 2 radials | 4 radials | Base coil instead of the MO-3 | 24.25 ft stack instead of 35 ft | "
             "50 ft instead of 35 ft |", "|---|---|---|---|---|---|"]

    def ch(band0, k, k2, mode):
        v = [D.by[band0][(k2,) + g[1:]]["rank"] - D.by[band0][(k,) + g[1:]]["rank"]
             for g in _groups(D, band0, mode) if (k2,) + g[1:] in D.by[band0] and (k,) + g[1:] in D.by[band0]]
        return rng(v)
    for band0 in D.bands():
        k = spec.get(band0)
        if not k:
            continue
        for band, mode in D.rows_of(band0):
            alts = [(2,) + k[1:], (4,) + k[1:]]
            if band0 in A.LOADED:
                alts += [k[:7] + ("base",), k[:3] + ("24.25 ft (stack)",) + k[4:], k[:3] + ("50 ft",) + k[4:]]
            cells = [ch(band0, k, k2, mode) for k2 in alts] + ["—"] * (5 - len(alts))
            lines.append(f"| {band} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block_prov(D):
    con = D.con
    pc, ph, created = con.execute("SELECT COUNT(*), score_code_hash, created FROM scoring_pass "
                                  "LEFT JOIN score ON score.pass_id=scoring_pass.id WHERE scoring_pass.id=?",
                                  (D.pid,)).fetchone()
    now_s, now_e = SC.file_hash(), S.code_hash()
    return ("| Item | Value |\n|---|---|\n"
            f"| Scoring pass | {D.pid} ({created} UTC), {pc:,} score rows |\n"
            f"| Engine code hash (cache key) | `{D.code_hash[:8]}…` — {'current' if D.code_hash == now_e else 'STALE: the engine code has changed since this run'} |\n"
            f"| Scoring code hash (score.py + models.py only) | `{(ph or '')[:8]}…` — {'current' if ph == now_s else 'STALE: the scoring code has changed since this pass'} |")


def block_runs(D):
    rows = D.con.execute("SELECT kind, COUNT(*), SUM(status='ok'), SUM(runtime_s), MIN(created), MAX(created) FROM config "
                         "WHERE code_hash=? GROUP BY kind ORDER BY kind DESC", (D.code_hash,)).fetchall()
    import datetime as dt
    lines = ["| Run | Configurations | Solved | First → last row (UTC) | Elapsed | CPU (sum of per-row times) |",
             "|---|---|---|---|---|---|"]
    for kind, n, ok, cpu, t0, t1 in rows:
        el = (dt.datetime.fromisoformat(t1) - dt.datetime.fromisoformat(t0)).total_seconds()
        lines.append(f"| {kind} | {n:,} | {ok:,} | {t0} → {t1} | {el / 3600:.1f} h | {cpu / 3600:.1f} h |")
    sk = D.con.execute("SELECT COUNT(*) FROM skipped WHERE run_id=(SELECT run_id FROM skipped ORDER BY id DESC LIMIT 1) "
                       "AND reason NOT LIKE 'solver:%'").fetchone()[0]
    lines.append(f"| skipped by constraint (last run, logged with reasons) | {sk:,} | — | — | — | — |")
    return "\n".join(lines)


def _groups(D, band0, mode):
    return [g for g in D.groups if g[0] == band0 and (mode is None or g[1] == mode)]


def block_kitref(D):
    """The kit's worst shortfall against two references: the best row anywhere in the grid, and the
    best row at a feed of 12 ft or lower. The 16/20 ft bracket (uncalibrated) moves only the first."""
    feeds = (12.0, 8.0, 5.0)
    lines = ["| Band | " + " | ".join(f"Kit at {f:g} ft{ht(f)}: worst vs best anywhere / vs best at feed ≤ 12 ft"
                                       for f in feeds) + " |", "|---|" + "---|" * len(feeds)]
    specs = {f: A.rec_spec(D.rows, f) for f in feeds}
    for band0 in D.bands():
        for band, mode in D.rows_of(band0):
            cells = []
            for f in feeds:
                k = specs[f].get(band0)
                d_all, d_12 = [], []
                for g in _groups(D, band0, mode):
                    r = D.by[band0].get((k,) + g[1:])
                    if r is None:
                        continue
                    d_all.append(D.best[g]["rank"] - r["rank"])
                    d_12.append(max(x["rank"] for x in D.groups[g] if x["cfg"]["feed_ft"] <= 12.0) - r["rank"])
                cells.append(f"{d1(max(d_all))} / {d1(max(d_12))}" if d_all else "—")
            lines.append(f"| {band} | " + " | ".join(cells) + " |")
    lines += ["", HT_NOTE]
    return "\n".join(lines)


def block_cut(D):
    """Radial cut: 1.15 x and 0.85 x sym against the kit's 1.00 x sym, same everything else
    (3 radials, flat, 12 ft); min to max over modes and coil-Q scenarios, per soil."""
    spec = A.rec_spec(D.rows, 12.0)
    lines = ["| Band | 1.15 × sym minus 1.00 × sym: good / avg / poor (dB) | 0.85 × sym minus 1.00 × sym: "
             "good / avg / poor (dB) |", "|---|---|---|"]
    for band in UNLOADED:
        k = spec.get(band)
        if k is None:
            continue
        cells = []
        for cut in ("1.15 x sym", "0.85 x sym"):
            k2 = k[:3] + (cut,) + k[4:]
            per = []
            for soil in SOILS:
                v = [D.by[band][(k2,) + g[1:]]["rank"] - D.by[band][(k,) + g[1:]]["rank"]
                     for g in _groups(D, band, None)
                     if g[2] == soil and (k2,) + g[1:] in D.by[band] and (k,) + g[1:] in D.by[band]]
                per.append(rng(v))
            cells.append(" / ".join(per) if any(x != "—" for x in per) else "no scored row")
        lines.append(f"| {band} | {cells[0]} | {cells[1]} |")
    return "\n".join(lines)


def block_gain(D):
    """What the kit gains over today's station, per group (same mode, soil, Q), min to max."""
    feeds = (5.0, 12.0)
    lines = ["| Band | " + " | ".join(f"Kit at {f:g} ft{ht(f)} minus today's station (5 ft ‡) (dB, every group)"
                                       for f in feeds) + " |", "|---|" + "---|" * len(feeds)]
    specs = {f: A.rec_spec(D.rows, f) for f in feeds}
    for band0 in D.bands():
        st = [r for r in D.rows if r["band"] == band0 and A.is_station(r)]
        if not st:
            continue
        ks = A.key(st[0])
        for band, mode in D.rows_of(band0):
            cells = []
            for f in feeds:
                k = specs[f].get(band0)
                v = [D.by[band0][(k,) + g[1:]]["rank"] - D.by[band0][(ks,) + g[1:]]["rank"]
                     for g in _groups(D, band0, mode)
                     if (k,) + g[1:] in D.by[band0] and (ks,) + g[1:] in D.by[band0]]
                cells.append(rng(v))
            lines.append(f"| {band} | " + " | ".join(cells) + " |")
    lines += ["", HT_NOTE]
    return "\n".join(lines)


BLOCKS = {
    "rec12": lambda D: block_rec(D, 12.0), "rec8": lambda D: block_rec(D, 8.0), "rec5": lambda D: block_rec(D, 5.0),
    "sloped": block_sloped, "station": block_station, "bands": block_bands, "choke": block_choke,
    "chokebc": block_chokebc, "levers": block_levers, "prov": block_prov, "runs": block_runs,
    "fiveeighths": block_58, "height": block_height, "excl": block_excl, "c2": block_c2, "cal": block_cal,
    "conv": block_conv, "gatepin": block_gatepin,
    "kitref": block_kitref, "cut": block_cut, "gain": block_gain, "leversd": block_levers_d,
}


def render(text, D, only=None):
    for name, fn in BLOCKS.items():
        # The closing newline is optional so that an EMPTY block (open marker directly followed by
        # the close marker) is filled too; requiring "\n" on both sides made empty blocks invisible,
        # and --check then passed on a report with no tables in it.
        pat = re.compile(rf"(<!-- GEN:{name} -->\n)(.*?)\n?(<!-- /GEN:{name} -->)", re.S)
        if not pat.search(text):
            continue
        body = fn(D).rstrip("\n")
        text = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(3), text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--pass", dest="pid", type=int)
    a = ap.parse_args()
    if not os.path.exists(S.DB):
        print("FAILED: no results.sqlite, so the report's tables cannot be checked (a missing dependency "
              "fails; it does not skip)")
        sys.exit(1)
    con = S.connect()
    pid = a.pid or con.execute("SELECT MAX(id) FROM scoring_pass").fetchone()[0]
    D = Data(con, pid)
    text = open(REPORT, encoding="utf-8").read()
    new = render(text, D)
    n = len(re.findall(r"<!-- GEN:(\w+) -->", text))
    if a.check:
        bad = []
        missing = [b for b in BLOCKS if f"<!-- GEN:{b} -->" not in text]
        if missing:
            bad.append(f"REPORT INCOMPLETE: generated blocks missing from the report: {', '.join(missing)}")
        ph = con.execute("SELECT score_code_hash FROM scoring_pass WHERE id=?", (pid,)).fetchone()[0]
        if ph != SC.file_hash():
            bad.append(f"STALE PASS: scoring pass {pid} was made by other scoring code (re-run sweep/score.py)")
        if D.code_hash != S.code_hash():
            bad.append("STALE ENGINE: the database's code_hash is not the current engine code (re-run the sweep)")
        if new != text:
            import difflib
            for l in list(difflib.unified_diff(text.splitlines(), new.splitlines(), lineterm=""))[:40]:
                print(l)
            bad.append(f"REPORT DRIFT: generated tables differ from scoring pass {pid}")
        if bad:
            print("\n".join(bad))
            sys.exit(1)
        print(f"report tables match scoring pass {pid}: {n} generated blocks")
        return
    open(REPORT, "w", encoding="utf-8").write(new)
    print(f"rewrote {n} generated blocks from scoring pass {pid}")


if __name__ == "__main__":
    main()
