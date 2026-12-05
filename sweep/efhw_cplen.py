#!/usr/bin/env python3
"""PILOT of the EFHW counterpoise-length sweep (recurring mistake #8; master section 3a gives the counterpoise only as
"the best of the three lengths modelled (3.5, 7, 13 ft)"). It proves the pipeline and finds the spacing at which the
answer changes; it is not the full sweep and makes no recommendation.

Scope (the brief of 2026-11-03):
  geometry  the matrix's reporting geometries for the sloper (efhw_matrix.geoms() 'sloper feed-low, apex 29 ft', on
            40 / 20 / 15 / 10 m) and the vertical ('17 m vertical, 29 ft mast', on 17 m); coax 25 ft; average soil
  lengths   3 to 16 ft in 1 ft steps, plus the matrix's own 3.5 ft node (7 and 13 ft are in the 1 ft set), so the
            pilot recomputes the stored 3.5 / 7 / 13 ft rows as a regression check
  routes    'ground' and 'hang' (the matrix's two); a counterpoise no longer than its drop collapses to the one
            'vertical' row (efhw_models B4), exactly as in the matrix
  returns   R1 (counterpoise + the K9YC choke at the box) and R3 (counterpoise, no choke, in parallel with the shield)
  grids     the matrix's two grids per band (efhw_matrix.GRIDS); convergence by efhw_run.conv_flags, read by
            efhw_report.Data (the printed grid rule F15)
  twins     an open-end budget twin for EVERY row (R1 and R3) and every companion, at the reporting grid; the report
            applies efhw_report.Data's gain rule (F1: a correction only from a twin inside 2 %, otherwise n/q with BF).
            (The first pass twinned R1 and NO-AGT R3 rows only, as the matrix does; its R3 series then switched between
            the AGT-corrected value of untwinned rows and the budget value of NO-AGT rows, a rule-state step, not
            physics, so every R3 row is twinned.)
  1b        RES-RETURN rows get the matrix's 'cp at shield radius' companion at both grids (decision (f), tier 1b)
  refine    an interval [L, L+1] whose answer moves faster than the 1 ft spacing resolves (|dGa| > 0.25 dB under the
            gain rule, |d Re(I_cp/I_f)| or |d Re(I_sh/I_f)| > 0.25, or RES-RETURN set at one end only) gets
            L + 0.25 / 0.5 / 0.75 ft, with their grids, companions and twins

Storage: a SIBLING database, sweep/efhw_cplen.sqlite, in efhw_run's schema with the matrix's label format, so
efhw_provenance.verify() over sweep/efhw_matrix.sqlite is untouched. Every row carries the physics producer's hash
(efhw_run.code_hash(), the matrix's own); meta.manifest records efhw_provenance.manifest() plus this file, so a change
to anything that shaped the rows shows as STALE in `check`. Resumable: a key already stored with status ok under the
producer's hash is skipped (efhw_run.run). Workers: efhw_run.workers() (16, or 4 while .git/index.lock exists).

    .venv/bin/python sweep/efhw_cplen.py plan
    .venv/bin/python sweep/efhw_cplen.py run [log]
    .venv/bin/python sweep/efhw_cplen.py check
"""
import hashlib
import json
import os
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import efhw_matrix as MX       # noqa: E402
import efhw_models as E        # noqa: E402
import efhw_provenance as PV   # noqa: E402
import efhw_run as R           # noqa: E402
import models as M             # noqa: E402

DB = os.path.join(HERE, "efhw_cplen.sqlite")
GEOMS = ("sloper feed-low, apex 29 ft", "17 m vertical, 29 ft mast")
LENGTHS = tuple(float(x) for x in range(3, 17)) + (3.5,)
NODES = (3.5, 7.0, 13.0)
ROUTES = ("ground", "hang")
RETS = ("R1", "R3")
COAX, SOIL = 25.0, "avg"
VAR_CP = "cp at shield radius"
REFINE_DB, REFINE_RE = 0.25, 0.25
REFINE_STEPS = (0.25, 0.5, 0.75)


def geoms():
    """[(name, kwargs, bands)] of the pilot: the matrix's own entries, by name."""
    g = [x for x in MX.geoms() if x[0] in GEOMS]
    assert [x[0] for x in g] == list(GEOMS), g
    return g


def model(gkw, band, ret, cp, route):
    kw = dict(ret=ret, cp_ft=cp, cp_route=route)
    if ret == "R1":
        kw["choke_rs"] = "k9yc"
    return E.EFHW(E.BANDS[band], coax_ft=COAX, soil=M.SOILS[SOIL], **gkw, **kw)      # as efhw_matrix.enumerate_models


