#!/usr/bin/env python3
"""The counterpoise-length PILOT report: docs/audit/2026-11-03-efhw-cplen-pilot.md, its tables generated between
<!-- GEN:name --> ... <!-- /GEN:name --> markers from sweep/efhw_cplen.sqlite (and, for the regression only, the stored
rows of sweep/efhw_matrix.sqlite). Every gain is under efhw_report.Data's gain rule (F1: a correction only from an
open-end twin inside the flux tool's 2 % closure, otherwise n/q with BF; F15: a NOT-CONV row on 40 / 20 / 17 m prints
its finer grid).

    .venv/bin/python sweep/efhw_cplen_report.py            # rewrite the generated blocks
    .venv/bin/python sweep/efhw_cplen_report.py --check    # exit 1 on drift, stale producers or bad markers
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

import efhw_cplen as C        # noqa: E402
import efhw_matrix as MX      # noqa: E402
import efhw_models as E       # noqa: E402
import efhw_report as RP      # noqa: E402
import efhw_run as R          # noqa: E402
import models as M            # noqa: E402

REPORT = os.path.join(ROOT, "docs", "audit", "2026-11-03-efhw-cplen-pilot.md")
WITHIN_DB = 0.25
SKIP = {"runtime_s", "canary_R"}

# ------------------------------------------------------------------ the proposed full sweep (shape of the job set)
FULL_SOILS = ("good", "avg", "poor")
FULL_COAX = (15.0, 25.0, 35.0)
FULL_RETS = ("R1", "R3")
FULL_RANGE = {"40 m": (3.0, 33.0), "20 m": (3.0, 33.0), "17 m": (3.0, 24.0), "15 m": (3.0, 24.0), "10 m": (3.0, 24.0)}
FULL_STEP = 1.0                         # base spacing (ft): the pilot's own, so its refined share applies unscaled
FULL_FINE = 0.25                        # adaptive refinement (the pilot's), where neighbours differ by more than WITHIN_DB
FULL_TWIN_COAX = FULL_COAX              # every row twinned (the pilot's finding), at every coax length


def f2(v, fmt="+.2f"):
    return "n/q" if v is None else format(v, fmt)


def lab(cp):
    return f"{cp:g}"


def zfeed(D, base):
    """(R, X, SWR against 2800 ohm through an ideal transformer and lossless line) under the gain rule's power
    normalisation; None where the row's AGT is rejected and no twin supplies the budget."""
    o = D.prow(base)
    if o is None:
        return None
    kind = D.state(base)[0]
    if kind == "fail":
        return None
    if kind == "raw":
        Rr = o["R"] * D.twin(base)["budget_sum"]
    elif o["agt_reject"] or RP.stake_db(o) > RP.FALLBACK_STAKE:
        return None
    else:
        Rr = o["R_corr"]
    z = complex(Rr, o["X"])
    g = abs((z - E.DESIGN_R) / (z + E.DESIGN_R))
    return Rr, o["X"], (1 + g) / (1 - g)


class P:
    def __init__(self, con, mcon):
        self.con, self.mcon = con, mcon
        self.D, self.S = C.series(con)
        self.meta = dict(con.execute("select key, value from meta"))
        self.refine = json.loads(self.meta.get("refine", "{}"))

    def keys(self):
        order = {b: i for i, b in enumerate(E.BANDS)}
        return sorted(self.S, key=lambda k: (order[k[0]], k[2], k[3]))


# ------------------------------------------------------------------ blocks
def b_scope(p):
    D = p.D
    nrow = p.con.execute("select count(*) from run where status='ok'").fetchone()[0]
    nflux = p.con.execute("select count(*) from flux where status='ok'").fetchone()[0]
    nb = len(D.rows)
    nv = len(D.var)
    lens = sorted({float(b.split("|")[3].split()[2]) for b in D.rows})
    return "\n".join([
        "| Item | Value |", "|---|---|",
        f"| Geometries | {', '.join(C.GEOMS)} (efhw_matrix.geoms(), by name) |",
        f"| Bands | sloper: {', '.join(MX.BANDS4)}; vertical: 17 m |",
        f"| Soil, coax | {C.SOIL}, {C.COAX:g} ft |",
        f"| Returns | R1 (K9YC choke at the box, tabulated cold R_S), R3 (no choke; counterpoise in parallel with the shield) |",
        f"| Counterpoise lengths modelled (ft) | {', '.join(lab(x) for x in lens)} |",
        f"| Models (base rows), RES-RETURN companions | {nb}, {nv} |",
        f"| NEC row runs (both grids), open-end twins | {nrow}, {nflux} |",
        f"| Producer (every row) | efhw_run.code_hash() = {p.meta.get('code_hash')} |",
    ])


