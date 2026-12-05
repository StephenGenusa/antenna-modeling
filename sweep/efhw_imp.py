#!/usr/bin/env python3
"""EFHW feed impedance against FREQUENCY and against WIRE LENGTH, for every model of the EFHW matrix, into table `imp`
of sweep/efhw_matrix.sqlite. The matrix itself solves each model at one frequency and one wire length; this is the
data that says what trimming the wire an inch, or moving across the band, does to the impedance and the SWR.

Per model, at the stated segment length (the matrix's reporting grid; 0.25 ft on 15 and 10 m, where the reporting grid
of 0.125 ft would cost four times as much for a trend):
    sweep    11 frequencies across the whole band, wire as modelled
    offset   wire length -2, -1, -0.5, +0.5, +1, +2 % at the band's model frequency (single-band wires on 80, 60, 30,
             12 and 6 m: -6 ... +6 %, ten lengths)
Stored: raw NEC feed R and X at the transformer's antenna side (not AGT-corrected; the row's AGT is in table run).
A length the geometry cannot place is stored as null. Each model is stored as it finishes; stored models are skipped.

    .venv/bin/python sweep/efhw_imp.py run [log]     # resumable
    .venv/bin/python sweep/efhw_imp.py plan
"""
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import efhw_matrix as MX       # noqa: E402
import efhw_models as E        # noqa: E402
import efhw_run as R           # noqa: E402

EDGES = {"40 m": (7.0, 7.3), "20 m": (14.0, 14.35), "17 m": (18.068, 18.168), "15 m": (21.0, 21.45), "10 m": (28.0, 29.7),
         "80 m": (3.5, 4.0), "60 m": (5.3305, 5.4065), "30 m": (10.1, 10.15), "12 m": (24.89, 24.99), "6 m": (50.0, 54.0)}
N_FREQ = 11
OFFSETS_PCT = (-2.0, -1.0, -0.5, 0.5, 1.0, 2.0)
OFFSETS_MONO_PCT = (-6.0, -4.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0, 4.0, 6.0)   # a single-band wire is cut to suit: a wider axis
SEG = {"40 m": 0.5, "20 m": 0.5, "17 m": 0.5, "15 m": 0.25, "10 m": 0.25,
       "80 m": 0.5, "60 m": 0.5, "30 m": 0.5, "12 m": 0.25, "6 m": 0.25}
SCHEMA = ("CREATE TABLE IF NOT EXISTS imp(id INTEGER PRIMARY KEY, key TEXT UNIQUE, label TEXT, band TEXT, seg_ft REAL, "
          "out_json TEXT, status TEXT, code_hash TEXT, runtime_s REAL, created TEXT)")


def code_hash():
    h = hashlib.sha256()
    for f in ("efhw_models.py", "efhw_run.py", "models.py", "efhw_imp.py"):
        with open(os.path.join(HERE, f), "rb") as fh:
            h.update(f.encode()); h.update(fh.read())
    return h.hexdigest()[:16]


def _z(e):
    try:
        z = E.zin(e)
        return [z.real, z.imag]
    except E.PlacementError:
        return None


def points(band, e):
    """[(kind, f_mhz, wire_ft, [R, X] or None)] for one model."""
    lo, hi = EDGES[band]
    out = [("sweep", f, e.wire_ft, _z(replace(e, f_mhz=f))) for f in (lo + (hi - lo) * i / (N_FREQ - 1) for i in range(N_FREQ))]
    out.append(("centre", e.f_mhz, e.wire_ft, _z(e)))
    out += [("offset", e.f_mhz, e.wire_ft * (1 + p / 100), _z(replace(e, wire_ft=e.wire_ft * (1 + p / 100))))
            for p in (OFFSETS_MONO_PCT if band in MX.MONO_FT else OFFSETS_PCT)]
    return out


def do_job(job):
    lab, band, e = job
    t0 = time.time()
    try:
        return lab, band, e, {"points": points(band, e)}, "ok", time.time() - t0
    except Exception as ex:                  # recorded, never dropped
        return lab, band, e, {"error": repr(ex)[:400]}, "error", time.time() - t0


def jobs():
    rows, _ = MX.enumerate_models()
    return [(MX.label(g, e), MX.band_of(e), replace(e, seg_ft=SEG[MX.band_of(e)])) for g, e in rows]


def main(argv):
    import limit
    con = R.connect(MX.DB)
    con.execute(SCHEMA)
    h = code_hash()
    js = jobs()
    have = {k for (k,) in con.execute("SELECT key FROM imp WHERE code_hash=? AND status='ok'", (h,))}
    td = limit.limited([j for j in js if R.key_of("imp", j[2]) not in have])
    if argv[:1] == ["plan"]:
        print(f"EFHW impedance against frequency and wire length: {len(js)} models, {len(have)} stored, {len(td)} to run")
        return
    from runner import pin_or_die
    log = open(argv[1], "a") if len(argv) > 1 else sys.stdout
    nw = R.workers()
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} PyNEC canary {pin_or_die():.4f} ohm (FIXED); {len(js)} models, {len(have)} stored, "
          f"{len(td)} to run on {nw} workers", file=log, flush=True)
    t0 = time.time()
    with mp.Pool(nw, initializer=R._init) as pool:
        for k, (lab, band, e, out, st, dt) in enumerate(pool.imap_unordered(do_job, td), 1):
            con.execute("INSERT OR REPLACE INTO imp(key, label, band, seg_ft, out_json, status, code_hash, runtime_s, created) "
                        "VALUES (?,?,?,?,?,?,?,?,datetime('now'))", (R.key_of("imp", e), lab, band, e.seg_ft, json.dumps(out), st, h, dt))
            con.commit()
            if st != "ok":
                print("ERROR", lab, out, file=log, flush=True)
            if k % 200 == 0 or k == len(td):
                print(f"{time.strftime('%H:%M:%S')}  {k}/{len(td)}  {time.time() - t0:.0f} s", file=log, flush=True)
    print(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} done", file=log, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["run"], ["plan"]):
        main(sys.argv[1:])
    else:
        print(__doc__)
