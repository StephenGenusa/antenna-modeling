#!/usr/bin/env python3
"""Probe (not stored): does the 25 ft coax shield's common-mode resonance drive the 17/15/12 m
results? 25 ft is 0.46 lambda on 17 m and 0.54 lambda on 15 m. Average soil, CW, flat radials,
1.00 x sym, lambda/4; ideal choke against the K9YC model at 5 / 1 kOhm and no choke.

    .venv/bin/python sweep/choke_hf_probe.py > sweep/logs/choke_hf_probe.out
"""
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compute
import models as M
import options as O
import store as S


def job(args):
    band, f, lo, hi, n, feed, rad, ch = args
    cfg = dict(band=band, mode="CW", f_mhz=f, seg_lo=lo, seg_hi=hi, loaded=False, erp_cap_W=None, n=n,
               feed_ft=feed, tip_ft=None, radial_ft=rad, radial_length="1.00 x sym", radial_kind="sym",
               radial_factor=1.0, whip_mode="1/4", eps_r=3.5, coil_Q=None, soil_name="avg", soil=[0.005, 13.0],
               offsets_pct=[], choke_ohm=ch, layout="even", loading=None)
    r = compute.run_config(cfg, sweep=False)
    op = r["ops"][0]
    a = 10 * math.log10(op["agt"])
    return args, (op["whip_ft"], op["R"] * op["agt"], M.window(op["G"], 5, 20)[0] - a)


def main():
    con = S.connect()
    sym = {(f, n): L for f, n, L in con.execute("SELECT f_mhz, n, length_ft FROM sym WHERE code_hash="
                                               "(SELECT value FROM meta WHERE key='code_hash')")}
    bands = (("20 m", 14.075, 14.0, 14.15), ("17 m", 18.089, 18.068, 18.11), ("15 m", 21.1, 21.0, 21.2),
             ("12 m", 24.91, 24.89, 24.93))
    jobs = [(b, f, lo, hi, n, fd, sym[(f, n)], ch) for b, f, lo, hi in bands for n in (2, 4) for fd in (5.0, 8.0)
            for ch in (None, 5000.0, 1000.0, 0.0)]
    with mp.Pool(22) as p:
        res = dict(p.map(job, jobs))
    print("G 5-20 deg worst az, AGT-corrected (dBi); R x AGT. Coax 25 ft = "
          + ", ".join(f"{b} {25 / (983.57 / f):.2f} lambda" for b, f, _, _ in bands))
    for b, f, lo, hi in bands:
        for n in (2, 4):
            for fd in (5.0, 8.0):
                cells = []
                for ch in (None, 5000.0, 1000.0, 0.0):
                    w, R, g = res[(b, f, lo, hi, n, fd, sym[(f, n)], ch)]
                    cells.append(f"{'ideal' if ch is None else ('none' if ch == 0 else f'{ch / 1000:g}k')}: "
                                 f"{g:+.2f} ({R:.0f} ohm)")
                print(f"  {b} n{n} feed {fd:g}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
