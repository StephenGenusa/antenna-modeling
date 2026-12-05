#!/usr/bin/env python3
"""Score raw NEC rows in Python (PLAN 'Goal' and 'Reporting'). No NEC here:
changing the coax, the ATU, the windows or the thresholds re-scores the database.

  net_dB = G_corr(window, azimuth rule) - coax_dB - atu_dB - feed_match_dB - base_coil_dB
  score  = P_radio [dBW] + net_dB

  G_corr     NEC gain over real soil minus 10 log AGT (review F1). It already holds
             near-field ground loss, detuning and far-field reflection; nothing is
             added to it (recurring-mistakes #6).
  coax_dB    RG-400 matched loss 0.37 sqrt(f) dB/100 ft (EXTRAPOLATED from 50-200 MHz
             data) with Maxwell's extra loss under SWR (Reflections III Eq 6-1,
             tools/coax_loss.py), SWR at the feed from R x AGT + jX.
  atu_dB     internal ATU class only: an L-network matching Z AT THE RADIO (the feed Z
             carried through 25 ft of lossy line, VF 0.69) to 50 ohm, inductor Qu 50,
             capacitors lossless, the better of the two L topologies.
  feed_match_dB  'feedpoint match' class only (SWR at the radio > radio_atu_range): an
             L-network AT THE FEED computed from Z with inductor Qu = atu_inductor_Qu (review
             F7; was a flat 0.2 dB); the line then runs matched; flagged as hardware not in the kit.
  base_coil_dB   5/8-wave rows: the JPC-350 at the feed as a series coil cancelling X,
             R = X_L/Q at Q 25/47/100 (scenarios); coil range 0.6-49.2 uH applies.

60 m rows (ERP cap 9.15 W band, 100 W channels): tx_for_cap_W = the TX power that reaches
the cap, from the PEAK AGT-corrected gain (any elevation and azimuth) less system loss,
relative to a half-wave dipole (2.15 dBi), per 47 CFR 97.313(i). They are RANKED on the
window EIRP delivered with min(P_radio, tx_for_cap_W) (review F1), not on net dB.
"""
import cmath
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import numpy as np

import models as M

Z0 = 50.0
RG400_VF = 0.69      # AWC RG 400 datasheet: 29.4 pF/ft at 50 ohm -> 1/(Z0 C c) = 0.692
DBD = 2.15           # half-wave dipole gain over isotropic, dBi
Q_SCENARIOS = (25.0, 47.0, 100.0)
COIL_MIN_X_OHM = 0.5    # base coil at its minimum: residual reactance accepted (and kept in Z), see score_op
Q_CENTRAL = 47.0


# ------------------------------------------------------------------ coax
def coax_coeff(station):
    m = re.match(r"\s*([\d.]+)\s*\*\s*sqrt", str(station.get("coax_attenuation", "0.37 * sqrt")))
    return float(m.group(1)) if m else 0.37


def matched_loss_db(f_mhz, feet, coeff=0.37):
    return coeff * math.sqrt(f_mhz) * feet / 100.0


def total_loss_db(ml_db, swr):
    """Maxwell, Reflections III Eq 6-1 -- the same formula as coax_loss.total_loss."""
    if swr <= 1.0:
        return ml_db
    p = (swr - 1) / (swr + 1)
    a = 10 ** (ml_db / 10.0)
    return 10 * math.log10((a * a - p * p) / (a * (1 - p * p)))


def swr_at_radio(swr_load, ml_db):
    """Same as coax_loss.swr_at_radio: |g_in| = |g_L| 10^(-ML/10) (return loss is 20 log)."""
    g = (swr_load - 1) / (swr_load + 1)
    gi = g * 10 ** (-ml_db / 10.0)
    return (1 + gi) / (1 - gi)


def z_at_radio(zl, f_mhz, feet, ml_db, vf=RG400_VF):
    """Lossy-line transform, Z0 real."""
    alpha_l = ml_db / (20 * math.log10(math.e))          # nepers
    beta_l = 2 * math.pi * feet * M.FT * f_mhz / (M.C0 * vf)
    t = cmath.tanh(complex(alpha_l, beta_l))
    return Z0 * (zl + Z0 * t) / (Z0 + zl * t)