def models(lengths_by_band=None):
    """[(geometry name, EFHW at seg 0.5)], unique by describe(); lengths per band (default LENGTHS)."""
    seen, out = set(), []
    for gname, gkw, bands in geoms():
        for band in bands:
            Ls = LENGTHS if lengths_by_band is None else lengths_by_band.get(band, ())
            for ret in RETS:
                for cp in sorted(Ls):
                    for route in ROUTES:
                        e = model(gkw, band, ret, cp, route)
                        k = json.dumps(E.describe(e), sort_keys=True)
                        if k in seen:
                            continue
                        seen.add(k)
                        E.geometry(e)
                        out.append((gname, e))
    return out


def row_jobs(ms):
    return [("row", MX.label(g, e), replace(e, seg_ft=sg)) for g, e in ms for sg in MX.GRIDS[MX.band_of(e)]]


def flags_at(con, lab, seg):
    r = con.execute("select out_json from run where label=? and seg_ft=? and status='ok'", (lab, seg)).fetchone()
    return json.loads(r[0]) if r else None


def companion_jobs(con, ms):
    out = []
    for g, e in ms:
        b = MX.band_of(e)
        o = flags_at(con, MX.label(g, e), MX.REPORT_GRID[b])
        if o and "RES-RETURN" in o["flags"]:
            out += [("row", MX.label(g, e, VAR_CP), replace(e, seg_ft=sg, cp_r=M.RG400_SHIELD_R)) for sg in MX.GRIDS[b]]
    return out


def twin_jobs(con, ms):
    """Open-end twins at the reporting grid: every row and every companion (R1 and R3)."""
    out = []
    for g, e in ms:
        b = MX.band_of(e)
        G = MX.REPORT_GRID[b]
        for v, ee in ((None, e), (VAR_CP, replace(e, cp_r=M.RG400_SHIELD_R))):
            lab = MX.label(g, e) if v is None else MX.label(g, e, v)
            o = flags_at(con, lab, G)
            if o is None:
                continue
            out.append(("flux", lab + " | open", replace(ee, seg_ft=G, radio_end="open")))
    return out


def todo(con, jobs, h):
    return [j for j in jobs if con.execute(f"SELECT 1 FROM {'run' if j[0] == 'row' else 'flux'} WHERE key=? AND code_hash=? "
                                           "AND status='ok'", (R.key_of(j[0], j[2]), h)).fetchone() is None]


# ------------------------------------------------------------------ the series, under the report's gain rule
def series(con):
    """{(band, geom, ret, route): [(cp_ft, base)]} with the 'vertical' (CP-SHORT) rows in both route series."""
    import efhw_report as RP
    D = RP.Data(con)
    S = {}
    for base in D.rows:
        _, band, geom, ret, coax, soil = [x.strip() for x in base.split("|")]
        t = ret.split()
        r, cp, route = t[0], float(t[2]), t[4]
        for rt in (ROUTES if route == "vertical" else (route,)):
            S.setdefault((band, geom, r, rt), []).append((cp, base))
    for k in S:
        S[k].sort()
    return D, S


def refine_intervals(con):
    """{(band, geom, ret, route): [L]} for 1 ft intervals [L, L+1] where the answer moves faster than 1 ft resolves."""
    D, S = series(con)
    out = {}
    for k, pts in S.items():
        whole = [(cp, b) for cp, b in pts if cp == int(cp)]
        for (c0, b0), (c1, b1) in zip(whole, whole[1:]):
            if c1 - c0 != 1:
                continue
            o0, o1 = D.prow(b0), D.prow(b1)
            if o0 is None or o1 is None:
                continue
            g0, g1 = D.gain(b0, "Ga_dBi"), D.gain(b1, "Ga_dBi")
            why = []
            if g0 is not None and g1 is not None and abs(g1 - g0) > REFINE_DB:
                why.append("Ga")
            for q in ("cp_re", "sh_re"):
                if o0.get(q) is not None and o1.get(q) is not None and abs(o1[q] - o0[q]) > REFINE_RE:
                    why.append(q)
            if ("RES-RETURN" in o0["flags"]) != ("RES-RETURN" in o1["flags"]):
                why.append("RR")
            if why:
                out.setdefault(k, []).append((c0, why))
    return out


def refine_models(con):
    """Models for the refined intervals: those the data now show, united with those recorded by an earlier pass
    (meta.refine), so stored refinement points keep their companions and twins."""
    iv = refine_intervals(con)
    old = json.loads(dict(con.execute("select key, value from meta")).get("refine", "{}"))
    for k, v in old.items():
        kk = tuple(x.strip() for x in k.split(" | "))
        have = {a for a, _ in iv.get(kk, [])}
        iv.setdefault(kk, []).extend((a, w + ["earlier pass"]) for a, w in v if a not in have)
    gk = {g: kw for g, kw, _ in geoms()}
    seen, ms = set(), []
    for (band, geom, ret, route), Ls in iv.items():
        for L, _ in Ls:
            for d in REFINE_STEPS:
                e = model(gk[geom], band, ret, L + d, route)
                k = json.dumps(E.describe(e), sort_keys=True)
                if k not in seen and (L + d) not in LENGTHS:
                    seen.add(k)
                    ms.append((geom, e))
    return iv, ms