def b_regress(p):
    """Every stored matrix row and twin whose key the pilot also made, compared field by field."""
    nr = same = 0
    worst, wlab, fl = 0.0, "", 0
    for key, lab_, out in p.con.execute("select key, label, out_json from run where status='ok'"):
        m = p.mcon.execute("select out_json from run where key=? and status='ok'", (key,)).fetchone()
        if not m:
            continue
        nr += 1
        a, b = json.loads(out), json.loads(m[0])
        d = 0.0
        for k in set(a) | set(b):
            if k in SKIP:
                continue
            x, y = a.get(k), b.get(k)
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
                if not (x != x and y != y):
                    d = max(d, abs(x - y))
            elif x != y:
                d = float("inf")
        fl += a["flags"] != b["flags"]
        same += d == 0.0
        if d > worst:
            worst, wlab = d, lab_
    nf = fs = 0
    fw = 0.0
    for key, out in p.con.execute("select key, out_json from flux where status='ok'"):
        m = p.mcon.execute("select out_json from flux where key=? and status='ok'", (key,)).fetchone()
        if not m:
            continue
        nf += 1
        a, b = json.loads(out), json.loads(m[0])
        d = max(abs(a[k] - b[k]) for k in ("residual_agt", "Ga_budget_dBi", "Ga_agt_dBi", "budget_sum"))
        fs += d == 0.0
        fw = max(fw, d)
    nodes = sum(1 for b in p.D.rows if float(b.split("|")[3].split()[2]) in C.NODES)
    return "\n".join([
        "| Check | Count | Identical | Largest absolute difference (any field) | Rows with different flags |", "|---|---|---|---|---|",
        f"| Pilot models at the stored nodes (3.5, 7, 13 ft) | {nodes} | — | — | — |",
        f"| Row runs (both grids) found in sweep/efhw_matrix.sqlite by key | {nr} | {same} | {worst:.3g}{(' (' + wlab + ')') if worst else ''} | {fl} |",
        f"| Open-end twins found there by key | {nf} | {fs} | {fw:.3g} | — |",
    ])


def row_flags(D, base):
    return D.flags(base)


def b_series(p):
    D = p.D
    out = []
    for k in p.keys():
        band, geom, ret, route = k
        out.append(f"\n**{band}, {geom}, {ret}, route {route}** (cp ≤ the drop: the one 'vertical' row, in both route series)\n")
        out.append("| cp (ft) | Ga (dBi) | 5-20° mean | 20-45° mean | Re(I_cp/I_f) | Re(I_sh/I_f) | choke W at 100 W | "
                   "R (Ω) | X (Ω) | SWR vs 2800 Ω | grid (ft) | flags |")
        out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for cp, base in p.S[k]:
            o = D.prow(base)
            z = zfeed(D, base)
            w = D.val(base, "choke_W") if ret == "R1" else None
            out.append(f"| {lab(cp)} | {f2(D.gain(base, 'Ga_dBi'))} | {f2(D.gain(base, 'dx_mean'))} | {f2(D.gain(base, 'reg_mean'))} | "
                       f"{o['cp_re']:+.3f} | {o['sh_re']:+.3f} | {('—' if ret == 'R3' else f2(w, '.1f'))} | "
                       f"{('n/q' if z is None else format(z[0], '.0f'))} | {('n/q' if z is None else format(z[1], '+.0f'))} | "
                       f"{('n/q' if z is None else format(z[2], '.2f'))} | {D.pgrid(base):g} | {row_flags(D, base)} |")
    return "\n".join(out).lstrip("\n")