# ------------------------------------------------------------------ L-network
def lnet(zl, qu=50.0, z0=Z0):
    """Best L-network from zl to z0 with a lossy inductor (R = X/qu), lossless C.
    Returns (loss_dB, topology, Xs, Xp). Solved by Newton from the lossless design."""
    def zel(x):
        return complex(x / qu if x > 0 else 0.0, x)

    def zin(top, xs, xp):
        if top == "shunt-at-radio":
            z1 = zl + zel(xs)
            return 1 / (1 / zel(xp) + 1 / z1)
        z1 = 1 / (1 / zl + 1 / zel(xp))
        return zel(xs) + z1

    def eff(top, xs, xp):
        zi = zin(top, xs, xp)
        pin = (1 / zi).real
        if top == "shunt-at-radio":
            i1 = 1 / (zl + zel(xs))
            pl = abs(i1) ** 2 * zl.real
        else:
            i = 1 / zi
            v1 = i / (1 / zl + 1 / zel(xp))
            pl = abs(v1 / zl) ** 2 * zl.real
        return pl / pin

    if abs(zl - z0) < 1e-9:
        return 0.0, "none", 0.0, None
    starts = []
    R, X = zl.real, zl.imag
    if R <= z0:
        for s in (1, -1):
            xt = s * math.sqrt(max(R * (z0 - R), 0.0))
            b1 = -xt / (R * R + xt * xt)
            if abs(b1) > 1e-12:
                starts.append(("shunt-at-radio", xt - X, 1 / b1))
    y = 1 / zl
    G, B = y.real, y.imag
    if G <= 1 / z0:
        for s in (1, -1):
            bt = s * math.sqrt(max(G / z0 - G * G, 0.0))
            bp = bt - B
            x1 = -bt / (G * G + bt * bt)
            if abs(bp) > 1e-12:
                starts.append(("shunt-at-load", -x1, -1 / bp))
    best = None
    for top, xs, xp in starts:
        v = np.array([xs, xp], dtype=float)
        ok = False
        for _ in range(50):
            f0 = zin(top, *v) - z0
            if abs(f0) < 1e-9:
                ok = True
                break
            J = np.zeros((2, 2))
            for k in range(2):
                dv = np.zeros(2)
                dv[k] = 1e-6 * max(1.0, abs(v[k]))
                fk = zin(top, *(v + dv)) - z0
                J[:, k] = [(fk - f0).real / dv[k], (fk - f0).imag / dv[k]]
            try:
                step = np.linalg.solve(J, [-f0.real, -f0.imag])
            except np.linalg.LinAlgError:
                break
            v = v + step
        if not ok:
            continue
        e = eff(top, *v)
        if best is None or e > best[0]:
            best = (e, top, v[0], v[1])
    if best is None:
        return None, "no_solution", None, None
    return -10 * math.log10(best[0]), best[1], best[2], best[3]


# ------------------------------------------------------------------ base coil (5/8 wave)
def base_coil(f, X_ant, Q, C_pF=M.COIL_C_PF, R_ant=0.0):
    """Series JPC-350 at the feed cancelling X_ant. Returns (L_uH, R_coil) or (None, None).
    Above the coil's self-resonance (22.7 MHz at 49.2 uH, 1 pF) the top of the range is
    CAPACITIVE, so the range ends do not bracket the root: use the scan-then-bisect solver
    on the series total and take the first -X -> +X crossing (lowest L)."""
    zf = lambda L: M.coil_z(f, L, Q, C_pF) + complex(R_ant, X_ant)
    L, st, n, _ = M.scan_then_bisect(zf, *M.COIL_L_RANGE, 2000, M.TOL["r_max_root"], 60)
    if L is None:
        return None, None
    return L, M.coil_z(f, L, Q, C_pF).real


