#!/usr/bin/env python3
"""Regression of the sweep engine against the earlier slope tables
(docs/audit/scripts/slope_match.py, slope_soil.py; docs/audit/2026-10-03-swr-and-whip-taper.md §1).

The published table: two #18 BARE radials at the chart's symmetric length, feed 5 ft,
THIN #18 whip re-resonated, 41 segments per wire, PEAK gain (any elevation, 5 deg grid),
NOT AGT-corrected. Peak-gain change, tips at 2 ft vs flat:
    20 m (14.15 MHz, 10 deg): good -0.03, avg -0.04, poor -0.37 dB
    10 m (28.40 MHz, 20 deg): good +0.16, avg -0.02, poor -0.48 dB
Each step below changes ONE thing, ending at the sweep's own headline metric.

    .venv/bin/python sweep/regress_slope.py
"""
import math
import multiprocessing as mp
import os
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import models as M

PUBLISHED = {("20 m", "good"): -0.03, ("20 m", "avg"): -0.04, ("20 m", "poor"): -0.37,
             ("10 m", "good"): +0.16, ("10 m", "avg"): -0.02, ("10 m", "poor"): -0.48}
STEPS = [("1 published model, this engine", dict(whip="thin", insul=None, seg="41"), "peak_raw"),
         ("2 + stepped whip", dict(whip="stepped", insul=None, seg=0.5), "peak_raw"),
         ("3 + UL 1015 insulated radials", dict(whip="stepped", insul=M.UL1015, seg=0.5), "peak_raw"),
         ("4 + AGT correction", dict(whip="stepped", insul=M.UL1015, seg=0.5), "peak_corr"),
         ("5 sweep metric: DX 5-20 worst az", dict(whip="stepped", insul=M.UL1015, seg=0.5), "dx_worst"),
         ("6 sweep metric: DX 5-20 mean az", dict(whip="stepped", insul=M.UL1015, seg=0.5), "dx_mean")]


def point(args):
    band, f, rad, tip, soil, kwt = args
    kw = dict(kwt)
    seg = rad / 41 if kw["seg"] == "41" else kw["seg"]
    a = M.Antenna(f, 2, 5.0, rad, tip_ft=tip, whip=kw["whip"], insul=kw["insul"],
                  soil=M.SOILS[soil], seg_ft=seg)
    w, st = M.solve_whip(a, 0.6 * rad, 1.6 * rad)
    a = replace(a, whip_ft=w)
    r = M.solve(a)
    agt = 10 * math.log10(M.agt(a))
    worst, mean, _, _ = M.window(r["G"], 5, 20)
    return args, {"whip": w, "R": r["Z"].real, "peak_raw": float(r["G"].max()),
                  "peak_corr": float(r["G"].max()) - agt, "dx_worst": worst - agt, "dx_mean": mean - agt,
                  "agt": agt}


def main():
    import radial_flat as rf
    from runner import pin_or_die
    pin_or_die()
    bands = (("20 m", 14.15), ("10 m", 28.40))
    rads = {b: rf.resonant_symmetric(f, 2, rf.AWG["#18"]) for b, f in bands}
    jobs = []
    for b, f in bands:
        for soil in ("good", "avg", "poor"):
            for tip in (None, 2.0):
                for lab, kw, metric in STEPS[:4]:
                    jobs.append((b, f, rads[b], tip, soil, tuple(sorted(kw.items(), key=str))))
    jobs = list(dict.fromkeys(jobs))
    with mp.Pool(22) as pool:
        res = dict(pool.map(point, jobs))
    print("Change in gain, tips at 2 ft minus flat (dB). Whip re-resonated at each point.")
    print(f"{'step':<38}" + "".join(f"{b} {s:<5}" for b, _ in bands for s in ("good", "avg", "poor")))
    print(f"{'0 published (slope_soil.py)':<38}" + "".join(f"{PUBLISHED[(b, s)]:>+10.2f}" for b, _ in bands
                                                         for s in ("good", "avg", "poor")))
    for lab, kw, metric in STEPS:
        kt = tuple(sorted(kw.items(), key=str))
        cells = []
        for b, f in bands:
            for s in ("good", "avg", "poor"):
                flat = [v for k, v in res.items() if k[0] == b and k[3] is None and k[4] == s and k[5] == kt]
                slop = [v for k, v in res.items() if k[0] == b and k[3] == 2.0 and k[4] == s and k[5] == kt]
                cells.append(slop[0][metric] - flat[0][metric])
        print(f"{lab:<38}" + "".join(f"{c:>+10.2f}" for c in cells))
    print("\nAGT (dB), flat / tips 2 ft, stepped + UL 1015:")
    kt = tuple(sorted(STEPS[2][1].items(), key=str))
    for b, f in bands:
        fl = [v for k, v in res.items() if k[0] == b and k[3] is None and k[4] == "avg" and k[5] == kt][0]
        sl = [v for k, v in res.items() if k[0] == b and k[3] == 2.0 and k[4] == "avg" and k[5] == kt][0]
        print(f"  {b}: {fl['agt']:+.3f} / {sl['agt']:+.3f};  R flat {fl['R']:.1f} sloped {sl['R']:.1f};"
              f"  whip flat {fl['whip']:.2f} ft sloped {sl['whip']:.2f} ft")


if __name__ == "__main__":
    main()
