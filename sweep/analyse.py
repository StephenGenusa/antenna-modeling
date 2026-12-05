#!/usr/bin/env python3
"""Analysis helpers shared by export.py, policy_search.py and the results report.

Headline metric: rank dB = window EIRP relative to 100 W (net dB, except under the 60 m ERP cap,
where it is the EIRP delivered at the cap -- code review F1), DX 5-20 deg, WORST azimuth, eps_r 3.5,
better of the tunings that pass the AGT tolerance. The regional and NVIS windows are reported
alongside (F11). Tied <= 0.5 dB; marginal 0.5-1; real > 1 only if the sign holds on every soil
and coil-Q scenario run.

Every row carries the flags that bound how far it can be trusted:
  SLOPE      sloped radials (any tip below the feed): no measurement backs NEC's slope penalty;
             corrected NEC understated it by ~0.2 dB on N6LF cfg 2 (F2, F12)
  NEAR-GND   tips <= 3 ft: as SLOPE, in the region where the AGT correction itself is doubtful
  COIL-Q     a JPC-350 coil is in the antenna (loaded bands, base loading, 5/8 wave, 30 m base
             coil): the result depends on the unmeasured Q (25/47/100 scenarios)
  5/8-COND   5/8-wave row: conditional on the coil's behaviour at 25-50 MHz (unmeasured above
             10 MHz, self-resonance ~16-23 MHz; F4)
  CHOKE      the ranking of this geometry moves by > 0.5 dB between a 5 kOhm and a 1 kOhm choke
             (choke-check subset; only geometries in that subset can carry it)
  FEED-NET   needs an L-network at the feed that the kit does not hold (F7)
  AGT-XCHK   scored from the uniform-6 mm-whip cross-check because the stepped-whip AGT failed (F6)
  CAP        60 m band: TX power to reach the 9.15 W ERP cap is below the radio's 100 W
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import score as SC

BAND_ORDER = ["80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"]
LOADED = ("80 m", "60 m", "40 m")


def tip(c):
    return "flat" if c["tip_ft"] is None else f"{c['tip_ft']:g} ft"


def desc(c):
    rl = c["radial_length"].replace(" (stack)", " stack").replace(" (lambda/4)", " = λ/4")
    lay = " at 90°" if c.get("layout") == "pair90" else ""
    ld = {"mo3": ", MO-3 + coil", "base": ", base coil (no MO-3)"}.get(c.get("loading"), "")
    wm = {"1/4": "λ/4", "5/8": "5/8 λ + feed coil", "3/4": "3/4 λ"}[c["whip_mode"]]
    return (f"{c['n']} × {c['radial_ft']:.1f} ft{lay} ({rl}), feed {c['feed_ft']:g} ft, tips {tip(c)}, "
            f"{wm}{ld}")


def ftin(x):
    ft = int(x)
    i = (x - ft) * 12
    if i >= 11.95:
        ft, i = ft + 1, 0.0
    return f"{ft} ft {i:.1f} in"


def key(r):
    return SC.geom_key(r["cfg"])


# Plan item 1.3 (2026-10-19): no measurement with a stated geometry covers a feed above 48 in. C7
# (N6LF Part 3 Fig 2) ends at 48 in and its 48 in point fails; N6LF's only higher point (Part 6, base
# 6 ft) leaves its radial slope unstated, so calibrate.py records it as a bracket (C8), not a pass.
HT_CAL_MAX_FT = 4.0

# oppoint's cm_I_foot_A, cm_I_end_A and cm_V_end are stored sqrt(2) low (models.lumped_losses: peak-phasor power
# taken as |I|^2 R); corrected where read, in choke_sensitivity (plan item 1.10 moves the fix into the engine).
CM_RMS_FIX = 2 ** 0.5


def flags(r, choke_sens=None):
    c = r["cfg"]
    f = []
    if c["feed_ft"] > HT_CAL_MAX_FT:
        f.append("HT-UNCAL")
    if c["tip_ft"] is not None:
        f.append("NEAR-GND" if c["tip_ft"] <= 3 else "SLOPE")
    post = SC.needs_base_coil(c, {"solver_status": r.get("solver") or ""})
    if c["loaded"] or post:
        f.append("COIL-Q")
    if c["whip_mode"] == "5/8":
        f.append("5/8-COND")
    if choke_sens and abs(choke_sens.get((r["band"], r["soil"], key(r)), 0.0)) > 0.5:
        f.append("CHOKE")
    if r.get("feed_net_hw"):
        f.append("FEED-NET")
    if r.get("agt_xcheck"):
        f.append("AGT-XCHK")
    if r.get("tx_for_cap_W") is not None and c.get("erp_cap_W") and float(c["erp_cap_W"]) < 50:
        f.append("CAP")
    # Round 2 (N14): with 2+ evenly spaced radials the radials alone spread worst/mean azimuth by
    # <= 0.3 dB; a larger spread is the coax shield's pattern, i.e. set by where the coax was laid.
    if c["n"] >= 2 and c.get("layout", "even") == "even" and r.get("mean_rank") is not None \
            and r["mean_rank"] - r["rank"] > COAX_AZ_DB:
        f.append("COAX-AZ")
    return f


COAX_AZ_DB = 0.5


def load(con, pid, window="DX", az="worst", eps_r=3.5, kind="grid"):
    rows = SC.headline_rows(con, pid, window, az, eps_r, kind)
    SC.classify(rows)
    ops = {(cid, k): (w, L) for cid, k, w, L in con.execute("SELECT config_id, kind, whip_ft, coil_uH FROM oppoint")}
    st = dict(con.execute("SELECT id, solver_status FROM config"))
    mean = {(m["config_id"], m["q"]): m["rank"] for m in SC.headline_rows(con, pid, window, "mean", eps_r, kind)} \
        if az == "worst" else {}
    for r in rows:
        r["mean_rank"] = mean.get((r["config_id"], r["q"]))
        r["prac"] = SC.practicality(r["cfg"], r["match"])
        r["whip"], r["coil"] = ops.get((r["config_id"], r["op"]), (None, None))
        r["solver"] = st.get(r["config_id"])
        if r["coil"] is None and SC.needs_base_coil(r["cfg"], {"solver_status": r["solver"]}) and r["q"]:
            r["base_coil_uH"] = None
    return rows


CHOKE_VARIANTS = [  # (choke, coax ft, radio end, label); the grid itself is ('k9yc', 25, 'ground')
    (None, 25.0, "ground", "ideal choke"), (2000.0, 25.0, "ground", "R_S 2 kOhm"),
    (1000.0, 25.0, "ground", "R_S 1 kOhm"), (0.0, 25.0, "ground", "no choke"),
    ("k9yc", 25.0, "open", "K9YC, radio end open"), (0.0, 25.0, "open", "no choke, radio end open"),
    ("k9yc", 66.0, "ground", "K9YC, 66 ft coax"), (0.0, 66.0, "ground", "no choke, 66 ft coax"),
    ("k9yc", 66.0, "open", "K9YC, 66 ft, open"), (0.0, 66.0, "open", "no choke, 66 ft, open")]


def _variant(c):
    v = (c.get("choke_ohm"), float(c.get("coax_ft", 25.0)), c.get("radio_end", "ground"))
    for ch, L, e, lab in CHOKE_VARIANTS:
        if (ch, L, e) == v or (ch is None and v[0] is None):
            return lab
    return None


def choke_sensitivity(con, pid, grid_rows=None):
    """From the FINAL scoring pass only (round 2, N1: the report's first choke table did not come
    from the database). Returns ({(band, soil, geom key): rank(R_S 1 kOhm) - rank(K9YC)}, rows)
    where each row is a dict: band, soil, q, variant, desc, cfg, grid rank, variant rank, change,
    choke W / CM current / radio-end V at 100 W into the feed (variant and grid). DX, worst az."""
    grid = {(r["band"], r["mode"], r["soil"], key(r), r["q"]): r for r in (grid_rows or load(con, pid))}
    # choke W: the booked share per watt NEC books at the feed, divided by the row's AGT (plan item 1.9: per watt
    # actually delivered, as every gain and R in the sweep; at 0.5 ft it moves the 80 m pin by 0.9 %, and it makes
    # the figure grid-independent: 39.7 / 39.3 / 39.6 / 39.7 W at 0.5 / 0.25 / 0.125 / 0.0625 ft)
    # 2026-10-19 (EFHW pilot §6.1, confirmed by its review §A to 1.4142 on pass-8 rows): models.lumped_losses
    # scales NEC's peak phasors to 100 W with sqrt(100 / |I|^2 R) / sqrt(2), but |I|^2 R is twice the input
    # power when I is peak, so the stored common-mode amps and the radio-end volts are sqrt(2) low. Fractions,
    # watts and gains are unaffected. models.py is hash-keyed to the grid (plan item 1.10 carries the engine
    # fix to the next re-run), so the factor is applied here, at the one place the printed tables read them.
    opx = {(cid, k): (cf, None if ia is None else ia * CM_RMS_FIX, None if ie is None else ie * CM_RMS_FIX,
                      None if ve is None else ve * CM_RMS_FIX) for cid, k, cf, ia, ie, ve in con.execute(
        "SELECT config_id, kind, choke_frac / agt, cm_I_foot_A, cm_I_end_A, cm_V_end FROM oppoint")}
    out, table = {}, []
    for r in SC.headline_rows(con, pid, "DX", "worst", 3.5, "choke_check"):
        c = r["cfg"]
        g = grid.get((r["band"], r["mode"], r["soil"], SC.geom_key(c), r["q"]))
        lab = _variant(c)
        if g is None or lab is None:
            continue
        v = opx.get((r["config_id"], r["op"]), (None,) * 4)
        gv = opx.get((g["config_id"], g["op"]), (None,) * 4)
        table.append({"band": r["band"], "soil": r["soil"], "q": r["q"], "variant": lab, "desc": desc(c), "cfg": c,
                      "grid_rank": g["rank"], "rank": r["rank"], "change": r["rank"] - g["rank"],
                      "choke_W": None if v[0] is None else 100 * v[0], "cm_foot_A": v[1], "cm_end_A": v[2],
                      "v_end": v[3], "grid_choke_W": None if gv[0] is None else 100 * gv[0],
                      "grid_cm_foot_A": gv[1]})
        if lab == "R_S 1 kOhm" and r["q"] in (47.0, None):
            out[(r["band"], r["soil"], SC.geom_key(c))] = r["rank"] - g["rank"]
    return out, table


# ------------------------------------------------------------------ station definitions
STATION_DESC = ("2 radials opposed, feed 5 ft, flat, λ/4 whip at the cut chart's 1.00 × sym; "
                "80/60/40 m: MO-3 + JPC-350, 25 ft whip, the 24.25 ft stack")


def is_station(r):
    c = r["cfg"]
    if (c["n"], c["feed_ft"], c["tip_ft"], c.get("layout", "even"), c["whip_mode"]) != (2, 5.0, None, "even", "1/4"):
        return False
    if c["loaded"]:
        return c["radial_length"] == "24.25 ft (stack)" and c.get("loading") == "mo3"
    return c["radial_length"] == "1.00 x sym"


# The recommendation is GENERATED from the scoring pass (round 2, N15: it was a hand-copied table).
# Kit: three UL 1015 radials, flat, evenly spaced; one feed height for every band; 30-15 m at the cut
# chart's 1.00 x sym; 80/60/40 m MO-3 + JPC-350 with 35 ft radials; 12/10/6 m whip mode (lambda/4,
# 5/8 + feed coil, 3/4) chosen per band by the smallest worst-case shortfall.
REC_N, REC_LOADED_LEN, REC_LOADING = 3, "35 ft", "mo3"
RECOMMENDED = None          # filled by set_recommended()
REC_SPEC = None


def rec_spec(rows, feed_ft, n=REC_N, loaded_len=REC_LOADED_LEN):
    """{band: geometry key} for the kit at one feed height, chosen from the data."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["band"], r["mode"], r["soil"], r["q"])].append(r)
    best = {g: max(v, key=lambda r: r["rank"])["rank"] for g, v in groups.items()}
    spec = {}
    for band in BAND_ORDER:
        cands = defaultdict(list)
        for g, v in groups.items():
            if g[0] != band:
                continue
            for r in v:
                k = key(r)
                if k[0] != n or k[1] != feed_ft or k[2] is not None or k[5] != 3.5 or k[6] != "even":
                    continue
                if band in LOADED:
                    if k[3] != loaded_len or k[7] != REC_LOADING:
                        continue
                elif k[3] != "1.00 x sym":
                    continue
                cands[k].append(best[g] - r["rank"])
        n_groups = sum(1 for g in groups if g[0] == band)
        full = {k: max(d) for k, d in cands.items() if len(d) == n_groups}
        if full:
            spec[band] = min(full, key=full.get)
    return spec


def set_recommended(rows, feed_ft=12.0):
    global RECOMMENDED, REC_SPEC
    REC_SPEC = rec_spec(rows, feed_ft)
    RECOMMENDED = (f"{REC_N} radials, UL 1015, flat, evenly spaced, feedpoint {feed_ft:g} ft on every band; "
                   f"30-15 m 1.00 x sym; 80/60/40 m MO-3 + JPC-350 with {REC_LOADED_LEN} radials; "
                   "12/10/6 m whip mode chosen from the data")
    return REC_SPEC


def is_recommended(r):
    if not REC_SPEC or r["band"] not in REC_SPEC:
        return False
    return key(r) == REC_SPEC[r["band"]]
