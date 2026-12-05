#!/usr/bin/env python3
"""The runs the results review (docs/audit/2026-10-20-efhw-results-review.md) asked for, added to
sweep/efhw_matrix.sqlite without touching the rows already there:

  F19  open-end twins for every central row (efhw_matrix.central, which now includes the CP-SHORT 'vertical' R1 of the
       25-30 ft feeds) at coax 25 ft that has none, at the reporting grid
  F1   every central R4 row whose open-end twin's residual exceeds the flux tool's 2 % limit: the step-free numerical
       variant (the radiator drawn at the shield's radius; R4 has no counterpoise, so no radius step remains) at both
       grids, and its own open-end twin at the reporting grid; printed beside R4, labelled
  F7   decision (b): every R5 row again with the 0.75 m stub at the radiator's radius (the second transformer-box
       model) at both grids (its own convergence test; the bracket member sits at the central's printed grid); R5 is
       printed as the bracket over the two box models
  F18  the 17 m vertical with its bottom at 0.5 ft (via sweep/efhw_extra.py, zero-length drops removed) and at
       0.1 wavelength, the four central returns, three soils, both grids, and their open-end twins at 0.5 ft

Resumable: a job whose key is already stored with status ok and its producer's code hash is skipped (the matrix hash
for everything but the 0.5 ft bottom rows, which carry efhw_extra's). Workers: efhw_run.workers() (16, or 4 while
.git/index.lock exists), re-checked before every batch. At the end the producer manifest is recorded (F12).

    .venv/bin/python sweep/efhw_matrix_rev.py plan          # job counts, what is already stored
    .venv/bin/python sweep/efhw_matrix_rev.py run [log]
"""
import json
import os
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import efhw_extra as X         # noqa: E402
import efhw_matrix as MX       # noqa: E402
import efhw_models as E        # noqa: E402
import efhw_provenance as PV   # noqa: E402
import efhw_run as R           # noqa: E402
import models as M             # noqa: E402

VAR_R4 = "radiator at shield radius (step-free numerical variant)"
VAR_R5 = "stub at radiator radius (second box model)"
LIMIT = 0.02                   # tools/flux_partition.py's own closure tolerance
QB0 = ("17 m vertical, bottom 0.5 ft", "17 m vertical, bottom 0.1 wavelength")


def q_b0_rows():
    """[(geometry name, through efhw_extra?, EFHW at seg 0.5)]: the Q-B0 17 m vertical at the two bottom heights."""
    f = E.BANDS["17 m"]
    lam_ft = M.LAMBDA_FT / f
    out = []
    for name, bottom, extra in ((QB0[0], 0.5, True), (QB0[1], 0.1 * lam_ft, False)):
        for kw in (dict(ret="R1", cp_ft=13.0, cp_route="ground", choke_rs="k9yc"), dict(ret="R4"),
                   dict(ret="R5", choke_rs="k9yc"), dict(ret="R6", choke_rs="k9yc", choke_at_ft=10.0)):
            for soil in MX.SOILS:
                out.append((name, extra, E.EFHW(f, "vert", feed_ft=bottom, wire_ft=26.425, coax_ft=25.0, soil=M.SOILS[soil], **kw)))
    return out


def groups(con):
    """[(name, jobs, producer hash, through efhw_extra?)] in run order."""
    rows, _ = MX.enumerate_models()
    G = lambda e: MX.REPORT_GRID[MX.band_of(e)]
    f19 = [("flux", MX.label(g, e) + " | open", replace(e, seg_ft=G(e), radio_end="open")) for g, e in rows
           if MX.central(e) and e.coax_ft == 25.0]
    f1r, f1f = [], []
    for g, e in rows:
        if e.ret != "R4" or e.coax_ft != 25.0:
            continue
        r = con.execute("select out_json from flux where label=? and status='ok'", (MX.label(g, e) + " | open",)).fetchone()
        if r and abs(json.loads(r[0])["residual_agt"]) > LIMIT:
            v = replace(e, wire_r=M.RG400_SHIELD_R)
            for sg in MX.GRIDS[MX.band_of(e)]:
                f1r.append(("row", MX.label(g, e, VAR_R4), replace(v, seg_ft=sg)))
            f1f.append(("flux", MX.label(g, e, VAR_R4) + " | open", replace(v, seg_ft=G(e), radio_end="open")))
    f7 = [("row", MX.label(g, e, VAR_R5), replace(e, seg_ft=sg, stub_r=E.R16)) for g, e in rows if e.ret == "R5"
          for sg in MX.GRIDS[MX.band_of(e)]]
    qb = q_b0_rows()
    f18r = [(x, ("row", MX.label(n, e), replace(e, seg_ft=sg))) for n, x, e in qb for sg in (0.5, 0.25)]
    f18f = [(x, ("flux", MX.label(n, e) + " | open", replace(e, seg_ft=0.5, radio_end="open"))) for n, x, e in qb]
    hm, hx = R.code_hash(), X.code_hash()
    return [("F19 twins", f19, hm, False), ("F1 rows", f1r, hm, False), ("F1 twins", f1f, hm, False), ("F7 rows", f7, hm, False),
            ("F18 rows (0.1 lambda)", [j for x, j in f18r if not x], hm, False),
            ("F18 twins (0.1 lambda)", [j for x, j in f18f if not x], hm, False),
            ("F18 rows (0.5 ft)", [j for x, j in f18r if x], hx, True), ("F18 twins (0.5 ft)", [j for x, j in f18f if x], hx, True)]


def todo(con, jobs, h):
    out = []
    for j in jobs:
        tbl = "run" if j[0] == "row" else "flux"
        if con.execute(f"SELECT 1 FROM {tbl} WHERE key=? AND code_hash=? AND status='ok'", (R.key_of(j[0], j[2]), h)).fetchone() is None:
            out.append(j)
    return out


def main(argv):
    con = R.connect(MX.DB)
    if argv[:1] == ["plan"]:
        for name, jobs, h, _ in groups(con):
            print(f"{name}: {len(jobs)} jobs, {len(jobs) - len(todo(con, jobs, h))} stored, {len(todo(con, jobs, h))} to run")
        return
    from runner import pin_or_die
    logp = argv[1] if len(argv) > 1 else os.path.join(HERE, "efhw_matrix_rev.log")
    log = open(logp, "a")
    t_all = time.time()
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} PyNEC canary {pin_or_die():.4f} ohm (FIXED)", file=log, flush=True)
    for name, jobs, h, extra in groups(con):
        td = todo(con, jobs, h)
        print(f"{time.strftime('%H:%M:%S')} {name}: {len(jobs)} jobs, {len(jobs) - len(td)} already stored, {len(td)} to run",
              file=log, flush=True)
        if not td:
            continue
        if extra:
            X.install()                  # before the pool forks; removed after
        try:
            MX.run_batches(td, con, log)
        finally:
            E.geometry = X._orig
        if extra:                        # R.run stamps the matrix hash; these rows are efhw_extra's
            for kind, lab, e in td:
                tbl = "run" if kind == "row" else "flux"
                con.execute(f"update {tbl} set code_hash=? where key=?", (h, R.key_of(kind, e)))
            con.commit()
    PV.record(con)
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} done in {time.time() - t_all:.0f} s; manifest recorded", file=log, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["run"], ["plan"]):
        main(sys.argv[1:])
    else:
        print(__doc__)
