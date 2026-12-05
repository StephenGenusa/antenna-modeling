#!/usr/bin/env python3
"""The EFHW matrix (plan item 2.2) under the lead's decisions of 2026-10-19 (spec §5 (f)-(i), (f) revised to Option A):
  (f) the counterpoise is the #16 wire; rows flagged RES-RETURN get a companion with the counterpoise at the shield's
      radius (the numerical variant), both reported as the bracket;
  (g) counterpoise lengths 3.5 / 7 / 13 ft for every band, hanging or along the ground only where longer than the drop;
  (h) central choke 'k9yc' (the sweep's tabulated 13-turn model), brackets R_S 1 kOhm, 2 kOhm, ideal = 1 MOhm with the
      shield kept;
  (i) tiers 1-3: every row at two grids (40 / 20 / 17 m at 0.5 + 0.25 ft; 15 / 10 m at 0.25 + 0.125 ft with the P3 and
      EX 5 bracket at 0.125 ft); open-end flux twins on the central cases and the NO-AGT rows.
Rows go to sweep/efhw_matrix.sqlite (efhw_run's schema). Workers: 16, or 4 while .git/index.lock exists, re-checked
before every batch.

    .venv/bin/python sweep/efhw_matrix.py plan        # counts and the time estimate (no NEC)
    .venv/bin/python sweep/efhw_matrix.py run         # tiers 1, 1b (RES-RETURN companions), 2, 3
"""
import json
import os
import statistics as st
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import efhw_models as E    # noqa: E402
import efhw_run as R       # noqa: E402
import models as M         # noqa: E402

DB = os.path.join(HERE, "efhw_matrix.sqlite")
CPS = (3.5, 7.0, 13.0)
CHOKES = ("k9yc", 1000.0, 2000.0, "ideal")
SOILS = ("good", "mid", "avg", "poor")          # mid: the fourth soil of mandate 5c, as in the vertical grid
COAX = (15.0, 25.0, 35.0)
BANDS4 = ("40 m", "20 m", "15 m", "10 m")
# Single-band half waves (owner 2026-11-15, "add those other bands on the efhw"): the 63 ft wire is a half wave on 40 m
# only, so each of these bands has its own wire. Lengths SOLVED by docs/audit/scripts/efhw-bands/solve_lengths.py: feed
# reactance zero near antiresonance in one reference set-up per band (R1, 13 ft counterpoise on the ground, K9YC choke,
# 25 ft coax, average soil; sloper 5 -> 29 ft on 80/60/30 m, vertical with its top at 29 ft on 12/6 m). The length that
# resonates moves with the set-up: efhw_imp.py stores every model's impedance at -6 ... +6 % of these lengths.
MONO_FT = {"80 m": 129.734, "60 m": 85.784, "30 m": 45.366, "12 m": 18.599, "6 m": 9.237}
MONO = " (single-band wire)"
GRIDS = {"40 m": (0.5, 0.25), "20 m": (0.5, 0.25), "17 m": (0.5, 0.25), "15 m": (0.25, 0.125), "10 m": (0.25, 0.125),
         "80 m": (0.5, 0.25), "60 m": (0.5, 0.25), "30 m": (0.5, 0.25), "12 m": (0.25, 0.125), "6 m": (0.25, 0.125)}
REPORT_GRID = {"40 m": 0.5, "20 m": 0.5, "17 m": 0.5, "15 m": 0.125, "10 m": 0.125,
               "80 m": 0.5, "60 m": 0.5, "30 m": 0.5, "12 m": 0.125, "6 m": 0.125}
FINE = ("15 m", "10 m", "12 m", "6 m")
BATCH = 400