def within(p, k):
    """(best Ga, best cp, [cp within WITHIN_DB of best], n quotable, n total)."""
    vals = [(cp, p.D.gain(b, "Ga_dBi")) for cp, b in p.S[k]]
    q = [(cp, g) for cp, g in vals if g is not None]
    if not q:
        return None, None, [], 0, len(vals)
    bc, bg = max(q, key=lambda t: t[1])
    return bg, bc, [cp for cp, g in q if g >= bg - WITHIN_DB], len(q), len(vals)


def spans(xs, all_q):
    """Contiguous runs of xs inside the ordered quotable lengths all_q, as 'a-b' strings."""
    out, run = [], []
    for c in all_q:
        if c in xs:
            run.append(c)
        elif run:
            out.append(run)
            run = []
    if run:
        out.append(run)
    return ", ".join(lab(r[0]) if len(r) == 1 else f"{lab(r[0])}–{lab(r[-1])}" for r in out)


def b_best(p):
    L = [f"| Band | Geometry | Return | Route | Best Ga of those modelled (dBi) | at cp (ft) | cp within {WITHIN_DB:g} dB of that best (ft) | "
         "quotable / modelled | 1 ft intervals refined (reason) |", "|---|---|---|---|---|---|---|---|---|"]
    for k in p.keys():
        band, geom, ret, route = k
        bg, bc, ws, nq, n = within(p, k)
        allq = [cp for cp, b in p.S[k] if p.D.gain(b, "Ga_dBi") is not None]
        rf = p.refine.get(" | ".join(k), [])
        rs = "; ".join(f"{lab(a)}–{lab(a + 1)} ({','.join(w)})" for a, w in rf) or "—"
        L.append(f"| {band} | {geom} | {ret} | {route} | {f2(bg)} | {('n/q' if bc is None else lab(bc))} | "
                 f"{spans(set(ws), allq) or 'n/q'} | {nq} / {n} | {rs} |")
    return "\n".join(L)


def b_fast(p):
    """Steepest 1-step change of Ga (rule) and of Re(I_cp/I_f) per series, over the lengths modelled (any spacing)."""
    L = ["| Band | Return | Route | Largest |dGa| per ft between neighbours (dB/ft) | between (ft) | "
         "Largest |dRe(I_cp/I_f)| per ft | between (ft) | Lengths flagged RES-RETURN (ft) |", "|---|---|---|---|---|---|---|---|---|"]
    for k in p.keys():
        band, geom, ret, route = k
        pts = p.S[k]
        g = [(cp, p.D.gain(b, "Ga_dBi")) for cp, b in pts]
        c = [(cp, p.D.prow(b)["cp_re"]) for cp, b in pts]
        def steep(v):
            best = (0.0, None)
            for (a, x), (b, y) in zip(v, v[1:]):
                if x is None or y is None:
                    continue
                s = abs(y - x) / (b - a)
                if s > best[0]:
                    best = (s, (a, b))
            return best
        sg, ig = steep(g)
        sc, ic = steep(c)
        rr = [lab(cp) for cp, b in pts if "RES-RETURN" in p.D.prow(b)["flags"]]
        L.append(f"| {band} | {ret} | {route} | {sg:.2f} | {('—' if ig is None else lab(ig[0]) + '–' + lab(ig[1]))} | {sc:.3f} | "
                 f"{('—' if ic is None else lab(ic[0]) + '–' + lab(ic[1]))} | {', '.join(rr) or '—'} |")
    return "\n".join(L)