# ------------------------------------------------------------------ windows
def windows_for(band, scoring):
    def rng(s):
        a, b = str(s).split("-")
        return float(a), float(b)
    w = {"DX": rng(scoring.get("dx_window_deg", "5-20")),
         "regional": rng(scoring.get("regional_window_deg", "20-45"))}
    if band in ("80 m", "60 m", "40 m") and scoring.get("nvis_window_deg"):
        w["NVIS"] = rng(scoring["nvis_window_deg"])
    return w


def match_class(swr_radio, atu_range):
    if swr_radio <= 1.5:
        return "direct"
    if swr_radio <= atu_range:
        return "internal ATU"
    return "feedpoint match"


def score_op(cfg, op, G_elev_az, station, scoring, q=None):
    """All windows x azimuth rules for one operating point. Returns list of dicts.

    rank_dBW is what the ranking uses (review F1): the window EIRP delivered at the other
    station's direction, 10 log(P_tx) + net dB, where on an ERP-capped band P_tx is
    min(P_radio, the power that reaches the cap). Under a binding cap efficiency cancels and
    only the window-to-peak pattern ratio remains."""
    f = cfg["f_mhz"]
    agt = op["agt"]
    agt_db = 10 * math.log10(agt)
    tol_db = float(scoring.get("agt_tolerance_dB", 1.0))
    # AGT within +/-tol dB AND the energy check (round 2, N4): lumped losses <= input power
    agt_ok = abs(agt_db) <= tol_db and bool(op.get("energy_ok", 1))
    feet = float(cfg.get("coax_ft", station.get("coax_length_ft", 25)))   # the length NEC modelled
    ml = matched_loss_db(f, feet, coax_coeff(station))
    atu_range = float(station.get("radio_atu_range", 3.0))
    qu = float(station.get("atu_inductor_Qu", 50))
    zf = complex(op["R"] * agt, op["X"])
    base_db, base_L = 0.0, None
    if needs_base_coil(cfg, op):
        base_L, rc = base_coil(f, op["X"], q, R_ant=zf.real)
        x_left = 0.0
        if base_L is None:
            # The solver shortened the whip so that the coil at its 0.6 uH minimum cancels X; this coil model (its own
            # Q and self-capacitance) can leave a fraction of an ohm inductive, and no root inside the range (2026-11-17:
            # 3,033 rows, at most 0.24 ohm). That is the antenna as built: coil at minimum, the residual X kept in Z.
            z_min = M.coil_z(f, M.COIL_L_RANGE[0], q, M.COIL_C_PF) + complex(zf.real, op["X"])
            if abs(z_min.imag) > COIL_MIN_X_OHM:
                return [{"status": "base_coil_out_of_range"}]
            base_L, rc, x_left = M.COIL_L_RANGE[0], z_min.real - zf.real, z_min.imag
        base_db = 10 * math.log10((zf.real + rc) / zf.real)
        zf = complex(zf.real + rc, x_left)
    s_feed = M.swr(zf)
    s_radio = swr_at_radio(s_feed, ml)
    cls = match_class(s_radio, atu_range)
    feed_hw = 0
    if cls == "feedpoint match":
        # Review F7: an L-network AT THE FEED, computed from Z with the same inductor Qu; the
        # line then runs matched. It is hardware the kit does not hold (feed_net_hw = 1).
        fmd, _, _, _ = lnet(zf, qu)
        if fmd is None:
            return [{"status": "feed_network_no_solution"}]
        coax, atu, feed_hw = ml, 0.0, 1
    else:
        coax, fmd = total_loss_db(ml, s_feed), 0.0
        atu = 0.0
        if cls == "internal ATU":
            atu, _, _, _ = lnet(z_at_radio(zf, f, feet, ml), qu)
            if atu is None:
                return [{"status": "atu_no_solution"}]
    loss = coax + atu + fmd + base_db
    p_w = float(station.get("tx_power_W", 100))
    p_dbw = 10 * math.log10(p_w)
    peak = float(np.max(G_elev_az)) - agt_db
    cap = cfg.get("erp_cap_W")
    tx_cap = None
    p_used = p_w
    if cap:
        tx_cap = float(cap) / 10 ** ((peak - loss - DBD) / 10)
        p_used = min(p_w, tx_cap)
    sky = op.get("sky")
    out = []
    for wname, (lo, hi) in windows_for(cfg["band"], scoring).items():
        worst, mean, aimed, _ = M.window(G_elev_az, lo, hi)
        for rule, g in (("worst", worst), ("mean", mean), ("aimed", aimed)):
            gc = g - agt_db
            out.append({"status": "ok", "window": wname, "az_rule": rule, "G_corr": gc,
                        "coax_dB": coax, "atu_dB": atu, "feed_match_dB": fmd, "base_coil_dB": base_db,
                        "base_coil_uH": base_L, "net_dB": gc - loss, "score_dBW": p_dbw + gc - loss,
                        "rank_dBW": 10 * math.log10(p_used) + gc - loss,
                        "swr_feed": s_feed, "swr_radio": s_radio, "match_class": cls, "agt_ok": agt_ok,
                        "agt_dB": agt_db, "peak_dBi_corr": peak, "tx_for_cap_W": tx_cap,
                        "feed_net_hw": feed_hw, "sky_corr": None if sky is None else sky / agt})
    return out


