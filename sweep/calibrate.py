#!/usr/bin/env python3
"""Calibration of the sweep ENGINE (sweep/models.py) -- PLAN 'Execution' step 1.

    .venv/bin/python sweep/calibrate.py            # C3, C4, C2 predictions -> results.sqlite
    .venv/bin/python sweep/calibrate.py --record C2 baseline f_X0_MHz 14.21   # enter a reading

C3  N6LF QEX Mar/Apr 2009 Part 3 (research/sources/n6lf-qex-2009-marapr-part3.txt),
    measured at 7.2 MHz over soil ~0.015/30 (Part 2), tubular aluminium vertical
    "averaging 1 inch in diameter" (Part 2), four no. 18 insulated radials (insulation
    unspecified: bare is the base case, the owner's UL 1015 parameters a sensitivity).
      T1: 33.5 ft vertical, 4 x 33 ft, base and radials at 6 / 12 / 48 in.
      T4 cfg 1: 34 ft vertical, 4 x 35 ft, flat at 48 in.        Tolerance R +/-10 %.
C4  T4 relative |S21| (measured toward the test range at 8 deg elevation, Part 3 Table 3).
    N6LF's own list, QEX Mar/Apr 2009 p. 31 (CORRECTED 2026-10-04, code review F2; the pilot
    mislabelled the gullwing as cfg 2):
      cfg 2 = "The far end of the radials at 48 inches sloping down to the base at ground
        level" -- a STRAIGHT slope: -0.47 dB, 36 + j6.2.
      cfg 3 = "A 'gullwing' configuration ... radials rising from the base at a 45 deg angle
        until they reached 48 inches ... kept at 48 inches" -- -0.65 dB, 29 - j11.
      NEC-2 cannot put the base AT the soil: both are modelled with the base at 3 and 6 in.
      cfg 4 - cfg 1 = -0.36 dB: 17.5 ft radials at 48 in, 2.2 uH at the base (lossless
        here; its Q is not published).                          Tolerance +/-0.15 dB.
    Gain = mean over azimuth at 8 deg, recorded RAW and AGT-corrected (the engine's method).
C6  N6LF Part 3 text: in configuration 1 "An earlier experiment which compared four elevated
    radials to eight ... showed very little difference in |S21| (about + 0.2 dB)." The one
    measured RADIAL-COUNT comparison in the corpus (code review F13). Tolerance +/-0.15 dB.
C7  N6LF Part 3 Fig 2, measured |S21| against the height of 4 radials and the base (T1 geometry,
    33.5 ft vertical, 4 x 33 ft): read from the figure by eye (+/-0.1 dB) 0.5 ft 5.0 dB, 1.0 ft
    5.2 dB, 4.0 ft 5.9 dB (the text confirms +5.9). The one measured HEIGHT lever (F13):
    12 in - 6 in = +0.2 dB, 48 in - 6 in = +0.9 dB. Tolerance +/-0.15 dB (plus the reading).
C8  N6LF QEX Nov/Dec 2009 Part 6 (research/sources/n6lf-qex-2009-novdec-part6.txt), elevated
    configuration C8: four 1/4-wave radials for the band in use (Table 1: 33 / 16.8 / 11.3 / 8.4 ft,
    "AWG no. 18 stranded, insulated wire"), SteppIR III vertical resonated by its height (Table 7:
    403 / 208 / 142 / 104 in, which includes "approximately another 12 inches of wire"), base 6 ft
    ("I had to place the base of the antenna only 6 feet above ground"), Table 8 R at resonance
    43.0 / 33.9 / 31.4 / 24.5 ohm at 7.2 / 14.2 / 21.2 / 28.5 MHz. The ONLY N6LF measurement in the
    corpus above 48 in (search: docs/audit/2026-10-19-sweep-hygiene.md section 3). NOT a calibration:
    the radial slope is unstated ("I could only lower the outer ends of the radials a small amount"),
    the soil was not measured at the time ("mid-summer ... The soil will have dried out
    considerably"), and the tape's equivalent radius is not given. The geometry is BRACKETED (radial
    tips at 6 / 5 / 4 ft; N6LF soil 0.015/30 (Part 2) and 0.02/30 (Part 4) and avg 0.005/13 as the
    dry case; 6 mm uniform conductor, 3 and 12 mm as a radius check) and recorded as a bracket
    (verdict BRACKET), never as PASS/FAIL. Run alone: --only C8.
C2  The owner's reading on 20 m, if taken. OPTIONAL, not a gate. Predictions with the
    eps_r 3.0-4.5 and good/avg/poor spread; measured column NULL until entered.
"""
import argparse
import math
import multiprocessing as mp
import os
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import numpy as np

