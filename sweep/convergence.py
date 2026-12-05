#!/usr/bin/env python3
"""Segmentation convergence per pilot band (PLAN 'Segmentation rule').

Every case carries the grid's coax shield and K9YC choke (radio end grounded) unless labelled
'ideal choke'; the coax stub is refined with everything else (round 2, N4).
Representative configurations are solved at the sweep's 0.5 ft and at 0.25 ft
(the operating point re-solved at each). Criterion: AGT-corrected G(5-20 deg, mean
azimuth) changes < 0.05 dB and R x AGT < 2 %. Average soil, eps_r 3.5.

    .venv/bin/python sweep/convergence.py
"""
import math
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import compute
import models as M
import store as S

BANDS = {"80 m": (3.55, 3.5, 3.6, True), "40 m": (7.0625, 7.0, 7.125, True),
         "20 m": (14.075, 14.0, 14.15, False), "10 m": (28.15, 28.0, 28.3, False),
         "6 m": (50.05, 50.0, 50.1, False)}


def cases(sym):
    out = []
    for band, (f, lo, hi, loaded) in BANDS.items():
        base = dict(band=band, mode="CW", f_mhz=f, seg_lo=lo, seg_hi=hi, loaded=loaded, erp_cap_W=None,
                    eps_r=3.5, soil_name="avg", soil=[0.005, 13.0], radial_kind="x", radial_factor=1.0,
                    radial_length="", offsets_pct=[], choke_ohm="k9yc", coax_ft=25.0, radio_end="ground",
                    layout="even")
        if loaded:
            long = 50.0      # 40 m: coil at 0.6 uH, whip shortened (owner decision 2026-10-04)
            lst = [("2 x stack, 5 ft flat, Q47", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=24.25, coil_Q=47.0)),
                   (f"4 x {long:g} ft, 8 ft -> 2 ft, Q47", dict(n=4, feed_ft=8.0, tip_ft=2.0, radial_ft=long, coil_Q=47.0)),
                   ("1 x 35 ft, 3 ft flat, Q25", dict(n=1, feed_ft=3.0, tip_ft=None, radial_ft=35.0, coil_Q=25.0))]
            lst.append(("2 x stack, 5 ft flat, Q47, ideal choke", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=24.25,
                                                                     coil_Q=47.0, choke_ohm=None)))
            lst.append(("2 x stack, base coil", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=24.25,
                                                   coil_Q=None, loading="base")))
            lst.append(("3 x 35 ft, 12 ft flat, Q47 (kit)", dict(n=3, feed_ft=12.0, tip_ft=None, radial_ft=35.0,
                                                                coil_Q=47.0)))
            lst = [(l, {"loading": "mo3", **d, "whip_mode": "1/4"}) for l, d in lst]
        else:
            s2, s1, s4 = sym[(f, 2)], sym[(f, 1)], sym[(f, 4)]
            lst = [("2 x sym, 5 ft flat", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=s2, whip_mode="1/4")),
                   ("1 x sym, 8 ft -> 2 ft" if band != "6 m" else "1 x sym, 5 ft -> 2 ft",
                    dict(n=1, feed_ft=8.0 if band != "6 m" else 5.0, tip_ft=2.0, radial_ft=s1, whip_mode="1/4")),
                   ("4 x sym, 3 ft flat", dict(n=4, feed_ft=3.0, tip_ft=None, radial_ft=s4, whip_mode="1/4"))]
            if band in ("10 m", "6 m"):
                lst.append(("2 x sym, 5 ft flat, 5/8 wave", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=s2, whip_mode="5/8")))
            if band == "6 m":
                lst.append(("2 x sym, 5 ft flat, 3/4 wave", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=s2, whip_mode="3/4")))
            lst.append(("2 x sym, 5 ft flat, ideal choke", dict(n=2, feed_ft=5.0, tip_ft=None, radial_ft=s2,
                                                              whip_mode="1/4", choke_ohm=None)))
            lst.append(("3 x sym, 12 ft flat (kit)", dict(n=3, feed_ft=12.0, tip_ft=None, radial_ft=sym[(f, 3)],
                                                         whip_mode="5/8" if band in ("10 m", "6 m") else "1/4")))
            lst = [(l, {**d, "coil_Q": None}) for l, d in lst]
        out += [(band, lab, {**base, **d}) for lab, d in lst]
    return out


