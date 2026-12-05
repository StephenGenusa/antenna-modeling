#!/usr/bin/env python3
"""Results tables of the EFHW matrix and the 5/8 lambda runs (plan item 2.4), generated into
docs/audit/2026-10-19-efhw-results.md between <!-- GEN:name --> ... <!-- /GEN:name --> markers, in the style of
sweep/report_gen.py. Single source: sweep/efhw_matrix.sqlite (tables run, flux, f58, meta).

    .venv/bin/python sweep/efhw_report.py            # rewrite the generated blocks
    .venv/bin/python sweep/efhw_report.py --check    # exit 1 on any rule below

--check fails when: a block is missing, unknown, duplicated or unclosed; a row was made by code other than the
current producer (efhw_provenance: per-row code hash, and every producer file against the manifest recorded with the
data); a generated block differs from the database; prose outside a block quotes a number (digits, a number in
backticks with a unit, a number in words with a unit, or inside an HTML comment); a table row's cell count differs
from its header's; a central value lies outside its own bracket; a twin's closure tolerance is not the limit used here.

The gain rule (one rule for every printed gain, every bracket member and every companion; review F1, F8, F13):
the central row's open-end twin (D2) sets the state, and the state is applied alike to each member:
  no twin           AGT-corrected value (BUDGET-UNCHECKED); a NO-AGT member is n/q
  residual > 2 %    n/q for every gain (BUDGET-FAIL, the flux tool's own refusal limit)
  NO-AGT row        raw gain (AGT removed) - 10 log10(budget sum); I, W and V scaled by AGT / budget sum
  residual <= 1 %   AGT-corrected value
  otherwise         AGT-corrected value + (Ga_budget - Ga_agt) of the twin (BUDGET-CORR)
and any AGT-scaled cell whose AGT-line fallback stake exceeds efhw_closure.FALLBACK_STAKE dB is n/q.
"""
import argparse
import json
import math
import os
import re
import sqlite3
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import efhw_run as R        # noqa: E402

DB = os.path.join(HERE, "efhw_matrix.sqlite")
REPORT = os.path.join(ROOT, "docs", "audit", "2026-10-19-efhw-results.md")
import efhw_matrix as _M    # noqa: E402
REPORT_GRID = dict(_M.REPORT_GRID)                            # all ten bands, as the matrix ran them
FINER = {b: g[1] for b, g in _M.GRIDS.items() if g[0] == REPORT_GRID[b] and g[1] < g[0]}   # F15: a NOT-CONV row prints its finer grid
FINE = ("15 m", "10 m")
BANDS = ("40 m", "20 m", "17 m", "15 m", "10 m")
SOILS = ("good", "avg", "poor")
CENTRAL = {"R1": "R1 cp 13 ft ground choke k9yc", "R4": "R4", "R5": "R5 choke k9yc", "R6": "R6 choke k9yc at 10 ft"}
CENTRAL_SET = set(CENTRAL.values()) | {"R1 cp 13 ft vertical choke k9yc"}
VAR_CP = "cp at shield radius"
VAR_R4 = "radiator at shield radius (step-free numerical variant)"
VAR_R5 = "stub at radiator radius (second box model)"
BUDGET_LIMIT = 0.02            # tools/flux_partition.py's closure tolerance (each twin stores it as 'tol'; --check)
BUDGET_APPLY = 0.01            # efhw_run.budget_correction applies the AGT-row correction above this residual
QS = {"Ga_dBi": "Ga", "dx_mean": "5-20", "reg_mean": "20-45", "cp_re": "cp", "sh_re": "sh", "choke_W": "W",
      "V_near_soil": "Vn", "V_far_soil": "Vf"}
ABBR = {"HT-UNCAL": "HT", "COAX-SHORT": "CS", "CP-SHORT": "CPS", "NO-AGT": "NA", "RES-RETURN": "RR", "CHOKE-MOVED": "CM"}
CURRENTS = ("I_feed_A", "I_sh_J_A", "I_sh_max_A", "I_sh_past_choke_A", "I_end_A", "I_choke_A")
VOLTS = ("V_near_soil", "V_far_soil", "V_cp_soil", "V_near_minus_cp", "choke_Vcm")


def fallback_stake_limit():
    import efhw_closure as C
    return C.FALLBACK_STAKE


FALLBACK_STAKE = fallback_stake_limit()


def stake_db(o):
    """The AGT-line fallback's stake (dB) of a row, 0 where the line was used or no line applies."""
    if o.get("agt_line") is False and o.get("agt_stake") is not None:
        return 10 * math.log10(1 + abs(o["agt_stake"]))
    return 0.0