import models as M
import store as S

F_N6LF = 7.2
SOIL_N6LF = (0.015, 30.0)
VERT = "uniform25.4"          # 1 in diameter aluminium
C3_TOL, C4_TOL = 0.10, 0.15


def n6lf(vert_ft, rad_ft, base_in, rise_to_in=None, base_uH=0.0, insul=None, seg=0.5, soil=SOIL_N6LF,
         tip_in=None, n=4):
    return M.Antenna(F_N6LF, n, base_in / 12, rad_ft, tip_ft=None if tip_in is None else tip_in / 12,
                     whip_ft=vert_ft, whip=VERT, insul=insul,
                     soil=soil, seg_ft=seg, base_uH=base_uH,
                     rise_to_ft=None if rise_to_in is None else rise_to_in / 12)


def g8(a):
    """AGT-corrected and raw mean-over-azimuth gain at 8 deg, Z, AGT."""
    r = M.solve(a)
    agt = M.agt(a)
    raw = 10 * math.log10((10 ** (r["G"][8] / 10)).mean())
    return {"Z": r["Z"], "agt": agt, "g8_raw": raw, "g8": raw - 10 * math.log10(agt)}


def c3_c4(insul=None, seg=0.5, log=print):
    out = {}
    meas = {"T1 6 in": (43, 6.4), "T1 12 in": (40.6, 0.08), "T1 48 in": (34.8, -9.7),
            "T4 cfg 1": (39, 6.3), "T4 cfg 2 (3 in)": (36, 6.2), "T4 cfg 2 (6 in)": (36, 6.2),
            "T4 cfg 3 (3 in)": (29, -11), "T4 cfg 3 (6 in)": (29, -11),
            "T4 cfg 4": (39, 0.9), "T4 cfg 1, 8 radials": (None, None)}
    geo = {"T1 6 in": n6lf(33.5, 33, 6, insul=insul, seg=seg),
           "T1 12 in": n6lf(33.5, 33, 12, insul=insul, seg=seg),
           "T1 48 in": n6lf(33.5, 33, 48, insul=insul, seg=seg),
           "T4 cfg 1": n6lf(34, 35, 48, insul=insul, seg=seg),
           "T4 cfg 2 (3 in)": n6lf(34, 35, 3, tip_in=48, insul=insul, seg=seg),       # straight slope
           "T4 cfg 2 (6 in)": n6lf(34, 35, 6, tip_in=48, insul=insul, seg=seg),
           "T4 cfg 3 (3 in)": n6lf(34, 35, 3, rise_to_in=48, insul=insul, seg=seg),   # gullwing
           "T4 cfg 3 (6 in)": n6lf(34, 35, 6, rise_to_in=48, insul=insul, seg=seg),
           "T4 cfg 4": n6lf(34, 17.5, 48, base_uH=2.2, insul=insul, seg=seg),
           "T4 cfg 1, 8 radials": n6lf(34, 35, 48, insul=insul, seg=seg, n=8)}
    for k, a in geo.items():
        r = g8(a)
        r["meas"] = None if meas[k][0] is None else complex(*meas[k])
        out[k] = r
    return out