def geoms():
    g = []
    for apex in (25.0, 29.0, 30.0):
        g.append((f"sloper feed-low, apex {apex:g} ft", dict(shape="sloper_low", feed_ft=5.0, end_ft=apex), BANDS4))
    for fh in (25.0, 30.0):
        for fe in (5.0, 10.0):
            g.append((f"sloper feed-high {fh:g} -> {fe:g} ft", dict(shape="sloper_high", feed_ft=fh, end_ft=fe), BANDS4))
    g.append(("inverted-L, 29 ft / horizontal", dict(shape="invL", feed_ft=5.0, top_ft=29.0, end_ft=29.0), BANDS4))
    g.append(("inverted-L, droop to 15 ft", dict(shape="invL", feed_ft=5.0, top_ft=29.0, end_ft=15.0), BANDS4))
    for fe in (0.5, 5.0, 10.0):
        g.append((f"inverted-V, apex 29 ft, end {fe:g} ft", dict(shape="invV", feed_ft=5.0, top_ft=29.0, end_ft=fe), BANDS4))
    for h in (25.0, 10.0):
        g.append((f"horizontal {h:g} ft", dict(shape="horiz", feed_ft=h, top_ft=h, end_ft=h), BANDS4))
    g.append(("17 m vertical, 29 ft mast", dict(shape="vert", feed_ft=29.0 - 26.425, wire_ft=26.425), ("17 m",)))
    g.append(("17 m vertical, 32.8 ft mast", dict(shape="vert", feed_ft=32.8 - 1.0 - 26.425, wire_ft=26.425), ("17 m",)))
    return g + mono_geoms(g)


def mono_geoms(four):
    """The single-band wires. 80, 60 and 30 m: the 63 ft wire's own twelve set-ups with the band's wire (on 30 m the
    inverted-V apex is 25 ft: half the wire is shorter than the climb to 29 ft). 12 and 6 m: the wire is shorter than the
    mast, so vertical (top at 29 ft; on the 32.8 ft mast; bottom at 5 ft), horizontal at 25 and 10 ft, and one sloper each
    way. The entries carry wire_ft and one band each; the 63 ft entries above are unchanged."""
    g = []
    for band in ("80 m", "60 m", "30 m"):
        L = MONO_FT[band]
        for name, kw, bands in four:
            if bands != BANDS4:
                continue
            if band == "30 m" and kw["shape"] == "invV":
                if kw["end_ft"] < 5.0:
                    continue
                name, kw = name.replace("apex 29 ft", "apex 25 ft"), dict(kw, top_ft=25.0)
            g.append((name + MONO, dict(kw, wire_ft=L), (band,)))
    for band, lo_end, hi_end in (("12 m", 20.0, 10.0), ("6 m", 12.0, 18.0)):
        L = MONO_FT[band]
        g.append((f"vertical, 29 ft mast{MONO}", dict(shape="vert", feed_ft=29.0 - L, wire_ft=L), (band,)))
        g.append((f"vertical, 32.8 ft mast{MONO}", dict(shape="vert", feed_ft=32.8 - 1.0 - L, wire_ft=L), (band,)))
        g.append((f"vertical, bottom 5 ft{MONO}", dict(shape="vert", feed_ft=5.0, wire_ft=L), (band,)))
        for h in (25.0, 10.0):
            g.append((f"horizontal {h:g} ft{MONO}", dict(shape="horiz", feed_ft=h, top_ft=h, end_ft=h, wire_ft=L), (band,)))
        g.append((f"sloper feed-low, 5 -> {lo_end:g} ft{MONO}", dict(shape="sloper_low", feed_ft=5.0, end_ft=lo_end, wire_ft=L), (band,)))
        g.append((f"sloper feed-high 25 -> {hi_end:g} ft{MONO}", dict(shape="sloper_high", feed_ft=25.0, end_ft=hi_end, wire_ft=L), (band,)))
    return g


def returns():
    out = []
    for cp in CPS:
        for route in ("hang", "ground"):
            for rc in CHOKES:
                out.append(("R1", dict(ret="R1", cp_ft=cp, cp_route=route, choke_rs=rc)))
            out.append(("R2", dict(ret="R2", cp_ft=cp, cp_route=route, choke_rs="k9yc", choke_at_ft=10.0)))
            out.append(("R3", dict(ret="R3", cp_ft=cp, cp_route=route)))
    out.append(("R4", dict(ret="R4")))
    for rc in CHOKES:
        out.append(("R5", dict(ret="R5", choke_rs=rc)))
        for at in (5.0, 10.0, 20.0):
            out.append(("R6", dict(ret="R6", choke_rs=rc, choke_at_ft=at)))
    return out