# ------------------------------------------------------------------ provenance
def manifest():
    m = PV.manifest()
    m["sweep/efhw_cplen.py"] = PV.sha("sweep/efhw_cplen.py")
    return m


def check(con):
    """[problems]: every row under the current producer hash, every producer file as recorded with the data."""
    bad = []
    meta = dict(con.execute("select key, value from meta"))
    if "manifest" not in meta:
        return ["NO MANIFEST"]
    now = manifest()
    for f, h in json.loads(meta["manifest"]).items():
        if now.get(f) != h:
            bad.append(f"STALE PRODUCER FILE: {f}")
    h = R.code_hash()
    for tbl in ("run", "flux"):
        for hh, n in con.execute(f"select code_hash, count(*) from {tbl} group by 1"):
            if hh != h:
                bad.append(f"STALE ROWS: {n} rows of {tbl} have code_hash {hh}, producer {h}")
        for (n,) in con.execute(f"select count(*) from {tbl} where status!='ok'"):
            if n:
                bad.append(f"ERROR ROWS: {n} rows of {tbl} not ok")
    return bad


# ------------------------------------------------------------------ main
def stage(con, log, name, jobs, h, walls):
    td = todo(con, jobs, h)
    print(f"{time.strftime('%H:%M:%S')} {name}: {len(jobs)} jobs, {len(jobs) - len(td)} stored, {len(td)} to run",
          file=log, flush=True)
    t0 = time.time()
    if td:
        MX.run_batches(td, con, log)
    walls.append({"stage": name, "jobs": len(jobs), "ran": len(td), "wall_s": time.time() - t0, "workers": R.workers()})


def main(argv):
    con = R.connect(DB)
    h = R.code_hash()
    if argv[:1] == ["plan"]:
        ms = models()
        rj = row_jobs(ms)
        print(f"stage 1: {len(ms)} models, {len(rj)} row jobs, {len(todo(con, rj, h))} to run")
        print(f"by band: " + ", ".join(f"{b}: {sum(1 for _, e in ms if MX.band_of(e) == b)}" for b in E.BANDS))
        print(f"R1 models (twins at least): {sum(1 for _, e in ms if e.ret == 'R1')}")
        return
    if argv[:1] == ["check"]:
        bad = check(con)
        print("\n".join(bad) or "OK: every row under the current producer; manifest matches")
        sys.exit(1 if bad else 0)
    if argv[:1] != ["run"]:
        print(__doc__)
        return
    from runner import pin_or_die
    log = open(argv[1] if len(argv) > 1 else os.path.join(HERE, "efhw_cplen.log"), "a")
    t_all = time.time()
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} PyNEC canary {pin_or_die():.4f} ohm (FIXED); producer {h}",
          file=log, flush=True)
    con.execute("INSERT OR REPLACE INTO meta VALUES ('code_hash', ?)", (h,))
    con.commit()
    walls = []
    ms = models()
    stage(con, log, "1 rows", row_jobs(ms), h, walls)
    stage(con, log, "1b companions", companion_jobs(con, ms), h, walls)
    stage(con, log, "2 twins", twin_jobs(con, ms), h, walls)
    iv, rm = refine_models(con)
    print(f"refine: {sum(len(v) for v in iv.values())} intervals, {len(rm)} models", file=log, flush=True)
    stage(con, log, "3 refine rows", row_jobs(rm), h, walls)
    stage(con, log, "3b refine companions", companion_jobs(con, rm), h, walls)
    stage(con, log, "3c refine twins", twin_jobs(con, rm), h, walls)
    iv = {f"{k[0]} | {k[1]} | {k[2]} | {k[3]}": v for k, v in iv.items()}
    prev = dict(con.execute("select key, value from meta")).get("walls")
    hist = json.loads(prev) if prev else []
    hist.append({"started": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t_all)), "total_s": time.time() - t_all,
                 "stages": walls})
    con.execute("INSERT OR REPLACE INTO meta VALUES ('walls', ?)", (json.dumps(hist),))
    con.execute("INSERT OR REPLACE INTO meta VALUES ('refine', ?)", (json.dumps(iv),))
    con.execute("INSERT OR REPLACE INTO meta VALUES ('manifest', ?)", (json.dumps(manifest(), sort_keys=True),))
    con.commit()
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} done in {time.time() - t_all:.0f} s; manifest recorded", file=log,
          flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