def c2_point(args):
    """(label, n, eps_r, soil_name, seg[, choke R]) -> f at X=0, R, R x AGT, 2:1 edges at the feed.
    Central model as in the grid: the coax shield in the model with the K9YC Table 2 R_S choke."""
    label, n, er, soil, seg = args[:5]
    ch = args[5] if len(args) > 5 else "k9yc"
    end = args[6] if len(args) > 6 else "ground"
    a = M.Antenna(14.0, n, 5.0, 16 + 9.5 / 12, whip_ft=17 + 7 / 12, insul=(M.UL1015[0], er),
                  radial_r=M.R_UL1015, soil=M.SOILS[soil], seg_ft=seg, coax_choke=M.choke_z(14.1, ch),
                  radio_end=end)
    xf = lambda f: M.zin(replace(a, f_mhz=f)).imag
    lo, hi = 12.5, 16.0
    fs = np.linspace(lo, hi, 15)
    xs = [xf(f) for f in fs]
    f0 = None
    for i in range(len(fs) - 1):
        if xs[i] < 0 <= xs[i + 1]:
            f0 = M.root_bracketed(xf, fs[i], fs[i + 1], xs[i], xs[i + 1], xtol=1e-5)
            break
    if f0 is None:
        return args, None
    a0 = replace(a, f_mhz=f0)
    z0 = M.zin(a0)
    agt = M.agt(a0, M.solve(a0, pattern=False).get("shield_frac"))      # rule v3: the twin line at this share
    swr = lambda f: M.swr(complex(M.zin(replace(a, f_mhz=f)).real * agt, M.zin(replace(a, f_mhz=f)).imag)) - 2.0
    edges = []
    for lo_, hi_ in ((f0 * 0.85, f0), (f0, f0 * 1.15)):
        v_lo, v_hi = swr(lo_), swr(hi_)
        edges.append(M.root_bracketed(swr, lo_, hi_, v_lo, v_hi, xtol=1e-5) if (v_lo < 0) != (v_hi < 0) else None)
    return args, {"f0": f0, "R": z0.real, "agt": agt, "R_corr": z0.real * agt,
                  "swr_min": M.swr(complex(z0.real * agt, 0)), "f_lo": edges[0], "f_hi": edges[1]}


# C8: N6LF Part 6 configuration C8, base 6 ft. f -> (radial ft, measured R ohm, vertical in)
C8_MEAS = {7.2: (33.0, 43.0, 403), 14.2: (16.8, 33.9, 208), 21.2: (11.3, 31.4, 142), 28.5: (8.4, 24.5, 104)}
C8_SOILS = {"N6LF 0.015/30": (0.015, 30.0), "N6LF 0.02/30": (0.02, 30.0), "avg 0.005/13 (dry case)": (0.005, 13.0)}
C8_TIPS = (None, 5.0, 4.0)          # radial tips: flat at 6 ft, 5 ft, 4 ft ("lowered ... a small amount")
C8_BASE_FT = 6.0


def c8_point(args):
    """(f, tip_ft, soil label, conductor dia mm, seg ft) -> resonant height, R, AGT, R x AGT.
    Bare #18 radials (insulation unspecified, as C3's base case); vertical a uniform conductor
    resonated by its length (root on X, |R| < 500, like the engine's whip solver, but not capped
    at 25 ft: the 7.2 MHz vertical is 33.6 ft)."""
    f, tip, soil, dia, seg = args
    rad, _, _ = C8_MEAS[f]
    lam = M.LAMBDA_FT / f
    a = M.Antenna(f, 4, C8_BASE_FT, rad, tip_ft=tip, whip=f"uniform{dia}", insul=None, radial_r=M.R18,
                  soil=C8_SOILS[soil], seg_ft=seg)
    xf = lambda w: M.zin(replace(a, whip_ft=w)).imag
    ws = np.linspace(0.20 * lam, 0.30 * lam, 9)
    xs = [xf(w) for w in ws]
    w0 = None
    for i in range(len(ws) - 1):
        if xs[i] < 0 <= xs[i + 1]:
            w0 = M.root_bracketed(xf, ws[i], ws[i + 1], xs[i], xs[i + 1], xtol=1e-3)
            break
    if w0 is None:
        return args, None
    a0 = replace(a, whip_ft=w0)
    z = M.zin(a0)
    if abs(z.real) >= 500:
        return args, None
    agt = M.agt(a0)
    return args, {"whip_in": 12 * w0, "R": z.real, "agt": agt, "R_corr": z.real * agt}


