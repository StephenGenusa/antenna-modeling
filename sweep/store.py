#!/usr/bin/env python3
"""sweep/results.sqlite: schema, cache key and writes (PLAN 'Storage').

Cache key = sha256 of
  the canonical inputs (the config dict, sorted JSON) + segmentation + the whip
  section table + the solver tolerances + the canary result + a CONTENT hash of
  the engine code (sweep/models.py, compute.py, options.py, runner.py, store.py).
  tools/radial_flat.py was hashed too until round 2, but the engine never imports it (only a
  comment cites it), so unrelated edits to its cut chart invalidated every row; the PyNEC
  library is covered by the canary instead. test_engine_imports_are_hashed keeps the list
  equal to the local modules the engine actually imports.
A changed line of engine code changes every key, so stale rows are never reused;
they stay in the file under their old key and are ignored.
"""
import hashlib
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB = os.path.join(HERE, "results.sqlite")
CODE_FILES = [os.path.join(HERE, f) for f in
              ("models.py", "compute.py", "options.py", "runner.py", "store.py")]

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS sym(key TEXT PRIMARY KEY, band TEXT, mode TEXT, f_mhz REAL, n INTEGER,
    eps_r REAL, seg_ft REAL, length_ft REAL, code_hash TEXT);
CREATE TABLE IF NOT EXISTS config(
    id INTEGER PRIMARY KEY, key TEXT UNIQUE, band TEXT, mode TEXT, f_mhz REAL, loaded INTEGER,
    n INTEGER, feed_ft REAL, tip_ft REAL, radial_length TEXT, radial_ft REAL, whip_mode TEXT,
    eps_r REAL, coil_Q REAL, soil_name TEXT, seg_ft REAL, inputs_json TEXT, code_hash TEXT,
    canary_R REAL, pin_status TEXT, status TEXT, solver_status TEXT, n_roots INTEGER,
    roots_json TEXT, agt REAL, runtime_s REAL, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS oppoint(config_id INTEGER, kind TEXT, whip_ft REAL, coil_uH REAL,
    R REAL, X REAL, agt REAL, R_corr REAL, sky REAL, coil_I_ratio REAL, surrogate_err_ohm REAL,
    PRIMARY KEY(config_id, kind));
CREATE TABLE IF NOT EXISTS impedance(config_id INTEGER, kind TEXT, freq_mhz REAL, whip_ft REAL,
    coil_uH REAL, R REAL, X REAL, R_corr REAL);
CREATE TABLE IF NOT EXISTS pattern(config_id INTEGER, op TEXT, blob BLOB, PRIMARY KEY(config_id, op));
CREATE TABLE IF NOT EXISTS pattern_summary(config_id INTEGER, op TEXT, elev_deg INTEGER,
    g_worst REAL, g_mean REAL, g_aimed REAL);
CREATE TABLE IF NOT EXISTS skipped(id INTEGER PRIMARY KEY, run_id TEXT, band TEXT, mode TEXT,
    combo_json TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS scoring_pass(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
    station_json TEXT, scoring_json TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS score(pass_id INTEGER, config_id INTEGER, op TEXT, q_scenario REAL,
    window TEXT, az_rule TEXT, G_corr REAL, coax_dB REAL, atu_dB REAL, feed_match_dB REAL,
    base_coil_dB REAL, net_dB REAL, swr_feed REAL, swr_radio REAL, match_class TEXT,
    agt_ok INTEGER, tx_for_cap_W REAL);
CREATE TABLE IF NOT EXISTS calibration(id TEXT, item TEXT, condition TEXT, quantity TEXT,
    predicted REAL, pred_lo REAL, pred_hi REAL, measured REAL, units TEXT, tolerance TEXT,
    verdict TEXT, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(id, item, condition, quantity));
CREATE TABLE IF NOT EXISTS convergence(band TEXT, label TEXT, seg_ft REAL, op_value REAL,
    R REAL, agt REAL, R_corr REAL, G_dx_corr REAL, G_dx_raw REAL, PRIMARY KEY(band, label, seg_ft));
CREATE INDEX IF NOT EXISTS ix_imp ON impedance(config_id);
CREATE INDEX IF NOT EXISTS ix_ps ON pattern_summary(config_id);
"""


MIGRATIONS = [   # columns added after the pilot (code review 2026-10-04)
    "ALTER TABLE score ADD COLUMN rank_dBW REAL",          # F1: delivered EIRP (capped bands) or score
    "ALTER TABLE score ADD COLUMN score_dBW REAL",
    "ALTER TABLE score ADD COLUMN feed_net_hw INTEGER",     # F7: needs a feed network not in the kit
    "ALTER TABLE score ADD COLUMN agt_xcheck INTEGER",      # F6: scored from the uniform-6 mm cross-check
    "ALTER TABLE score ADD COLUMN sky_corr REAL",           # F8: sky-wave fraction, AGT-corrected
    "ALTER TABLE scoring_pass ADD COLUMN score_code_hash TEXT",   # F9: which scoring code made the pass
    "ALTER TABLE config ADD COLUMN kind TEXT",                    # F3: 'grid' or 'choke_check'
    "ALTER TABLE oppoint ADD COLUMN choke_frac REAL",             # round 2 N5: choke share of P_in
    "ALTER TABLE oppoint ADD COLUMN cm_I_foot_A REAL",            # CM current, foot of support, 100 W
    "ALTER TABLE oppoint ADD COLUMN cm_I_end_A REAL",             # CM current at the radio end, 100 W
    "ALTER TABLE oppoint ADD COLUMN cm_V_end REAL",               # radio-end voltage (open case), 100 W
    "ALTER TABLE oppoint ADD COLUMN lumped_frac REAL",            # all lumped losses / P_in
    "ALTER TABLE oppoint ADD COLUMN energy_ok INTEGER",           # N4 energy check
    "ALTER TABLE score ADD COLUMN energy_ok INTEGER",
    "ALTER TABLE oppoint ADD COLUMN agt_twin REAL",       # plan 1.9: the single-twin AGT (agt is the v3 value)
    "ALTER TABLE oppoint ADD COLUMN agt_slope REAL",      # plan 1.9: dAGT/d(shield share), models.agt_parts
]


def connect(path=DB):
    con = sqlite3.connect(path, timeout=600)
    con.execute("PRAGMA journal_mode=WAL")       # readers and short writers never block the runner
    con.execute("PRAGMA busy_timeout=600000")
    con.executescript(SCHEMA)
    have = {(t, c[1]) for t in ("score", "scoring_pass", "config", "oppoint")
            for c in con.execute(f"PRAGMA table_info({t})")}
    for m in MIGRATIONS:
        t, col = m.split()[2], m.split()[5]
        if (t, col) not in have:
            con.execute(m)
    con.execute("CREATE TABLE IF NOT EXISTS choke_check(band TEXT, mode TEXT, soil TEXT, n INTEGER, feed_ft REAL,"
                " radial_length TEXT, radial_ft REAL, coil_Q REAL, choke TEXT, whip_ft REAL, coil_uH REAL,"
                " R REAL, X REAL, agt REAL, G_dx_worst REAL, G_dx_mean REAL, net_dB REAL, swr_feed REAL,"
                " status TEXT, PRIMARY KEY(band, mode, soil, n, feed_ft, radial_length, coil_Q, choke))")
    con.commit()
    return con


def code_hash(files=None):
    h = hashlib.sha256()
    for p in (files or CODE_FILES):
        h.update(os.path.basename(p).encode())
        with open(p, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def cache_key(cfg, seg_ft, canary_R, chash, whip_table, tol):
    payload = {"cfg": cfg, "seg_ft": seg_ft, "whip": whip_table, "tol": tol,
               "canary": round(canary_R, 4), "code": chash}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def done_keys(con):
    return {k for (k,) in con.execute("SELECT key FROM config")}


def write_result(con, key, cfg, seg_ft, chash, canary_R, res, unpack_G=None):
    import numpy as np
    from compute import pack
    import models as M
    x0 = res["ops"][0] if res["ops"] else None
    cur = con.execute(
        "INSERT OR IGNORE INTO config(key, band, mode, f_mhz, loaded, n, feed_ft, tip_ft, radial_length,"
        " radial_ft, whip_mode, eps_r, coil_Q, soil_name, seg_ft, inputs_json, code_hash, canary_R,"
        " pin_status, status, solver_status, n_roots, roots_json, agt, runtime_s)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (key, cfg["band"], cfg["mode"], cfg["f_mhz"], int(cfg["loaded"]), cfg["n"], cfg["feed_ft"],
         cfg["tip_ft"], cfg["radial_length"], cfg["radial_ft"], cfg["whip_mode"], cfg["eps_r"],
         cfg["coil_Q"], cfg["soil_name"], seg_ft, json.dumps(cfg, sort_keys=True), chash, canary_R,
         "FIXED", res["status"], res["solver_status"], res.get("n_roots"),
         json.dumps(res.get("roots")), x0["agt"] if x0 else None, res["runtime_s"]))
    if cur.rowcount == 0:
        return None
    cid = cur.lastrowid
    con.execute("UPDATE config SET kind=? WHERE id=?", (cfg.get("kind", "grid"), cid))
    for op in res["ops"]:
        con.execute("INSERT INTO oppoint(config_id, kind, whip_ft, coil_uH, R, X, agt, R_corr, sky, coil_I_ratio,"
                    " surrogate_err_ohm, choke_frac, cm_I_foot_A, cm_I_end_A, cm_V_end, lumped_frac, energy_ok,"
                    " agt_twin, agt_slope)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (cid, op["kind"], op["whip_ft"], op["coil_uH"], op["R"], op["X"], op["agt"],
                     op["R"] * op["agt"], op["sky"], op.get("coil_I_ratio"), op.get("surrogate_err_ohm"),
                     op.get("choke_frac"), op.get("cm_I_foot_A"), op.get("cm_I_end_A"), op.get("cm_V_end"),
                     op.get("lumped_frac"), op.get("energy_ok", 1), op.get("agt_twin"), op.get("agt_slope")))
        G = np.asarray(op["G"])
        con.execute("INSERT INTO pattern VALUES (?,?,?)", (cid, op["kind"], pack(G)))
        lin = 10 ** (G / 10)
        rows = [(cid, op["kind"], e, float(G[e].min()), float(10 * np.log10(lin[e].mean())),
                 float(G[e].max())) for e in range(G.shape[0])]
        con.executemany("INSERT INTO pattern_summary VALUES (?,?,?,?,?,?)", rows)
    con.executemany("INSERT INTO impedance VALUES (?,?,?,?,?,?,?,?)",
                    [(cid, i["kind"], i["freq_mhz"], i["whip_ft"], i["coil_uH"], i["R"], i["X"],
                      i["R_corr"]) for i in res["imp"]])
    return cid