def needs_base_coil(cfg, op=None):
    """Series coil at the feed, post-NEC: 5/8-wave whips, base loading without the MO-3, and a
    lambda/4 whip still capacitive at 25 ft (30 m short radials). The solver status says which."""
    st = (op or {}).get("solver_status") or cfg.get("_solver_status") or ""
    return ((not cfg["loaded"] and cfg["whip_mode"] == "5/8") or cfg.get("loading") == "base"
            or "base_coil" in st)


def file_hash(names=("score.py", "models.py")):
    """Hash of the code that DETERMINES the scores (score.py, and models.py for window/coil_z).
    Presentation code (export, analyse, report generation) is deliberately excluded, so a
    report edit does not make a current pass look stale (round 2, N15)."""
    import hashlib
    h = hashlib.sha256()
    for n in names:
        p = os.path.join(HERE, n)
        if os.path.exists(p):
            h.update(n.encode())
            h.update(open(p, "rb").read())
    return h.hexdigest()


# ------------------------------------------------------------------ the scoring pass
def run_pass(con, opts, code_hash=None, note=""):
    from compute import unpack
    station, scoring = opts["station"], opts["scoring"]
    cur = con.execute("INSERT INTO scoring_pass(station_json, scoring_json, note, score_code_hash) VALUES (?,?,?,?)",
                      (json.dumps(station, default=str), json.dumps(scoring, default=str), note, file_hash()))
    pid = cur.lastrowid
    q = "SELECT c.id, c.inputs_json, o.kind, o.R, o.X, o.agt, o.sky, p.blob, c.solver_status, " \
        "COALESCE(o.energy_ok, 1) FROM config c " \
        "JOIN oppoint o ON o.config_id=c.id JOIN pattern p ON p.config_id=c.id AND p.op=o.kind " \
        "WHERE c.status='ok'" + (" AND c.code_hash=?" if code_hash else "")
    rows = con.execute(q, (code_hash,) if code_hash else ()).fetchall()
    batch = []
    for cid, js, kind, R, X, agt, sky, blob, solver, eok in rows:
        cfg = json.loads(js)
        G = unpack(blob)
        op = {"R": R, "X": X, "agt": agt, "sky": sky, "solver_status": solver, "energy_ok": eok}
        if cfg["loaded"] and cfg.get("coil_Q") is not None:
            scen = [cfg["coil_Q"]]
        elif needs_base_coil(cfg, op):
            scen = list(Q_SCENARIOS)
        else:
            scen = [None]
        xck = int(kind == "X0_u6")
        for qs in scen:
            for s in score_op(cfg, op, G, station, scoring, q=qs):
                if s["status"] != "ok":
                    batch.append((pid, cid, kind, qs, None, None, None, None, None, None, None, None,
                                  None, None, s["status"], 0, None, None, None, None, xck, None))
                    continue
                batch.append((pid, cid, kind, qs, s["window"], s["az_rule"], s["G_corr"], s["coax_dB"],
                              s["atu_dB"], s["feed_match_dB"], s["base_coil_dB"], s["net_dB"],
                              s["swr_feed"], s["swr_radio"], s["match_class"], int(s["agt_ok"]),
                              s["tx_for_cap_W"], s["rank_dBW"], s["score_dBW"], s["feed_net_hw"], xck,
                              s["sky_corr"]))
    con.executemany("INSERT INTO score(pass_id, config_id, op, q_scenario, window, az_rule, G_corr, coax_dB, "
                    "atu_dB, feed_match_dB, base_coil_dB, net_dB, swr_feed, swr_radio, match_class, agt_ok, "
                    "tx_for_cap_W, rank_dBW, score_dBW, feed_net_hw, agt_xcheck, sky_corr) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", batch)
    con.commit()
    return pid