def c8(con, workers=22, log=print):
    jobs = [(f, t, s, 6, seg) for f in C8_MEAS for t in C8_TIPS for s in C8_SOILS for seg in (0.5, 0.25)]
    jobs += [(f, None, "N6LF 0.015/30", d, 0.5) for f in C8_MEAS for d in (3, 12)]
    with mp.Pool(min(workers, len(jobs))) as pool:
        out = dict(pool.map(c8_point, jobs))
    con.execute("DELETE FROM calibration WHERE id='C8'")
    log(f"\nC8 -- N6LF QEX Nov/Dec 2009 Part 6, cfg C8, base {C8_BASE_FT:g} ft, 4 x 1/4-wave bare #18, "
        "6 mm vertical; R x AGT against Table 8 (BRACKET: the radial slope is unstated)")
    for f, (rad, Rm, h_in) in C8_MEAS.items():
        for t in C8_TIPS:
            for s in C8_SOILS:
                v, v2 = out[(f, t, s, 6, 0.5)], out[(f, t, s, 6, 0.25)]
                tip = "flat at 6 ft" if t is None else f"tips {t:g} ft"
                if v is None or v2 is None:
                    log(f"  {f:5} MHz {tip:<13} {s:<24} NO ROOT")
                    continue
                err = 100 * (v["R_corr"] / Rm - 1)
                dseg = 100 * (v2["R_corr"] / v["R_corr"] - 1)
                log(f"  {f:5} MHz {tip:<13} {s:<24} vertical {v['whip_in']:6.1f} in (Table 7: {h_in}) "
                    f"R x AGT {v['R_corr']:5.1f} (AGT {10 * math.log10(v['agt']):+.2f} dB; 0.25 ft {dseg:+.1f} %)"
                    f"  measured {Rm}  residual {err:+.1f} %")
                record(con, "C8", f"{f:g} MHz, {tip}", s, "R_ohm", v["R_corr"], v["R"], v2["R_corr"], "ohm",
                       "none: bracket (slope, soil, radius unstated)",
                       f"pred = R x AGT at 0.5 ft; pred_lo = raw R; pred_hi = R x AGT at 0.25 ft; AGT "
                       f"{10 * math.log10(v['agt']):+.2f} dB; resonant vertical {v['whip_in']:.1f} in vs "
                       f"Table 7 {h_in} in", "BRACKET", Rm)
        for d in (3, 12):
            v = out[(f, None, "N6LF 0.015/30", d, 0.5)]
            if v is not None:
                log(f"  {f:5} MHz flat, N6LF 0.015/30, {d} mm conductor: R x AGT {v['R_corr']:5.1f} "
                    f"({100 * (v['R_corr'] / Rm - 1):+.1f} %)")
                record(con, "C8", f"{f:g} MHz, flat at 6 ft, {d} mm vertical", "N6LF 0.015/30", "R_ohm",
                       v["R_corr"], v["R"], None, "ohm", "none: radius check", "conductor-radius check",
                       "BRACKET", Rm)
    return out


