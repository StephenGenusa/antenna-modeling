#!/usr/bin/env python3
"""The regression ladder for builder revision 4 (docs/project-mandate.md section 7a; demanded by the run-kit review,
docs/audit/2026-11-14-run-kit-review.md).

    rung 0   every switch in models.FEATURES OFF: the revised files must reproduce the STORED results of the previous
             engine (sweep/results.sqlite, rows of --engine) to the cross-machine pass limits
    rung 1-4 each switch ON ALONE: the answers must move by the amount predicted for that change, and nothing else
    rung 5   every switch ON: reported (this is what the re-run will produce)

    .venv/bin/python sweep/ladder.py [--rows 60] [--workers 16] [--engine 275e002e] [--out ladder.json]

Exit 1 if rung 0 does not reproduce, or a rung moves an answer outside its predicted band. Reads the database
read-only; writes nothing but the report.
"""
import argparse, json, math, multiprocessing as mp, os, random, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import numpy as np
import models as M
import compute
import runner

OFF = dict.fromkeys(M.FEATURES, False)
PASS = {"R": 2e-5, "X": 2e-5, "whip_ft": 1e-5, "coil_uH": 1e-5, "agt_dB": 1e-5, "choke_frac": 1e-7}     # run-kit review, level B
OLD_RS = dict(M.K9YC_13T_RS)


def klass(c):
    if c["loaded"]:
        return "loaded-base" if c.get("loading") == "base" else "loaded-mo3"
    return {"1/4": "qw"}.get(c["whip_mode"], c["whip_mode"])


def job(args):
    cid, cfg, seg, feat = args
    if feat.get("_numeric_choke") and cfg.get("choke_ohm") == "k9yc":
        with M.features(choke=True):                             # the new table's resistance, entered as a plain number:
            cfg = dict(cfg, choke_ohm=M.k9yc_rs(cfg["f_mhz"]))   # an independent path through the old code
    keep_f0 = M.CHOKE_F0_MHZ
    if feat.get("_numeric_choke"):
        M.CHOKE_F0_MHZ = M.CHOKE_F0[13]                          # ... with the new table's resonance, which the old code
    feat = {k: v for k, v in feat.items() if not k.startswith("_")}     # reads from this one constant
    with M.features(**feat):
        try:
            res = compute.run_config(cfg, seg_ft=seg)
        except Exception as e:                                   # recorded, never silent
            return cid, {"status": f"error: {type(e).__name__}: {e}"}
        finally:
            M.CHOKE_F0_MHZ = keep_f0
    out = {"status": res["status"], "solver": res.get("solver_status")}
    op = next((o for o in res["ops"] if o["kind"] == "X0"), None)
    if res["status"] == "ok" and op:
        agt_db = 10 * math.log10(op["agt"])
        worst, mean, _a, _ = M.window(np.asarray(op["G"]), 5.0, 20.0)
        out.update(R=op["R"] * op["agt"], Rraw=op["R"], X=op["X"], whip_ft=op["whip_ft"], coil_uH=op.get("coil_uH"), agt_dB=agt_db,
                   dx_mean=mean - agt_db, dx_worst=worst - agt_db, choke_frac=op.get("choke_frac"),
                   cm_foot=op.get("cm_I_foot_A"), cm_end=op.get("cm_I_end_A"), sky=op["sky"] / op["agt"])
    return cid, out


def pick(con, engine, n):
    rows = con.execute("select c.id, c.seg_ft, c.inputs_json, o.whip_ft, o.coil_uH, o.R, o.X, o.agt, o.choke_frac, o.cm_I_foot_A "
                       "from config c join oppoint o on o.config_id=c.id and o.kind='X0' where c.kind='grid' and c.status='ok' and c.code_hash like ?",
                       (engine + "%",)).fetchall()
    rnd = random.Random(20261114); rnd.shuffle(rows)
    need, out = {}, []
    for r in rows:
        c = json.loads(r[2])
        cover = [(klass(c), c["band"]), (klass(c), "n", c["n"]), (klass(c), "feed", c["feed_ft"]), (klass(c), "tip", c["tip_ft"] is None),
                 (klass(c), "len", c["radial_length"]), (klass(c), "soil", c["soil_name"]), (klass(c), "layout", c["layout"])]
        if any(need.get(k, 0) < 1 for k in cover) and len(out) < n:
            out.append(r)
            for k in cover:
                need[k] = need.get(k, 0) + 1
    return out


