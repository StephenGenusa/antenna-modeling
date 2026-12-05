#!/usr/bin/env python3
"""Every sweep figure quoted in PROSE, re-derived from the final scoring pass and compared with the
text as printed (recurring mistake #15: fixed at the source, stale downstream).

`sweep/report_gen.py --check` proves the generated tables in the results report match the database.
Nothing proved that the sentences quoting those tables elsewhere still did: the choke-load fix
(`docs/audit/2026-10-19-choke-load-fix.md` §7) left 23 stale figures in the levers document, the
evidence files, the inventory, the vetted ranking, the unun analysis, the expansion spec and the
results report's own prose, and the gate passed. This stage closes that gap.

Each PASSAGE names a file, a regular expression that must match exactly `count` times and captures
the figure(s) as printed in its group(s), and the name of the FIGURE it must equal. Each figure is
computed here from the same sources the report blocks use (`report_gen.Data` on the final pass), in
the printed form (sign style, order, en-dash). Minus signs are normalised before comparison.

    .venv/bin/python tools/verify_sweep_prose.py              # compare
    .venv/bin/python tools/verify_sweep_prose.py --self-test  # every passage's figure, perturbed in
                                                              # memory, must turn the check red
A missing database, a missing anchor or a passage that matches the wrong number of times FAILS; it
never skips.
"""
import argparse
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "sweep"))
sys.path.insert(0, HERE)

import analyse as A      # noqa: E402
import report_gen as RG  # noqa: E402
import score as SC       # noqa: E402
import store as S        # noqa: E402

MINUS = "−"
DASH = "–"


# ------------------------------------------------------------------ formatting (the printed forms)
def s1(x):
    return f"{x:+.1f}".replace("-", MINUS)


def rng_asc(v):
    """'+0.6 to +3.0': ascending, the report blocks' order (report_gen.rng)."""
    return RG.rng(v)


def rng_mag(v):
    """'−1.9 to −4.7': the prose order for a loss range, nearer zero first."""
    v = [x for x in v if x is not None]
    a, b = max(v), min(v)
    return s1(a) if s1(a) == s1(b) else f"{s1(a)} to {s1(b)}"


def span_w(v):
    return RG._span(v, "{:.0f}")


def norm(s):
    return re.sub(r"\s+", " ", s.replace("-", MINUS).replace("—", MINUS)).strip()


# ------------------------------------------------------------------ the figures
def choke_rows(D):
    return RG._choke_agg(D)


def ab_rows(D):
    """5/8 λ minus λ/4 at the station geometry: two radials, 5 ft, flat, 1.00 × sym, CW, mean azimuth,
    per (band, layout, soil, Q); plus the config ids (5/8, 1/4). The reviewer's raw-SQL check of plan
    item 1.8 (`docs/audit/scripts/choke-load-fix/printed/dbcheck.py`) defines this row set."""
    rows = SC.headline_rows(D.con, D.pid, "DX", "mean", 3.5, "grid")
    pick = {}
    for r in rows:
        c = r["cfg"]
        if (c["mode"] == "CW" and c["tip_ft"] is None and c["n"] == 2 and c["feed_ft"] == 5.0
                and c["radial_length"] == "1.00 x sym" and c["band"] in ("10 m", "12 m")):
            pick[(c["band"], c.get("layout", "even"), r["soil"], r["q"], c["whip_mode"])] = r
    out, ids = {}, {}
    for (band, lay, soil, q, wm), r in pick.items():
        if wm != "5/8":
            continue
        b = pick.get((band, lay, soil, q, "1/4"))
        if b is None:
            continue
        out[(band, lay, soil, q)] = r["rank"] - b["rank"]
        ids[(band, lay, soil, q)] = (r["config_id"], b["config_id"])
    return out, ids


def conv_rows(D):
    by = defaultdict(dict)
    for b, l, s, R, G, Gw, e in D.con.execute(
            "SELECT band, label, seg_ft, R_corr, G_dx_corr, G_dx_worst, energy_ok FROM convergence"):
        by[(b, l)][s] = (R, G, Gw, e)
    return by