def central(e):
    """The cut's central cases: R1 13 ft along the ground with the K9YC choke (on the 25-30 ft feeds, where 13 ft is
    no longer than the drop, the same counterpoise is CP-SHORT and hangs: route 'vertical'; review F19); R4; R5 K9YC;
    R6 K9YC at 10 ft."""
    if e.ret == "R1":
        return e.cp_ft == 13.0 and e.cp_route in ("ground", "vertical") and e.choke_rs == "k9yc"
    if e.ret == "R4":
        return True
    if e.ret == "R5":
        return e.choke_rs == "k9yc"
    if e.ret == "R6":
        return e.choke_rs == "k9yc" and e.choke_at_ft == 10.0
    return False


def band_of(e):
    return [b for b, f in E.BANDS.items() if abs(f - e.f_mhz) < 1e-6][0]


def enumerate_models():
    """[(geometry name, EFHW at seg 0.5)] unique (B4), placeable; and the refusals by reason."""
    seen, rows, refused = set(), [], {}
    for gname, gkw, bands in geoms():
        for band in bands:
            for ret, kw in returns():
                for coax in COAX:
                    for soil in SOILS:
                        e = E.EFHW(E.BANDS[band], coax_ft=coax, soil=M.SOILS[soil], **gkw, **kw)
                        k = json.dumps(E.describe(e), sort_keys=True)
                        if k in seen:
                            continue
                        seen.add(k)
                        try:
                            E.geometry(e)
                        except E.PlacementError as ex:
                            why = "choke beyond the shield" if "beyond" in str(ex) else "coax ends at the ground run"
                            refused[why] = refused.get(why, 0) + 1
                            continue
                        rows.append((gname, e))
    return rows, refused


def soil_name(e):
    return [k for k, v in M.SOILS.items() if tuple(v) == tuple(e.soil)][0]


def label(gname, e, extra=""):
    ch = "" if e.choke_where is None else f" choke {e.choke_rs}" + (f" at {e.choke_at_ft:g} ft" if e.choke_where == "line" else "")
    cp = f" cp {e.cp_ft:g} ft {e.cp_route}" if e.has_cp else ""
    return f"M | {band_of(e)} | {gname} | {e.ret}{cp}{ch} | coax {e.coax_ft:g} | {soil_name(e)}" + (f" | {extra}" if extra else "")


def tier1_jobs(rows):
    jobs = []
    for gname, e in rows:
        b = band_of(e)
        for sg in GRIDS[b]:
            jobs.append(("row", label(gname, e), replace(e, seg_ft=sg)))
        if b in FINE:
            for v, kw in (("P3", dict(feed="P3")), ("EX5", dict(ex_type=5))):
                jobs.append(("row", label(gname, e, v), replace(e, seg_ft=0.125, **kw)))
    return jobs


def timings(path=R.DB):
    import sqlite3
    con = sqlite3.connect(path)
    t = {}
    for ret, seg, rt in con.execute("select ret, seg_ft, runtime_s from run where status='ok'"):
        t.setdefault((ret, seg), []).append(rt)
    fl = {}
    for seg, rt in con.execute("select seg_ft, runtime_s from flux where status='ok'"):
        fl.setdefault(seg, []).append(rt)
    return {k: st.median(v) for k, v in t.items()}, {k: st.median(v) for k, v in fl.items()}