# ------------------------------------------------------------------ the reporting rule
HAZ = lambda tip: 2 if tip <= 3 else (1 if tip < 8 else 0)
MATCH_RANK = {"direct": 0, "internal ATU": 1, "feedpoint match": 2}


def geom_key(c):
    return (c["n"], c["feed_ft"], c["tip_ft"], c["radial_length"], c["whip_mode"], c["eps_r"],
            c.get("layout", "even"), c.get("loading"))


TALL_SUPPORT_FT = 5.0


def practicality(c, match):
    """Tie-break order (lower is more practical):
      1. hardware the kit does not hold (a feedpoint network, F7);
      2. wire carried;
      3. tall supports: the mast if the feed is >= 8 ft, plus one per radial whose tip is held at
         >= 5 ft. 'Flat' means the tips are at FEED height, so flat at 12 ft is a 12 ft mast plus
         n 12 ft tip supports (round 2, N7; the old key counted only the mast);
      4. tip hazard (high-voltage ends at <= 3 ft high, < 8 ft medium);
      5. match class."""
    tip = c["feed_ft"] if c["tip_ft"] is None else c["tip_ft"]
    wire = c["n"] * c["radial_ft"]
    hw = 1 if match == "feedpoint match" else 0
    supports = (1 if c["feed_ft"] >= 8 else 0) + (c["n"] if tip >= TALL_SUPPORT_FT else 0)
    return (hw, round(wire), supports, HAZ(tip), MATCH_RANK[match])


def tip_supports(c):
    """(number of tip supports, their height ft): every radial tip is held at its tip height."""
    tip = c["feed_ft"] if c["tip_ft"] is None else c["tip_ft"]
    return c["n"], tip


def _v(r):
    return r.get("rank", r["net"])


def classify(rows, tie=0.5, marginal=1.0):
    """rows: dicts with band, mode, soil, q, gkey and 'rank' (or 'net'). Adds 'delta' and 'cls'
    per (band, mode, soil, q) group. A gap > marginal is 'real' only if the group's best beats
    the row on every soil and Q scenario present; otherwise 'large here, sign not robust'."""
    from collections import defaultdict
    groups = defaultdict(list)
    for r in rows:
        groups[(r["band"], r["mode"], r["soil"], r["q"])].append(r)
    by = defaultdict(dict)
    for r in rows:
        by[(r["band"], r["mode"])][(r["gkey"], r["soil"], r["q"])] = _v(r)
    for (band, mode, soil, q), g in groups.items():
        best = max(g, key=_v)
        for r in g:
            d = _v(best) - _v(r)
            r["delta"], r["best_gkey"] = d, best["gkey"]
            if d <= tie:
                r["cls"] = "tied"
            elif d <= marginal:
                r["cls"] = "marginal"
            else:
                tab = by[(band, mode)]
                scen = {(s, qq) for (gk, s, qq) in tab if gk == r["gkey"]}
                holds = all((best["gkey"], s, qq) in tab and tab[(best["gkey"], s, qq)] > tab[(r["gkey"], s, qq)]
                            for s, qq in scen)
                r["cls"] = "real" if holds else "large here, sign not robust"
    return rows