class Data:
    def __init__(self, con):
        self.rows, self.var, self.fx = {}, {}, {}
        for lab, seg, out, stt in con.execute("select label, seg_ft, out_json, status from run"):
            if stt != "ok":
                continue
            p = [x.strip() for x in lab.split("|")]
            if p[0] != "M":
                continue
            base = " | ".join(p[:6])
            o = json.loads(out)
            if len(p) > 6:
                self.var.setdefault((base, p[6]), {})[seg] = o
            else:
                self.rows.setdefault(base, {})[seg] = o
        for lab, out, stt in con.execute("select label, out_json, status from flux"):
            if stt == "ok":
                self.fx[lab.replace(" | open", "")] = json.loads(out)
        self.f58 = [json.loads(o) for (o,) in con.execute("select out_json from f58")] if \
            con.execute("select name from sqlite_master where name='f58'").fetchone() else []
        self.meta = dict(con.execute("select key, value from meta"))
        self.idx = {}
        for base in self.rows:
            _, band, geom, ret, coax, soil = [x.strip() for x in base.split("|")]
            self.idx[(band, geom, ret, coax, soil)] = base
        self.built = {t: con.execute(f"select min(created), max(created), count(*), sum(runtime_s) from {t} where status='ok'").fetchone()
                      for t in ("run", "flux")}

    # ---------------------------------------------------------------- lookup
    def key(self, band, geom, ret, coax="coax 25", soil="avg"):
        k = self.idx.get((band, geom, ret, coax, soil))
        if k is None and (" hang " in ret or " ground " in ret):      # a CP-SHORT counterpoise is one row, route "vertical"
            k = self.idx.get((band, geom, ret.replace(" hang ", " vertical ").replace(" ground ", " vertical "), coax, soil))
        return k

    @staticmethod
    def band(base):
        return base.split("|")[1].strip()

    def series(self, base, v=None):
        return self.rows.get(base, {}) if v is None else self.var.get((base, v), {})

    def twin(self, base, v=None):
        return self.fx.get(base if v is None else f"{base} | {v}")

    # ---------------------------------------------------------------- convergence (B5) and the printed grid (F15)
    def conv(self, base, v=None, raw=False):
        """R.conv_flags over the series' grids, less the voltages the row does not quote (paths above lambda / 12)."""
        by = self.series(base, v)
        c = R.conv_flags(by)
        if raw:
            return c
        o = by.get(REPORT_GRID[self.band(base)]) or {"flags": []}
        drop = {"NOT-CONV:V_near_soil"} if "V-NONQS-NEAR" in o["flags"] else set()
        drop |= {"NOT-CONV:V_far_soil"} if "V-NONQS-FAR" in o["flags"] else set()
        return [x for x in c if x not in drop]

    def nc(self, base, v=None):
        return [x.replace("NOT-CONV:", "") for x in self.conv(base, v) if x.startswith("NOT-CONV:")]

    def pgrid(self, base, v=None):
        """The printed grid: the reporting grid, or the finer one where the series did not converge (F15); for a series
        sweep/efhw_refine.py carried below the matrix's grids, the finest grid it reached (2026-11-17)."""
        b = self.band(base)
        g = REPORT_GRID[b]
        s = self.series(base, v)
        if s and min(s) < min(_M.GRIDS[b]) - 1e-12:
            return min(s)
        if b in FINER and self.nc(base, v) and FINER[b] in s:
            return FINER[b]
        return g

    def prow(self, base, v=None):
        return self.series(base, v).get(self.pgrid(base, v))

    def member(self, base, v):
        """A bracket member (a variant of the central row) at the central's printed grid."""
        return self.var.get((base, v), {}).get(self.pgrid(base))

    # ---------------------------------------------------------------- the gain rule (D2, F1, F8, F13)
    def state(self, base, v=None):
        """(kind, correction dB, residual) from the series' own open-end twin: kind none | fail | raw | ok | agt."""
        o = self.prow(base, v)
        f = self.twin(base, v)
        if o is None or f is None or "error" in f:
            return ("none", None, None)
        res = f["residual_agt"]
        if abs(res) > BUDGET_LIMIT:
            return ("fail", None, res)
        c = R.budget_correction(o, f)
        if c is None:
            return ("ok", 0.0, res)
        return (c[0], c[1], res)

    @staticmethod
    def apply(state, m, q):
        """The state's rule applied to one member row m, quantity q (a gain, dBi). None = n/q."""
        kind, c, _ = state
        if m is None or kind == "fail" or m.get(q) is None:
            return None
        if kind == "raw":
            return m[q] + m["agt_dB"] + c
        if m["agt_reject"] or stake_db(m) > FALLBACK_STAKE:
            return None
        return m[q] + (c if kind == "agt" else 0.0)

    def scale(self, state, m, q, budget_sum):
        """An AGT-scaled quantity (current, watts, voltage) of member m under the state's rule. None = n/q."""
        if m is None or m.get(q) is None:
            return None
        kind = state[0]
        if kind == "raw":                              # F13: the twin's delivered-power estimate replaces the AGT's
            k = m["agt"] / budget_sum
            if q == "V_feed":
                zf = complex(m["R"] * budget_sum, m["X"])
                return math.sqrt(100.0 * abs(zf) ** 2 / zf.real)
            if q == "choke_W":
                return m[q] * k
            return m[q] * math.sqrt(k)
        if m["agt_reject"] or stake_db(m) > FALLBACK_STAKE:
            return None
        return m[q]

    def gain(self, base, q, v=None):
        return self.apply(self.state(base, v), self.prow(base, v), q)

    def val(self, base, q, v=None):
        f = self.twin(base, v)
        return self.scale(self.state(base, v), self.prow(base, v), q, f["budget_sum"] if f else None)

    def mgain(self, base, v, q):
        """A member's gain under the central's rule (F8)."""
        return self.apply(self.state(base), self.member(base, v), q)

    def mval(self, base, v, q):
        f = self.twin(base)
        return self.scale(self.state(base), self.member(base, v), q, f["budget_sum"] if f else None)

    def src_bracket(self, base, q):
        """15 / 10 m: (lo, hi) over P1 / P3 / EX 5 at 0.125 ft, each member under the central's rule; None if the
        central is n/q or fewer than two members are quotable."""
        if self.band(base) not in FINE:
            return None
        c = self.gain(base, q)
        if c is None:
            return None
        vals = [c] + [x for x in (self.mgain(base, v, q) for v in ("P3", "EX5")) if x is not None]
        return (min(vals), max(vals)) if len(vals) >= 2 else None

    def box_bracket(self, base, q, kind="gain"):
        """R5: (box A, box B) under the central's rule; kind gain | val | ratio."""
        if kind == "gain":
            a, b = self.gain(base, q), self.mgain(base, VAR_R5, q)
        elif kind == "val":
            a, b = self.val(base, q), self.mval(base, VAR_R5, q)
        else:
            o, m = self.prow(base), self.member(base, VAR_R5)
            a, b = (o or {}).get(q), (m or {}).get(q)
        return a, b

    # ---------------------------------------------------------------- flags
    def flag_list(self, base, v=None):
        o = self.prow(base, v)
        if o is None:
            return ["MISSING"]
        f = []
        for x in o["flags"]:
            w = x.split()[0]
            if w in ABBR:
                f.append(ABBR[w])
            elif w == "AGT-FALLBACK":
                f.append(f"FB±{stake_db(o):.2f}")
        n = self.nc(base, v)
        if n:
            f.append("NC:" + ",".join(QS[q] for q in n))
        if self.pgrid(base, v) != REPORT_GRID[self.band(base)]:
            f.append("FG")
        kind, c, res = self.state(base, v)
        if kind == "none":
            f.append("BU")
        elif kind == "fail":
            f.append(f"BF {100 * res:+.1f} %")
        elif kind in ("raw", "agt"):
            f.append("BC")
        return f

    def flags(self, base, v=None):
        return " ".join(self.flag_list(base, v)) or "—"


def f2(v):
    return "n/q" if v is None else f"{v:+.2f}"


def fw(v, fmt):
    return "n/q" if v is None else format(v, fmt)


def rng(a, b, fmt="+.2f"):
    """A bracket printed low…high; one member n/q prints the other with the n/q noted."""
    if a is None and b is None:
        return "n/q"
    if a is None or b is None:
        return f"{format(a if b is None else b, fmt)} (box {'B' if b is None else 'A'} n/q)"
    lo, hi = min(a, b), max(a, b)
    return f"{format(lo, fmt)}…{format(hi, fmt)}"


def geoms_of(D, band):
    return sorted({k[1] for k in D.idx if k[0] == band})


def label_of(base):
    """F5: a row label with no '|' (a pipe inside a cell splits it in GitHub-flavoured Markdown)."""
    return " · ".join(x.strip() for x in base.split("|")[1:])


# ------------------------------------------------------------------ blocks
def b_build(D):
    import efhw_provenance as PV
    r0, r1, nr, tr = D.built["run"]
    f0, f1, nf, tf = D.built["flux"]
    cpu_h = ((tr or 0) + (tf or 0)) / 3600
    P = PV.producers()
    return "\n".join([
        f"Database `sweep/efhw_matrix.sqlite` (gitignored): NEC rows written {r0} to {r1} UTC "
        f"({nr} rows), open-end twins {f0} to {f1} UTC ({nf} twins). NEC time {cpu_h:.1f} h in all, so about "
        f"{cpu_h / 16:.1f} h at 16 workers. Producers (code hash per row, checked by `--check`): matrix `{P['matrix']}`, "
        f"zero-length-drop builder `{P['extra']}`, 5/8 λ `{P['f58']}`.",
        "",
        "Rebuild from a clean clone: `.venv/bin/python sweep/efhw_matrix.py run`, then `.venv/bin/python sweep/efhw_matrix_rev.py run`, "
        "then `.venv/bin/python sweep/fiveeighths_run.py 16`, then `.venv/bin/python sweep/efhw_report.py`.",
    ])


