#!/usr/bin/env python3
"""Open-end budget twins for the 7 ft R1 rows on 15 and 10 m (master-section review 3.4, finding B1; lead's decision
2026-10-25), added to sweep/efhw_matrix.sqlite without touching the rows already there.

Of the three counterpoise lengths modelled (3.5, 7, 13 ft), 7 ft is the best on 15 and 10 m (on those bands 13 ft
forms a loop with the shield near resonance; a finer length sweep is pending), so GEN:contrast's R1 rows there are the 7 ft ones: 'R1 cp 7 ft ground choke k9yc', or route 'vertical' where the
feed is high and the wire is no longer than its drop (CP-SHORT). Those rows had no twin (BUDGET-UNCHECKED). This module
runs one open-end twin per such row at coax 25 ft, every geometry and soil, at the reporting grid, through the matrix's
own runner (efhw_matrix.run_batches -> efhw_run.run, stamped with the matrix producer's code hash, so efhw_provenance's
per-row check covers them). The report then applies its one gain rule (F1): a correction only from a twin inside the
flux tool's 2 % closure, otherwise every gain of the row is n/q with BF.

Resumable: a twin already stored with status ok and the matrix hash is skipped. Workers: efhw_run.workers().

    .venv/bin/python sweep/efhw_twins7.py plan
    .venv/bin/python sweep/efhw_twins7.py run [log]
"""
import os
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import efhw_matrix as MX       # noqa: E402
import efhw_run as R           # noqa: E402

BANDS7 = ("15 m", "10 m")


def r1_7ft(e):
    return e.ret == "R1" and e.cp_ft == 7.0 and e.cp_route in ("ground", "vertical") and e.choke_rs == "k9yc"


def jobs():
    rows, _ = MX.enumerate_models()
    return [("flux", MX.label(g, e) + " | open", replace(e, seg_ft=MX.REPORT_GRID[MX.band_of(e)], radio_end="open"))
            for g, e in rows if MX.band_of(e) in BANDS7 and e.coax_ft == 25.0 and r1_7ft(e)]


def todo(con, js, h):
    return [j for j in js if con.execute("SELECT 1 FROM flux WHERE key=? AND code_hash=? AND status='ok'",
                                         (R.key_of(j[0], j[2]), h)).fetchone() is None]


def main(argv):
    con = R.connect(MX.DB)
    js, h = jobs(), R.code_hash()
    td = todo(con, js, h)
    if argv[:1] == ["plan"]:
        print(f"7 ft R1 twins on 15/10 m: {len(js)} jobs, {len(js) - len(td)} stored, {len(td)} to run")
        return
    from runner import pin_or_die
    log = open(argv[1] if len(argv) > 1 else os.path.join(HERE, "efhw_twins7.log"), "a")
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} PyNEC canary {pin_or_die():.4f} ohm (FIXED); {len(js)} jobs, "
          f"{len(td)} to run", file=log, flush=True)
    if td:
        MX.run_batches(td, con, log)
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} done", file=log, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["run"], ["plan"]):
        main(sys.argv[1:])
    else:
        print(__doc__)
