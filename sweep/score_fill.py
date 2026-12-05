#!/usr/bin/env python3
"""Score rows added after the latest scoring pass INTO that pass, instead of a full new pass over every row (a full pass
re-scores 3.3 million rows of a 7 GB database). Same function (score.score_op), same station and scoring options.

Refuses unless the pass was made by the current scoring code (score.file_hash) with the current station and scoring
options, so the added rows are scored exactly as the pass's own rows were. Only configurations with no score rows in
that pass are touched; nothing already stored is changed.

    .venv/bin/python sweep/score_fill.py --dry-run
    .venv/bin/python sweep/score_fill.py
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import options as O    # noqa: E402
import score as SC     # noqa: E402
import store as S      # noqa: E402

INS = ("INSERT INTO score(pass_id, config_id, op, q_scenario, window, az_rule, G_corr, coax_dB, atu_dB, feed_match_dB, "
       "base_coil_dB, net_dB, swr_feed, swr_radio, match_class, agt_ok, tx_for_cap_W, rank_dBW, score_dBW, feed_net_hw, "
       "agt_xcheck, sky_corr) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")


def score_rows(con, cid, pid, opts):
    """The score rows of one configuration, as score.run_pass writes them (column order of INS)."""
    from compute import unpack
    q = ("SELECT c.inputs_json, o.kind, o.R, o.X, o.agt, o.sky, p.blob, c.solver_status, COALESCE(o.energy_ok, 1) "
         "FROM config c JOIN oppoint o ON o.config_id=c.id JOIN pattern p ON p.config_id=c.id AND p.op=o.kind WHERE c.id=?")
    batch = []
    for js, kind, R, X, agt, sky, blob, solver, eok in con.execute(q, (cid,)).fetchall():
        cfg = json.loads(js)
        G = unpack(blob)
        op = {"R": R, "X": X, "agt": agt, "sky": sky, "solver_status": solver, "energy_ok": eok}
        if cfg["loaded"] and cfg.get("coil_Q") is not None:
            scen = [cfg["coil_Q"]]
        elif SC.needs_base_coil(cfg, op):
            scen = list(SC.Q_SCENARIOS)
        else:
            scen = [None]
        xck = int(kind == "X0_u6")
        for qs in scen:
            for s in SC.score_op(cfg, op, G, opts["station"], opts["scoring"], q=qs):
                if s["status"] != "ok":
                    batch.append((pid, cid, kind, qs) + (None,) * 10 + (s["status"], 0) + (None,) * 4 + (xck, None))
                    continue
                batch.append((pid, cid, kind, qs, s["window"], s["az_rule"], s["G_corr"], s["coax_dB"], s["atu_dB"],
                              s["feed_match_dB"], s["base_coil_dB"], s["net_dB"], s["swr_feed"], s["swr_radio"],
                              s["match_class"], int(s["agt_ok"]), s["tx_for_cap_W"], s["rank_dBW"], s["score_dBW"],
                              s["feed_net_hw"], xck, s["sky_corr"]))
    return batch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    con = S.connect()
    opts = O.read()
    pid, st, sc, h = con.execute("SELECT id, station_json, scoring_json, score_code_hash FROM scoring_pass "
                                 "ORDER BY id DESC LIMIT 1").fetchone()
    same = lambda stored, cur: json.loads(stored) == json.loads(json.dumps(cur, default=str))
    if h != SC.file_hash() or not same(st, opts["station"]) or not same(sc, opts["scoring"]):
        raise SystemExit(f"pass {pid} was not made by the current scoring code and options: run sweep/score.py for a new pass")
    ch = con.execute("SELECT value FROM meta WHERE key='code_hash'").fetchone()[0]
    scored = {r[0] for r in con.execute("SELECT DISTINCT config_id FROM score WHERE pass_id=?", (pid,))}
    todo = [r[0] for r in con.execute("SELECT id FROM config WHERE status='ok' AND code_hash=?", (ch,)) if r[0] not in scored]
    print(f"pass {pid}: {len(todo)} configurations not yet scored")
    if a.dry_run or not todo:
        return
    n = 0
    for k, cid in enumerate(todo, 1):
        batch = score_rows(con, cid, pid, opts)
        con.executemany(INS, batch)
        n += len(batch)
        if k % 500 == 0 or k == len(todo):
            con.commit()
            print(f"  {k}/{len(todo)}  {n} score rows", flush=True)
    con.commit()


if __name__ == "__main__":
    main()