def b_counts(D):
    import efhw_matrix as MX
    names = {g for g, _, _ in MX.geoms()}
    n = len(D.rows)
    nm = sum(1 for b in D.rows if b.split("|")[2].strip() in names)
    nj = sum(len(v) for v in D.rows.values()) + sum(len(v) for v in D.var.values())
    var = {}
    for (b, v), by in D.var.items():
        var[v] = var.get(v, 0) + len(by)
    nc_raw = sum(1 for b in D.rows if any(c.startswith("NOT-CONV") for c in D.conv(b, raw=True)))
    nc_q = sum(1 for b in D.rows if D.nc(b))
    tally = {}
    for base in D.rows:
        for f in D.flag_list(base):
            k = f.split(":")[0].split("±")[0].split(" ")[0]
            tally[k] = tally.get(k, 0) + 1
    L = [f"Rows (unique models with a reporting-grid result): {n}, of which {nm} are the enumerated matrix and {n - nm} the "
         f"Q-B0 17 m vertical at its two bottom heights. NEC row jobs stored: {nj}. Open-end flux twins: {len(D.fx)}. "
         "Drive: 100 W delivered to the antenna side (P_in x AGT, or P_in x the twin's budget sum on a NO-AGT row); "
         "transformer loss (VENDOR, at most 0.6 dB) not modelled, a separate budget term.",
         "",
         "| Variant rows (label suffix) | NEC jobs |", "|---|---|"]
    L += [f"| {v} | {k} |" for v, k in sorted(var.items())]
    L += ["", f"NOT-CONV: {nc_raw} rows on every stored quantity; {nc_q} rows on the quantities the report quotes "
          "(a voltage to soil whose path is above λ/12 is not quoted, so its convergence is not counted).",
          "", "| Flag (as printed) | Rows |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(tally.items())]
    return "\n".join(L)


def b_legend(D):
    return "\n".join([
        "| Abbreviation | Flag | Meaning |", "|---|---|---|",
        f"| HT | HT-UNCAL | no EFHW row is calibrated against a measurement; HT-UNCAL marks a feed above the λ/4 system's "
        f"4 ft calibration (sweep hygiene report §3) |",
        "| CS | COAX-SHORT | the coax cannot reach the ground; the shield hangs and ends in the air at its stated length |",
        "| CPS | CP-SHORT | the counterpoise is no longer than its drop and hangs vertically (route 'vertical') |",
        "| NA | NO-AGT | AGT acceptance failed (abs(AGT) above 1 dB, twin R not positive, or twin conductance outside 0.2-5 x "
        "the row's); gains, currents, watts and voltages only through the open-end twin's budget sum, else n/q |",
        "| RR | RES-RETURN | (abs(I_cp) + abs(I_sh)) / abs(I_f) above 2.5: a resonant return |",
        f"| FB±s | AGT-FALLBACK | the AGT line was non-linear; the single twin is used and s is the stake in dB; every "
        f"AGT-scaled cell (gain, current, watts, voltage) of a row whose stake exceeds {FALLBACK_STAKE:g} dB is n/q |",
        "| CM | CHOKE-MOVED | a down-the-line choke was moved to 0.40 m from a bend |",
        "| NC:q,… | NOT-CONV | the named quantities did not converge between the row's two grids: Ga, 5-20, 20-45 "
        "(gains, 0.05 dB), cp and sh (Re(I_cp/I_f), Re(I_sh/I_f)), W (choke watts), Vn and Vf (near- and far-end "
        "voltage; 5 % or the absolute floor). The slow-drift test needs three grids and is not applied to matrix rows |",
        "| FG | | the row is NOT-CONV on 40 / 20 / 17 m and is printed at its finer grid (0.25 ft) |",
        "| BU | BUDGET-UNCHECKED | no open-end flux twin was run for this row (twins cover the central cases at coax 25 ft "
        "and the NO-AGT rows) |",
        f"| BC | BUDGET-CORR | the open twin's budget correction is applied (D2): its residual is between "
        f"{100 * BUDGET_APPLY:g} and {100 * BUDGET_LIMIT:g} %, or the row is NO-AGT |",
        f"| BF r | BUDGET-FAIL | the open twin's budget residual r exceeds the flux tool's own {100 * BUDGET_LIMIT:g} % "
        "limit: no correction is applied from it and every gain of the row is n/q |",
        "| n/q | | not quotable: BUDGET-FAIL, NO-AGT without a twin, a fallback stake above the limit, or a voltage path "
        "above λ/12 |",
    ])


def b_chokes(D):
    import efhw_models as E
    import models as M
    L = ["| Band | f (MHz) | K9YC central R_S + jX_S (Ω) | R_S source | Brackets |", "|---|---|---|---|---|"]
    for b in BANDS:
        f = E.BANDS[b]
        z = M.choke_z(f, "k9yc")
        src = ("ASSUMED (the cookbook does not tabulate 13 turns on 10 m; the 1 k and 2 k brackets cover it)" if f > 21.5 else
               "interpolated between the cookbook's 20 m and 15 m values" if 15.0 < f < 20.0 else "K9YC cookbook, Table 2")
        L.append(f"| {b} | {f:g} | {z.real:.0f} {'+' if z.imag >= 0 else '−'} j{abs(z.imag):.0f} | {src} | R_S {M.choke_z(f, 1000.0).real:.0f} Ω and "
                 f"{M.choke_z(f, 2000.0).real:.0f} Ω (X_S as the model); ideal: {E.IDEAL_CHOKE_OHM / 1e6:g} MΩ resistive with the shield kept |")
    return "\n".join(L)


def b_split(D):
    L = ["| Band | Counterpoise | Re(I_cp/I_f) | Re(I_sh/I_f) | I past choke (A RMS) | I into soil at radio (A RMS) | Choke (W) | "
         "Ga (dBi) | Re(I_sh/I_f) over all shapes (min to max) | Flags |", "|---|---|---|---|---|---|---|---|---|---|"]
    for band in ("40 m", "20 m", "15 m", "10 m", "17 m"):
        g0 = "sloper feed-low, apex 29 ft" if band != "17 m" else "17 m vertical, 29 ft mast"
        for cp in ("3.5", "7", "13"):
            for route in ("ground", "hang", "vertical"):
                ret = f"R1 cp {cp} ft {route} choke k9yc"
                base = D.idx.get((band, g0, ret, "coax 25", "avg"))
                if not base:
                    continue
                o = D.prow(base)
                allsh = [D.prow(k)["sh_re"] for k in (D.key(band, g, ret) for g in geoms_of(D, band)) if k and D.prow(k)]
                ip = "—" if o["I_sh_past_choke_A"] is None else fw(D.val(base, "I_sh_past_choke_A"), ".3f")
                ie = "—" if o["I_end_A"] is None else fw(D.val(base, "I_end_A"), ".3f")
                L.append(f"| {band} | {cp} ft {route} | {o['cp_re']:+.2f} | {o['sh_re']:+.2f} | {ip} | {ie} | "
                         f"{fw(D.val(base, 'choke_W'), '.1f')} | {f2(D.gain(base, 'Ga_dBi'))} | {min(allsh):+.2f} to {max(allsh):+.2f} | "
                         f"{D.flags(base)} |")
    return "\n".join(L)


def bracket_cell(D, base, r):
    """The returns table's bracket column for one central row."""
    out = []
    if r in ("R1", "R4") and D.band(base) in FINE:
        b = D.src_bracket(base, "Ga_dBi")
        out.append("P1/P3/EX 5 " + ("n/q" if b is None else f"{b[0]:+.2f}…{b[1]:+.2f}"))
    if r == "R4" and D.series(base, VAR_R4):
        out.append(f"step-free variant {f2(D.gain(base, 'Ga_dBi', VAR_R4))} ({D.flags(base, VAR_R4)})")
    if r == "R5":
        out.append("box models " + rng(*D.box_bracket(base, "Ga_dBi")))
    return "; ".join(out) or "—"


def b_returns(D):
    L = ["| Band | Geometry | Soil | Return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Bracket of Ga (dBi) | Flags |",
         "|---|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for g in geoms_of(D, band):
            for soil in SOILS:
                for r in ("R1", "R4", "R5", "R6"):
                    base = D.key(band, g, CENTRAL[r], soil=soil)
                    if not base:
                        continue
                    if r == "R5":
                        c = [rng(*D.box_bracket(base, q)) for q in ("Ga_dBi", "dx_mean", "dx_best", "reg_mean", "reg_best")]
                    else:
                        c = [f2(D.gain(base, q)) for q in ("Ga_dBi", "dx_mean", "dx_best", "reg_mean", "reg_best")]
                    L.append(f"| {band} | {g} | {soil} | {r} | {c[0]} | {c[1]} / {c[2]} | {c[3]} / {c[4]} | "
                             f"{bracket_cell(D, base, r)} | {D.flags(base)} |")
    return "\n".join(L)


def b_coax(D):
    L = ["| Band | Geometry | Return | Ga at coax 15 / 25 / 35 ft (dBi) | Flags at 15 / 25 / 35 ft |", "|---|---|---|---|---|"]
    for band in BANDS:
        for g in geoms_of(D, band):
            for r in ("R4", "R1"):
                bs = [D.key(band, g, CENTRAL[r], f"coax {c}") for c in ("15", "25", "35")]
                if not any(bs):
                    continue
                L.append(f"| {band} | {g} | {r} | " + " / ".join(f2(D.gain(b, "Ga_dBi")) if b else "—" for b in bs) + " | " +
                         " / ".join(D.flags(b) if b else "—" for b in bs) + " |")
    return "\n".join(L)


def b_choke(D):
    L = ["| Band | Geometry | Return | Choke | Choke dissipation at 100 W (W) | CM voltage across the choke (V RMS) | Ga (dBi) | Flags |",
         "|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for g in geoms_of(D, band):
            for r, stem in (("R1", "R1 cp 13 ft ground choke {}"), ("R5", "R5 choke {}"), ("R6", "R6 choke {} at 10 ft")):
                for c, nm in (("k9yc", "K9YC"), ("1000.0", "R_S 1 k"), ("2000.0", "R_S 2 k"), ("ideal", "ideal")):
                    b = D.key(band, g, stem.format(c))
                    if not b or D.prow(b) is None:
                        continue
                    if r == "R5":
                        W, V, G = (rng(*D.box_bracket(b, "choke_W", "val"), fmt=".1f"), rng(*D.box_bracket(b, "choke_Vcm", "val"), fmt=".0f"),
                                   rng(*D.box_bracket(b, "Ga_dBi")))
                    else:
                        W, V, G = fw(D.val(b, "choke_W"), ".1f"), fw(D.val(b, "choke_Vcm"), ".0f"), f2(D.gain(b, "Ga_dBi"))
                    L.append(f"| {band} | {g} | {r} | {nm} | {W} | {V} | {G} | {D.flags(b)} |")
    return "\n".join(L)


def b_volts(D):
    L = ["| Band | Geometry | Return | Across the transformer (V RMS) | Radiator near end to soil (V RMS) | Far end to soil (V RMS) | Flags |",
         "|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for g in geoms_of(D, band):
            for r in ("R1", "R4"):
                b = D.key(band, g, CENTRAL[r])
                o = D.prow(b) if b else None
                if o is None:
                    continue
                nq, fq = "V-NONQS-NEAR" in o["flags"], "V-NONQS-FAR" in o["flags"]
                if nq and fq:
                    continue
                vn = "n/q" if nq else fw(D.val(b, "V_near_soil"), ".0f")
                vf = "n/q" if fq else fw(D.val(b, "V_far_soil"), ".0f")
                L.append(f"| {band} | {g} | {r} | {fw(D.val(b, 'V_feed'), '.0f')} | {vn} | {vf} | {D.flags(b)} |")
    return "\n".join(L)


def b_vert(D):
    L = ["| Mast | Return | Soil | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Re(I_cp/I_f); Re(I_sh/I_f) | "
         "Choke (W) | V across transformer; near end to soil (V RMS) | Flags |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    rets = [CENTRAL[r] for r in ("R1", "R4", "R5", "R6")] + ["R1 cp 3.5 ft vertical choke k9yc", "R1 cp 7 ft ground choke k9yc"]
    for g in geoms_of(D, "17 m"):
        for ret in rets:
            for soil in SOILS:
                b = D.key("17 m", g, ret, soil=soil)
                o = D.prow(b) if b else None
                if o is None:
                    continue
                cps = "—" if o["cp_re"] is None else f"{o['cp_re']:+.2f}"
                if ret.startswith("R5"):
                    G = [rng(*D.box_bracket(b, q)) for q in ("Ga_dBi", "dx_mean", "dx_best", "reg_mean", "reg_best")]
                    sh = rng(*D.box_bracket(b, "sh_re", "ratio"))
                    cw = rng(*D.box_bracket(b, "choke_W", "val"), fmt=".1f")
                    vf = rng(*D.box_bracket(b, "V_feed", "val"), fmt=".0f")
                    vn = "n/q" if "V-NONQS-NEAR" in o["flags"] else rng(*D.box_bracket(b, "V_near_soil", "val"), fmt=".0f")
                else:
                    G = [f2(D.gain(b, q)) for q in ("Ga_dBi", "dx_mean", "dx_best", "reg_mean", "reg_best")]
                    sh = f"{o['sh_re']:+.2f}"
                    cw = "—" if o["I_choke_A"] is None else fw(D.val(b, "choke_W"), ".1f")
                    vf = fw(D.val(b, "V_feed"), ".0f")
                    vn = "n/q" if "V-NONQS-NEAR" in o["flags"] else fw(D.val(b, "V_near_soil"), ".0f")
                L.append(f"| {g} | {ret} | {soil} | {G[0]} | {G[1]} / {G[2]} | {G[3]} / {G[4]} | {cps}; {sh} | {cw} | {vf}; {vn} | {D.flags(b)} |")
    return "\n".join(L)


def b_resret(D):
    L = ["| Row (printed grid) | As built (#16 counterpoise): Ga / 5-20 / 20-45 (dBi) | Flags, as built | Companion (counterpoise at "
         "the shield's radius), same rule: Ga / 5-20 / 20-45 (dBi) | Flags, companion | Circulation (abs(I_cp) + abs(I_sh)) / abs(I_f): "
         "as built; companion |", "|---|---|---|---|---|---|"]
    n = 0
    for base in sorted(D.rows):
        o = D.prow(base)
        if not o or "RES-RETURN" not in o["flags"]:
            continue
        m = D.member(base, VAR_CP)
        vv = "not run" if m is None else " / ".join(f2(D.mgain(base, VAR_CP, q)) for q in ("Ga_dBi", "dx_mean", "reg_mean"))
        vf = "—" if m is None else companion_flags(D, base)
        vc = "—" if m is None else f"{m['circ']:.2f}"
        L.append(f"| {label_of(base)} | " + " / ".join(f2(D.gain(base, q)) for q in ("Ga_dBi", "dx_mean", "reg_mean")) +
                 f" | {D.flags(base)} | {vv} | {vf} | {o['circ']:.2f}; {vc} |")
        n += 1
    if not n:
        L.append("| none | | | | | |")
    return "\n".join(L)


def companion_flags(D, base):
    """The companion's own flags (AGT, fallback, resonance, its own convergence), the central's twin state."""
    m = D.member(base, VAR_CP)
    f = [ABBR[x.split()[0]] for x in m["flags"] if x.split()[0] in ABBR]
    if m.get("agt_line") is False:
        f.append(f"FB±{stake_db(m):.2f}")
    n = D.nc(base, VAR_CP)
    if n:
        f.append("NC:" + ",".join(QS[q] for q in n))
    return " ".join(f) or "—"


def b_conv(D):
    L = ["| Band | Rows | NOT-CONV rows: Ga | 5-20 | 20-45 | Re(I_cp) | Re(I_sh) | choke W | V near | V far | Rows printed at the finer grid | "
         "median abs dGa, last halving (dB) | median P1/P3/EX 5 bracket width of Ga (dB) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        bs = [b for b in D.rows if D.band(b) == band]
        cnt = {q: 0 for q in R.GAINS + R.OTHERS}
        dga, wid, fg = [], [], 0
        for b in bs:
            for q in D.nc(b):
                cnt[q] += 1
            fg += D.pgrid(b) != REPORT_GRID[band]
            segs = sorted(D.rows[b], reverse=True)
            if len(segs) >= 2:
                dga.append(abs(D.rows[b][segs[-1]]["Ga_dBi"] - D.rows[b][segs[-2]]["Ga_dBi"]))
            br = D.src_bracket(b, "Ga_dBi")
            if br:
                wid.append(br[1] - br[0])
        L.append(f"| {band} | {len(bs)} | " + " | ".join(str(cnt[q]) for q in R.GAINS + R.OTHERS) + f" | {fg} | {st.median(dga):.3f} | " +
                 (f"{st.median(wid):.2f}" if wid else "—") + " |")
    return "\n".join(L)


def b_qb0(D):
    L = ["| Band | Geometry | Return | Soil | Sky (fraction of delivered power) | Choke (fraction) | Soil within 0-0.125 λ / "
         "0.125-0.5 λ / beyond 0.5 λ (fraction) | Budget residual (%) | Flags |", "|---|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for g in geoms_of(D, band):
            rets = [("R1", CENTRAL["R1"]), ("R4", CENTRAL["R4"]), ("R5", CENTRAL["R5"]), ("R6", CENTRAL["R6"])]
            if band in ("15 m", "10 m"):            # review 3.4 B1: 7 ft, the best of the three lengths modelled there
                rets.insert(1, ("R1 (7 ft)", "R1 cp 7 ft ground choke k9yc"))
            for r, rname in rets:
                for soil in SOILS:
                    b = D.key(band, g, rname, soil=soil)
                    f = D.twin(b) if b else None
                    if f is None or "error" in f:
                        continue
                    res = f["residual_agt"]
                    a = f["flux_annuli_budget"]
                    if abs(res) > BUDGET_LIMIT:
                        cells = "n/q | n/q | n/q"
                    else:
                        cells = (f"{f['sky'] / f['budget_sum']:.3f} | {f['choke_frac_budget']:.3f} | "
                                 f"{a['0-0.125']:.3f} / {a['0.125-0.5']:.3f} / {a['>0.5']:.3f}")
                    L.append(f"| {band} | {g} | {r} | {soil} | {cells} | {100 * res:+.2f} | {D.flags(b)} |")
    return "\n".join(L)


def b_f58a1(D):
    L = ["| Band | Ground system | Soil | Grid (ft) | R x AGT (Ω), X (Ω) | AGT (dB) | Ga (dBi) | 5-20 mean / worst az (dBi) | 20-45 mean (dBi) | "
         "High-angle lobe (dBi at deg elevation) | I_min / I_base at height (ft) | I_max / I_base at height (ft) | Coil X_L (Ω) and loss (dB) at "
         "Q 25 / 47 / 100 | Base voltage at 5 W / 100 W, Q 47 (V RMS) | Flags |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted([x for x in D.f58 if x["kind"] == "qa1"], key=lambda x: (x["band"], x["geom"], ["pg", "good", "avg", "poor"].index(x["soil"]), -x["seg"])):
        c = r["coil"]
        fl = " ".join(x for x in ("HT", "" if r["agt_ok"] else "NA") if x)
        L.append(f"| {r['band']} | {r['geom']} | {'perfect ground (twin)' if r['soil'] == 'pg' else r['soil']} | {r['seg']} | {r['R_corr']:.1f}, {r['X']:+.0f} | "
                 f"{r['agt_dB']:+.2f} | {r['Ga']:+.2f} | {r['dx_mean']:+.2f} / {r['dx_worst']:+.2f} | {r['reg_mean']:+.2f} | "
                 f"{r['hi_lobe_dBi']:+.2f} at {r['hi_lobe_el']} | {r['I_min']:.3f} at {r['z_min_ft']:.2f} | {r['I_max']:.3f} at {r['z_max_ft']:.2f} | "
                 + " / ".join(f"{c[q]['X_L']:.0f}, {c[q]['loss_dB']:.2f}" for q in ("25", "47", "100")) +
                 f" | {c['47']['V_base_5W']:.0f} / {c['47']['V_base_100W']:.0f} | {fl} |")
    return "\n".join(L)


def b_f58a3(D):
    L = ["| Band | Ground system | Whip | Soil | Grid (ft) | Soil loss 0-0.125 / 0.125-0.5 / beyond 0.5 λ (fraction of the input) | "
         "Sky (Ga fraction) | Budget residual (%) | Model | Flags |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted([x for x in D.f58 if x["kind"] == "qa3"], key=lambda x: (x["band"], x["geom"], x["whip"], ["good", "avg", "poor"].index(x["soil"]), -x["seg"])):
        a = r["annuli"]
        res = r["residual"]
        bad = abs(res) > BUDGET_LIMIT
        cells = "n/q | n/q" if bad else f"{a['0-0.125']:.3f} / {a['0.125-0.5']:.3f} / {a['>0.5']:.3f} | {r['sky']:.3f}"
        L.append(f"| {r['band']} | {r['geom']} | {r['whip']} | {r['soil']} | {r['seg']} | {cells} | {100 * res:+.2f} | "
                 f"no coax (the tool refuses a grounded shield) | HT{' BF' if bad else ''} |")
    return "\n".join(L)


# ------------------------------------------------------------------ phase 3: the three radiators side by side
# The vertical comparators are read from scoring pass 8 (sweep/results.sqlite, the rows docs/audit/2026-10-04-sweep-results.md
# is generated from), on the antenna side and in the EFHW tables' metrics: Ga = 10 log(sky / AGT) less the post-NEC base-coil
# loss (5/8 lambda only; the MO-3 coil is inside the NEC model), and the 5-20 / 20-45 deg windows in the mean azimuth
# (G_corr less the same coil loss), all at the X0 operating point, CW, K9YC choke, 25 ft coax grounded at the radio, even
# layout, eps_r 3.5, feed 5 ft flat, the radials' own 1.00 x sym lengths (40 m: the 24.25 ft stack for two radials, lambda/4
# for four). The coax line's loss, the ATU and the EFHW transformer (VENDOR, at most 0.6 dB) are outside every row alike.
PASS8_DB = os.path.join(HERE, "results.sqlite")
VBANDS = ("40 m", "20 m", "17 m", "15 m", "12 m", "10 m")
CONV_LABEL = {("20 m", "1/4", 2): "2 x sym, 5 ft flat", ("10 m", "1/4", 2): "2 x sym, 5 ft flat",
              ("10 m", "5/8", 2): "2 x sym, 5 ft flat, 5/8 wave", ("40 m", "1/4", 2): "2 x stack, 5 ft flat, Q47"}
CONTRAST_GEOMS = (("mast", "sloper feed-low, apex 29 ft"), ("mast", "inverted-L, 29 ft / horizontal"),
                  ("mast", "inverted-V, apex 29 ft, end 5 ft"), ("tree", "sloper feed-low, apex 30 ft"),
                  ("tree", "horizontal 25 ft"), ("tree", "sloper feed-high 30 -> 5 ft"),
                  ("mast", "17 m vertical, 29 ft mast"), ("mast", "17 m vertical, 32.8 ft mast"))


# review 3.4 B1 (lead, 2026-10-25): the R1 counterpoise of GEN:contrast is the best of the three lengths modelled (3.5, 7, 13 ft) per
# band, 13 ft on 40 / 20 / 17 m and 7 ft on 15 / 10 m (on those two bands 13 ft forms a loop with the shield); the 7 ft
# rows' open-end twins are run by sweep/efhw_twins7.py and the one gain rule applies to them as to every row.
CP_FT = {"40 m": "13", "20 m": "13", "17 m": "13", "15 m": "7", "10 m": "7"}
TRANSFORMER_DB = 0.6           # VENDOR: the 4010's average loss bound over 3.5-30 MHz (review 3.4 M2: inside the comparison)


def contrast_ret(band, r):
    return f"R1 cp {CP_FT.get(band, '13')} ft ground choke k9yc" if r == "R1" else CENTRAL[r]


class Pass8:
    """The vertical comparator rows of scoring pass 8, keyed (band, whip, n radials, soil, Q)."""

    def __init__(self):
        if not os.path.exists(PASS8_DB):
            raise SystemExit("FAILED: no sweep/results.sqlite, so the vertical comparators cannot be read "
                             "(a missing dependency fails; it does not skip)")
        con = sqlite3.connect(f"file:{PASS8_DB}?mode=ro", uri=True)
        self.pid = con.execute("select max(id) from scoring_pass").fetchone()[0]
        h = con.execute("select c.code_hash from score s join config c on c.id = s.config_id where s.pass_id = ? limit 1",
                        (self.pid,)).fetchone()[0]
        self.rows = {}
        q = ("select c.id, c.band, c.n, c.radial_length, c.whip_mode, c.coil_Q, c.soil_name, c.inputs_json, o.whip_ft, "
             "o.R_corr, o.X from config c join oppoint o on o.config_id = c.id and o.kind = 'X0' where c.code_hash = ? "
             "and c.mode = 'CW' and c.feed_ft = 5 and c.tip_ft is null and c.eps_r = 3.5 and coalesce(c.kind, 'grid') = 'grid' "
             "and c.status = 'ok' and c.n in (2, 4)")
        for cid, band, n, rl, wm, cq, soil, js, wft, Rc, X in con.execute(q, (h,)):
            c = json.loads(js)
            if band not in VBANDS or c.get("choke_ohm") != "k9yc" or float(c.get("coax_ft", 25)) != 25.0 or \
                    c.get("layout", "even") != "even" or c.get("radio_end", "ground") != "ground":
                continue
            if band == "40 m":
                if c.get("loading") != "mo3" or rl != {2: "24.25 ft (stack)", 4: "1.00 x sym (lambda/4)"}[n]:
                    continue
            elif rl != "1.00 x sym" or c.get("loading") is not None:
                continue
            sc = {}
            for qs, win, gc, bc, ok, skc in con.execute(
                    "select q_scenario, window, G_corr, base_coil_dB, agt_ok, sky_corr from score where pass_id = ? and "
                    "config_id = ? and op = 'X0' and az_rule = 'mean' and window in ('DX', 'regional')", (self.pid, cid)):
                sc.setdefault(qs, {})[win] = (gc, bc or 0.0, ok, skc)
            for qs, w in sc.items():
                qq = cq if cq is not None else qs
                gdx, bc, ok, skc = w["DX"]
                self.rows[(band, wm, n, soil, qq)] = dict(
                    cid=cid, whip_ft=wft, R_corr=Rc, X=X, agt_ok=bool(ok and w["regional"][2]),
                    Ga=10 * math.log10(skc) - bc, dx_mean=gdx - bc, reg_mean=w["regional"][0] - bc, coil_dB=bc)
        self.conv = {}
        for b, lab, seg, Rc, G in con.execute("select band, label, seg_ft, R_corr, G_dx_corr from convergence"):
            self.conv.setdefault((b, lab), {})[seg] = (Rc, G)

    def get(self, band, whip, n, soil, q=None):
        return self.rows.get((band, whip, n, soil, q))

    def flags(self, band, whip, n):
        """HT always (feed 5 ft); the sweep's own convergence case where one covers the geometry, else CU."""
        f = ["HT"]
        lab = CONV_LABEL.get((band, whip, n))
        v = self.conv.get((band, lab)) if lab else None
        if not v or 0.5 not in v or 0.25 not in v:
            f.append("CU")
        else:
            dG, dR = v[0.25][1] - v[0.5][1], 100 * (v[0.25][0] / v[0.5][0] - 1)
            nc = [x for x, bad in (("G", abs(dG) >= 0.05), ("R", abs(dR) >= 2)) if bad]
            if nc:
                f.append("NC:" + ",".join(nc))
        if band == "40 m" or whip == "5/8":
            f.append("COIL-Q")
        if whip == "5/8":
            f.append("5/8-COND")
        return f


def vert_q(band, whip):
    """The central coil Q of a comparator row (None for an unloaded lambda/4)."""
    return 47.0 if band == "40 m" or whip == "5/8" else None


def vert_name(band, whip):
    if band == "40 m":
        return "vertical: 25 ft whip on the MO-3, JPC-350 at Q 47 (loaded), no support"
    if whip == "5/8":
        return "vertical: 5/8 λ whip, JPC-350 at the feed at Q 47, no support"
    return "vertical: λ/4 whip, no support"


def b_contrast(D):
    P = Pass8()
    L = ["| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | "
         "20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | "
         "Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]

    def d(a, b):
        return "n/q" if a is None or b is None else f"{a - b:+.2f}"

    for band in VBANDS:
        for soil in SOILS:
            ref = P.get(band, "1/4", 4, soil, vert_q(band, "1/4"))
            refv = (ref["Ga"], ref["dx_mean"], ref["reg_mean"]) if ref and ref["agt_ok"] else (None, None, None)
            whips = ("1/4", "5/8") if band in ("12 m", "10 m") else ("1/4",)
            for whip in whips:
                for n in (4, 2):
                    r = P.get(band, whip, n, soil, vert_q(band, whip))
                    if r is None:
                        continue
                    ok = r["agt_ok"]
                    g = [r[k] if ok else None for k in ("Ga", "dx_mean", "reg_mean")]
                    if vert_q(band, whip):
                        qb = [P.get(band, whip, n, soil, q) for q in (25.0, 100.0)]
                        br = "Q 25…100 " + ("n/q" if None in qb else f"{min(x['Ga'] for x in qb):+.2f}…{max(x['Ga'] for x in qb):+.2f}")
                    else:
                        br = "—"
                    fl = P.flags(band, whip, n) + ([] if ok else ["NA"])
                    delta = "0 (the reference)" if (whip, n) == ("1/4", 4) else " / ".join(d(a, b) for a, b in zip(g, refv))
                    L.append(f"| {band} | {soil} | {vert_name(band, whip)} | {n} radials flat at 5 ft | {f2(g[0])} | "
                             f"{f2(g[1])} / — | {f2(g[2])} / — | {delta} | — (no transformer) | {br} | {' '.join(fl)} |")
            for sup, geom in CONTRAST_GEOMS:
                for r in ("R1", "R4"):
                    base = D.key(band, geom, contrast_ret(band, r), soil=soil)
                    if not base or D.prow(base) is None:
                        continue
                    g = [D.gain(base, q) for q in ("Ga_dBi", "dx_mean", "dx_best", "reg_mean", "reg_best")]
                    ret = (f"R1: {CP_FT[band]} ft counterpoise and K9YC choke at the box" if r == "R1"
                           else "R4: shield only (the vendor's set-up)")
                    tx = "n/q" if g[0] is None else f"{g[0] - TRANSFORMER_DB:+.2f}…{g[0]:+.2f}"
                    delta = " / ".join(d(a, b) for a, b in zip((g[0], g[1], g[3]), refv))
                    who = "EFHW, a home-cut λ/2 wire on the 4010's transformer" if "17 m vertical" in geom else "EFHW 4010"
                    L.append(f"| {band} | {soil} | {who}, {sup}: {geom} | {ret} | {f2(g[0])} | {f2(g[1])} / {f2(g[2])} | "
                             f"{f2(g[3])} / {f2(g[4])} | {delta} | {tx} | {bracket_cell(D, base, r)} | {D.flags(base)} |")
    return "\n".join(L)


def swr_of(o):
    g = o["gamma_2800"]
    return (1 + g) / (1 - g)


def b_swrga(D):
    """Does the SWR change predict the efficiency change when the return is changed? (the counterpoise-reports review, T5
    and T3, re-derived here from the matrix under the report's gain rule). SWR: DERIVED, against 2800 ohm through an ideal
    transformer and lossless line (no transformer is modelled), so only its changes are used."""
    R3S = [f"R3 cp {c} ft {r}" for c in ("3.5", "7", "13") for r in ("ground", "hang", "vertical")]
    R1S = [f"R1 cp {c} ft {r} choke k9yc" for c in ("3.5", "7", "13") for r in ("ground", "hang", "vertical")]
    L = ["| Change of return | Band | Matched pairs with both Ga quotable | SWR up, Ga up | SWR up, Ga down | SWR down, Ga up | "
         "SWR down, Ga down | Small (ΔSWR under 0.25 or ΔGa under 0.2 dB) |", "|---|---|---|---|---|---|---|---|"]
    for lab, rets in (("R4 → R3: counterpoise added, no choke", R3S), ("R4 → R1: counterpoise and K9YC choke at the box", R1S)):
        for band in ("40 m", "20 m"):
            q = {"uu": 0, "ud": 0, "du": 0, "dd": 0, "s": 0}
            n = 0
            for ret in rets:
                for (bb, g, rr, coax, soil), base in D.idx.items():
                    if bb != band or rr != ret:
                        continue
                    b4 = D.key(band, g, "R4", coax, soil)
                    if not b4:
                        continue
                    ga, gb = D.gain(base, "Ga_dBi"), D.gain(b4, "Ga_dBi")
                    if ga is None or gb is None:
                        continue
                    n += 1
                    ds, dg = swr_of(D.prow(base)) - swr_of(D.prow(b4)), ga - gb
                    if abs(ds) < 0.25 or abs(dg) < 0.2:
                        q["s"] += 1
                    else:
                        q[("u" if ds > 0 else "d") + ("u" if dg > 0 else "d")] += 1
            L.append(f"| {lab} | {band} | {n} | {q['uu']} | {q['ud']} | {q['du']} | {q['dd']} | {q['s']} |")
    L += ["", "| Band | Return | Largest change of SWR from 15 to 35 ft of coax, over the geometries (average soil) | Geometries |",
          "|---|---|---|---|"]
    for band in ("40 m", "20 m", "15 m", "10 m"):
        for r in ("R4", "R1"):
            sp = []
            for g in geoms_of(D, band):
                bs = [D.key(band, g, CENTRAL[r], f"coax {c}") for c in ("15", "35")]
                if all(bs) and all(D.prow(b) for b in bs):
                    sp.append(abs(swr_of(D.prow(bs[1])) - swr_of(D.prow(bs[0]))))
            if sp:
                L.append(f"| {band} | {r} | {max(sp):.2f} | {len(sp)} |")
    return "\n".join(L)


BLOCKS = {"build": b_build, "counts": b_counts, "legend": b_legend, "chokes": b_chokes, "split": b_split, "returns": b_returns,
          "coax": b_coax, "choke": b_choke, "volts": b_volts, "vert17": b_vert, "resret": b_resret, "conv": b_conv, "qb0": b_qb0,
          "f58a1": b_f58a1, "f58a3": b_f58a3, "contrast": b_contrast, "swrga": b_swrga}


def render(text, D):
    for name, fn in BLOCKS.items():
        pat = re.compile(rf"(<!-- GEN:{name} -->\n)(.*?)\n?(<!-- /GEN:{name} -->)", re.S)
        if not pat.search(text):
            continue
        body = fn(D).rstrip("\n")
        text = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(3), text)
    return text


# ------------------------------------------------------------------ --check rules
def marker_errors(text):
    """F11: every GEN marker must name a known block, open once and close once, in order."""
    bad = []
    opens = re.findall(r"<!-- GEN:([^ ]+) -->", text)
    closes = re.findall(r"<!-- /GEN:([^ ]+) -->", text)
    for nm in sorted(set(opens) | set(closes)):
        if nm not in BLOCKS:
            bad.append(f"UNKNOWN BLOCK: GEN:{nm} is not generated (a hand-written block is never checked)")
        if opens.count(nm) != 1 or closes.count(nm) != 1:
            bad.append(f"BLOCK MARKERS: GEN:{nm} opens {opens.count(nm)} and closes {closes.count(nm)} times")
    for nm in BLOCKS:
        if nm in opens and nm in closes and text.index(f"<!-- GEN:{nm} -->") > text.index(f"<!-- /GEN:{nm} -->"):
            bad.append(f"BLOCK MARKERS: GEN:{nm} closes before it opens")
    miss = [b for b in BLOCKS if b not in opens]
    if miss:
        bad.append(f"REPORT INCOMPLETE: blocks missing: {', '.join(miss)}")
    return bad


BAND_NAMES = r"(?:160|80|60|40|30|20|17|15|12|10|6) m"
UNIT = r"(?:dBi|dBd|dB|W|kW|mW|V|kV|A|mA|%|ft|in|m|cm|mm|Ω|kΩ|MΩ|ohms?|kohms?|MHz|kHz|Hz|deg|°)"
IDS = r"(?:[BDF]\d{1,2}|R[1-6]|Q-[A-C]\d[ab]?|#16|NEC-2|JPC-350|K9YC|4010)"
ALLOW = re.compile(
    rf"(?<![\w.])(?:{IDS})(?!\w|\.\d)(?!\s*{UNIT}(?!\w))"          # ids as whole tokens, not followed by a unit
    rf"|(?<![\w.]){BAND_NAMES}(?!\w|\.\d)"                         # band names from a fixed list
    r"|\b5-20\b|\b20-45\b|λ/2|λ/4|λ/12|\b5/8\b"                    # window and radiator names
    r"|\b20\d\d-\d\d-\d\d\b|§\d+(?:\.\d+)*")                       # dates, section refs
NUMWORD = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fifteen|twenty|thirty|forty|fifty|"
           r"sixty|hundred|thousand|half|quarter|eighth|tenth)")
UNITWORD = (r"(?:decibels?|dbi?|watts?|volts?|amps?|amperes?|ohms?|kilohms?|megohms?|percent|per\s*cent|feet|foot|metres?|meters?|"
            r"wavelengths?|megahertz)")
WORDNUM = re.compile(rf"\b{NUMWORD}(?:[\s-]+(?:and|or|to|a|of)?\s*{NUMWORD})*(?:[\s-]+\w+)?[\s-]+{UNITWORD}\b", re.I)
TICKNUM = re.compile(rf"\d(?:[.,]\d+)?\s*{UNIT}(?![\w])")


def prose_numbers(text):
    """Lines outside the generated blocks that quote a number (F11: digits outside the allow-list, a number with a
    unit inside backticks, a number in words with a unit, digits inside an HTML comment)."""
    out = []
    stripped = re.sub(r"<!-- GEN:(\w+) -->.*?<!-- /GEN:\1 -->", "", text, flags=re.S)
    for line in stripped.splitlines():
        ticks = re.findall(r"`([^`]*)`", line)
        rest = re.sub(r"`[^`]*`", " ", line)
        rest = ALLOW.sub(" ", rest)
        if re.search(r"\d", rest) or any(TICKNUM.search(t) for t in ticks) or WORDNUM.search(line):
            out.append(line.strip()[:100])
    return out


def table_shape_errors(text):
    """F5: every table row in a generated block has its header's cell count (a '|' inside a cell splits it)."""
    bad = []
    for m in re.finditer(r"<!-- GEN:(\w+) -->\n(.*?)<!-- /GEN:\1 -->", text, flags=re.S):
        n = None
        for line in m.group(2).splitlines():
            if not line.startswith("|"):
                n = None
                continue
            k = len(re.findall(r"(?<!\\)\|", line.strip())) - 1
            if n is None:
                n = k
            elif k != n:
                bad.append(f"TABLE SHAPE: GEN:{m.group(1)} row has {k} cells, header {n}: {line[:80]}")
    return bad


def bracket_errors(D, text):
    """F8: every central value lies inside its own bracket, in the data (all rows) and in the printed returns table."""
    bad = []
    for base in D.rows:
        for q in ("Ga_dBi", "dx_mean", "reg_mean"):
            c = D.gain(base, q)
            b = D.src_bracket(base, q)
            if c is not None and b is not None and not (b[0] - 1e-9 <= c <= b[1] + 1e-9):
                bad.append(f"BRACKET: {label_of(base)} {q} {c:+.3f} outside P1/P3/EX 5 {b[0]:+.3f}…{b[1]:+.3f}")
    m = re.search(r"<!-- GEN:returns -->\n(.*?)<!-- /GEN:returns -->", text, flags=re.S)
    for line in (m.group(1).splitlines()[2:] if m else []):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 8:
            continue
        x = re.fullmatch(r"[+-]\d+\.\d+", c[4])
        for lo, hi in re.findall(r"P1/P3/EX 5 ([+-]\d+\.\d+)…([+-]\d+\.\d+)", c[7]):
            if x and not (float(lo) <= float(c[4]) <= float(hi)):
                bad.append(f"BRACKET (printed): {line[:90]}")
    return bad


def twin_tol_errors(D):
    return [f"TWIN TOLERANCE: {k} was judged at tol {f.get('tol')}, the report refuses above {BUDGET_LIMIT}"
            for k, f in D.fx.items() if "error" not in f and f.get("tol") != BUDGET_LIMIT]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(DB):
        print("FAILED: no sweep/efhw_matrix.sqlite (a missing dependency fails; it does not skip)")
        sys.exit(1)
    con = sqlite3.connect(DB)
    D = Data(con)
    text = open(REPORT, encoding="utf-8").read()
    new = render(text, D)
    n = len(re.findall(r"<!-- GEN:(\w+) -->", text))
    if a.check:
        import efhw_provenance as PV
        bad = marker_errors(text)
        if D.meta.get("code_hash") != R.code_hash():
            bad.append(f"STALE CODE: the matrix was made by code hash {D.meta.get('code_hash')}, the tree is {R.code_hash()}")
        bad += PV.verify(con)
        if new != text:
            import difflib
            for l in list(difflib.unified_diff(text.splitlines(), new.splitlines(), lineterm=""))[:30]:
                print(l[:200])
            bad.append("REPORT DRIFT: generated tables differ from the database")
        pn = prose_numbers(text)
        if pn:
            bad.append("PROSE NUMBERS outside a GEN block: " + " || ".join(pn[:10]))
        bad += table_shape_errors(text)
        bad += bracket_errors(D, text)
        bad += twin_tol_errors(D)
        if bad:
            print("\n".join(bad[:40]))
            sys.exit(1)
        print(f"EFHW results report matches sweep/efhw_matrix.sqlite: {n} generated blocks; producers, shapes, brackets and prose clean")
        return
    open(REPORT, "w", encoding="utf-8").write(new)
    print(f"rewrote {n} generated blocks")


if __name__ == "__main__":
    main()