def record(con, cid, item, cond, qty, pred, lo, hi, units, tol, note, verdict=None, measured=None):
    con.execute("INSERT INTO calibration(id, item, condition, quantity, predicted, pred_lo, pred_hi, measured,"
                " units, tolerance, verdict, note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(id, item, condition, quantity) DO UPDATE SET predicted=excluded.predicted, "
                "pred_lo=excluded.pred_lo, pred_hi=excluded.pred_hi, units=excluded.units, "
                "tolerance=excluded.tolerance, verdict=excluded.verdict, note=excluded.note",
                (cid, item, cond, qty, pred, lo, hi, measured, units, tol, verdict, note))
    con.commit()          # never hold the write lock across NEC runs (the runner shares the file)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", nargs=4, metavar=("ID", "ITEM", "QUANTITY", "VALUE"))
    ap.add_argument("--workers", type=int, default=22)
    ap.add_argument("--only", choices=["C8"], help="run one point without rewriting the others")
    a = ap.parse_args()
    con = S.connect()
    if a.record:
        cid, item, qty, val = a.record
        n = con.execute("UPDATE calibration SET measured=? WHERE id=? AND item=? AND quantity=? "
                        "AND condition='eps_r 3.5, avg'", (float(val), cid, item, qty)).rowcount
        con.commit()
        print(f"recorded {val} for {cid}/{item}/{qty} ({n} row)")
        return
    from runner import pin_or_die
    print(f"PyNEC FIXED (canary {pin_or_die():.4f})")
    if a.only == "C8":
        c8(con, a.workers)
        return

    print("\nC3 / C4 -- N6LF QEX 3/2009, 7.2 MHz, 0.015/30, engine builder, seg 0.5 ft")
    res = {}
    for lab, ins in (("bare #18", None), ("insulated (UL 1015 params)", M.UL1015)):
        r = c3_c4(ins)
        res[lab] = r
        print(f"\n  radials: {lab}")
        print(f"  {'config':<18}{'measured':>14}{'NEC':>16}{'R err':>8}{'AGT dB':>8}{'G8 raw':>8}{'G8 corr':>8}")
        for k, v in r.items():
            if v["meas"] is None:
                print(f"  {k:<18}{'(no Z published)':>14} {v['Z'].real:>8.1f}{v['Z'].imag:+6.1f}j{'':>8}"
                      f"{10 * math.log10(v['agt']):>+8.3f}{v['g8_raw']:>+8.2f}{v['g8']:>+8.2f}")
                continue
            err = v["Z"].real / v["meas"].real - 1
            print(f"  {k:<18}{v['meas'].real:>7.1f}{v['meas'].imag:+6.1f}j {v['Z'].real:>8.1f}{v['Z'].imag:+6.1f}j"
                  f"{100 * err:>+7.1f}%{10 * math.log10(v['agt']):>+8.3f}{v['g8_raw']:>+8.2f}{v['g8']:>+8.2f}")
            if k in ("T1 6 in", "T1 12 in", "T1 48 in", "T4 cfg 1", "T4 cfg 4"):
                record(con, "C3", k, lab, "R_ohm", v["Z"].real, None, None, "ohm", "+/-10%",
                       "N6LF QEX 3/2009 Table 1/4", "PASS" if abs(err) <= C3_TOL else "FAIL", v["meas"].real)
        b = r["T4 cfg 1"]["g8"]
        for cid, k, m in (("C4", "T4 cfg 2 (3 in)", -0.47), ("C4", "T4 cfg 2 (6 in)", -0.47),
                          ("C4", "T4 cfg 3 (3 in)", -0.65), ("C4", "T4 cfg 3 (6 in)", -0.65),
                          ("C4", "T4 cfg 4", -0.36), ("C6", "T4 cfg 1, 8 radials", +0.2)):
            d, draw = r[k]["g8"] - b, r[k]["g8_raw"] - r["T4 cfg 1"]["g8_raw"]
            ok = abs(d - m) <= C4_TOL
            okr = abs(draw - m) <= C4_TOL
            print(f"  {cid} {k} - cfg 1: AGT-corrected {d:+.2f} dB {'PASS' if ok else 'FAIL'}; raw {draw:+.2f} "
                  f"{'PASS' if okr else 'FAIL'}   measured {m:+.2f} (+/-{C4_TOL})")
            record(con, cid, k + " - cfg 1", lab, "dG_8deg_dB", d, draw, None, "dB", "+/-0.15 dB",
                   "predicted = AGT-corrected; pred_lo = RAW", f"corrected {'PASS' if ok else 'FAIL'}, raw "
                   f"{'PASS' if okr else 'FAIL'}", m)
        t1 = r
        for k, m in (("T1 12 in", 0.2), ("T1 48 in", 0.9)):
            d = t1[k]["g8"] - t1["T1 6 in"]["g8"]
            draw = t1[k]["g8_raw"] - t1["T1 6 in"]["g8_raw"]
            ok, okr = abs(d - m) <= C4_TOL, abs(draw - m) <= C4_TOL
            print(f"  C7 {k} - T1 6 in: AGT-corrected {d:+.2f} dB {'PASS' if ok else 'FAIL'}; raw {draw:+.2f} "
                  f"{'PASS' if okr else 'FAIL'}   measured {m:+.2f} (Fig 2, read by eye +/-0.1)")
            record(con, "C7", k + " - T1 6 in", lab, "dG_8deg_dB", d, draw, None, "dB", "+/-0.15 dB (+ reading)",
                   "predicted = AGT-corrected; pred_lo = RAW; measured read from N6LF Fig 2",
                   f"corrected {'PASS' if ok else 'FAIL'}, raw {'PASS' if okr else 'FAIL'}", m)
    # segmentation check on the C4 differences
    print("\n  C4 at seg 0.25 ft (bare):")
    r = c3_c4(None, seg=0.25)
    b = r["T4 cfg 1"]["g8"]
    for k in ("T4 cfg 2 (3 in)", "T4 cfg 2 (6 in)", "T4 cfg 3 (3 in)", "T4 cfg 3 (6 in)", "T4 cfg 4",
              "T4 cfg 1, 8 radials"):
        print(f"    {k} - cfg 1: corrected {r[k]['g8'] - b:+.2f}  raw {r[k]['g8_raw'] - r['T4 cfg 1']['g8_raw']:+.2f}"
              f"  R {r[k]['Z'].real:.1f} (cfg1 R {r['T4 cfg 1']['Z'].real:.1f})")

    print("\nC2 predictions (OPTIONAL owner reading, not a gate). UL 1015 radials 16 ft 9.5 in, flat at 5 ft;")
    print("stepped whip 17 ft 7 in; analyser AT the feedpoint, 50 ohm; 25 ft coax, K9YC choke, radio end grounded.")
    jobs = [(lab, n, er, s, 0.5) for lab, n in (("baseline", 2), ("one radial", 1))
            for er in (3.0, 3.5, 4.5) for s in ("good", "avg", "poor")]
    jobs += [("baseline", 2, 3.5, "avg", 0.25)]
    jobs += [("baseline", 2, 3.5, "avg", 0.5, None), ("baseline", 2, 3.5, "avg", 0.5, 1000.0),
             ("baseline", 2, 3.5, "avg", 0.5, 0.0), ("baseline", 2, 3.5, "avg", 0.5, "k9yc", "open"),
             ("baseline", 2, 3.5, "avg", 0.5, 0.0, "open")]
    with mp.Pool(min(a.workers, len(jobs))) as pool:
        out = dict(pool.map(c2_point, jobs))
    for lab in ("baseline", "one radial"):
        rows = {(k[2], k[3]): v for k, v in out.items() if k[0] == lab and k[4] == 0.5 and len(k) == 5 and v}
        print(f"\n  ({'a' if lab == 'baseline' else 'b'}) {lab}")
        print(f"  {'eps_r':>6}{'soil':>6}{'f(X=0) MHz':>12}{'R raw':>8}{'R x AGT':>9}{'2:1 lo':>9}{'2:1 hi':>9}")
        for (er, s), v in sorted(rows.items()):
            lo = f"{v['f_lo']:.3f}" if v["f_lo"] else "none"
            hi = f"{v['f_hi']:.3f}" if v["f_hi"] else "none"
            print(f"  {er:>6}{s:>6}{v['f0']:>12.3f}{v['R']:>8.1f}{v['R_corr']:>9.1f}{lo:>9}{hi:>9}")
        c = rows[(3.5, "avg")]
        for qty, key, units in (("f_X0_MHz", "f0", "MHz"), ("R_ohm", "R_corr", "ohm"),
                                ("swr2_lo_MHz", "f_lo", "MHz"), ("swr2_hi_MHz", "f_hi", "MHz")):
            vals = [v[key] for v in rows.values() if v[key]]
            record(con, "C2", lab, "eps_r 3.5, avg", qty, c[key], min(vals), max(vals), units,
                   "f 2%, R 10% (R high >15%: unmodelled loss)",
                   "pred_lo/hi: spread over eps_r 3.0-4.5 x good/avg/poor; R is R x AGT")
    s25 = out[("baseline", 2, 3.5, "avg", 0.25)]
    print(f"\n  segmentation: baseline eps_r 3.5 avg at seg 0.25 ft: f {s25['f0']:.3f} MHz, R x AGT {s25['R_corr']:.1f}")
    cen = out[("baseline", 2, 3.5, "avg", 0.5)]
    print("\n  (c) common-mode sensitivity, baseline eps_r 3.5 avg (25 ft coax down the support, along the ground,")
    print("      radio end grounded unless stated); central = K9YC choke, grounded:")
    con.execute("DELETE FROM calibration WHERE id='C2' AND item='coax/choke'")
    for lab2, key in (("ideal choke (no shield)", (None,)), ("R_S 1 kOhm choke", (1000.0,)), ("no choke", (0.0,)),
                      ("K9YC choke, radio end open", ("k9yc", "open")), ("no choke, radio end open", (0.0, "open"))):
        v = out[("baseline", 2, 3.5, "avg", 0.5) + key]
        if v:
            print(f"    {lab2:<28} f {v['f0']:.3f} MHz ({1000 * (v['f0'] - cen['f0']):+.0f} kHz vs central), "
                  f"R x AGT {v['R_corr']:.1f}")
            record(con, "C2", "coax/choke", lab2, "f_shift_kHz", 1000 * (v["f0"] - cen["f0"]), None, None, "kHz",
                   "a repeatable shift when the coax is moved = common-mode current",
                   f"model: shift from the central case (K9YC choke, grounded); R x AGT {v['R_corr']:.1f} ohm")
    con.commit()


if __name__ == "__main__":
    main()