def b_r1r3(p):
    L = ["| Band | Route | Lengths with both quotable | Ga(R1) − Ga(R3), range over them (dB) | at the R1 best: R1 / R3 Ga (dBi) | "
         "Re(I_sh/I_f) R1, range | Re(I_sh/I_f) R3, range |", "|---|---|---|---|---|---|---|"]
    for band in E.BANDS:
        for route in C.ROUTES:
            k1 = [k for k in p.S if k[0] == band and k[2] == "R1" and k[3] == route]
            k3 = [k for k in p.S if k[0] == band and k[2] == "R3" and k[3] == route]
            if not k1 or not k3:
                continue
            a = dict(p.S[k1[0]])
            b = dict(p.S[k3[0]])
            ds = []
            for cp in sorted(set(a) & set(b)):
                g1, g3 = p.D.gain(a[cp], "Ga_dBi"), p.D.gain(b[cp], "Ga_dBi")
                if g1 is not None and g3 is not None:
                    ds.append(g1 - g3)
            bg, bc, _, _, _ = within(p, k1[0])
            g3b = p.D.gain(b[bc], "Ga_dBi") if bc in b else None
            s1 = [p.D.prow(x)["sh_re"] for x in a.values()]
            s3 = [p.D.prow(x)["sh_re"] for x in b.values()]
            L.append(f"| {band} | {route} | {len(ds)} | {(f'{min(ds):+.2f} to {max(ds):+.2f}' if ds else 'n/q')} | "
                     f"{f2(bg)} / {f2(g3b)} (cp {('n/q' if bc is None else lab(bc))} ft) | {min(s1):+.3f} to {max(s1):+.3f} | "
                     f"{min(s3):+.3f} to {max(s3):+.3f} |")
    return "\n".join(L)


def b_twins(p):
    D = p.D
    L = ["| Band | Return | Twins | within 1 % (no correction) | 1-2 % (BUDGET-CORR) | over 2 % (BF: n/q) | NO-AGT row, raw + budget | "
         "rows with no twin (BU) | largest abs residual |", "|---|---|---|---|---|---|---|---|---|"]
    for band in E.BANDS:
        for ret in C.RETS:
            bs = [(b, None) for b in D.rows if D.band(b) == band and b.split("|")[3].split()[0] == ret]
            bs += [(b, v) for (b, v) in D.var if D.band(b) == band and b.split("|")[3].split()[0] == ret]
            if not bs:
                continue
            cnt = {"ok": 0, "agt": 0, "fail": 0, "raw": 0, "none": 0}
            mx = 0.0
            for b, v in bs:
                k, c, res = D.state(b, v)
                cnt[k] += 1
                if res is not None:
                    mx = max(mx, abs(res))
            nt = len(bs) - cnt["none"]
            L.append(f"| {band} | {ret} | {nt} | {cnt['ok']} | {cnt['agt']} | {cnt['fail']} | {cnt['raw']} | {cnt['none']} | "
                     f"{100 * mx:.1f} % |")
    return "\n".join(L)


def b_nc(p):
    D = p.D
    allb = [(b, None) for b in sorted(D.rows)] + sorted(D.var)
    Q = R.GAINS + R.OTHERS
    L = ["| Band, return | Series | NOT-CONV: " + " | ".join(RP.QS[q] for q in Q) + " | any gain NOT-CONV | printed at the finer grid (FG) |",
         "|---|---|" + "---|" * (len(Q) + 2)]
    for band, ret in [(b, r) for b in E.BANDS for r in C.RETS]:
        bs = [(b, v) for b, v in allb if D.band(b) == band and b.split("|")[3].split()[0] == ret]
        if not bs:
            continue
        cnt = {q: 0 for q in Q}
        g = fg = 0
        for b, v in bs:
            nc = D.nc(b, v)
            for q in nc:
                cnt[q] += 1
            g += any(q in R.GAINS for q in nc)
            fg += D.pgrid(b, v) != RP.REPORT_GRID[band]
        L.append(f"| {band} {ret} | {len(bs)} | " + " | ".join(str(cnt[q]) for q in Q) + f" | {g} | {fg} |")
    L += ["", "Series with a gain (Ga, 5-20, 20-45) NOT-CONV, at the two grids (AGT-corrected, before the twin rule):", "",
          "| Row | NOT-CONV | printed grid (ft) | Ga by grid (dBi) |", "|---|---|---|---|"]
    n = 0
    for b, v in allb:
        nc = D.nc(b, v)
        if not any(q in R.GAINS for q in nc):
            continue
        n += 1
        ser = D.series(b, v)
        gs = ", ".join(f"{x:g}: {ser[x]['Ga_dBi']:+.3f}" for x in sorted(ser, reverse=True))
        L.append(f"| {b.replace('M | ', '').replace(' | coax 25 | avg', '')}{(' | ' + v) if v else ''} | "
                 f"{', '.join(RP.QS[q] for q in nc)} | {D.pgrid(b, v):g} | {gs} |")
    if n == 0:
        L.append("| none | — | — | — |")
    return "\n".join(L)


