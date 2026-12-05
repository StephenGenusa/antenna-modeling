#!/usr/bin/env python3
"""F12 (results review): the provenance of every row in sweep/efhw_matrix.sqlite.

PRODUCERS maps each producer id (stored as a row's code_hash) to the files that made the row. --check in
sweep/efhw_report.py recomputes every producer's hash from the current files, requires every stored row's code_hash to be
one of them, and requires every file to match the sha256 recorded in meta.manifest when the data were made. A changed
producer therefore shows as STALE, whichever table it feeds.

  matrix rows and flux twins: efhw_models.py, efhw_run.py, models.py (efhw_run.code_hash, unchanged definition),
      with tools/flux_partition.py (flux twins) and efhw_matrix.py / efhw_matrix_rev.py (the job selection) in the manifest
  efhw_extra rows (the 17 m vertical with its bottom at 0.5 ft): the matrix producer + sweep/efhw_extra.py
  f58 rows: fiveeighths_run.code_hash (fiveeighths_run.py, models.py, score.py, tools/flux_partition.py)
The manifest also carries the job selection (efhw_matrix.py, efhw_matrix_rev.py) and the FIXED-ground pin
(tools/pynec_pin.py, sweep/runner.py), so a change to any file that shaped the stored data shows as STALE.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MANIFEST_FILES = ("sweep/efhw_models.py", "sweep/efhw_run.py", "sweep/models.py", "sweep/efhw_matrix.py",
                  "sweep/efhw_matrix_rev.py", "sweep/efhw_extra.py", "sweep/fiveeighths_run.py", "sweep/score.py",
                  "tools/flux_partition.py", "tools/pynec_pin.py", "sweep/runner.py")
EXTRA_GEOM = "17 m vertical, bottom 0.5 ft"          # the rows efhw_extra builds (efhw_matrix_rev.QB0[0])


def sha(f):
    with open(os.path.join(ROOT, f), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def manifest():
    return {f: sha(f) for f in MANIFEST_FILES}


def producers():
    import efhw_run as R
    import fiveeighths_run as F
    import efhw_extra as X
    return {"matrix": R.code_hash(), "extra": X.code_hash(), "f58": F.code_hash()}


def verify(con):
    """[problems] (empty = every row's producer is the current code and every producer file matches the manifest)."""
    bad = []
    meta = dict(con.execute("select key, value from meta"))
    if "manifest" not in meta:
        return ["NO MANIFEST: meta.manifest missing (run sweep/efhw_matrix_rev.py)"]
    man = json.loads(meta["manifest"])
    now = manifest()
    for f, h in man.items():
        if now.get(f) != h:
            bad.append(f"STALE PRODUCER FILE: {f} differs from the manifest recorded with the data")
    P = producers()
    for tbl in ("run", "flux"):                       # per row: the producer its label says made it
        for h, x, n in con.execute(f"select code_hash, label like ?, count(*) from {tbl} group by 1, 2", (f"%{EXTRA_GEOM}%",)):
            want = P["extra"] if x else P["matrix"]
            if h != want:
                bad.append(f"STALE ROWS: {n} rows of table {tbl} have code_hash {h}; their producer "
                           f"({'efhw_extra' if x else 'the matrix'}) is {want}")
    for h, n in con.execute("select code_hash, count(*) from f58 group by 1"):
        if h != P["f58"]:
            bad.append(f"STALE ROWS: {n} rows of table f58 have code_hash {h}; fiveeighths_run.code_hash() is {P['f58']}")
    return bad


def record(con):
    con.execute("INSERT OR REPLACE INTO meta VALUES ('manifest', ?)", (json.dumps(manifest(), sort_keys=True),))
    con.commit()