def job(args):
    band, lab, cfg, seg = args
    r = compute.run_config(cfg, seg_ft=seg, sweep=False)
    if r["status"] != "ok":
        return args, None
    op = r["ops"][0]
    worst, mean, _, _ = M.window(op["G"], 5, 20)
    a = 10 * math.log10(op["agt"])
    opv = op["whip_ft"] if (cfg.get("loading") == "base" or not cfg["loaded"]) else op["coil_uH"]
    return args, {"op": opv, "R": op["R"], "agt": op["agt"], "R_corr": op["R"] * op["agt"], "G": mean - a,
                  "G_raw": mean, "G_worst": worst - a, "energy_ok": op["energy_ok"]}


def main():
    from runner import pin_or_die
    pin_or_die()
    con = S.connect()
    sym = {(f, n): L for f, n, L in con.execute("SELECT f_mhz, n, length_ft FROM sym WHERE code_hash="
                                               "(SELECT value FROM meta WHERE key='code_hash')")}
    con.execute("DELETE FROM convergence")
    have = {c[1] for c in con.execute("PRAGMA table_info(convergence)")}
    for col, typ in (("G_dx_worst", "REAL"), ("energy_ok", "INTEGER")):     # round 2 columns
        if col not in have:
            con.execute(f"ALTER TABLE convergence ADD COLUMN {col} {typ}")
    import limit
    cs = limit.limited(cases(sym))
    jobs = [(b, l, c, s) for b, l, c in cs for s in (0.5, 0.25, 0.125)]
    with mp.Pool(int(os.environ.get("SWEEP_WORKERS", 22))) as pool:
        res = dict(((a[0], a[1], a[3]), v) for a, v in pool.map(job, jobs))
    print(f"{'band':<6}{'configuration':<32}{'op 0.5':>9}{'op 0.25':>9}{'R*AGT 0.5':>10}{'0.25':>7}{'dR %':>7}"
          f"{'AGT 0.5':>8}{'0.25':>7}{'G 0.5':>7}{'0.25':>7}{'dG':>7}{'raw dG':>7}  verdict")
    allok = True
    for b, l, c in cs:
        r5, r2, r1 = res[(b, l, 0.5)], res[(b, l, 0.25)], res[(b, l, 0.125)]
        if r5 is None or r2 is None:
            print(f"{b:<6}{l:<32} NOT SOLVED at one segmentation")
            allok = False
            continue
        for s, r in ((0.5, r5), (0.25, r2), (0.125, r1)):
            if r is None:
                continue
            con.execute("INSERT OR REPLACE INTO convergence(band, label, seg_ft, op_value, R, agt, R_corr, G_dx_corr,"
                        " G_dx_raw, G_dx_worst, energy_ok) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (b, l, s, r["op"], r["R"], r["agt"], r["R_corr"], r["G"], r["G_raw"], r["G_worst"],
                         r["energy_ok"]))
        dR = 100 * (r2["R_corr"] / r5["R_corr"] - 1)
        dG = r2["G"] - r5["G"]
        ok = abs(dG) < 0.05 and abs(dR) < 2
        allok &= ok
        print(f"{b:<6}{l:<32}{r5['op']:>9.3f}{r2['op']:>9.3f}{r5['R_corr']:>10.2f}{r2['R_corr']:>7.2f}{dR:>+7.2f}"
              f"{10 * math.log10(r5['agt']):>+8.3f}{10 * math.log10(r2['agt']):>+7.3f}{r5['G']:>+7.2f}{r2['G']:>+7.2f}"
              f"{dG:>+7.3f}{r2['G_raw'] - r5['G_raw']:>+7.3f}  {'ok' if ok else 'FAIL'}"
              + (f"   [0.125: G {r1['G']:+.2f}, R*AGT {r1['R_corr']:.2f}]" if r1 else ""))
    con.commit()
    print("\nALL CONVERGED" if allok else "\nNOT ALL CONVERGED")


if __name__ == "__main__":
    main()