def b_switch(p):
    """Neighbouring lengths whose Ga differs by more than WITHIN_DB while the rule state differs (AGT-corrected vs
    NO-AGT raw + budget vs BUDGET-CORR): a step that may be the rule's, not the antenna's."""
    D = p.D
    L = ["| Band | Return | Route | neighbour pairs | pairs with |dGa| > 0.25 dB | of those, rule state differs | "
         "largest such step (dB, between ft, states) |", "|---|---|---|---|---|---|---|"]
    for k in p.keys():
        band, geom, ret, route = k
        pts = p.S[k]
        n = big = sw = 0
        worst = (0.0, "—")
        for (c0, b0), (c1, b1) in zip(pts, pts[1:]):
            g0, g1 = D.gain(b0, "Ga_dBi"), D.gain(b1, "Ga_dBi")
            if g0 is None or g1 is None:
                continue
            n += 1
            if abs(g1 - g0) > WITHIN_DB:
                big += 1
                s0, s1 = D.state(b0)[0], D.state(b1)[0]
                if s0 != s1:
                    sw += 1
                    if abs(g1 - g0) > worst[0]:
                        worst = (abs(g1 - g0), f"{abs(g1 - g0):.2f}, {lab(c0)}–{lab(c1)}, {s0}→{s1}")
        L.append(f"| {band} | {ret} | {route} | {n} | {big} | {sw} | {worst[1]} |")
    return "\n".join(L) + "\n\nStates: ok = twin within 1 % (AGT value); agt = BUDGET-CORR; raw = NO-AGT row, raw gain normalised by the twin's budget; none = no twin (BU)."


def b_time(p):
    h = json.loads(p.meta.get("walls", "[]"))
    L = ["| Run started | Stage | Jobs | Run (not already stored) | Wall (s) | Workers |", "|---|---|---|---|---|---|"]
    for r in h:
        for s in r["stages"]:
            L.append(f"| {r['started']} | {s['stage']} | {s['jobs']} | {s['ran']} | {s['wall_s']:.0f} | {s['workers']} |")
        L.append(f"| {r['started']} | total | — | — | {r['total_s']:.0f} | — |")
    return "\n".join(L)


def med_times(con):
    rows, fl = {}, {}
    for band, seg, rt in con.execute("select band, seg_ft, runtime_s from run where status='ok'"):
        rows.setdefault((band, seg), []).append(rt)
    for band, rt in con.execute("select band, runtime_s from flux where status='ok'"):
        fl.setdefault(band, []).append(rt)
    return {k: st.mean(v) for k, v in rows.items()}, {k: st.mean(v) for k, v in fl.items()}


_FC = None


def full_counts():
    """{(band, ret, coax): unique placeable base models} of the proposed full sweep (every geometry, soil, route)."""
    global _FC
    if _FC is not None:
        return _FC
    seen, per = set(), {}
    for gname, gkw, bands in MX.geoms():
        for band in bands:
            lo, hi = FULL_RANGE[band]
            n = int(round((hi - lo) / FULL_STEP))
            Ls = sorted(set([lo + i * FULL_STEP for i in range(n + 1)] + [3.5]))
            for ret in FULL_RETS:
                for cp in Ls:
                    for route in C.ROUTES:
                        for coax in FULL_COAX:
                            for soil in FULL_SOILS:
                                kw = dict(ret=ret, cp_ft=cp, cp_route=route)
                                if ret == "R1":
                                    kw["choke_rs"] = "k9yc"
                                try:
                                    e = E.EFHW(E.BANDS[band], coax_ft=coax, soil=M.SOILS[soil], **gkw, **kw)
                                    k = json.dumps(E.describe(e), sort_keys=True)
                                    if k in seen:
                                        continue
                                    seen.add(k)
                                    E.geometry(e)
                                except (E.PlacementError, ValueError):
                                    continue
                                per[(band, ret, coax)] = per.get((band, ret, coax), 0) + 1
    _FC = per
    return per