def table_cells(block_text, first_col):
    """{row label: [cell strings]} of a generated markdown table."""
    out = {}
    for line in block_text.splitlines():
        if not line.startswith("|") or line.startswith("|---") or line.startswith(f"| {first_col}"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        out[cells[0]] = cells[1:]
    return out


def floats(cell):
    return [float(x.replace(MINUS, "-")) for x in re.findall(rf"[+\-{MINUS}]?\d+\.\d+", cell)]


def figures(D):
    F = {}
    agg = choke_rows(D)
    # --- the choke on 20-10 m, lambda/4, two radials (UN §4.4, lever 9, L7, R9, inventory #4)
    hi = ["20 m", "17 m", "15 m", "10 m"]
    F["choke_hi_ideal_2rad"] = rng_asc([x for b in hi for x in agg[(b, "2 × 1.00 x sym")]["ideal choke"]])
    for b in hi:
        F[f"choke_hi_ideal_2rad_{b[:2]}"] = rng_asc(agg[(b, "2 × 1.00 x sym")]["ideal choke"])
    F["choke_hi_ideal_3to4rad_max"] = s1(max(x for b in hi for n in (3, 4)
                                             for x in agg[(b, f"{n} × 1.00 x sym")]["ideal choke"]))
    F["choke_hi_W_2to4rad"] = span_w([x for b in hi for n in (2, 3, 4) for x in agg[(b, f"{n} × 1.00 x sym")]["_gridW"]])
    # --- the choke on 80 m with short radials: 2 and 3 radials x 24.25 / 35 ft x MO-3 / base coil
    k80 = [(2 if n == 2 else 3, L, ld) for n in (2, 3) for L in ("24.25 ft", "35 ft") for ld in ("MO-3", "base coil")]
    rows80 = [agg[("80 m", f"{n} × {L} {ld}")] for n, L, ld in k80]
    F["choke80_ideal"] = rng_asc([x for a in rows80 for x in a["ideal choke"]])
    F["choke80_1k"] = rng_mag([x for a in rows80 for x in a["R_S 1 kOhm"]])
    F["choke80_1k_W"] = span_w([x for a in rows80 for x in a["_1kW"]])
    F["choke80_1k_W_max"] = f"{max(x for a in rows80 for x in a['_1kW']):.0f}"
    # --- the results report's own prose: the 80 m kit (3 x 35 ft MO-3) and the station stack (2 x 24.25 ft MO-3)
    kit, stk = agg[("80 m", "3 × 35 ft MO-3")], agg[("80 m", "2 × 24.25 ft MO-3")]
    F["rr_kit_1k"], F["rr_stack_1k"] = rng_mag(kit["R_S 1 kOhm"]), rng_mag(stk["R_S 1 kOhm"])
    F["rr_kit_ideal"], F["rr_stack_ideal"] = rng_asc(kit["ideal choke"]), rng_asc(stk["ideal choke"])
    F["rr_kit_W"], F["rr_stack_W"] = span_w(kit["_gridW"]), span_w(stk["_gridW"])
    F["rr_kit_1k_W"], F["rr_stack_1k_W"] = span_w(kit["_1kW"]), span_w(stk["_1kW"])
    # --- the levers-d block: one element changed against the 12 ft kit, per group (SW §5.2)
    ld = table_cells(RG.block_levers_d(D), "Band")
    two, base, stack = (lambda r: floats(ld[r][0])), (lambda r: floats(ld[r][2])), (lambda r: floats(ld[r][3]))
    F["lev_80_2rad"] = rng_mag(two("80 m"))                                   # 3 -> 2 radials
    F["lev_17_15_2rad_maxabs"] = f"{max(abs(x) for r in ('17 m', '15 m') for x in two(r)):.1f}"
    F["lev_80_mo3_vs_base"] = rng_asc([-x for x in base("80 m")])             # MO-3 against base coil
    F["lev_60ch_mo3_vs_base"] = rng_asc([-x for x in base("60 m channels")])
    F["lev_40_mo3_vs_base"] = rng_asc([-x for x in base("40 m")])
    F["lev_80_stack_vs_35"] = rng_mag(stack("80 m"))                          # 24.25 ft stack against 35 ft
    F["lev_40_stack_vs_35"] = rng_mag(stack("40 m"))
    # --- GEN:fiveeighths: three radials flat at 12 ft, worst azimuth, 5/8 over the best other whip
    cells = {}
    for line in RG.block_58(D).splitlines()[2:]:
        band, q, c = [x.strip() for x in line.strip().strip("|").split("|")]
        cells[(band, q)] = floats(c)        # good / avg / poor
    F["fe_10_good_q"] = " / ".join(s1(cells[("10 m", q)][0]) for q in ("25", "47", "100"))
    F["fe_12_good_q"] = " / ".join(s1(cells[("12 m", q)][0]) for q in ("25", "47", "100"))
    F["fe_10_all"] = rng_asc([x for q in ("25", "47", "100") for x in cells[("10 m", q)]])
    F["fe_6_all"] = rng_asc([x for q in ("25", "47", "100") for x in cells[("6 m", q)]])
    F["fe_6_good"] = rng_asc([cells[("6 m", q)][0] for q in ("25", "47", "100")])
    F["fe_12_good_q25"] = s1(cells[("12 m", "25")][0])
    F["fe_12_poor"] = rng_asc([cells[("12 m", q)][2] for q in ("25", "47", "100")])
    F["fe_12_avg"] = rng_asc([cells[("12 m", q)][1] for q in ("25", "47", "100")])
    F["fe_10_good_q25"] = s1(cells[("10 m", "25")][0])
    # --- 5/8 minus lambda/4 at the 5 ft station geometry (UN §4.3, lever 6, L8, R6, spec §1.1)
    ab, ids = ab_rows(D)
    lays = ("even", "pair90")
    F["ab_10_q47"] = rng_asc([ab[("10 m", l, "avg", 47.0)] for l in lays])
    F["ab_12_q47"] = rng_asc([ab[("12 m", l, "avg", 47.0)] for l in lays])
    F["ab_12_10_q47"] = rng_asc([ab[(b, l, "avg", 47.0)] for b in ("10 m", "12 m") for l in lays])
    F["ab_10_allq"] = rng_asc([ab[("10 m", l, "avg", q)] for l in lays for q in (25.0, 47.0, 100.0)])
    F["ab_10_good_even_q"] = " / ".join(s1(ab[("10 m", "even", "good", q)]) for q in (25.0, 47.0, 100.0))
    F["ab_ids"] = ", ".join(f"{ids[(b, l, 'avg', 47.0)][0]}/{ids[(b, l, 'avg', 47.0)][1]}"
                            for b in ("10 m", "12 m") for l in lays)
    # --- GEN:conv: dB per halving 0.5 -> 0.25 ft, mean azimuth, and R
    cv = conv_rows(D)

    def dG(band, label):
        v = cv[(band, label)]
        return f"{v[0.25][1] - v[0.5][1]:+.2f}".replace("-", MINUS)
    F["conv_80_kit"] = dG("80 m", "3 x 35 ft, 12 ft flat, Q47 (kit)")
    F["conv_80_stack"] = dG("80 m", "2 x stack, 5 ft flat, Q47")
    F["conv_40_kit"] = dG("40 m", "3 x 35 ft, 12 ft flat, Q47 (kit)")
    F["conv_80_1x35"] = dG("80 m", "1 x 35 ft, 3 ft flat, Q25")
    F["conv_80_base"] = dG("80 m", "2 x stack, base coil")
    v = cv[("80 m", "2 x stack, base coil")]
    F["conv_80_base_R"] = f"{100 * (v[0.25][0] / v[0.5][0] - 1):+.1f}".replace("-", MINUS)
    v = cv[("10 m", "2 x sym, 5 ft flat, 5/8 wave")]
    F["conv_10_58_G"] = f"{abs(v[0.25][1] - v[0.5][1]):.2f}"
    F["conv_10_58_R"] = f"{100 * (v[0.25][0] / v[0.5][0] - 1):+.1f}".replace("-", MINUS)
    # common-mode amps and radio-end volts at 100 W (stored sqrt(2) low; analyse.CM_RMS_FIX applies the factor)
    def a2(v):
        return RG._span(v, "{:.2f}")
    F["rr_kit_cm_nochoke"], F["rr_kit_cm_k9yc"] = a2(kit["_cmI"]), a2(kit["_gridI"])
    F["rr_stack_cm_nochoke"], F["rr_stack_cm_k9yc"] = a2(stk["_cmI"]), a2(stk["_gridI"])
    F["rr_kit_V_nochoke"], F["rr_kit_V_k9yc"] = span_w(kit["_V"]), span_w(kit["_Vk"])
    F["rr_stack_V_nochoke"], F["rr_stack_V_k9yc"] = span_w(stk["_V"]), span_w(stk["_Vk"])
    short80 = [agg[k] for k in agg if k[0] == "80 m" and "1.00 x sym" not in k[1]]     # 2-4 radials, short
    F["cm80_nochoke_short"] = a2([x for a in short80 for x in a["_cmI"]])
    F["cm80_k9yc_short"] = a2([x for a in short80 for x in a["_gridI"]])
    F["pass"] = str(D.pid)
    # a dated measurement, not re-derived here: the change of worst-azimuth rank between scoring passes 7 and 8
    # on 17 m (docs/audit/2026-10-19-choke-fix-review.md §D, d_pass78.txt: max |change| 1.579 dB). Pass 7's rows
    # are not guaranteed to stay in the database, so the constant is pinned to its source instead.
    F["route_17m_max"] = "1.6"
    return F


# ------------------------------------------------------------------ the EFHW / 5/8 lambda results report (phase 3)
# The master section "Three radiators, three ground systems" quotes the EFHW results report's generated blocks. Each figure
# below is computed from the block AS GENERATED NOW from sweep/efhw_matrix.sqlite (and, for GEN:contrast, scoring pass 8)
# by sweep/efhw_report.py's own block functions, never from the report file, so a stale report cannot vouch for itself.
MASTER = "portable-vertical-reference.md"
EFHW_BLOCKS = ("contrast", "swrga", "returns", "choke", "split", "qb0", "volts", "f58a1", "f58a3")



def efhw_blocks():
    import sqlite3
    import efhw_report as ER
    if not os.path.exists(ER.DB):
        raise SystemExit("FAILED: no sweep/efhw_matrix.sqlite, so the EFHW figures cannot be checked "
                         "(a missing dependency fails; it does not skip)")
    D = ER.Data(sqlite3.connect(ER.DB))
    return {nm: ER.BLOCKS[nm](D) for nm in EFHW_BLOCKS}


def gen_rows(text):
    """The data rows of every table in a generated block, as cell lists (headers and rules dropped)."""
    out, hdr = [], True
    for line in text.splitlines():
        if not line.startswith("|"):
            hdr = True
            continue
        if hdr:
            hdr = False
            continue
        if line.startswith("|---"):
            continue
        out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


def nums(cell):
    return [float(x.replace(MINUS, "-")) for x in re.findall(r"[+\-−]?\d+(?:\.\d+)?", cell)]


def sg(x, d=2):
    return f"{x:+.{d}f}".replace("-", MINUS)


def rs(v, d=2, signed=True):
    """'lo to hi' ascending; a single value when they print alike."""
    f = (lambda x: sg(x, d)) if signed else (lambda x: f"{x:.{d}f}")
    a, b = f(min(v)), f(max(v))
    return a if a == b else f"{a} to {b}"


def rd(v, d=0):
    """an unsigned span 'lo–hi' (en dash), the prose form for watts, volts and ohms."""
    a, b = f"{min(v):.{d}f}", f"{max(v):.{d}f}"
    return a if a == b else f"{a}{DASH}{b}"


def efhw_figures(B):
    F = {}
    cx = gen_rows(B["contrast"])

    def crow(band, soil, rad_sub, ground_sub):
        r = [c for c in cx if c[0] == band and c[1] == soil and rad_sub in c[2] and c[3].startswith(ground_sub)]
        if len(r) != 1:
            raise SystemExit(f"FAILED: GEN:contrast has {len(r)} rows for {band} {soil} {rad_sub} {ground_sub}")
        return r[0]

    def deltas(c):
        return [None if x == "n/q" else float(x.replace(MINUS, "-")) for x in c[7].split(" / ")]

    import efhw_report as ER
    # review 3.4 B3: the shapes are the generator's own list, never a hand-picked subset
    efhw_geoms = [f"{sup}: {g}" for sup, g in ER.CONTRAST_GEOMS if "17 m vertical" not in g]
    F["cx_nshapes"] = str(len(efhw_geoms))
    TX = ER.TRANSFORMER_DB

    def verdict(v, pos, neg, mixed):
        return pos if v and min(v) > 0 else neg if v and max(v) < 0 else mixed

    for band in ("40 m", "20 m", "15 m", "10 m"):
        for ret in ("R1", "R4"):
            ds = [deltas(crow(band, "avg", g, ret)) for g in efhw_geoms]
            for i, nm in enumerate(("dGa", "d520", "d2045")):
                v = [d[i] for d in ds if d[i] is not None]
                F[f"cx_{band[:2]}_{ret}_{nm}"] = rs(v) if v else "n/q"
                # M2: the same range after the transformer's VENDOR bound (0 to 0.6 dB off each EFHW figure)
                F[f"cx_{band[:2]}_{ret}_{nm}_tx"] = rs([min(v) - TX, max(v)]) if v else "n/q"
            F[f"cx_{band[:2]}_{ret}_nq"] = str(sum(d[0] is None for d in ds))
        # R1 minus R4 in Ga over the same shapes (quotable pairs only), and the verdict word it supports
        dd = []
        for g in efhw_geoms:
            a, b = crow(band, "avg", g, "R1")[4], crow(band, "avg", g, "R4")[4]
            if "n/q" not in (a, b):
                dd.append(nums(a)[0] - nums(b)[0])
        F[f"cx_{band[:2]}_R1mR4"] = rs(dd) if dd else "n/q"
        F[f"cx_{band[:2]}_R1mR4_n"] = str(len(dd))
        F[f"vd_{band[:2]}_cp"] = verdict(dd, "helps", "does not help", "is not resolved")
        # how many EFHW shapes lead the vertical in Ga, before the transformer (R1)
        g1 = [deltas(crow(band, "avg", g, "R1"))[0] for g in efhw_geoms]
        F[f"cx_{band[:2]}_R1_lead"] = f"{sum(1 for x in g1 if x is not None and x > 0)} of {sum(1 for x in g1 if x is not None)}"
    # verdict words of the §9 summary, from the same rows, after the transformer's bound
    def all_lead(band):
        g = [deltas(crow(band, "avg", x, "R1"))[0] for x in efhw_geoms]
        return all(v is not None and v - TX > 0 for v in g)
    F["vd_40_every"] = "every EFHW shape" if all_lead("40 m") else "not every EFHW shape"
    F["vd_1510_every"] = "on every shape" if all_lead("15 m") and all_lead("10 m") else "not on every shape"
    for g, k in (("29 ft mast", "29"), ("32.8 ft mast", "33")):
        d = deltas(crow("17 m", "avg", g, "R1"))
        for i, nm in enumerate(("dGa", "d520", "d2045")):
            F[f"cx_17_{k}_{nm}"] = sg(d[i])
            F[f"cx_17_{k}_{nm}_tx"] = rs([d[i] - TX, d[i]])
    # the 5/8 lambda against the lambda/4 over the SAME radials (review m2), average / good / poor soil, 12 and 10 m
    for soil in ("avg", "good", "poor"):
        for i, nm in enumerate(("dGa", "d520", "d2045")):
            v = []
            for b in ("12 m", "10 m"):
                for n in (4, 2):
                    a, q = crow(b, soil, "5/8", f"{n} radials"), crow(b, soil, "λ/4", f"{n} radials")
                    v.append(nums(a[4 + i])[0] - nums(q[4 + i])[0])
            F[f"cx_58_{soil}_{nm}"] = rs(v)
    # M3: the 10 m ranking per support (Ga, 5-20 mean), R1 at the recommended counterpoise, with the transformer bracket
    f58 = crow("10 m", "avg", "5/8", "4 radials")
    F["rk_10_58"] = f"{f58[4]} / {nums(f58[5])[0]:+.2f}".replace("-", MINUS)
    for sup in ("mast", "tree"):
        rows = [crow("10 m", "avg", g, "R1") for g in efhw_geoms if g.startswith(sup)]
        rows = [r for r in rows if r[4] != "n/q"]
        best = max(rows, key=lambda r: nums(r[4])[0])
        ga, dx = nums(best[4])[0], nums(best[5])[0]
        F[f"rk_10_{sup}"] = f"{rs([ga - TX, ga])} / {rs([dx - TX, dx])}"
        F[f"rk_10_{sup}_vs58"] = verdict([ga - TX - nums(f58[4])[0], dx - TX - nums(f58[5])[0]], "ahead of", "behind",
                                           "level with, within the transformer's bracket,")
    # the 13 ft counterpoise on 10 m (GEN:returns' central R1) against the lambda/4: why the section recommends 7 ft
    rt0 = {(c[0], c[1], c[2], c[3]): c for c in gen_rows(B["returns"])}
    ref10 = nums(crow("10 m", "avg", "λ/4", "4 radials")[4])[0]
    v13 = [nums(rt0[("10 m", g.split(": ", 1)[1], "avg", "R1")][4])[0] - ref10 for g in efhw_geoms
           if rt0[("10 m", g.split(": ", 1)[1], "avg", "R1")][4] != "n/q"]
    F["cx13_10_dGa"] = rs(v13)
    # R6 (shield only, choke 10 ft down the line): its cost on 40 m against R4, on 10 m against R1 at 7 ft (review m13)
    r6_40 = [nums(rt0[("40 m", g.split(": ", 1)[1], "avg", "R6")][4])[0] - nums(rt0[("40 m", g.split(": ", 1)[1], "avg", "R4")][4])[0]
             for g in efhw_geoms]
    F["rt6_40"] = rs(r6_40)
    r6_10 = []
    for g in efhw_geoms:
        a, b = rt0[("10 m", g.split(": ", 1)[1], "avg", "R6")][4], crow("10 m", "avg", g, "R1")[4]
        if "n/q" not in (a, b):
            r6_10.append(nums(a)[0] - nums(b)[0])
    F["rt6_10"] = rs(r6_10)
    # the lambda/4 with two radials against four, 20-10 m, average soil (Ga)
    F["cx_qw_2v4_dGa"] = rs([deltas(crow(b, "avg", "λ/4", "2 radials"))[0] for b in ("20 m", "17 m", "15 m", "12 m", "10 m")])
    d40 = deltas(crow("40 m", "avg", "loaded", "2 radials"))
    F["cx_40_stack_dGa"], F["cx_40_stack_d520"] = sg(d40[0]), sg(d40[1])
    # --- GEN:f58a1 at the finest grid over real soil, both bands and ground systems
    fa = [c for c in gen_rows(B["f58a1"]) if c[3] == "0.125" and not c[2].startswith("perfect")]
    F["f58_R"] = rd([nums(c[4])[0] for c in fa], 1)
    F["f58_X"] = rd([abs(nums(c[4])[1]) for c in fa])
    F["f58_XL"] = rd([nums(c[12])[0] for c in fa])
    for i, q in enumerate(("25", "47", "100")):
        F[f"f58_coil_{q}"] = rd([nums(c[12].split(" / ")[i])[1] for c in fa], 2)
    F["f58_V5"] = rd([nums(c[13])[0] for c in fa])
    F["f58_V100"] = rd([nums(c[13])[1] for c in fa])
    F["f58_Imin"] = rd([nums(c[10])[0] for c in fa], 2)
    F["f58_zmin"] = rd([nums(c[10])[1] for c in fa], 1)
    F["f58_Imax"] = rd([nums(c[11])[0] for c in fa], 2)
    F["f58_zmax"] = rd([nums(c[11])[1] for c in fa], 1)
    xd = [abs(nums(c[4])[1]) for c in gen_rows(B["f58a1"]) if c[0] == "10 m" and c[1] == "2 x sym flat at 5 ft" and c[2] == "avg"]
    F["f58_Xdrift"] = " → ".join(f"{MINUS}{x:.0f}" for x in xd)
    pg = [nums(c[4])[0] for c in gen_rows(B["f58a1"]) if c[2].startswith("perfect")]
    F["f58_pgR"] = rd(pg, 1)
    F["f58_Iratio"] = rd([math.sqrt(36.6 / r) for r in pg], 2)          # base current per radiated watt vs 36.6 ohm
    F["f58_I2ratio"] = rd([36.6 / r for r in pg], 2)
    # --- GEN:f58a3: within 0.5 lambda, 10 m, two radials at 5 ft, average soil, 0.25 ft
    for c in gen_rows(B["f58a3"]):
        if c[0] == "10 m" and c[1] == "2 x sym flat at 5 ft" and c[3] == "avg" and c[4] == "0.25":
            a = nums(c[5])
            F[f"f58a3_{c[2].replace('/', '')}_in"] = f"{a[0] + a[1]:.3f}"
            F[f"f58a3_{c[2].replace('/', '')}_res"] = sg(nums(c[7])[0])
    # --- GEN:qb0
    qb = gen_rows(B["qb0"])

    def q0(band, geom, ret, soil="avg"):
        r = [c for c in qb if c[0] == band and c[1] == geom and c[2] == ret and c[3] == soil]
        return r[0]
    for geom, k in (("17 m vertical, bottom 0.5 ft", "b05"), ("17 m vertical, 29 ft mast", "m29"),
                    ("17 m vertical, bottom 0.1 wavelength", "b01")):
        a = nums(q0("17 m", geom, "R1")[6])
        F[f"qb0_17_{k}_in"] = f"{a[0] + a[1]:.3f}"
        F[f"qb0_17_{k}_out"] = f"{a[2]:.3f}"
    # review 3.4 B2: the soil within 0.5 lambda, R4 minus R1 (R1 at the recommended counterpoise), every shape whose two
    # twins close, per band
    for band in ("40 m", "20 m", "17 m", "15 m", "10 m"):
        r1 = "R1 (7 ft)" if band in ("15 m", "10 m") else "R1"
        dv = []
        for geom in sorted({c[1] for c in qb if c[0] == band}):
            a = [c for c in qb if c[0] == band and c[1] == geom and c[2] == r1 and c[3] == "avg"]
            b = [c for c in qb if c[0] == band and c[1] == geom and c[2] == "R4" and c[3] == "avg"]
            if a and b and a[0][6] != "n/q" and b[0][6] != "n/q":
                x, y = nums(a[0][6]), nums(b[0][6])
                dv.append((y[0] + y[1]) - (x[0] + x[1]))
        F[f"qb0_d{band[:2]}"] = (rs(dv, 3) if band != "40 m" else f"{max(abs(v) for v in dv):.3f} or less") if dv else "n/q"
        F[f"qb0_n{band[:2]}"] = str(len(dv))
    for ret in ("R1", "R4", "R5"):
        c = q0("40 m", "sloper feed-low, apex 29 ft", ret)
        a = nums(c[6])
        F[f"qb0_40_{ret}_mid"], F[f"qb0_40_{ret}_sky"], F[f"qb0_40_{ret}_choke"] = f"{a[1]:.3f}", c[4], c[5]
    # --- GEN:split, the R1 return-current split (sloper feed-low, apex 29 ft, average soil)
    sp = {(c[0], c[1]): c for c in gen_rows(B["split"])}
    for band in ("40 m", "20 m", "15 m", "10 m"):
        c = sp[(band, "13 ft ground")]
        F[f"sp_{band[:2]}_13g_cp"], F[f"sp_{band[:2]}_13g_sh"] = c[2], c[3]
    for band in ("15 m", "10 m"):
        c = sp[(band, "7 ft ground")]
        F[f"sp_{band[:2]}_7g"] = f"{c[2]} / {c[3]}"
    F["sp_35v_sh_all"] = rs([nums(sp[(b, "3.5 ft vertical")][3])[0] for b in ("40 m", "20 m", "15 m", "10 m")])
    c = sp[("40 m", "3.5 ft vertical")]
    F["sp_40_35v_sh"], F["sp_40_35v_W"] = c[3], c[6]
    c = sp[("40 m", "7 ft ground")]
    F["sp_40_7g_sh"], F["sp_40_7g_W"] = c[3], c[6]
    F["sp_40_7v13_dGa"] = sg(nums(c[7])[0] - nums(sp[("40 m", "13 ft ground")][7])[0])
    # --- GEN:returns and GEN:choke: R5 against R4, 40 m sloper feed-low apex 29 ft, average soil
    rt = {(c[0], c[1], c[2], c[3]): c for c in gen_rows(B["returns"])}
    g29 = "sloper feed-low, apex 29 ft"
    F["rt_40_R4_Ga"] = rt[("40 m", g29, "avg", "R4")][4].replace("-", MINUS)
    F["rt_40_R5_Ga"] = rt[("40 m", g29, "avg", "R5")][4].replace("-", MINUS)
    F["rt_20_R5_Ga"] = rt[("20 m", g29, "avg", "R5")][4].replace("-", MINUS)
    F["rt_20_R4_Ga"] = rt[("20 m", g29, "avg", "R4")][4].replace("-", MINUS)
    ck = {(c[0], c[1], c[2], c[3]): c for c in gen_rows(B["choke"])}
    F["ck_40_R5_W"], F["ck_40_R5_V"] = ck[("40 m", g29, "R5", "K9YC")][4], ck[("40 m", g29, "R5", "K9YC")][5]
    F["ck_20_R5_W"] = ck[("20 m", g29, "R5", "K9YC")][4]
    F["ck_40_R1_W"] = ck[("40 m", g29, "R1", "K9YC")][4]
    # --- GEN:volts at 100 W, R1, and the 5 W figure by sqrt(P) (DERIVED)
    vt = gen_rows(B["volts"])
    for band in ("40 m", "20 m"):
        vf = [nums(c[3])[0] for c in vt if c[0] == band and c[2] == "R1"]
        vn = [nums(c[4])[0] for c in vt if c[0] == band and c[2] == "R1" and c[4] != "n/q"]
        vx = [nums(c[5])[0] for c in vt if c[0] == band and c[2] == "R1" and c[5] != "n/q"]
        ends = vn + vx
        F[f"vt_{band[:2]}_feed"], F[f"vt_{band[:2]}_end"] = rd(vf), rd(ends)
        F[f"vt_{band[:2]}_end5"] = rd([v * math.sqrt(5 / 100) for v in ends])
    c = [c for c in vt if c[0] == "17 m" and c[1] == "17 m vertical, 29 ft mast" and c[2] == "R1"][0]
    F["vt_17_feed"], F["vt_17_near"] = c[3], c[4]
    # --- GEN:swrga
    for c in gen_rows(B["swrga"]):
        if len(c) == 8:
            k = ("R3" if "R3" in c[0] else "R1") + "_" + c[1][:2]
            for nm, v in zip(("n", "uu", "ud", "du", "dd", "small"), c[2:]):
                F[f"sw_{k}_{nm}"] = v
            q = [int(x) for x in c[2:]]
            F[f"sw_{k}_same"], F[f"sw_{k}_big"] = str(q[1] + q[4]), str(q[0] - q[5])
        elif len(c) == 4:
            F[f"sw_coax_{c[0][:2]}_{c[1]}"] = c[2]
    # --- D17: the EFHW panel's feed current over the wire's maximum, from diagrams/gen/d17_currents.json (which
    # d17_currents.py --check re-models in NEC in the gate)
    import json
    d17 = json.load(open(os.path.join(ROOT, "diagrams", "gen", "d17_currents.json")))
    F["d17_efhw"] = f"{d17['panels']['efhw']['I_feed_over_max']:.2f}"
    F["d17_efhw_fine"] = f"{d17['panels']['efhw']['I_feed_over_max_fine']:.2f}"
    F["d17_Rf"] = f"{73 / d17['panels']['efhw']['I_feed_over_max'] ** 2 / 1000:.1f}"      # R_f = R_m / (I_f/I_max)^2
    return F


def mirror_tables(text):
    """[(block name, declared rows, header line, [data row lines])] for every table the master marks as a mirror."""
    out = []
    for m in re.finditer(r"<!-- mirror: GEN:(\w+) rows=(\d+)[^>]*-->\n((?:\|.*\n)+)", text):
        lines = m.group(3).rstrip("\n").split("\n")
        out.append((m.group(1), int(m.group(2)), lines[0], [l for l in lines[2:]]))
    return out


def mirror_fails(B, text):
    """A mirrored table: its header is the block's header, every row is a row of the block as generated now, and it has
    the number of rows it declares. Review 3.4 B3 / m21: together the mirrored tables must carry EVERY average-soil row
    of GEN:contrast (no shape or radiator silently dropped), and no table with the block's header may go unmarked."""
    fails = []
    tabs = mirror_tables(text)
    if not tabs:
        fails.append((MASTER, "mirror", "no mirrored table found", "the master section's GEN:contrast tables"))
    seen = set()
    for name, n, hdr, rows in tabs:
        blk = B[name].splitlines()
        have = {norm(l) for l in blk if l.startswith("|") and not l.startswith("|---")}
        if norm(hdr) != norm(blk[0]):
            fails.append((MASTER, f"mirror GEN:{name}", "header differs", blk[0][:60]))
        if len(rows) != n:
            fails.append((MASTER, f"mirror GEN:{name}", f"{len(rows)} rows, declared {n}", "rows="))
        for r in rows:
            if norm(r) not in have:
                fails.append((MASTER, f"mirror GEN:{name}", r[:90], "not a row of the block as generated now"))
            seen.add(norm(r))
    want = {norm(l) for l in B["contrast"].splitlines()[2:] if l.startswith("| ") and "| avg |" in l}
    for r in sorted(want - seen):
        fails.append((MASTER, "mirror coverage", r[:90], "an average-soil GEN:contrast row the master does not carry"))
    hdr0 = norm(B["contrast"].splitlines()[0])
    marked = len(tabs)
    plain = sum(1 for l in text.splitlines() if norm(l) == hdr0)
    if plain != marked:
        fails.append((MASTER, "mirror marker", f"{plain} tables carry the GEN:contrast header, {marked} are marked",
                      "every copy of the block must be marked, so that it is checked"))
    return fails


# ------------------------------------------------------------------ the passages
LEV = "docs/antenna-efficiency-levers.md"
INV = "docs/levers/01-inventory.md"
EVA = "docs/levers/02-evidence-a.md"
EVB = "docs/levers/03-evidence-b.md"
VET = "docs/levers/04-vetted-ranking.md"
UN = "docs/audit/2026-10-05-unun-analysis.md"
SPEC = "docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md"
RR = "docs/audit/2026-10-04-sweep-results.md"

R = r"([+−-]?\d+\.\d+(?: to\s+[+−-]?\d+\.\d+)?)"        # a signed range or value (may wrap after "to")
Q3 = r"([+−-]?\d+\.\d+ / [+−-]?\d+\.\d+ / [+−-]?\d+\.\d+)"  # three values at Q 25 / 47 / 100
W = r"(\d+(?:[–-]\d+)?)"                                   # a watt span
N = r"(\d+\.\d+)"

PASSAGES = [
    # (file, pattern, figure, count)
    # lever 9 / L7 / R9 / inventory #4: 20-10 m choke against ideal, two radials, lambda/4
    (LEV, rf"no coax at all, so its {R} dB G-worst over the K9YC row \(two radials; with three or four, 17 m reaches {R} dB\)", ("choke_hi_ideal_2rad", "choke_hi_ideal_3to4rad_max"), 1),
    (LEV, rf"short-loaded-radiator case \([+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB, [+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB, {R} dB G-worst", "choke_hi_ideal_2rad", 1),
    (INV, rf"The {R} dB is G-worst with two radials, the K9YC-choked 25 ft coax against a model with no coax", "choke_hi_ideal_2rad", 1),
    (INV, rf"20–10 m: the coax shield's presence \(K9YC-choked 25 ft coax against no coax\) {R} dB G-worst, two radials", "choke_hi_ideal_2rad", 1),
    (VET, rf"on 20–10 m the K9YC-choked coax against no coax {R} dB \(two radials\)", "choke_hi_ideal_2rad", 1),
    (VET, rf"R9\.\*\* Lever 9: [+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB, [+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB, {R} dB G-worst", "choke_hi_ideal_2rad", 1),
    (UN, rf"the K9YC-choked 25 ft coax costs {R} dB at the worst azimuth against a model with no coax", "choke_hi_ideal_2rad", 1),
    (UN, rf"\(the {R} of the earlier edition was the coax shield's presence", "choke_hi_ideal_2rad", 1),
    (UN, rf"\*\*20 m {R}, 17 m {R}, 15 m {R}, 10 m {R} dB\.\*\*",
     ("choke_hi_ideal_2rad_20", "choke_hi_ideal_2rad_17", "choke_hi_ideal_2rad_15", "choke_hi_ideal_2rad_10"), 1),
    (UN, rf"The 13-turn choke dissipates {W} W of the 100 W", "choke_hi_W_2to4rad", 1),
    (UN, rf"with three or four radials 17 m reaches {R} dB", "choke_hi_ideal_3to4rad_max", 1),
    (UN, rf"the route change between passes 7 and 8 alone moved 17 m rows by up to (\d+\.\d+) dB", "route_17m_max", 1),
    # lever 9 / L7 / R9 / evidence A / inventory: 80 m, short radials
    (LEV, rf"with short radials: {R} dB G-worst for a 1 kΩ resistive choke against the K9YC choke", "choke80_1k", 1),
    (LEV, rf"ideal choke against a K9YC-type choke {R} dB G-worst on 80 m", "choke80_ideal", 1),
    (LEV, rf"a 1 kΩ resistive choke {R} dB G-worst\s+against the K9YC choke \(the sweep's R_S 1 kΩ row against its K9YC grid row\), dissipating {W} W of 100 W", ("choke80_1k", "choke80_1k_W"), 1),
    (LEV, rf"short-loaded-radiator case \({R} dB, ", "choke80_1k", 1),
    (LEV, rf"short-loaded-radiator case \([+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB, {R} dB, ", "choke80_ideal", 1),
    (LEV, rf"G-worst for the coax shield's presence on 20–10 m, and\s+{W} W of choke dissipation\) is repo-only", "choke80_1k_W", 1),
    (LEV, rf"repo {R} dB G-worst \[repo-only\], unverified \| MODELLED", "choke80_1k", 1),
    (INV, rf"a resistive choke of R_S 1 kΩ costs {R} dB and\s+dissipates up to {W} W of 100 W", ("choke80_1k", "choke80_1k_W_max"), 1),
    (INV, rf"choke R_S 1 kΩ vs K9YC 13-turn {R} dB G-worst, choke\s+dissipating {W} W of 100 W; ideal choke vs K9YC {R} dB", ("choke80_1k", "choke80_1k_W", "choke80_ideal"), 1),
    (EVA, rf"The repo's\s+{W} W of 100 W \(SW §5\.1\) is the short-radial", "choke80_1k_W", 1),
    (EVA, rf"The large repo figures \({R} dB G-worst\) exist only for short radials", "choke80_1k", 1),
    (VET, rf"an ideal choke vs the K9YC choke \*\*{R} dB G-worst\*\* \(80 m\); a 1 kΩ resistive choke against the K9YC \*\*{R} dB\*\*, dissipating {W} W of 100 W", ("choke80_ideal", "choke80_1k", "choke80_1k_W"), 1),
    (VET, rf"R9\.\*\* Lever 9: {R} dB, {R} dB, [+−-]?\d+\.\d+ to [+−-]?\d+\.\d+ dB G-worst, and {W} W choke dissipation", ("choke80_1k", "choke80_ideal", "choke80_1k_W"), 1),
    # lever 4 / L4 / R5: radial count and length within a 2-4 elevated system (SW §5.2 leversd)
    (LEV, rf"3 → 2 radials {R} dB G-worst on 80 m; 24\.25 ft against 35 ft radials\s+{R} dB G-worst on 80 m and {R} dB G-worst on 40 m", ("lev_80_2rad", "lev_80_stack_vs_35", "lev_40_stack_vs_35"), 1),
    (INV, rf"Elevated, count: 2→3 {R} dB on 80 m, ≤ {N} dB on 17/15 m", ("lev_80_2rad", "lev_17_15_2rad_maxabs"), 1),
    (INV, rf"24\.25 ft vs 35 ft {R} dB \(80 m\), {R} \(40 m\)", ("lev_80_stack_vs_35", "lev_40_stack_vs_35"), 1),
    (VET, rf"2 → 3 radials {R} dB G-worst on 80 m; 24\.25 vs 35 ft radials {R} dB on 80 m", ("lev_80_2rad", "lev_80_stack_vs_35"), 1),
    (VET, rf"- 2 → 3 radials {R} dB;", "lev_80_2rad", 1),
    (VET, rf"- radial length {R} dB \(80 m\) and {R} dB \(40 m\);", ("lev_80_stack_vs_35", "lev_40_stack_vs_35"), 1),
    # L3 / R4: MO-3 against the base coil (SW §5.2 leversd)
    (INV, rf"MO-3 \(raised coil\) vs base coil {R} dB G-worst on 80 m, {R} on 60 m\s+channels, {R} on 40 m", ("lev_80_mo3_vs_base", "lev_60ch_mo3_vs_base", "lev_40_mo3_vs_base"), 1),
    (VET, rf"raised coil \(MO-3\) vs base {R} dB G-worst on 80 m", "lev_80_mo3_vs_base", 1),
    (LEV, rf"a raised-coil figure of {R} dB G-worst on 80 m \(SW §5\.2 leversd", "lev_80_mo3_vs_base", 1),
    # lever 6 / L8 / R6 / UN §4.3 / spec §1.1 / evidence B: 5/8 against lambda/4
    (LEV, rf"the sweep gives {R} dB on 10 m\s+and {R} dB on 12 m in the 5–20° window", ("ab_10_q47", "ab_12_q47"), 1),
    (LEV, rf"over Q 25–100 the 10 m rows span {R} dB", "ab_10_allq", 1),
    (LEV, rf"it shrinks to {Q3} dB on 10 m and reads {Q3} dB on 12 m at Q 25 / 47 / 100", ("fe_10_good_q", "fe_12_good_q"), 1),
    (LEV, rf"pass \d+ itself gives {Q3} dB on good soil at Q 25 / 47 / 100 \(mean azimuth", "ab_10_good_even_q", 1),
    (LEV, rf"the sweep gives {R} dB on 10 m and {R} dB on 12 m at 5–20°", ("ab_10_q47", "ab_12_q47"), 1),
    (LEV, rf"\+3\.00 dB peak \(perfect ground\); {R} dB G-low \[repo-only\]", "ab_12_10_q47", 1),
    (EVB, rf"\(sweep, 2 radials, 5 ft feed, average soil, coil Q 47, JPC-350 at the feed\): \"{R} dB on 10 m\s+and {R} dB on 12 m\"", ("ab_10_q47", "ab_12_q47"), 1),
    (EVB, rf"the sweep models {R} dB on 10 m and {R} dB on 12 m at\s+5–20° \(Q 47, the 10 m rows spanning {R} dB over Q 25–100", ("ab_10_q47", "ab_12_q47", "ab_10_allq"), 1),
    (EVB, rf"it shrinks to {Q3} dB on 10 m and reads {Q3} dB on 12 m at Q 25 / 47 / 100", ("fe_10_good_q", "fe_12_good_q"), 1),
    (EVB, rf"pass \d+ itself gives {Q3} dB on good soil at Q 25 / 47 / 100 \(mean azimuth", "ab_10_good_even_q", 1),
    (EVB, rf"Real-soil window gain is {R} dB\s+\(repo-modelled, 12/10 m", "ab_12_10_q47", 1),
    (EVB, rf"\*\*L8:\*\* \"3 dB\" is a perfect-ground number only\. Use {R} dB G-low on 12/10 m", "ab_12_10_q47", 1),
    (INV, rf"5/8 λ \(with series matching coil\) vs λ/4 {R} dB G-low on 12/10 m", "ab_12_10_q47", 1),
    (VET, rf"Over average soil, 2 radials, coil included: \*\*{R} dB G-low\*\* on 12/10 m", "ab_12_10_q47", 1),
    (VET, rf"R6\.\*\* Lever 6: 5/8 λ {R} dB G-low on 12/10 m", "ab_12_10_q47", 1),
    (UN, rf"with the JPC-350 moved to the feed as the match:\*\* {R} dB at\s+5–20°", "ab_12_10_q47", 1),
    (UN, rf"\*\*{R} dB on 10 m and {R} dB on 12 m\*\* in sweep rank \(5–20°, mean azimuth", ("ab_10_q47", "ab_12_q47"), 1),
    (UN, rf"scoring pass (\d+) \(the engine", "pass", 1),
    (UN, rf"configs (\d+/\d+, \d+/\d+, \d+/\d+, \d+/\d+)", "ab_ids", 1),
    (UN, rf"5/8 λ whip \+ JPC-350 at feed, 12/10 m \| {R} \(sweep rank, 5–20°\)", "ab_12_10_q47", 1),
    (SPEC, rf"the sweep gives {R} dB on 10 m and {R} dB on 12 m\s+\(sweep rank, 5–20°, mean azimuth", ("ab_10_q47", "ab_12_q47"), 1),
    (SPEC, rf"over Q 25–100 the 10 m rows\s+span {R} dB", "ab_10_allq", 1),
    (SPEC, rf"worst azimuth; its comparator rows carry the coax route's ±0.3 dB, [^)]*\): 10 m {Q3} dB at Q 25 / 47 / 100, 12 m {Q3} dB", ("fe_10_good_q", "fe_12_good_q"), 1),
    (SPEC, rf"pass \d+ itself gives {Q3} dB on good soil at Q 25 / 47 / 100 \(mean azimuth", "ab_10_good_even_q", 1),
    (SPEC, rf"pass (\d+): 10 m [+−-]?\d+\.\d+ to [+−-]?\d+\.\d+, 12 m", "pass", 1),
    (SPEC, rf"pass \d+: 10 m {R}, 12 m {R}", ("ab_10_q47", "ab_12_q47"), 1),
    # the results report's hand-written prose around its generated blocks
    (RR, rf"R_S 5 → 1 kΩ moves the 80 m kit \(3 × 35 ft, MO-3\) by {R} dB and the 2 × 24\.25 ft stack by {R} dB; an ideal choke moves them {R} and {R} dB", ("rr_kit_1k", "rr_stack_1k", "rr_kit_ideal", "rr_stack_ideal"), 1),
    (RR, rf"the model puts {W} W of 100 W into the\s+choke with the 80 m kit and {W} W with the 2 × 24\.25 ft stack\. A 1 kΩ choke would take {W} W and\s+{W} W", ("rr_kit_W", "rr_stack_W", "rr_kit_1k_W", "rr_stack_1k_W"), 1),
    (RR, rf"the kit dissipates {W} W at 100 W \(stack {W} W\)", ("rr_kit_W", "rr_stack_W"), 1),
    (RR, rf"\| Kit \(3 × 35 ft\) \| (\d+\.\d+–\d+\.\d+) A / (\d+\.\d+–\d+\.\d+) A \| {W} V / {W} V \|",
     ("rr_kit_cm_nochoke", "rr_kit_cm_k9yc", "rr_kit_V_nochoke", "rr_kit_V_k9yc"), 1),
    (RR, rf"\| 2 × 24\.25 ft stack \| (\d+\.\d+–\d+\.\d+) A / (\d+\.\d+–\d+\.\d+) A \| {W} V / {W} V \|",
     ("rr_stack_cm_nochoke", "rr_stack_cm_k9yc", "rr_stack_V_nochoke", "rr_stack_V_k9yc"), 1),
    (INV, rf"no-choke CM current at the support foot (\d+\.\d+–\d+\.\d+) A at 100 W on 80 m, against\s+(\d+\.\d+–\d+\.\d+) A with the K9YC choke",
     ("cm80_nochoke_short", "cm80_k9yc_short"), 1),
    (RR, rf"\(80 m kit {R}, 80 m stack {R},\s+40 m kit {R}, 80 m 1 × 35 ft {R}\)", ("conv_80_kit", "conv_80_stack", "conv_40_kit", "conv_80_1x35"), 1),
    (RR, rf"On 80 m the base-coil row moves {R} dB and R {R} %", ("conv_80_base", "conv_80_base_R"), 1),
    (RR, rf"\*\*10 m:\*\* the 5/8 λ beats the best other whip in every soil and Q scenario \({R} dB\)", "fe_10_all", 1),
    (RR, rf"on good soil it is a tie at Q 25 \({R}\)", "fe_10_good_q25", 1),
    (RR, rf"\*\*6 m:\*\* the sign holds everywhere \({R}\)", "fe_6_all", 1),
    (RR, rf"On good soil it is marginal to real \({R}\)", "fe_6_good", 1),
    (RR, rf"\*\*12 m:\*\* the sign fails on good soil at Q 25 \({R}\), so the poor-soil {R} does not count", ("fe_12_good_q25", "fe_12_poor"), 1),
    (RR, rf"tie to marginal on average\s+\({R}\)", "fe_12_avg", 1),
    # the master section "Three radiators, three ground systems" (§3a) and its amendments: figures from the EFHW results
    # report's blocks as generated now (efhw_figures); the GEN:contrast tables themselves are checked whole by mirror_fails
    # --- generated master passages: begin
    (MASTER, r"r\s+its\s+maximum\s+at\s+the\s+base;\s+above\s+it\s+a\s+current\s+minimum,\s+not\s+a\s+null,\s+of\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+of\s+the\s+base\s+current\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+ft\s+up,\s+then\s+the\s+maximum\s+\(([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+of\s+the\s+base\)\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('f58_Imin', 'f58_zmin', 'f58_Imax', 'f58_zmax'), 1),
    (MASTER, r"near\s+a\s+current\s+\*minimum\*:\s+the\s+feed\s+carries\s+([+−-]?\d+(?:\.\d+)?)", 'd17_efhw', 1),
    (MASTER, r"of\s+the\s+wire's\s+maximum\s+current\s+on\s+the\s+17\s+m\s+vertical\s+wire\s+\(([+−-]?\d+(?:\.\d+)?)", 'd17_efhw_fine', 1),
    (MASTER, r"the\s+same\s+job,\s+at\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_Iratio', 1),
    (MASTER, r"over\s+the\s+package's\s+radials,\s+the\s+stepped\s+25\s+ft\s+whip\s+at\s+5/8\s+λ\s+presents\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_R', 1),
    (MASTER, r"Ω\s+\(R\s+×\s+AGT\)\s+with\s+a\s+capacitive\s+reactance\s+of\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_X', 1),
    (MASTER, r"R\s+×\s+AGT\s+has\s+settled\s+at\s+that\s+grid;\s+the\s+reactance\s+is\s+still\s+moving,\s+from\s+([+−-]?\d+(?:\.\d+)?\ →\ [+−-]?\d+(?:\.\d+)?\ →\ [+−-]?\d+(?:\.\d+)?)", 'f58_Xdrift', 1),
    (MASTER, r"s\s+matched\s+by\s+a\s+series\s+coil\s+at\s+the\s+feed,\s+and\s+the\s+JPC\-350\s+must\s+supply\s+\+j([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_XL', 1),
    (MASTER, r"ase\s+current\*\*,\s+and\s+its\s+loss,\s+as\s+a\s+fraction\s+of\s+the\s+power\s+delivered,\s+is\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+/\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+/\s+([+−-]?\d+(?:\.\d+)?)", ('f58_coil_25', 'f58_coil_47', 'f58_coil_100'), 1),
    (MASTER, r"s\s+the\s+λ/4's\s+job\s+at\s+a\s+lower\s+current:\s+per\s+radiated\s+watt\s+the\s+5/8\s+λ\s+draws\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_Iratio', 1),
    (MASTER, r"on\s+an\s+infinite\s+perfect\s+plane,\s+so\s+a\s+given\s+return\s+resistance\s+dissipates\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_I2ratio', 1),
    (MASTER, r"d\s+feed\s+moves\s+with\s+segmentation,\s+and\s+D17's\s+feed\s+fraction\s+implies\s+about\s+([+−-]?\d+(?:\.\d+)?)", 'd17_Rf', 1),
    (MASTER, r"ge\s+soil,\s+a\s+13\s+ft\s+counterpoise\s+along\s+the\s+ground\s+carries\s+Re\(I_cp/I_f\)\s+=\s+([+−-]?\d+(?:\.\d+)?)", 'sp_40_13g_cp', 1),
    (MASTER, r"of\s+the\s+feed\s+current\s+on\s+40\s+m\s+and\s+([+−-]?\d+(?:\.\d+)?)", 'sp_20_13g_cp', 1),
    (MASTER, r"on\s+20\s+m,\s+leaving\s+Re\(I_sh/I_f\)\s+=\s+([+−-]?\d+(?:\.\d+)?)", 'sp_40_13g_sh', 1),
    (MASTER, r"on\s+the\s+shield\.\s+A\s+3\.5\s+ft\s+wire\s+hanging\s+straight\s+down\s+leaves\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+the\s+shield\s+and\s+puts\s+([+−-]?\d+(?:\.\d+)?)", ('sp_40_35v_sh', 'sp_40_35v_W'), 1),
    (MASTER, r"that\s+row\s+is\s+CPS,\s+FB,\s+NC:sh,\s+FG\s+and\s+BU\)\.\s+On\s+15\s+m\s+the\s+13\s+ft\s+wire\s+takes\s+([+−-]?\d+(?:\.\d+)?)\s+and\s+on\s+10\s+m\s+([+−-]?\d+(?:\.\d+)?),\s+with\s+([+−-]?\d+(?:\.\d+)?)", ('sp_15_13g_cp', 'sp_10_13g_cp', 'sp_10_13g_sh'), 1),
    (MASTER, r"pace,\s+longer\s+electrically\s+0\.5\s+ft\s+over\s+the\s+soil\),\s+while\s+7\s+ft\s+does\s+not\s+\(([+−-]?\d+(?:\.\d+)?\ /\ [+−-]?\d+(?:\.\d+)?)\s+on\s+15\s+m,\s+([+−-]?\d+(?:\.\d+)?\ /\ [+−-]?\d+(?:\.\d+)?)", ('sp_15_7g', 'sp_10_7g'), 1),
    (MASTER, r"or\s+leaves\s+about\s+a\s+third\s+of\s+the\s+return\s+on\s+the\s+shield\s+\(3\.5\s+ft\s+hanging:\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'sp_35v_sh_all', 1),
    (MASTER, r"on\s+40–10\s+m\)\.\s+On\s+40\s+m\s+it\s+costs\s+([+−-]?\d+(?:\.\d+)?)", 'sp_40_7v13_dGa', 1),
    (MASTER, r"dB\s+of\s+Ga\s+against\s+13\s+ft\s+on\s+the\s+sloper,\s+where\s+it\s+leaves\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+the\s+shield\s+and\s+puts\s+([+−-]?\d+(?:\.\d+)?)", ('sp_40_7g_sh', 'sp_40_7g_W'), 1),
    (MASTER, r"vertical\s+wire\s+with\s+R1\s+over\s+average\s+soil,\s+the\s+soil\s+within\s+0\.5\s+λ\s+takes\s+([+−-]?\d+(?:\.\d+)?)", 'qb0_17_b05_in', 1),
    (MASTER, r"of\s+the\s+delivered\s+power\s+with\s+the\s+bottom\s+end\s+at\s+0\.5\s+ft,\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+the\s+29\s+ft\s+mast,\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('qb0_17_m29_in', 'qb0_17_b01_in'), 1),
    (MASTER, r"while\s+the\s+share\s+beyond\s+0\.5\s+λ,\s+mostly\s+far\-field\s+reflection,\s+rises\s+from\s+([+−-]?\d+(?:\.\d+)?)\s+to\s+([+−-]?\d+(?:\.\d+)?)\s+to\s+([+−-]?\d+(?:\.\d+)?)", ('qb0_17_b05_out', 'qb0_17_m29_out', 'qb0_17_b01_out'), 1),
    (MASTER, r"irst\s+box\s+model\s+only\):\s+on\s+40\s+m\s+the\s+counterpoise\s+and\s+choke\s+change\s+it\s+by\s+([+−-]?\d+(?:\.\d+)?\ or\ less)", 'qb0_d40', 1),
    (MASTER, r"of\s+the\s+input\s+against\s+the\s+shield\s+alone\s+\(R4\s+minus\s+R1,\s+([+−-]?\d+(?:\.\d+)?)", 'qb0_n40', 1),
    (MASTER, r"shapes\);\s+on\s+20\s+m\s+R1's\s+share\s+is\s+below\s+R4's\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+\(([+−-]?\d+(?:\.\d+)?)\s+shapes\),\s+on\s+17\s+m\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+\(([+−-]?\d+(?:\.\d+)?)\),\s+on\s+15\s+m\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+\(([+−-]?\d+(?:\.\d+)?)\)\s+and\s+on\s+10\s+m\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+\(([+−-]?\d+(?:\.\d+)?)", ('qb0_d20', 'qb0_n20', 'qb0_d17', 'qb0_n17', 'qb0_d15', 'qb0_n15', 'qb0_d10', 'qb0_n10'), 1),
    (MASTER, r"/8\s+λ's\s+own\s+partition\s+on\s+10\s+m\s+\(two\s+radials\s+at\s+5\s+ft,\s+average\s+soil\)\s+puts\s+([+−-]?\d+(?:\.\d+)?)", 'f58a3_58_in', 1),
    (MASTER, r"of\s+the\s+input\s+within\s+0\.5\s+λ\s+against\s+([+−-]?\d+(?:\.\d+)?)", 'f58a3_14_in', 1),
    (MASTER, r"for\s+the\s+λ/4\s+over\s+the\s+same\s+radials,\s+with\s+the\s+budget\s+closed\s+to\s+([+−-]?\d+(?:\.\d+)?)\s+%\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('f58a3_58_res', 'f58a3_14_res'), 1),
    (MASTER, r"All\s+([+−-]?\d+(?:\.\d+)?)\s+EFHW\s+shapes\s+have\s+more\s+Ga", 'cx_nshapes', 1),
    (MASTER, r"HW\s+shapes\s+have\s+more\s+Ga\s+than\s+the\s+loaded\s+vertical\s+over\s+four\s+radials,\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_40_R1_dGa', 1),
    (MASTER, r"dB\s+with\s+R1\s+on\s+the\s+antenna\s+side\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_40_R1_dGa_tx', 1),
    (MASTER, r"iciency\.\s+\*\*In\s+the\s+5–20°\s+window\s+the\s+vertical\s+is\s+ahead\*\*,\s+by\s+the\s+EFHW's\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_40_R1_d520', 1),
    (MASTER, r"th,\s+R1,\s+before\s+the\s+transformer\),\s+and\s+in\s+the\s+20–45°\s+window\s+the\s+EFHW\s+is\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_40_R1_d2045', 1),
    (MASTER, r"it\.\s+That\s+is\s+§9\.3's\s+result,\s+now\s+with\s+the\s+support\s+stated\.\s+On\s+40\s+m\s+\*\*R1\s+(is\s+not\s+resolved|does\s+not\s+help|helps)", 'vd_40_cp', 1),
    (MASTER, r"\*\*\s+against\s+the\s+shield\s+alone:\s+R1\s+minus\s+R4\s+is\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_40_R1mR4', 1),
    (MASTER, r"s\s+\(the\s+station's\s+stack\)\s+instead\s+of\s+four\s+λ/4\s+radials\s+cost\s+the\s+vertical\s+([+−-]?\d+(?:\.\d+)?)\s+dB\s+in\s+Ga\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('cx_40_stack_dGa', 'cx_40_stack_d520'), 1),
    (MASTER, r"With\s+R1\s+the\s+EFHW\s+against\s+the\s+λ/4\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_20_R1_dGa', 1),
    (MASTER, r"dB\s+in\s+Ga\s+before\s+the\s+transformer\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+after\s+it\),\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+in\s+the\s+20–45°\s+window\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+at\s+5–20°:\s+([+−-]?\d+(?:\.\d+)?\ of\ [+−-]?\d+(?:\.\d+)?)", ('cx_20_R1_dGa_tx', 'cx_20_R1_d2045', 'cx_20_R1_d520', 'cx_20_R1_lead'), 1),
    (MASTER, r"the\s+lowest\s+angles,\s+in\s+the\s+mean\s+azimuth,\s+the\s+two\s+are\s+close\.\s+\*\*Here\s+R1\s+(is\s+not\s+resolved|does\s+not\s+help|helps)\*\*:\s+R1\s+minus\s+R4\s+is\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('vd_20_cp', 'cx_20_R1mR4'), 1),
    (MASTER, r"wire\s+on\s+the\s+mast\s+is\s+\*\*level\s+with\s+the\s+λ/4\s+in\s+Ga\s+on\s+the\s+antenna\s+side\*\*\s+\(([+−-]?\d+(?:\.\d+)?)\s+dB\s+on\s+the\s+29\s+ft\s+mast,\s+([+−-]?\d+(?:\.\d+)?)", ('cx_17_29_dGa', 'cx_17_33_dGa'), 1),
    (MASTER, r"at\s+32\.8\s+ft\),\s+\*\*level\s+to\s+about\s+0\.7\s+dB\s+behind\s+after\s+the\s+transformer\*\*\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\),\s+and\s+ahead\s+at\s+5–20°\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_17_29_dGa_tx', 'cx_17_33_dGa_tx', 'cx_17_29_d520_tx', 'cx_17_33_d520_tx'), 1),
    (MASTER, r"dB\s+after\s+it,\s+while\s+it\s+gives\s+up\s+([+−-]?\d+(?:\.\d+)?)\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('cx_17_29_d2045', 'cx_17_33_d2045'), 1),
    (MASTER, r"he\s+best\s+of\s+the\s+three\s+lengths\s+modelled,\s+the\s+EFHW\s+against\s+the\s+λ/4\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_15_R1_dGa', 1),
    (MASTER, r"dB\s+in\s+Ga\s+before\s+the\s+transformer\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+after\s+it\),\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+at\s+20–45°\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+at\s+5–20°\s+\(([+−-]?\d+(?:\.\d+)?)\s+of\s+the\s+([+−-]?\d+(?:\.\d+)?)", ('cx_15_R1_dGa_tx', 'cx_15_R1_d2045', 'cx_15_R1_d520', 'cx_15_R1_nq', 'cx_nshapes'), 1),
    (MASTER, r"R1\s+rows\s+n/q\)\.\s+\*\*R4\s+is\s+n/q\s+on\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+the\s+([+−-]?\d+(?:\.\d+)?)", ('cx_15_R4_nq', 'cx_nshapes'), 1),
    (MASTER, r"twins\s+outside\s+the\s+flux\s+tool's\s+closure,\s+BF\);\s+where\s+both\s+are\s+quotable\s+\(([+−-]?\d+(?:\.\d+)?)\s+shapes\)\s+R1\s+minus\s+R4\s+is\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_15_R1mR4_n', 'cx_15_R1mR4'), 1),
    (MASTER, r"over\s+the\s+same\s+four\s+or\s+two\s+radials\s+on\s+12\s+and\s+10\s+m,\s+the\s+5/8\s+λ\s+leads\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+in\s+Ga,\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+at\s+5–20°\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_58_avg_dGa', 'cx_58_avg_d520', 'cx_58_avg_d2045'), 1),
    (MASTER, r"20–45°,\s+coil\s+included\s+at\s+Q\s+47\.\s+Over\s+poor\s+soil\s+the\s+5–20°\s+lead\s+grows\s+to\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_58_poor_d520', 1),
    (MASTER, r"dB\.\s+\*\*Over\s+good\s+soil\s+the\s+sign\s+reverses\s+at\s+5–20°\*\*:\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB,\s+while\s+Ga\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_58_good_d520', 'cx_58_good_dGa'), 1),
    (MASTER, r"the\s+three\s+lengths\s+modelled\s+\(3\.5,\s+7,\s+13\s+ft\):\s+against\s+the\s+λ/4\s+it\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx_10_R1_dGa', 1),
    (MASTER, r"dB\s+in\s+Ga\s+before\s+the\s+transformer\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+after\s+it\)\s+and\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+dB\s+at\s+5–20°\s+\(([+−-]?\d+(?:\.\d+)?\ of\ [+−-]?\d+(?:\.\d+)?)\s+shapes\s+ahead\s+in\s+Ga;\s+([+−-]?\d+(?:\.\d+)?)", ('cx_10_R1_dGa_tx', 'cx_10_R1_d520', 'cx_10_R1_lead', 'cx_10_R1_nq'), 1),
    (MASTER, r"R1\s+rows\s+n/q\)\.\s+With\s+the\s+13\s+ft\s+counterpoise\s+the\s+same\s+shapes\s+read\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'cx13_10_dGa', 1),
    (MASTER, r"the\s+shield\s+is\s+why\s+13\s+ft\s+is\s+the\s+worst\s+of\s+the\s+three\s+there\.\s+R4\s+is\s+n/q\s+on\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+the\s+([+−-]?\d+(?:\.\d+)?)", ('cx_10_R4_nq', 'cx_nshapes'), 1),
    (MASTER, r"shapes\s+\(BF,\s+NA\);\s+where\s+both\s+are\s+quotable\s+\(([+−-]?\d+(?:\.\d+)?)\s+shapes\)\s+R1\s+minus\s+R4\s+is\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_10_R1mR4_n', 'cx_10_R1mR4'), 1),
    (MASTER, r"of\s+coax\s+and\s+moved\s+by\s+its\s+length\s+\(GEN:coax\),\s+so\s+on\s+10\s+m\s+with\s+7\s+ft\s+\*\*R1\s+(is\s+not\s+resolved|does\s+not\s+help|helps)", 'vd_10_cp', 1),
    (MASTER, r"the\s+transformer's\s+0–0\.6\s+dB\)\.\s+No\s+support:\s+the\s+5/8\s+λ\s+over\s+four\s+radials,\s+([+−-]?\d+(?:\.\d+)?\ /\ [+−-]?\d+(?:\.\d+)?)", 'rk_10_58', 1),
    (MASTER, r",\s+ahead\s+of\s+the\s+λ/4\.\s+On\s+the\s+mast,\s+the\s+best\s+EFHW\s+shape\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?\ /\ [+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?),\s+(level\s+with,\s+within\s+the\s+transformer's\s+bracket,|ahead\s+of|behind)", ('rk_10_mast', 'rk_10_mast_vs58'), 1),
    (MASTER, r"the\s+5/8\s+λ\.\s+In\s+a\s+tree,\s+the\s+best\s+shape\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?\ /\ [+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?),\s+(level\s+with,\s+within\s+the\s+transformer's\s+bracket,|ahead\s+of|behind)", ('rk_10_tree', 'rk_10_tree_vs58'), 1),
    (MASTER, r"does\s+not\s+leave\s+a\s+third\s+of\s+the\s+return\s+on\s+the\s+shield\s+on\s+any\s+band,\s+at\s+([+−-]?\d+(?:\.\d+)?)", 'sp_40_7v13_dGa', 1),
    (MASTER, r"fitted\s+as\s+well\s+is\s+R2\.\s+What\s+it\s+costs\s+in\s+the\s+model:\s+on\s+40\s+m\s+R6\s+reads\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'rt6_40', 1),
    (MASTER, r"dB\s+against\s+R4\s+over\s+the\s+six\s+shapes,\s+and\s+on\s+10\s+m\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'rt6_10', 1),
    (MASTER, r"means\s+in\s+numbers,\s+on\s+the\s+40\s+m\s+sloper\s+\(apex\s+29\s+ft,\s+average\s+soil\):\s+Ga\s+([+−-]?\d+(?:\.\d+)?…[+−-]?\d+(?:\.\d+)?)", 'rt_40_R5_Ga', 1),
    (MASTER, r"dBi\s+over\s+the\s+two\s+transformer\-box\s+models,\s+against\s+([+−-]?\d+(?:\.\d+)?)", 'rt_40_R4_Ga', 1),
    (MASTER, r"dBi\s+for\s+the\s+shield\s+alone,\s+with\s+the\s+choke\s+taking\s+([+−-]?\d+(?:\.\d+)?…[+−-]?\d+(?:\.\d+)?)\s+W\s+of\s+100\s+W\s+at\s+([+−-]?\d+(?:\.\d+)?…[+−-]?\d+(?:\.\d+)?)\s+V\s+across\s+it;\s+on\s+20\s+m,\s+([+−-]?\d+(?:\.\d+)?…[+−-]?\d+(?:\.\d+)?)\s+against\s+([+−-]?\d+(?:\.\d+)?)\s+dBi\s+and\s+([+−-]?\d+(?:\.\d+)?…[+−-]?\d+(?:\.\d+)?)", ('ck_40_R5_W', 'ck_40_R5_V', 'rt_20_R5_Ga', 'rt_20_R4_Ga', 'ck_20_R5_W'), 1),
    (MASTER, r"W\.\s+In\s+the\s+budget\s+the\s+choke\s+takes\s+([+−-]?\d+(?:\.\d+)?)", 'qb0_40_R5_choke', 1),
    (MASTER, r"of\s+the\s+delivered\s+power\s+and\s+the\s+sky\s+([+−-]?\d+(?:\.\d+)?),\s+against\s+([+−-]?\d+(?:\.\d+)?)", ('qb0_40_R5_sky', 'qb0_40_R4_sky'), 1),
    (MASTER, r"MODELLED;\s+NC:Ga\s+and\s+FG\s+on\s+those\s+rows\.\)\s+With\s+R1\s+the\s+same\s+choke\s+takes\s+([+−-]?\d+(?:\.\d+)?)", 'ck_40_R1_W', 1),
    (MASTER, r"nna:\s+from\s+15\s+to\s+35\s+ft\s+of\s+coax\s+the\s+largest\s+change\s+over\s+the\s+shapes\s+is\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+20\s+m,\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+15\s+m\s+and\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+10\s+m,\s+against\s+([+−-]?\d+(?:\.\d+)?),\s+([+−-]?\d+(?:\.\d+)?)\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('sw_coax_20_R4', 'sw_coax_15_R4', 'sw_coax_10_R4', 'sw_coax_20_R1', 'sw_coax_15_R1', 'sw_coax_10_R1'), 1),
    (MASTER, r"→\s+R3\)\s+never\s+lowered\s+the\s+SWR\s+while\s+raising\s+Ga:\s+.SWR\s+down,\s+Ga\s+up.\s+was\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)\s+pairs\s+on\s+40\s+m\s+and\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)", ('sw_R3_40_du', 'sw_R3_40_n', 'sw_R3_20_du', 'sw_R3_20_n'), 1),
    (MASTER, r"\*\*and\*\*\s+the\s+choke\s+\(R4\s+→\s+R1\)\s+on\s+20\s+m\s+raised\s+the\s+SWR\s+and\s+Ga\s+together\s+in\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)", ('sw_R1_20_uu', 'sw_R1_20_n'), 1),
    (MASTER, r"e\s+way:\s+of\s+the\s+pairs\s+that\s+changed\s+by\s+more\s+than\s+the\s+small\s+thresholds,\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)\s+on\s+40\s+m\s+and\s+([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)", ('sw_R3_40_same', 'sw_R3_40_big', 'sw_R3_20_same', 'sw_R3_20_big'), 1),
    (MASTER, r"on\s+20\s+m\s+went\s+up\s+together\s+or\s+down\s+together,\s+and\s+on\s+40\s+m\s+most\s+changes\s+\(([+−-]?\d+(?:\.\d+)?)\s+of\s+([+−-]?\d+(?:\.\d+)?)", ('sw_R3_40_small', 'sw_R3_40_n'), 1),
    (MASTER, r"nds\s+\(Q\-B3\)\.\*\*\s+At\s+100\s+W\s+with\s+R1,\s+the\s+voltage\s+across\s+the\s+transformer\s+is\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+V\s+on\s+40\s+m\s+and\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('vt_40_feed', 'vt_20_feed'), 1),
    (MASTER, r"V\s+on\s+20\s+m,\s+and\s+the\s+wire's\s+ends\s+sit\s+at\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+V\s+and\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('vt_40_end', 'vt_20_end'), 1),
    (MASTER, r"V\s+to\s+the\s+soil\s+where\s+the\s+near\-field\s+path\s+is\s+quotable;\s+at\s+5\s+W,\s+by\s+√P,\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+V\s+and\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('vt_40_end5', 'vt_20_end5'), 1),
    (MASTER, r"V\s+\(DERIVED\)\.\s+The\s+17\s+m\s+vertical\s+on\s+the\s+mast:\s+([+−-]?\d+(?:\.\d+)?)", 'vt_17_feed', 1),
    (MASTER, r"V\s+across\s+the\s+transformer\s+and\s+([+−-]?\d+(?:\.\d+)?)", 'vt_17_near', 1),
    (MASTER, r"uced\s+by\s+raising\s+the\s+bottom;\s+within\s+0\.5\s+λ,\s+R1's\s+share\s+is\s+below\s+R4's\s+by\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", 'qb0_d17', 1),
    (MASTER, r"on\s+40\s+m\s+the\s+return\s+moves\s+the\s+share\s+within\s+0\.5\s+λ\s+by\s+([+−-]?\d+(?:\.\d+)?\ or\ less)", 'qb0_d40', 1),
    (MASTER, r";\s+on\s+20–10\s+m\s+R1's\s+is\s+below\s+R4's\s+\(([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?),\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?),\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('qb0_d20', 'qb0_d15', 'qb0_d10'), 1),
    (MASTER, r"\),\s+7\s+ft\s+is\s+the\s+only\s+one\s+forming\s+no\s+near\-resonant\s+loop\s+on\s+any\s+band,\s+at\s+([+−-]?\d+(?:\.\d+)?)", 'sp_40_7v13_dGa', 1),
    (MASTER, r"he\s+JPC\-350\s+moved\s+off\s+the\s+MO\-3\s+to\s+the\s+base,\s+set\s+to\s+cancel\s+the\s+whip's\s+−j([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+Ω\s+with\s+\+j([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('f58_X', 'f58_XL'), 1),
    (MASTER, r"n,\s+R_coil\s+=\s+X_L/Q,\s+now\s+in\s+series\s+with\s+a\s+much\s+larger\s+resistance,\s+about\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+Ω\s+\(R\s+×\s+AGT\):\s+the\s+coil\s+costs\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?),\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+and\s+([+−-]?\d+(?:\.\d+)?)", ('f58_R', 'f58_coil_25', 'f58_coil_47', 'f58_coil_100'), 1),
    (MASTER, r"ase\s+current,\s+as\s+the\s+λ/4's\s+does,\s+but\s+per\s+radiated\s+watt\s+that\s+current\s+is\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_Iratio', 1),
    (MASTER, r"ite\s+perfect\s+plane,\s+so\s+a\s+given\s+radial\s+field's\s+loss\s+resistance\s+costs\s+it\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_I2ratio', 1),
    (MASTER, r"over\s+the\s+same\s+two\s+radials\s+at\s+5\s+ft\s+on\s+10\s+m\s+the\s+soil\s+within\s+0\.5\s+λ\s+takes\s+([+−-]?\d+(?:\.\d+)?)", 'f58a3_58_in', 1),
    (MASTER, r"of\s+the\s+input\s+under\s+the\s+5/8\s+λ\s+against\s+([+−-]?\d+(?:\.\d+)?)", 'f58a3_14_in', 1),
    (MASTER, r"nt\s+maximum\.\s+On\s+40\s+m\s+the\s+return\s+moves\s+the\s+soil's\s+share\s+within\s+0\.5\s+λ\s+by\s+([+−-]?\d+(?:\.\d+)?\ or\ less)", 'qb0_d40', 1),
    (MASTER, r"\*\*\s+With\s+the\s+JPC\-350\s+at\s+the\s+feed\s+on\s+12\s+or\s+10\s+m,\s+NEC\s+puts\s+the\s+base\s+at\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)\s+V\s+at\s+5\s+W\s+and\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", ('f58_V5', 'f58_V100'), 1),
    (MASTER, r"e\s+base\.\s+\*\*If\s+you\s+ground\-mount\s+the\s+feed\*\*,\s+the\s+whip's\s+current\s+minimum,\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_zmin', 1),
    (MASTER, r"collapse\s+the\s+25\s+ft\s+whip\s+to\s+5/8\s+λ,\s+coil\s+at\s+the\s+feed\s+\|\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)\s+Ga,\s+([+−-]?\d+(?:\.\d+)?\ to\ [+−-]?\d+(?:\.\d+)?)", ('cx_58_avg_dGa', 'cx_58_avg_d520'), 1),
    (MASTER, r"EFHW's\s+transformer\s+inside\s+the\s+comparison\s+as\s+its\s+vendor\s+bound:\s+on\s+40\s+m\s+(not\s+every\s+EFHW\s+shape|every\s+EFHW\s+shape)", 'vd_40_every', 1),
    (MASTER, r"angles;\s+on\s+20\s+m\s+the\s+EFHW\s+with\s+a\s+counterpoise\s+and\s+choke\s+leads\s+in\s+Ga\s+on\s+([+−-]?\d+(?:\.\d+)?\ of\ [+−-]?\d+(?:\.\d+)?)", 'cx_20_R1_lead', 1),
    (MASTER, r"terpoise\s+\(the\s+best\s+of\s+the\s+three\s+lengths\s+modelled\)\s+leads\s+the\s+λ/4\s+in\s+Ga\s+(not\s+on\s+every\s+shape|on\s+every\s+shape)", 'vd_1510_every', 1),
    (MASTER, r"xcept\s+at\s+low\s+angles\s+over\s+good\s+soil,\s+and\s+on\s+10\s+m\s+in\s+a\s+tree\s+the\s+EFHW\s+is\s+(level\s+with,\s+within\s+the\s+transformer's\s+bracket,|ahead\s+of|behind)", 'rk_10_tree_vs58', 1),
    (MASTER, r"the\s+maximum\s+current;\s+D17's\s+NEC\s+currents\s+put\s+the\s+17\s+m\s+vertical\s+wire\s+at\s+([+−-]?\d+(?:\.\d+)?)", 'd17_efhw', 1),
    (MASTER, r"With\s+R_5/8\s+=\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_pgR', 1),
    (MASTER, r"twin\s+over\s+its\s+radials\s+at\s+the\s+three\s+grids\s+\(GEN:f58a1\),\s+the\s+5/8\s+λ\s+draws\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_Iratio', 1),
    (MASTER, r"n\s+an\s+infinite\s+perfect\s+plane,\s+and\s+a\s+given\s+return\s+resistance\s+dissipates\s+([+−-]?\d+(?:\.\d+)?–[+−-]?\d+(?:\.\d+)?)", 'f58_I2ratio', 1),
    # --- generated master passages: end
]


# Figures retired by the propagation passes of 2026-10-19 (pass 6/7 values): none may reappear in the
# files above, in any sentence, anchored or not (review finding 10: a new sentence carrying an old value).
BANNED = ["0 to +2.2 dB", "−1.9 to −5.0", "+0.6 to +3.1", "35–100 W", "+1.3 to +1.6 dB on 10 m", "+0.9 to +1.8 dB",
          "+0.2 / +0.5 / +0.7", "−0.4 / −0.1 / +0.1", "−1.2 to −1.7", "+1.7 to +2.5 dB G-worst", "85–100 W",
          "13–16 W", "41–46 W", "0.12–0.57 A", "175–231 V", "scoring pass 7 (the engine", "+1.3–1.6",
          "160–30 m choke against ideal", "choke vs ideal −0.1 to +1.4", "against an ideal one"]


# ------------------------------------------------------------------ compare
def compare(F, texts, B=None):
    """[(file, figure, printed, expected)] of failures, plus the count checked. With the EFHW blocks B, the master's
    mirrored GEN:contrast tables are checked whole (mirror_fails)."""
    fails, n = [], 0
    if B is not None and MASTER in texts:
        fails += mirror_fails(B, texts[MASTER])
    for path, text in texts.items():
        for b in BANNED:
            if norm(b) in norm(text):
                fails.append((path, "retired figure", b, "must not reappear"))
    for path, pat, fig, count in PASSAGES:
        text = texts[path]
        ms = list(re.finditer(pat, text))
        if len(ms) != count:
            fails.append((path, fig, f"anchor matched {len(ms)}x, expected {count}", pat[:70]))
            continue
        names = (fig,) if isinstance(fig, str) else fig
        for m in ms:
            got = [g for g in m.groups() if g is not None]
            for name, g in zip(names, got):
                n += 1
                if norm(g) != norm(F[name]):
                    fails.append((path, name, g, F[name]))
    return fails, n


def perturb(s):
    """Move the first number in a printed figure by one unit in its last place."""
    m = re.search(r"\d+(\.\d+)?", s)
    if m is None:                       # a verdict word computed from the data: flip it to a wrong one
        return {"helps": "does not help", "does not help": "helps", "is not resolved": "helps", "ahead of": "behind",
                "behind": "ahead of", "every EFHW shape": "not every EFHW shape", "on every shape": "not on every shape"
                }.get(s, "behind")
    x = m.group(0)
    if "." in x:
        d = len(x.split(".")[1])
        y = f"{float(x) + 10 ** -d:.{d}f}"
    else:
        y = str(int(x) + 1)
    return s[:m.start()] + y + s[m.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--figures", action="store_true", help="print every computed figure and stop")
    a = ap.parse_args()
    if not os.path.exists(S.DB):
        print("FAILED: no results.sqlite, so the prose cannot be checked (a missing dependency fails; it does not skip)")
        sys.exit(1)
    con = S.connect()
    pid = con.execute("SELECT MAX(id) FROM scoring_pass").fetchone()[0]
    D = RG.Data(con, pid)
    F = figures(D)
    B = efhw_blocks()
    F.update(efhw_figures(B))
    if a.figures:
        for k, v in F.items():
            print(f"{k:28s} {v}")
        return
    files = sorted({p for p, *_ in PASSAGES})
    texts = {p: open(os.path.join(ROOT, p), encoding="utf-8").read() for p in files}
    fails, n = compare(F, texts, B)
    nm = sum(len(r) for _, _, _, r in mirror_tables(texts[MASTER]))
    for path, fig, got, exp in fails:
        print(f"  FAIL {path}: {fig}: printed {got!r}, scoring pass {pid} gives {exp!r}")
    if fails:
        print(f"\n{len(fails)} of {n} printed sweep figures do not match scoring pass {pid}")
        sys.exit(1)
    print(f"All {n} printed sweep figures in {len(files)} files match scoring pass {pid} and the EFHW matrix; "
          f"{nm} mirrored GEN:contrast rows in the master match the block as generated now")
    if a.self_test:
        print("\nSelf-test: each printed figure, perturbed, must be caught.")
        missed = 0
        for path, pat, fig, count in PASSAGES:
            m = re.search(pat, texts[path])
            names = (fig,) if isinstance(fig, str) else fig
            gi = [j for j in range(1, len(m.groups()) + 1) if m.group(j) is not None]
            for i, name in enumerate(names):
                g = m.group(gi[i])
                t = dict(texts)
                # perturb the figure where the passage captured it, not the first look-alike in the anchor text
                # (a '2' or a '225' also occurs in "20 m" or an earlier figure; review 2026-10-25)
                t[path] = texts[path][:m.start(gi[i])] + perturb(g) + texts[path][m.end(gi[i]):]
                f2, _ = compare(F, t, B)
                caught = any(x[1] == name and x[0] == path for x in f2)
                missed += not caught
                print(f"  {'caught' if caught else 'MISSED'}: {path}: {name} {g!r} -> {perturb(g)!r}")
        # a retired figure written into a new sentence must fail
        t = dict(texts)
        t[INV] = texts[INV] + "\n\nA new sentence quoting the old 0 to +2.2 dB figure.\n"
        f2, _ = compare(F, t, B)
        caught = any(x[1] == "retired figure" for x in f2)
        missed += not caught
        print(f"  {'caught' if caught else 'MISSED'}: a retired figure quoted in a new sentence")
        # an anchor that no longer matches must fail too, not pass silently
        t = dict(texts)
        t[LEV] = texts[LEV].replace("no coax at all, so its", "no coax, so its", 1)
        f2, _ = compare(F, t, B)
        caught = any("anchor matched" in str(x[2]) for x in f2)
        missed += not caught
        print(f"  {'caught' if caught else 'MISSED'}: a passage whose anchor sentence was reworded")
        # the master's mirrored tables: a perturbed cell, a dropped row and a changed header must each fail
        for k, (name, nrow, hdr, rows) in enumerate(mirror_tables(texts[MASTER])):
            r0 = rows[0]
            cells = r0.split("|")
            j = next(i for i, c in enumerate(cells) if re.search(r"\d\.\d", c) and i > 3)
            cells[j] = perturb(cells[j])
            for what, new in (("perturbed cell", texts[MASTER].replace(r0, "|".join(cells), 1)),
                              ("dropped row", texts[MASTER].replace(r0 + "\n", "", 1)),
                              ("changed header", texts[MASTER].replace(hdr, hdr.replace("Ga (dBi)", "Ga (dB)"), 1))):
                t = dict(texts)
                t[MASTER] = new
                f2, _ = compare(F, t, B)
                caught = any(x[1].startswith("mirror") for x in f2)
                missed += not caught
                print(f"  {'caught' if caught else 'MISSED'}: mirrored table {k + 1}: {what}")
        # B3: a shape dropped from a table together with its declared count, so the table itself stays consistent
        name, nrow, hdr, rows = mirror_tables(texts[MASTER])[0]
        efr = [r for r in rows if "EFHW" in r][0]
        t = dict(texts)
        t[MASTER] = texts[MASTER].replace(efr + "\n", "", 1).replace(f"rows={nrow};", f"rows={nrow - 1};", 1)
        f2, _ = compare(F, t, B)
        caught = any(x[1] == "mirror coverage" for x in f2)
        missed += not caught
        print(f"  {'caught' if caught else 'MISSED'}: an EFHW shape dropped with its declared row count")
        # m21: a table's marker removed (so it would be skipped) and one of its cells changed
        t = dict(texts)
        mk = re.search(r"<!-- mirror: GEN:contrast rows=\d+[^>]*-->\n", texts[MASTER]).group(0)
        t[MASTER] = texts[MASTER].replace(mk, "", 1)
        f2, _ = compare(F, t, B)
        caught = any(x[1] in ("mirror marker", "mirror coverage") for x in f2)
        missed += not caught
        print(f"  {'caught' if caught else 'MISSED'}: a mirrored table's marker removed")
        if missed:
            print(f"\nSelf-test FAILED: {missed} corruption(s) not caught")
            sys.exit(1)
        print("Self-test passed: every corruption turned the gate red.")


if __name__ == "__main__":
    main()
