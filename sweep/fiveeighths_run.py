#!/usr/bin/env python3
"""Q-A1 / Q-A6 / Q-A3 for the 5/8 lambda on 12 and 10 m (plan item 2.3), into sweep/efhw_matrix.sqlite table f58.
Engine helpers only (models.build / solve / agt_parts; score.base_coil), the grid's own geometry: stepped whip at 0.625
lambda, UL 1015 radials 1.00 x sym (lengths read from the pass-8 configs), two flat at 5 ft and three flat at 12 ft,
K9YC choke, 25 ft coax; perfect ground (the AGT twin) and good / avg / poor; 0.5 / 0.25 / 0.125 ft. Q-A3: the flux
partition under the 5/8 lambda and the lambda/4 over the same radials, with NO coax in the model (the tool refuses a
grounded shield): a different model from the Q-A1 rows, which carry the K9YC choke and 25 ft of coax (review F9).
Base-coil reactance includes the coil's 1 pF self-capacitance (models.COIL_C_PF, ASSUMED).

    .venv/bin/python sweep/fiveeighths_run.py [workers]
"""
import json, math, os, sqlite3, sys, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import models as M
import score as SC

DB = os.path.join(HERE, "efhw_matrix.sqlite")
BANDS = {"10 m": 28.15, "12 m": 24.91}
# 1.00 x sym radial lengths from the pass-8 configs (code hash 275e002e): 10 m 229229 / 229531, 12 m 258106 / 258546;
# lambda/4 whips (X0) 229256 / 229543, 258119 / 258564
SYM = {("10 m", 2): 8.627138040423, ("10 m", 3): 8.65449695412414, ("12 m", 2): 9.75839946291419, ("12 m", 3): 9.79041379898622}
QW = {("10 m", 2): 8.638, ("10 m", 3): 8.568, ("12 m", 2): 9.770, ("12 m", 3): 9.701}
GEOMS = {"2 x sym flat at 5 ft": (2, 5.0), "3 x sym flat at 12 ft": (3, 12.0)}


F58_FILES = ("sweep/fiveeighths_run.py", "sweep/models.py", "sweep/score.py", "tools/flux_partition.py")


def code_hash():
    """F12: the f58 table's own hash, over every file that produces it."""
    import hashlib
    h = hashlib.sha256()
    for f in F58_FILES:
        with open(os.path.join(os.path.dirname(HERE), f), "rb") as fh:
            h.update(f.encode())
            h.update(fh.read())
    return h.hexdigest()[:16]


def ant(band, geom, soil, seg, whip_ft=None, choke="k9yc"):
    n, feed = GEOMS[geom]
    f = BANDS[band]
    return M.Antenna(f, n, feed, SYM[(band, n)], whip_ft=whip_ft or 0.625 * M.LAMBDA_FT / f, insul=(M.UL1015[0], 3.5),
                     radial_r=M.R_UL1015, soil=None if soil == "pg" else M.SOILS[soil], seg_ft=seg,
                     coax_choke=M.choke_z(f, choke), coax_ft=25.0)


def whip_currents(a):
    c, info = M.build(a)
    c.xq_card(0)
    sc = c.get_structure_currents(0)
    lam = M.C0 / a.f_mhz
    I = np.array(sc.get_current()); tags = np.array(sc.get_current_segment_tag())
    z = np.array(sc.get_current_segment_center_z()) * lam
    nw = len(M.whip_sections(a.whip_ft, a.whip, a.seg_ft))
    m = (tags >= 1) & (tags <= nw)
    zz = (z[m] - a.feed_ft * M.FT) / M.FT; ii = np.abs(I[m]) / abs(I[0])
    o = np.argsort(zz); zz, ii = zz[o], ii[o]
    k = int(np.argmin(np.where((zz < 0.85 * a.whip_ft) & (zz > 1.0), ii, np.inf)))
    km = k + int(np.argmax(ii[k:]))
    return dict(z_min_ft=float(zz[k]), I_min=float(ii[k]), z_max_ft=float(zz[km]), I_max=float(ii[km]))