def shares(p, band, ret):
    """The pilot's (share of 1 ft intervals refined, companions per row) for this band and return."""
    tot = ref = 0
    for k, pts in p.S.items():
        if k[0] != band or k[2] != ret:
            continue
        whole = [cp for cp, _ in pts if cp == int(cp)]
        tot += sum(1 for a, b in zip(whole, whole[1:]) if b - a == 1)
        ref += len(p.refine.get(" | ".join(k), []))
    rows = [b for b in p.D.rows if p.D.band(b) == band and b.split("|")[3].split()[0] == ret]
    comp = [b for (b, v) in p.D.var if p.D.band(b) == band and b.split("|")[3].split()[0] == ret]
    return (ref / tot if tot else 0.0), (len(comp) / len(rows) if rows else 0.0)


SCENARIOS = (
    ("A (proposed first): R1, coax 25 ft", ("R1",), (25.0,)),
    ("B: A + coax 15 and 35 ft", ("R1",), FULL_COAX),
    ("C: B + R3 (only after the R3 rule question is settled)", ("R1", "R3"), FULL_COAX),
)


def cost(p, rets, coaxes, band):
    rows_t, fl_t = med_times(p.con)
    k_ref = int(round(FULL_STEP / FULL_FINE)) - 1
    per = full_counts()
    m = nr = tw = sec = 0.0
    for ret in rets:
        f, rr = shares(p, band, ret)
        base = sum(per.get((band, ret, c), 0) for c in coaxes)
        mm = base * (1 + k_ref * f) * (1 + rr)
        g = MX.GRIDS[band]
        m += mm
        nr += mm * len(g)
        tw += mm
        sec += mm * (sum(rows_t.get((band, x), 0.0) for x in g) + fl_t.get(band, 0.0))
    return m, nr, tw, sec / 16 / 3600


def b_proposal(p):
    rows_t, fl_t = med_times(p.con)
    per = full_counts()
    L = ["| Band | Range (ft) | Base models R1 / R3 (every geometry, soil, coax, route) | pilot share of 1 ft intervals refined, R1 / R3 | "
         "mean row s by grid | mean twin s | scenario A: rows + companions, NEC row runs, twins, hours |", "|---|---|---|---|---|---|---|"]
    for band in E.BANDS:
        if not any(k[0] == band for k in per):
            continue
        b1 = sum(v for k, v in per.items() if k[0] == band and k[1] == "R1")
        b3 = sum(v for k, v in per.items() if k[0] == band and k[1] == "R3")
        f1, f3 = shares(p, band, "R1")[0], shares(p, band, "R3")[0]
        m, nr, tw, h = cost(p, ("R1",), (25.0,), band)
        L.append(f"| {band} | {FULL_RANGE[band][0]:g}–{FULL_RANGE[band][1]:g} | {b1} / {b3} | {100 * f1:.0f} % / {100 * f3:.0f} % | "
                 f"{' + '.join(format(rows_t.get((band, x), 0.0), '.1f') for x in MX.GRIDS[band])} | {fl_t.get(band, 0.0):.0f} | "
                 f"{m:.0f}, {nr:.0f}, {tw:.0f}, {h:.1f} |")
    S = ["| Scenario | Models incl. refinement and companions | NEC row runs | Twins | Hours at 16 workers |", "|---|---|---|---|---|"]
    for name, rets, cx in SCENARIOS:
        t = [cost(p, rets, cx, b) for b in E.BANDS if any(k[0] == b for k in per)]
        S.append(f"| {name} | {sum(x[0] for x in t):.0f} | {sum(x[1] for x in t):.0f} | {sum(x[2] for x in t):.0f} | "
                 f"{sum(x[3] for x in t):.1f} |")
    head = (f"Shapes: every efhw_matrix.geoms() entry (the sloper, inverted-L, inverted-V and horizontal geometries on "
            f"{', '.join(MX.BANDS4)}; both verticals on 17 m). Soils {', '.join(FULL_SOILS)}; routes ground and hang. Base spacing "
            f"{FULL_STEP:g} ft (plus 3.5 ft, the matrix node), refined adaptively to {FULL_FINE:g} ft between neighbours whose Ga "
            f"differs by more than {WITHIN_DB:g} dB or whose current split or RES-RETURN flag changes; every row and every RES-RETURN "
            f"companion twinned at the reporting grid; both grids per row. The refined and companion shares and the runtimes are the "
            f"pilot's own, per band and return (runtimes are means under 16 concurrent workers, so hours = sum(runtime) / 16, as "
            f"efhw_matrix.plan() estimates). The pilot used the same {FULL_STEP:g} / {FULL_FINE:g} ft scheme, so its refined share "
            f"applies unscaled, but only from one shape and one soil per band; the twins are most of the hours.")
    return head + "\n\n" + "\n".join(L) + "\n\n" + "\n".join(S)