def stat(v):
    v = sorted(v)
    return f"min {v[0]:+.4g}  median {v[len(v) // 2]:+.4g}  max {v[-1]:+.4g}" if v else "none"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=60); ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--engine", default="275e002e"); ap.add_argument("--out", default=os.path.join(HERE, "logs", "ladder.json"))
    a = ap.parse_args()
    runner.pin_or_die()
    con = sqlite3.connect(f"file:{os.path.join(HERE, 'results.sqlite')}?mode=ro", uri=True)
    rows = pick(con, a.engine, a.rows)
    cfgs = {r[0]: (json.loads(r[2]), r[1]) for r in rows}
    stored = {r[0]: dict(whip_ft=r[3], coil_uH=r[4], R=r[5] * r[7], X=r[6], agt_dB=10 * math.log10(r[7]), choke_frac=r[8], cm_foot=r[9]) for r in rows}
    print(f"{len(rows)} stored antennas of engine {a.engine}: " + ", ".join(f"{k} {sum(klass(c) == k for c, _ in cfgs.values())}" for k in ("qw", "5/8", "3/4", "loaded-mo3", "loaded-base")))
    rungs = [("0 all off", OFF)] + [(f"{i + 1} {k} alone", dict(OFF, **{k: True})) for i, k in enumerate(M.FEATURES)] + [("5 all on", dict.fromkeys(M.FEATURES, True)), ("2x numeric choke", dict(OFF, _numeric_choke=True))]
    res = {}
    with mp.Pool(a.workers, initializer=runner._worker_init) as pool:
        for name, feat in rungs:
            res[name] = dict(pool.imap_unordered(job, [(cid, c, seg, feat) for cid, (c, seg) in cfgs.items()], chunksize=1))
    bad = []
    # ---- rung 0
    print("\nRUNG 0: every switch off, against the stored results (largest difference; pass limit)")
    r0 = res["0 all off"]
    for q, lim in PASS.items():
        d = [abs(r0[c][q] - stored[c][q]) for c in cfgs if r0[c]["status"] == "ok" and stored[c][q] is not None and r0[c].get(q) is not None]
        w = max(d) if d else 0.0
        print(f"  {q:10} {w:.3g}   (limit {lim:g}, {len(d)} rows)" + ("" if w <= lim else "   FAIL"))
        if w > lim:
            bad.append(f"rung 0: {q} differs from the stored results by {w:.3g}")
    notok = [c for c in cfgs if r0[c]["status"] != "ok"]
    if notok:
        bad.append(f"rung 0: {len(notok)} stored-ok rows did not solve"); print("  NOT SOLVED:", notok)

    def deltas(name, sel=lambda c: True):
        r = res[name]; out = {"gain": [], "R": [], "whip_pct": [], "whip_in": [], "coil": [], "agt": [], "cm": [], "ids": []}
        for cid, (c, _s) in cfgs.items():
            if not sel(c) or r0[cid]["status"] != "ok":
                continue
            if r[cid]["status"] != "ok":
                out.setdefault("lost", []).append((cid, r[cid]["status"])); continue
            out["ids"].append(cid)
            out["gain"].append(r[cid]["dx_mean"] - r0[cid]["dx_mean"]); out["R"].append(r[cid]["R"] - r0[cid]["R"])
            out["whip_pct"].append(100 * (r[cid]["whip_ft"] / r0[cid]["whip_ft"] - 1)); out["whip_in"].append(12 * (r[cid]["whip_ft"] - r0[cid]["whip_ft"]))
            out["agt"].append(r[cid]["agt_dB"] - r0[cid]["agt_dB"])
            if r0[cid].get("coil_uH"):
                out["coil"].append(r[cid]["coil_uH"] - r0[cid]["coil_uH"])
            if r0[cid].get("cm_foot"):
                out["cm"].append(r[cid]["cm_foot"] / r0[cid]["cm_foot"])
        return out

    def band(label, v, lo, hi, tag):
        out = [x for x in v if not lo <= x <= hi]
        print(f"    {label:34} {stat(v)}   expected {lo:+g} to {hi:+g}" + (f"   {len(out)} OUTSIDE" if out else ""))
        if out:
            bad.append(f"{tag}: {label}: {len(out)} of {len(v)} outside {lo:+g} to {hi:+g} (worst {max(out, key=abs):+.4g})")

    # ---- loss
    print("\nRUNG 1: conductor loss alone (new minus all-off)")
    print("  Loss adds resistance in series and leaves the radiation alone, so the gain must fall by 10 log(R_new / R_old).")
    d = deltas("1 loss alone")
    r1 = res["1 loss alone"]
    cons = [(r1[c]["dx_mean"] - r0[c]["dx_mean"]) + 10 * math.log10(r1[c]["Rraw"] / r0[c]["Rraw"]) for c in d["ids"]
            if abs(r1[c]["whip_ft"] - r0[c]["whip_ft"]) < 1e-9 and (r0[c].get("coil_uH") or 0) == (r1[c].get("coil_uH") or 0)]
    band("gain change + 10 log(R ratio), dB (rows not re-tuned)", cons, -0.03, 0.03, "loss")
    band("DX mean gain, dB", d["gain"], -0.50, -0.005, "loss")
    band("feed R, ohm", d["R"], 0.05, 2.5, "loss")
    band("whip, %", d["whip_pct"], -0.30, 0.0005, "loss")
    band("AGT, dB (the twin is lossless; only re-tuning moves it)", d["agt"], -0.02, 0.02, "loss")
    for kl in ("qw", "5/8", "3/4", "loaded-mo3", "loaded-base"):
        dd = deltas("1 loss alone", lambda c, kl=kl: klass(c) == kl)
        print(f"      {kl:11} gain {stat(dd['gain'])} dB | R {stat(dd['R'])} ohm")
    for cid, stt in d.get("lost", []):
        bad.append(f"loss: row {cid} no longer solves ({stt})")
    # ---- choke
    print("\nRUNG 2: K9YC spreadsheet chokes alone")
    print("  Check: the new 13-turn table through the switch must equal the same resistance typed in as a number with the switch off.")
    r, rn = res["2 choke alone"], res["2x numeric choke"]
    ids13 = [c for c, (cf, _s) in cfgs.items() if M.choke_turns(cf["f_mhz"]) == 13 and r[c]["status"] == "ok" and rn[c]["status"] == "ok"]
    for q in ("R", "X", "whip_ft", "dx_mean", "agt_dB", "choke_frac"):
        w = max(abs(r[c][q] - rn[c][q]) for c in ids13)
        print(f"    {q:10} largest difference {w:.3g} over {len(ids13)} rows above 80 m" + ("" if w <= 2e-5 else "   FAIL"))
        if w > 2e-5:
            bad.append(f"choke: switch and numeric entry differ in {q} by {w:.3g}")
    for f_, t_, want in ((3.55, 16, 8087 + (7831 - 8087) * 0.1), (7.0, 13, 5132.0), (14.0, 13, 5379.0), (21.0, 13, 3311.0), (28.0, 13, 1759.0)):
        got = M.choke_z(f_, "k9yc").real
        print(f"    table read-back {f_:g} MHz, {t_} turns: {got:.1f} ohm (spreadsheet {want:.1f})" + ("" if abs(got - want) < 0.05 and M.choke_turns(f_) == t_ else "   FAIL"))
        if abs(got - want) >= 0.05 or M.choke_turns(f_) != t_:
            bad.append(f"choke: table read-back at {f_} MHz")
    print("  What it moves (new minus all-off), DX mean gain by band:")
    byb = {}
    for cid, (c, _s) in cfgs.items():
        if r0[cid]["status"] == "ok" and r[cid]["status"] == "ok":
            byb.setdefault(c["band"], []).append(r[cid]["dx_mean"] - r0[cid]["dx_mean"])
    for b_ in ("80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m"):
        if b_ in byb:
            print(f"      {b_:5} {stat(byb[b_])} dB  ({len(byb[b_])} rows)")
    lost = [(c, r[c]["status"]) for c in cfgs if r0[c]["status"] == "ok" and r[c]["status"] != "ok"]
    if lost:
        print("    NO LONGER SOLVE:", lost)
    # ---- mount
    print("\nRUNG 3: the mount alone (new minus all-off)")
    tuned = {cid for cid in cfgs if r0[cid].get("solver") == "ok"}       # a whip already at its 25 ft limit cannot shorten
    d = deltas("3 mount alone", lambda c: not c["loaded"] and c["whip_mode"] == "1/4")
    keep = [i for i, cid in enumerate(d["ids"]) if cid in tuned]
    d = {k: ([v[i] for i in keep] if k in ("gain", "R", "whip_pct", "whip_in", "agt", "ids") else v) for k, v in d.items()}
    print(f"  bare quarter-wave whip, whip-tuned ({len(d['gain'])} rows): the whip should shorten by the mount's 1 in")
    band("whip, in", d["whip_in"], -1.25, -0.75, "mount")
    band("DX mean gain, dB", d["gain"], -0.02, 0.02, "mount")
    band("feed R, ohm", d["R"], -0.15, 0.15, "mount")
    band("AGT, dB", d["agt"], -0.05, 0.05, "mount")
    for kl in ("5/8", "3/4", "loaded-mo3", "loaded-base"):
        d = deltas("3 mount alone", lambda c, kl=kl: klass(c) == kl)
        print(f"  {kl} ({len(d['gain'])} rows; reported): gain {stat(d['gain'])} dB | R {stat(d['R'])} ohm | whip {stat(d['whip_in'])} in"
              + (f" | coil {stat(d['coil'])} uH" if d["coil"] else "") + f" | AGT {stat(d['agt'])} dB" + (f" | NO LONGER SOLVE: {d['lost']}" if d.get("lost") else ""))
    # ---- cm_rms
    print("\nRUNG 4: the common-mode rms correction alone")
    d = deltas("4 cm_rms alone")
    band("common-mode current, ratio", d["cm"], math.sqrt(2) - 1e-9, math.sqrt(2) + 1e-9, "cm_rms")
    for q in ("gain", "R", "whip_in", "agt"):
        band(f"{q}, change", d[q], -1e-12, 1e-12, "cm_rms")
    # ---- all on
    print("\nRUNG 5: every switch on (new minus all-off), by class")
    for kl in ("qw", "5/8", "3/4", "loaded-mo3", "loaded-base"):
        d = deltas("5 all on", lambda c, kl=kl: klass(c) == kl)
        print(f"  {kl} ({len(d['gain'])} rows): gain {stat(d['gain'])} dB | R {stat(d['R'])} ohm | whip {stat(d['whip_in'])} in"
              + (f" | coil {stat(d['coil'])} uH" if d["coil"] else "") + (f" | NO LONGER SOLVE: {d['lost']}" if d.get("lost") else ""))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump({"engine": a.engine, "rows": {str(k): v[0] for k, v in cfgs.items()}, "stored": {str(k): v for k, v in stored.items()},
               "results": {n: {str(k): v for k, v in r.items()} for n, r in res.items()}, "failed": bad}, open(a.out, "w"), indent=0, default=float)
    print("\n" + ("LADDER FAILED:\n  - " + "\n  - ".join(bad) if bad else "LADDER PASSED"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