def qa1(args):
    band, geom, soil, seg = args
    a = ant(band, geom, soil, seg)
    r = M.solve(a, pattern=True)
    ap = M.agt_parts(a, r.get("shield_frac"))
    agt = ap["agt"]; adb = 10 * math.log10(agt)
    zc = complex(r["Z"].real * agt, r["Z"].imag)
    out = dict(kind="qa1", band=band, geom=geom, soil=soil, seg=seg, R=r["Z"].real, X=r["Z"].imag, agt=agt, agt_dB=adb,
               R_corr=zc.real, Ga=10 * math.log10(r["sky"]) - adb)
    for lo, hi, nm in ((5, 20, "dx"), (20, 45, "reg")):
        w, mean, _, _ = M.window(r["G"], lo, hi)
        out[nm + "_mean"], out[nm + "_worst"] = mean - adb, w - adb
    gm = 10 * np.log10((10 ** (r["G"] / 10)).mean(axis=1)) - adb
    k = 30 + int(np.argmax(gm[30:]))
    out["hi_lobe_el"], out["hi_lobe_dBi"] = k, float(gm[k])
    out.update(whip_currents(a))
    coil = {}
    for q in SC.Q_SCENARIOS:
        L, rc = SC.base_coil(BANDS[band], zc.imag, q, R_ant=zc.real)
        coil[str(int(q))] = dict(L_uH=L, X_L=M.coil_z(BANDS[band], L, q).imag, R_c=rc,
                                 loss_dB=10 * math.log10((zc.real + rc) / zc.real),
                                 I_base=math.sqrt(100 / (zc.real + rc)),
                                 V_base_5W=math.sqrt(5 / (zc.real + rc)) * abs(zc), V_base_100W=math.sqrt(100 / (zc.real + rc)) * abs(zc))
    out["coil"] = coil
    out["agt_ok"] = abs(adb) <= 1.0
    return out


def qa3(args):
    import tools.flux_partition as FP
    band, geom, whip, soil, seg = args
    n, feed = GEOMS[geom]
    a = ant(band, geom, soil, seg, whip_ft=(None if whip == "5/8" else QW[(band, n)]), choke=None)
    p = FP.partition(FP.sweep_model(a), soil, enforce=False)
    return dict(kind="qa3", band=band, geom=geom, whip=whip, soil=soil, seg=seg, AGT=p["AGT"], residual=p["residual"],
                sky=p["sky_agt"], annuli=p["flux_annuli_agt"], Z=p["Z_in"])


def _key(kind, band, geom, soil, seg, whip=None):
    d = {"kind": kind, "band": band, "geom": geom, "soil": soil, "seg": seg}
    if whip is not None:
        d["whip"] = whip
    return json.dumps(d, sort_keys=True)


def _job(j):
    return j, (qa1 if j[0] == "qa1" else qa3)(j[1])


def main():
    """Each row is stored as it finishes; a row already stored under this code hash is not run again."""
    from runner import pin_or_die
    import limit
    pin_or_die()
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("SWEEP_WORKERS", 16))
    j1 = [("qa1", (b, g, s, sg)) for b in BANDS for g in GEOMS for s in ("pg", "good", "avg", "poor") for sg in (0.5, 0.25, 0.125)]
    j3 = [("qa3", (b, g, w, s, sg)) for b in BANDS for g in GEOMS for w in ("5/8", "1/4") for s in ("good", "avg", "poor") for sg in (0.5, 0.25)]
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS f58(id INTEGER PRIMARY KEY, kind TEXT, key TEXT UNIQUE, out_json TEXT, code_hash TEXT)")
    ch = code_hash()
    have = {k for (k,) in con.execute("SELECT key FROM f58 WHERE code_hash=?", (ch,))}
    keyof = lambda j: _key(j[0], *j[1][:2], *((j[1][2], j[1][3]) if j[0] == "qa1" else (j[1][3], j[1][4], j[1][2])))
    todo = limit.limited([j for j in j1 + j3 if keyof(j) not in have])
    print(f"5/8 lambda rows: {len(j1) + len(j3)} jobs, {len(have)} stored, {len(todo)} to run on {nw} workers", flush=True)
    with mp.Pool(nw) as pool:
        for k, (j, r) in enumerate(pool.imap_unordered(_job, todo), 1):
            con.execute("INSERT OR REPLACE INTO f58(kind, key, out_json, code_hash) VALUES (?,?,?,?)", (r["kind"], keyof(j), json.dumps(r, default=float), ch))
            con.commit()
            if k % 8 == 0 or k == len(todo):
                print(f"  {k}/{len(todo)}", flush=True)
    print(len(todo), "5/8 lambda rows stored")


if __name__ == "__main__":
    main()