def b_agtgap(p):
    """The grounded row's own AGT (dB, at the printed grid) against its open-end twin's AGT: the F1 residual tests the twin's
    budget against the TWIN's AGT only, so a row whose own AGT departs from its twin's passes unseen. Different structures
    (radio end grounded vs open, #2): a diagnostic of where the rule's AGT reading is unsupported, not a correction."""
    D = p.D
    L = ["| Band | Return | rows with a twin, AGT accepted (not NO-AGT) | max abs(row AGT − twin AGT) (dB) | rows above 0.25 dB | "
         "rows above 0.5 dB | worst at cp (ft), route |", "|---|---|---|---|---|---|---|"]
    for band in E.BANDS:
        for ret in C.RETS:
            n = a25 = a50 = 0
            worst = (0.0, "—")
            for b in D.rows:
                if D.band(b) != band or b.split("|")[3].split()[0] != ret:
                    continue
                o, f = D.prow(b), D.twin(b)
                if o is None or f is None or o["agt_reject"] or not f.get("agt_row", 0) > 0:
                    continue
                n += 1
                g = abs(o["agt_dB"] - 10 * math.log10(f["agt_row"]))
                a25 += g > 0.25
                a50 += g > 0.5
                if g > worst[0]:
                    t = b.split("|")[3].split()
                    worst = (g, f"{t[2]}, {t[4]}")
            if n:
                L.append(f"| {band} | {ret} | {n} | {worst[0]:.2f} | {a25} | {a50} | {worst[1]} |")
    return "\n".join(L)


BLOCKS = {"scope": b_scope, "regress": b_regress, "switch": b_switch, "agtgap": b_agtgap, "best": b_best, "fast": b_fast, "r1r3": b_r1r3, "twins": b_twins,
          "nc": b_nc, "time": b_time, "proposal": b_proposal, "series": b_series}


def render(text, p):
    for name, fn in BLOCKS.items():
        pat = re.compile(rf"(<!-- GEN:{name} -->\n)(.*?)\n?(<!-- /GEN:{name} -->)", re.S)
        if not pat.search(text):
            continue
        body = fn(p).rstrip("\n")
        text = pat.sub(lambda m: m.group(1) + body + "\n" + m.group(3), text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    for f in (C.DB, MX.DB):
        if not os.path.exists(f):
            print(f"FAILED: no {f}")
            sys.exit(1)
    con, mcon = sqlite3.connect(C.DB), sqlite3.connect(MX.DB)
    p = P(con, mcon)
    text = open(REPORT, encoding="utf-8").read()
    new = render(text, p)
    if a.check:
        bad = C.check(con)
        opens = re.findall(r"<!-- GEN:(\w+) -->", text)
        bad += [f"BLOCK MISSING: {b}" for b in BLOCKS if b not in opens]
        bad += [f"UNKNOWN BLOCK: {b}" for b in opens if b not in BLOCKS]
        if new != text:
            bad.append("REPORT DRIFT: generated tables differ from the database")
        print("\n".join(bad) or f"cplen pilot report matches sweep/efhw_cplen.sqlite: {len(opens)} blocks; producers clean")
        sys.exit(1 if bad else 0)
    open(REPORT, "w", encoding="utf-8").write(new)
    print(f"rewrote {len(re.findall(r'<!-- GEN:(\w+) -->', text))} blocks")


if __name__ == "__main__":
    main()