def plan(out=sys.stdout):
    rows, refused = enumerate_models()
    med, flm = timings()
    t = lambda e, g: med.get((e.ret, g), med.get(("R1", g), 2.0))
    by = {}
    for _, e in rows:
        by[(band_of(e), e.ret)] = by.get((band_of(e), e.ret), 0) + 1
    j1 = tier1_jobs(rows)
    s1 = sum(t(e, e.seg_ft) for _, _, e in j1)
    cen = [e for _, e in rows if central(e) and e.coax_ft == 25.0]
    s2 = sum(flm.get(REPORT_GRID[band_of(e)], 60) for e in cen)
    s3 = 0.06 * len(rows) * st.mean(list(flm.values()))
    s1b = 0.02 * len(rows) * 2 * st.mean([t(e, 0.25) for _, e in rows[:200]])
    W = 16
    print(f"EFHW matrix after decisions (f) Option A, (g), (h), (i): {len(rows)} unique models; refused {refused}", file=out)
    print("per band x return: " + ", ".join(f"{b} {r}: {n}" for (b, r), n in sorted(by.items())), file=out)
    print(f"per return: " + ", ".join(f"{r}: {sum(n for (b, rr), n in by.items() if rr == r)}" for r in ("R1", "R2", "R3", "R4", "R5", "R6")), file=out)
    print(f"tier 1: {len(j1)} NEC jobs (two grids; 15 / 10 m P3 + EX 5 at 0.125 ft): {s1 / W / 3600:.2f} h at {W} workers", file=out)
    print(f"tier 1b: RES-RETURN companions (estimated 2 % of rows, two grids): {s1b / W / 3600:.2f} h", file=out)
    print(f"tier 2: {len(cen)} flux twins (central cases, coax 25 ft, every geometry, band, soil, reporting grid): {s2 / W / 3600:.2f} h", file=out)
    print(f"tier 3: flux twins for NO-AGT rows (estimated 6 %): {s3 / W / 3600:.2f} h", file=out)
    tot = (s1 + s1b + s2 + s3) / W / 3600
    print(f"TOTAL about {tot:.1f} h at {W} workers ({tot * 4:.1f} h at 4 while the gate's lock holds)", file=out)
    print(f"timings: medians from {R.DB} (re-pilot): " + ", ".join(f"{k[0]}@{k[1]} {v:.2f}s" for k, v in sorted(med.items())), file=out)
    return rows


def run_batches(jobs, con, log):
    import limit
    if limit.limit() and len(jobs) > limit.limit():
        print(f"REHEARSAL (SWEEP_LIMIT): {limit.limit()} of {len(jobs)} jobs", file=log, flush=True)
    jobs = limit.limited(jobs)
    n = 0
    for i in range(0, len(jobs), BATCH):
        b = jobs[i:i + BATCH]
        w = R.workers()
        t0 = time.time()
        done = R.run(b, con)
        n += done
        print(f"{time.strftime('%H:%M:%S')} batch {i // BATCH + 1}/{(len(jobs) + BATCH - 1) // BATCH}: {done} new of {len(b)} "
              f"on {w} workers in {time.time() - t0:.0f} s (lock {'present' if os.path.exists(R.LOCK) else 'absent'})", file=log, flush=True)
    return n


def flags_at(con, lab, seg):
    r = con.execute("select out_json from run where label=? and seg_ft=? and status='ok'", (lab, seg)).fetchone()
    return json.loads(r[0]) if r else None


def main(argv):
    if argv[:1] == ["plan"]:
        plan()
        return
    if argv[:1] != ["run"]:
        print(__doc__)
        return
    from runner import pin_or_die
    logp = argv[1] if len(argv) > 1 else os.path.join(HERE, "efhw_matrix.log")
    log = open(logp, "a")
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} PyNEC canary {pin_or_die():.4f} ohm (FIXED)", file=log, flush=True)
    rows = plan(out=log)
    log.flush()
    con = R.connect(DB)
    con.execute("INSERT OR REPLACE INTO meta VALUES ('code_hash', ?)", (R.code_hash(),))
    con.commit()
    # tier 1
    run_batches(tier1_jobs(rows), con, log)
    # tier 1b: RES-RETURN companions with the counterpoise at the shield's radius (numerical variant)
    comp = []
    for gname, e in rows:
        b = band_of(e)
        o = flags_at(con, label(gname, e), REPORT_GRID[b] if b not in FINE else 0.125)
        if o and "RES-RETURN" in o["flags"] and e.has_cp:
            for sg in GRIDS[b]:
                comp.append(("row", label(gname, e, "cp at shield radius"), replace(e, seg_ft=sg, cp_r=M.RG400_SHIELD_R)))
    print(f"tier 1b: {len(comp)} companion jobs for RES-RETURN rows", file=log, flush=True)
    run_batches(comp, con, log)
    # tier 2 + 3: flux twins (open radio end) at the reporting grid
    fj = []
    for gname, e in rows:
        b = band_of(e)
        g = REPORT_GRID[b]
        o = flags_at(con, label(gname, e), g)
        if (central(e) and e.coax_ft == 25.0) or (o and "NO-AGT" in o["flags"]):
            fj.append(("flux", label(gname, e) + " | open", replace(e, seg_ft=g, radio_end="open")))
    print(f"tiers 2-3: {len(fj)} flux twins", file=log, flush=True)
    run_batches(fj, con, log)
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} done", file=log, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