def robust(rows):
    """Minimax regret across soils, per (band, mode, q)."""
    from collections import defaultdict
    best = defaultdict(lambda: -1e9)
    for r in rows:
        k = (r["band"], r["mode"], r["soil"], r["q"])
        best[k] = max(best[k], _v(r))
    reg = defaultdict(lambda: defaultdict(float))
    for r in rows:
        k = (r["band"], r["mode"], r["q"])
        reg[k][r["gkey"]] = max(reg[k][r["gkey"]], best[(r["band"], r["mode"], r["soil"], r["q"])] - _v(r))
    return {k: sorted((v, g) for g, v in d.items()) for k, d in reg.items()}


def headline_rows(con, pid, window="DX", az_rule="worst", eps_r=3.5, kind="grid"):
    """One row per (config, Q scenario): the better of the operating points that pass the
    AGT tolerance; the uniform-whip cross-check point (X0_u6, review F6) stands in when the
    stepped-whip points fail it. 'rank' = rank_dBW - 10 log P_radio (= net dB except under an
    ERP cap, review F1)."""
    q = ("SELECT c.inputs_json, s.op, s.q_scenario, s.net_dB, s.G_corr, s.match_class, s.swr_feed, "
         "s.swr_radio, s.coax_dB, s.atu_dB, s.feed_match_dB, s.base_coil_dB, s.agt_ok, c.id, c.agt, "
         "s.rank_dBW, s.score_dBW, s.tx_for_cap_W, s.agt_xcheck, s.feed_net_hw "
         "FROM score s JOIN config c ON c.id=s.config_id "
         "WHERE s.pass_id=? AND s.window=? AND s.az_rule=? AND COALESCE(c.kind, 'grid')=?")
    best = {}
    for (js, op, qs, net, gc, mc, sf, sr, cx, atu, fm, bc, ok, cid, agt, rk, sc, txc, xck, hw) in \
            con.execute(q, (pid, window, az_rule, kind)):
        if not ok:
            continue
        c = json.loads(js)
        if eps_r is not None and abs(c["eps_r"] - eps_r) > 1e-9:
            continue
        qq = c["coil_Q"] if c.get("coil_Q") is not None else qs
        k = (cid, qq)
        rank = net if rk is None else net + (rk - sc)
        cand = {"band": c["band"], "mode": c["mode"], "soil": c["soil_name"], "q": qq,
                "gkey": geom_key(c), "net": net, "rank": rank, "G_corr": gc, "cfg": c, "op": op,
                "match": mc, "swr_feed": sf, "swr_radio": sr, "coax_dB": cx, "atu_dB": atu,
                "feed_match_dB": fm, "base_coil_dB": bc, "config_id": cid, "tx_for_cap_W": txc,
                "agt_xcheck": bool(xck), "feed_net_hw": bool(hw)}
        if k not in best:
            best[k] = cand
        else:
            b = best[k]
            # a stepped-whip point that passes AGT always beats the cross-check stand-in
            if (b["agt_xcheck"], -b["rank"]) > (cand["agt_xcheck"], -cand["rank"]):
                best[k] = cand
    rows = list(best.values())
    has_q = {(r["band"], r["mode"]) for r in rows if r["q"] is not None}
    out = []
    for r in rows:
        if r["q"] is None and (r["band"], r["mode"]) in has_q:
            out += [{**r, "q": qq} for qq in Q_SCENARIOS]
        else:
            out.append(r)
    return out


def main():
    import options as O
    import store as S
    con = S.connect()
    opts = O.read()
    ch = con.execute("SELECT value FROM meta WHERE key='code_hash'").fetchone()[0]
    pid = run_pass(con, opts, ch, note="scored by score.py")
    print(f"scoring pass {pid}: {con.execute('SELECT COUNT(*) FROM score WHERE pass_id=?', (pid,)).fetchone()[0]} rows")


if __name__ == "__main__":
    main()
