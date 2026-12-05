#!/usr/bin/env python3
"""Invariants of the EFHW builder (sweep/efhw_models.py). Each test exists to catch one defect;
sweep/tests/prove_efhw_bites.py re-introduces each defect in memory and requires
the test to FAIL (recurring-mistakes, "guards must be able to fail").

    .venv/bin/python -m unittest sweep/tests/test_efhw.py -v
"""
import math
import os
import sys
import unittest
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SWEEP = os.path.dirname(HERE)
sys.path.insert(0, SWEEP)

import efhw_models as E    # noqa: E402
import models as M         # noqa: E402

FT = M.FT
SHAPES = [
    dict(shape="sloper_low", feed_ft=5.0, end_ft=29.0),
    dict(shape="sloper_high", feed_ft=29.0, end_ft=5.0),
    dict(shape="invL", feed_ft=5.0, top_ft=29.0, end_ft=29.0),
    dict(shape="invL", feed_ft=5.0, top_ft=29.0, end_ft=15.0),
    dict(shape="invV", feed_ft=5.0, top_ft=29.0, end_ft=0.5),
    dict(shape="horiz", feed_ft=25.0, top_ft=25.0, end_ft=25.0),
    dict(shape="horiz", feed_ft=10.0, top_ft=10.0, end_ft=10.0),
    dict(shape="vert", feed_ft=2.575, wire_ft=26.425),
]
RETS = [dict(ret="R1"), dict(ret="R2", choke_at_ft=10.0), dict(ret="R3"), dict(ret="R4"), dict(ret="R5"),
        dict(ret="R6", choke_at_ft=5.0), dict(ret="R6", choke_at_ft=10.0), dict(ret="R6", choke_at_ft=20.0)]


def cases(bands=("40 m", "10 m"), segs=(0.5, 0.25), cps=((13.0, "ground"), (13.0, "hang"))):
    for b in bands:
        for s in SHAPES:
            for r in RETS:
                for sg in segs:
                    for cp, route in cps:
                        yield E.EFHW(E.BANDS[b], seg_ft=sg, cp_ft=cp, cp_route=route, choke_rs=5000.0, **s, **r)


def wlen(w):
    return float(np.linalg.norm(np.subtract(w["p2"], w["p1"])))


class TestGeometry(unittest.TestCase):
    def test_wire_counts_and_lengths(self):
        refused = 0
        for e in cases():
            try:
                W, info = E.geometry(e)
            except E.PlacementError:
                refused += 1
                continue
            rad = sum(wlen(w) for w in W if w["role"] == "rad")
            self.assertAlmostEqual(rad / FT, e.wire_ft, places=6, msg=f"radiator length {e}")
            cp = sum(wlen(w) for w in W if w["role"] == "cp")
            self.assertAlmostEqual(cp / FT, e.cp_ft if e.has_cp else 0.0, places=6, msg=f"counterpoise {e}")
            sh = sum(wlen(w) for w in W if w["role"].startswith("sh_") or w["role"] == "choke")
            self.assertAlmostEqual(sh / FT, e.coax_ft, places=6, msg=f"shield length (B1: always coax_ft) {e}")
            n_choke = sum(w["role"] == "choke" for w in W)
            self.assertEqual(n_choke, 0 if e.ret in ("R3", "R4") else 1, msg=e)
            self.assertEqual(W[0]["tag"], 1)
            self.assertIn(W[0]["role"], ("rad", "box"))
        self.assertLess(refused, 40)

    def test_coax_axis_is_monotonic(self):
        # B1: for every feed height the shield grows with coax_ft; a high feed hangs the short coax (COAX-SHORT)
        for s in SHAPES:
            L, fl = [], []
            for cx in (15.0, 25.0, 35.0, 50.0):
                e = E.EFHW(E.BANDS["40 m"], ret="R4", coax_ft=cx, **s)
                W, info = E.geometry(e)
                L.append(info["shield_len_m"] / FT)
                fl.append("COAX-SHORT" in info["flags"])
            self.assertEqual(L, sorted(L), msg=f"shield length not monotonic in coax_ft: {L} {s}")
            self.assertEqual(len(set(L)), len(L), msg=f"two coax lengths gave one shield: {L} {s}")
            for cx, ln, f in zip((15.0, 25.0, 35.0, 50.0), L, fl):
                self.assertAlmostEqual(ln, cx, places=6)
                self.assertEqual(f, cx * FT < E.STUB_M + (s["feed_ft"] - 0.5) * FT + 0.5 * FT + E.MIN_RUN_M, msg=s)

    def test_counterpoise_default_is_the_thin_wire(self):
        # revised decision (f): the as-built row is the #16 wire; the shield-radius variant only on request
        self.assertEqual(E.EFHW(E.BANDS["40 m"]).cp_r, E.R16)
        W, _ = E.geometry(E.EFHW(E.BANDS["40 m"], ret="R1", cp_ft=13.0))
        self.assertTrue(all(abs(w["r"] - E.R16) < 1e-12 for w in W if w["role"] == "cp"))

    def test_cp_short_routes_are_one_row(self):
        # B4: a counterpoise no longer than its drop is one model, whatever the route
        for fh, cp in ((5.0, 2.0), (25.0, 13.0), (29.0, 7.0)):
            a = E.EFHW(E.BANDS["10 m"], "sloper_high" if fh > 5 else "sloper_low", feed_ft=fh, end_ft=5.0 if fh > 5 else 29.0,
                       ret="R1", cp_ft=cp, cp_route="hang")
            b = replace(a, cp_route="ground")
            self.assertEqual(E.describe(a), E.describe(b))
        a = E.EFHW(E.BANDS["40 m"], ret="R1", cp_ft=13.0, cp_route="hang")
        self.assertNotEqual(E.describe(a), E.describe(replace(a, cp_route="ground")))

    def test_source_gap_is_fixed_and_graded(self):
        # D3: the source segment is gap_m at every grid; its neighbours step at most 2:1
        for sg in (0.5, 0.25, 0.125, 0.0625):
            for feed in ("P1", "P3"):
                W, _ = E.geometry(E.EFHW(E.BANDS["10 m"], seg_ft=sg, feed=feed))
                self.assertAlmostEqual(wlen(W[0]), E.GAP_M, places=9, msg=(sg, feed))
                rad = sorted([w for w in W if w["role"] == "rad"][:8], key=lambda w: float(np.linalg.norm(w["p1"])))
                segl = [wlen(w) / w["ns"] for w in rad]
                for x, y in zip(segl, segl[1:]):
                    self.assertLessEqual(max(x, y) / min(x, y), 2.0 + 1e-6, msg=(sg, feed, segl))

    def test_no_wire_below_half_foot(self):
        for e in cases():
            W, _ = E.geometry(e)
            for w in W:
                if w["role"] == "sh_end":          # the grounded radio-end drop, by design
                    continue
                zmin = min(w["p1"][2], w["p2"][2])
                self.assertGreaterEqual(zmin / FT, 0.5 - 1e-9, msg=f"{w['role']} at {zmin / FT:.3f} ft in {e}")

    def test_choke_never_beside_a_bend_junction_or_step(self):
        for e in cases(bands=("40 m", "20 m", "10 m"), segs=(0.5, 0.25, 0.125), cps=((13.0, "ground"),)):
            W, info = E.geometry(e)
            ch = [w for w in W if w["role"] == "choke"]
            if not ch:
                continue
            c = ch[0]
            self.assertEqual(c["ns"], 1)
            d = wlen(c)
            u = (np.asarray(c["p2"]) - c["p1"]) / d
            ends = {}
            for w in W:
                for p in (w["p1"], w["p2"]):
                    ends.setdefault(tuple(np.round(p, 7)), []).append(w)
            # walk two segments away on each side: each must be collinear, same radius, length within 10 %
            for start, sign in ((c["p1"], -1), (c["p2"], +1)):
                p, steps = np.asarray(start, float), 0
                prev = c
                while steps < 2:
                    nb = [w for w in ends[tuple(np.round(p, 7))] if w is not prev]
                    self.assertEqual(len(nb), 1, msg=f"choke within {steps} segment(s) of a junction or an end: {e}")
                    w = nb[0]
                    v = (np.asarray(w["p2"]) - w["p1"]) / wlen(w)
                    self.assertGreater(abs(float(v @ u)), 1 - 1e-9, msg=f"choke within {steps} segment(s) of a bend: {e}")
                    self.assertAlmostEqual(w["r"], c["r"], msg=f"radius step beside the choke: {e}")
                    seg = wlen(w) / w["ns"]
                    if steps == 0:
                        self.assertLess(abs(seg / d - 1), E.NEIGHBOUR_TOL + 1e-9, msg=f"length step beside the choke: {e}")
                    steps += w["ns"]
                    far = w["p1"] if np.allclose(w["p2"], p) else w["p2"]
                    p, prev = np.asarray(far, float), w

    def test_placement_refuses_a_choke_beside_a_bend(self):
        # one segment into a run (a bend behind it): place_choke must refuse, never place it there
        with self.assertRaises(E.PlacementError):
            E.place_choke(6.0, 0.15, 0.5 * FT, M.RG400_SHIELD_R)
        # a request 0.14 ft past the stub's corner is moved to the clearance, and the row says so
        e = E.EFHW(E.BANDS["40 m"], "sloper_low", end_ft=29.0, ret="R6", choke_at_ft=2.6, choke_rs=5000.0)
        W, info = E.geometry(e)
        self.assertTrue(any(f.startswith("CHOKE-MOVED") for f in info["flags"]))
        self.assertAlmostEqual(info["choke_s_m"], E.STUB_M + E.CHOKE_CLEAR_M, places=6)


class TestRowOutputs(unittest.TestCase):
    E40 = E.EFHW(E.BANDS["40 m"], "invV", feed_ft=5.0, top_ft=29.0, end_ft=0.5, ret="R1", choke_rs=5000.0, seg_ft=0.25)

    def test_100W_identity(self):
        # the gap probe the review's mutant found: run_row's scale must deliver 100 W to the antenna side
        r = E.run_row(self.E40)
        self.assertAlmostEqual(r["I_feed_A"] ** 2 * r["R_corr"], 100.0, places=6)
        self.assertAlmostEqual(r["V_feed"], r["I_feed_A"] * math.hypot(r["R_corr"], r["X"]), places=6)

    def test_end_potentials_against_the_source(self):
        # B2: radiator-end minus counterpoise potential (side path, counterpoise 0.3 m from J) against the source voltage
        r = E.run_row(self.E40)
        self.assertGreater(r["V_near_minus_cp"] / r["V_feed"], 0.85)
        self.assertLess(r["V_near_minus_cp"] / r["V_feed"], 1.15)          # the stated +-15 % (vcheck_rev.txt)
        self.assertGreater(r["V_far_soil"] / r["V_near_soil"], 0.85)     # the lambda/2's two ends alike
        self.assertLess(r["V_far_soil"] / r["V_near_soil"], 1.15)
        self.assertAlmostEqual((r["cp_re"] or 0) + r["sh_re"], 1.0, delta=0.03)   # KCL at J

    def test_agt_acceptance_rejects_a_resonant_twin(self):
        # B3: 40 m R3 with a 13 ft counterpoise along the ground: the perfect-ground twin sits on a parallel resonance
        r = E.run_row(E.EFHW(E.BANDS["40 m"], "sloper_low", end_ft=29.0, ret="R3", cp_ft=13.0, cp_route="ground"))
        self.assertIn("NO-AGT", r["flags"])
        self.assertLess(r["twin_G_ratio"], E.G_RATIO[0])
        ok = E.run_row(E.EFHW(E.BANDS["40 m"], "sloper_low", end_ft=29.0, ret="R1", choke_rs=5000.0))
        self.assertNotIn("NO-AGT", ok["flags"])


class TestConvergenceFlags(unittest.TestCase):
    def test_not_conv_reads_every_quantity(self):
        # B5: converged gains but a shield share moving 10 % per halving must be flagged
        sys.path.insert(0, SWEEP)
        import efhw_run as R
        base = dict(Ga_dBi=-6.0, dx_mean=-2.0, reg_mean=-3.0, cp_re=0.6, sh_re=0.40, choke_W=5.0, V_near_soil=700.0,
                    V_far_soil=700.0)
        rows = {0.5: dict(base), 0.25: dict(base, sh_re=0.44, Ga_dBi=-5.99), 0.125: dict(base, sh_re=0.484, Ga_dBi=-5.985)}
        f = R.conv_flags(rows)
        self.assertIn("NOT-CONV:sh_re", f)
        self.assertNotIn("NOT-CONV:Ga_dBi", f)
        slow = {0.5: dict(base), 0.25: dict(base, Ga_dBi=-6.045), 0.125: dict(base, Ga_dBi=-6.085)}
        self.assertIn("NOT-CONV:Ga_dBi", R.conv_flags(slow))           # 0.045 then 0.040: not shrinking by half


class TestAGTTwin(unittest.TestCase):
    def test_twin_is_perfect_ground_and_keeps_only_the_choke(self):
        e = E.EFHW(E.BANDS["20 m"], "sloper_low", end_ft=29.0, ret="R1", choke_rs=5000.0, soil=M.SOILS["poor"])
        t = e.perfect_lossless()
        self.assertIsNone(t.soil)
        self.assertEqual(t.choke_imp(), e.choke_imp())      # the choke keeps its REAL impedance
        r = E.run_nec(t)
        T, c = E.agt_twin(e)
        self.assertAlmostEqual(T, r["sky"] + r["choke_frac"], places=9)
        # lossless twin with no lossy load: the energy budget is the pattern alone and near 1
        T4, c4 = E.agt_twin(replace(e, ret="R4"))
        self.assertIsNone(c4)
        self.assertLess(abs(10 * math.log10(T4)), 0.5)
        # the real-soil run differs (soil loss), so the twin really is a different ground
        self.assertLess(E.run_nec(e)["sky"], 0.9 * r["sky"])


# ------------------------------------------------------------------ the report's rules (sweep/efhw_report.py), on a
# synthetic database: no NEC, no sweep/efhw_matrix.sqlite
def _row(**kw):
    o = dict(Ga_dBi=-6.0, dx_mean=-2.0, dx_best=-1.5, reg_mean=-3.0, reg_best=-2.5, cp_re=0.6, sh_re=0.4, choke_W=10.0,
             V_near_soil=700.0, V_far_soil=600.0, V_feed=900.0, choke_Vcm=300.0, I_end_A=0.04, I_choke_A=0.1, agt=0.9,
             agt_dB=10 * math.log10(0.9), agt_reject=None, agt_line=None, agt_stake=None, flags=[], R=60.0, X=40.0, circ=1.0)
    o.update(kw)
    return o


def _twin(res, corr=0.0, tot=None):
    tot = (1 - res) * 0.9 if tot is None else tot
    return dict(residual_agt=res, sky=0.4 * tot, flux_total=0.6 * tot, lumped=0.0, budget_sum=tot, Ga_agt_dBi=-5.0,
                Ga_budget_dBi=-5.0 + corr, tol=0.02, flux_annuli_budget={"0-0.125": 0.1, "0.125-0.5": 0.3, ">0.5": 0.2},
                choke_frac_budget=0.0)


def _data(rows, fx):
    import json
    import sqlite3
    import efhw_report as RP
    import efhw_run as R
    con = sqlite3.connect(":memory:")
    con.executescript(R.SCHEMA)
    for lab, by in rows.items():
        for seg, o in by.items():
            con.execute("insert into run(key, label, seg_ft, out_json, status) values (?,?,?,?,'ok')", (f"{lab}@{seg}", lab, seg, json.dumps(o)))
    for lab, o in fx.items():
        con.execute("insert into flux(key, label, out_json, status) values (?,?,?,'ok')", (lab, lab + " | open", json.dumps(o)))
    return RP.Data(con)


def _lab(band="10 m", ret="R4", soil="avg", geom="g"):
    return f"M | {band} | {geom} | {ret} | coax 25 | {soil}"


class TestReportRules(unittest.TestCase):
    """Each test guards one rule of the report generator (review F1, F4, F8, F11, F13, F15, F5)."""

    def test_budget_correction_rules(self):
        import efhw_run as R
        self.assertIsNone(R.budget_correction(_row(), _twin(0.005, 0.3)))
        self.assertEqual(R.budget_correction(_row(), _twin(0.015, 0.3))[0], "agt")
        self.assertAlmostEqual(R.budget_correction(_row(), _twin(0.015, 0.3))[1], 0.3, places=9)
        k, c = R.budget_correction(_row(flags=["NO-AGT"]), _twin(0.005, tot=0.8))
        self.assertEqual(k, "raw")
        self.assertAlmostEqual(c, -10 * math.log10(0.8), places=9)

    def test_gain_rule(self):
        g = lambda o, t=None: (_data({_lab(): {0.25: o, 0.125: o}}, {_lab(): t} if t else {}), _lab())
        D, b = g(_row())
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -6.0)                       # no twin: AGT-corrected, BU
        self.assertIn("BU", D.flags(b))
        D, b = g(_row(), _twin(0.015, 0.3))
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -5.7)                       # 1-2 %: the twin's correction, BC
        self.assertIn("BC", D.flags(b))
        D, b = g(_row(), _twin(0.005, 0.3))
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -6.0)                       # within 1 %: no correction
        D, b = g(_row(), _twin(0.03, 0.3))
        self.assertIsNone(D.gain(b, "Ga_dBi"))                                  # F1: above 2 %, n/q and BF with r
        self.assertIn("BF +3.0 %", D.flags(b))
        D, b = g(_row(agt_reject="x", flags=["NO-AGT"]), _twin(0.012, tot=0.8))
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -6.0 + 10 * math.log10(0.9) - 10 * math.log10(0.8))
        D, b = g(_row(agt_reject="x", flags=["NO-AGT"]))
        self.assertIsNone(D.gain(b, "Ga_dBi"))                                  # NO-AGT, no twin: n/q
        D, b = g(_row(agt_line=False, agt_stake=10 ** 0.06 - 1, flags=["AGT-FALLBACK +-0.60 dB"]))
        self.assertIsNone(D.gain(b, "Ga_dBi"))                                  # F4: stake above the limit
        self.assertIsNone(D.val(b, "choke_W"))
        self.assertIn("FB±0.60", D.flags(b))
        D, b = g(_row(agt_line=False, agt_stake=10 ** 0.03 - 1, flags=["AGT-FALLBACK +-0.30 dB"]))
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -6.0)

    def test_noagt_scaling(self):
        # F13: a NO-AGT row's watts, currents and voltages follow the twin's budget sum, not the rejected AGT
        o = _row(agt_reject="x", flags=["NO-AGT"])
        D = _data({_lab(): {0.25: o, 0.125: o}}, {_lab(): _twin(0.01, tot=0.6)})
        self.assertAlmostEqual(D.val(_lab(), "choke_W"), 10.0 * 0.9 / 0.6)
        self.assertAlmostEqual(D.val(_lab(), "I_end_A"), 0.04 * math.sqrt(0.9 / 0.6))
        zf = complex(60.0 * 0.6, 40.0)
        self.assertAlmostEqual(D.val(_lab(), "V_feed"), math.sqrt(100 * abs(zf) ** 2 / zf.real))
        D = _data({_lab(): {0.25: o, 0.125: o}}, {})
        self.assertIsNone(D.val(_lab(), "choke_W"))

    def test_brackets_hold_their_central(self):
        # F8: P3 / EX 5 and the R5 second box model take the central's correction, so the central lies inside
        import efhw_report as RP
        b = _lab()
        rows = {b: {0.25: _row(), 0.125: _row()}, b + " | P3": {0.125: _row(Ga_dBi=-6.2)}, b + " | EX5": {0.125: _row(Ga_dBi=-5.9)}}
        D = _data(rows, {b: _twin(0.015, 0.5)})
        lo, hi = D.src_bracket(b, "Ga_dBi")
        self.assertAlmostEqual(lo, -5.7)
        self.assertAlmostEqual(hi, -5.4)
        self.assertTrue(lo <= D.gain(b, "Ga_dBi") <= hi)
        b5 = _lab(ret="R5 choke k9yc")
        D = _data({b5: {0.25: _row(), 0.125: _row()}, f"{b5} | {RP.VAR_R5}": {0.125: _row(Ga_dBi=-6.4)}}, {b5: _twin(0.015, 0.5)})
        self.assertEqual(tuple(round(x, 9) for x in D.box_bracket(b5, "Ga_dBi")), (-5.5, -5.9))

    def test_conv_drop_and_finer_grid(self):
        # the voltage a row does not quote is not counted against it; a NOT-CONV 40 m row prints its 0.25 ft grid (F15)
        b = _lab(band="40 m")
        rows = {b: {0.5: _row(flags=["V-NONQS-NEAR"]), 0.25: _row(V_near_soil=900.0, flags=["V-NONQS-NEAR"])}}
        D = _data(rows, {})
        self.assertEqual(D.nc(b), [])
        self.assertEqual(D.pgrid(b), 0.5)
        rows = {b: {0.5: _row(), 0.25: _row(V_near_soil=900.0, Ga_dBi=-6.3)}}
        D = _data(rows, {})
        self.assertEqual(D.nc(b), ["Ga_dBi", "V_near_soil"])
        self.assertEqual(D.pgrid(b), 0.25)
        self.assertAlmostEqual(D.gain(b, "Ga_dBi"), -6.3)
        self.assertIn("FG", D.flags(b))

    def test_table_shape(self):
        import efhw_report as RP
        ok = "<!-- GEN:split -->\n| a | b |\n|---|---|\n| 1 | 2 |\n<!-- /GEN:split -->"
        self.assertEqual(RP.table_shape_errors(ok), [])
        self.assertTrue(RP.table_shape_errors(ok.replace("| 1 | 2 |", "| 10 m | g | 2 |")))
        self.assertNotIn("|", RP.label_of(_lab()))

    def test_prose_rules(self):
        # F11: each hole the review found must fail; the allowed forms must pass
        import efhw_report as RP
        for line in ("a `3.8 dB` drop", "about four decibels", "a 58 m run", "x <!-- 12 --> y", "B6 dB", "one and two kilohms",
                     "the one-megohm choke", "it reads -7.55", "R1 is 13 ft long"):
            self.assertTrue(RP.prose_numbers(line), line)
        for line in ("on 10 m.", "R1 and R4 (D2).", "λ/4 and the 5/8 λ", "`sweep/efhw_report.py`", "plan item `2.4`", "Q-B0, F19, §5",
                     "2026-10-25", "the 5-20 window", "K9YC on #16 wire, NEC-2"):
            self.assertFalse(RP.prose_numbers(line), line)
        good = "".join(f"<!-- GEN:{n} -->\n<!-- /GEN:{n} -->\n" for n in RP.BLOCKS)
        self.assertEqual(RP.marker_errors(good), [])
        self.assertTrue(RP.marker_errors(good + "<!-- GEN:fake -->\n| 3.8 dB |\n<!-- /GEN:fake -->\n"))
        self.assertTrue(RP.marker_errors(good + "<!-- GEN:split -->\n<!-- /GEN:split -->\n"))

    def test_provenance_per_row(self):
        # F12: every row's code hash must be its producer's, and every producer file must match the manifest
        import json
        import sqlite3
        import efhw_provenance as PV
        import efhw_run as R
        P = PV.producers()
        con = sqlite3.connect(":memory:")
        con.executescript(R.SCHEMA)
        con.execute("CREATE TABLE f58(id INTEGER PRIMARY KEY, kind TEXT, key TEXT UNIQUE, out_json TEXT, code_hash TEXT)")
        self.assertTrue(PV.verify(con))                                          # no manifest: fails
        PV.record(con)
        ins = lambda k, lab, h: con.execute("insert into run(key, label, status, code_hash) values (?,?,'ok',?)", (k, lab, h))
        ins("a", _lab(), P["matrix"])
        ins("b", f"M | 17 m | {PV.EXTRA_GEOM} | R4 | coax 25 | avg", P["extra"])
        con.execute("insert into f58(kind, key, out_json, code_hash) values ('qa1', 'k', '{}', ?)", (P["f58"],))
        self.assertEqual(PV.verify(con), [])
        ins("c", f"M | 17 m | {PV.EXTRA_GEOM} | R1 | coax 25 | avg", P["matrix"])  # an extra row with the matrix hash
        self.assertTrue(PV.verify(con))
        con.execute("delete from run where key='c'")
        con.execute("update f58 set code_hash='0000'")
        self.assertTrue(PV.verify(con))
        con.execute("update f58 set code_hash=?", (P["f58"],))
        man = json.loads(dict(con.execute("select key, value from meta"))["manifest"])
        man["sweep/score.py"] = "0" * 64                                         # a producer file changed since
        con.execute("update meta set value=? where key='manifest'", (json.dumps(man),))
        self.assertTrue(PV.verify(con))

    def test_printed_bracket_check(self):
        import efhw_report as RP
        D = _data({}, {})
        row = "| 10 m | g | avg | R1 | {} | -1.00 / -1.00 | -2.00 / -2.00 | P1/P3/EX 5 -5.90…-5.80 | — |"
        txt = "<!-- GEN:returns -->\n| h |\n|---|\n" + row + "\n<!-- /GEN:returns -->"
        self.assertTrue(RP.bracket_errors(D, txt.format("-6.00")))
        self.assertFalse(RP.bracket_errors(D, txt.format("-5.85")))


class TestImpedanceAxes(unittest.TestCase):
    """sweep/efhw_imp.py: feed impedance against frequency and against wire length, for every model of the matrix."""

    def test_one_model_gives_the_sweep_and_the_length_offsets(self):
        import efhw_imp as I
        e = E.EFHW(E.BANDS["20 m"], "sloper_low", feed_ft=5.0, end_ft=29.0, ret="R1", cp_ft=13.0, cp_route="ground",
                   choke_rs="k9yc", coax_ft=25.0, soil=M.SOILS["avg"], seg_ft=0.5)
        p = I.points("20 m", e)
        sw = [x for x in p if x[0] == "sweep"]; off = [x for x in p if x[0] == "offset"]
        self.assertEqual(len(sw), 11); self.assertEqual(len(off), 6); self.assertEqual(sum(1 for x in p if x[0] == "centre"), 1)
        self.assertAlmostEqual(sw[0][1], 14.0); self.assertAlmostEqual(sw[-1][1], 14.35)
        self.assertEqual([round(100 * (x[2] / e.wire_ft - 1), 3) for x in off], [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0])
        self.assertTrue(all(x[3] is not None and x[3][0] > 0 for x in p))
        cen = [x for x in p if x[0] == "centre"][0]
        z = E.zin(e)
        self.assertAlmostEqual(cen[3][0], z.real, places=6); self.assertAlmostEqual(cen[3][1], z.imag, places=6)
        # a 1 % change of wire length moves the feed point by far more than NEC's noise: the axis carries information
        self.assertGreater(abs(complex(*off[1][3]) - complex(*off[4][3])), 50.0)

    def test_every_matrix_model_is_a_job_and_the_matrix_has_four_soils(self):
        import efhw_imp as I
        import efhw_matrix as MX
        js = I.jobs()
        self.assertEqual(len(js), len(MX.enumerate_models()[0]))
        self.assertEqual(set(MX.SOILS), {"good", "mid", "avg", "poor"})
        self.assertEqual({MX.soil_name(e) for _, _, e in js}, set(MX.SOILS))
        self.assertEqual({e.seg_ft for _, b, e in js if b in ("15 m", "10 m")}, {0.25})


class TestSingleBandWires(unittest.TestCase):
    """80, 60, 30, 12 and 6 m: each band its own half-wave wire (owner 2026-11-15), beside the 63 ft wire's rows."""

    def test_every_band_in_scope_has_models_and_the_63_ft_rows_are_untouched(self):
        import efhw_imp as I
        import efhw_matrix as MX
        g = MX.geoms()
        self.assertEqual(len({x[0] + "|" + ",".join(x[2]) for x in g}), len(g))
        old = [x for x in g if MX.MONO not in x[0]]
        self.assertEqual(len(old), 16)
        self.assertTrue(all("wire_ft" not in kw or kw["wire_ft"] == 26.425 for _, kw, _ in old))
        self.assertEqual({b for _, _, bs in old for b in bs}, {"40 m", "20 m", "17 m", "15 m", "10 m"})
        new = [x for x in g if MX.MONO in x[0]]
        self.assertEqual({bs for _, _, bs in new}, {(b,) for b in MX.MONO_FT})
        for name, kw, (band,) in new:
            self.assertEqual(kw["wire_ft"], MX.MONO_FT[band], name)
            self.assertTrue(0.45 < kw["wire_ft"] / (M.LAMBDA_FT / E.BANDS[band]) < 0.49, name)
            E.geometry(E.EFHW(E.BANDS[band], ret="R4", coax_ft=35.0, **kw))     # every shape can be laid with its wire
        self.assertEqual(len(E.BANDS), 10)
        for table in (MX.GRIDS, MX.REPORT_GRID, I.EDGES, I.SEG):
            self.assertEqual(set(table), set(E.BANDS))
        for band, (lo, hi) in I.EDGES.items():
            self.assertTrue(lo <= E.BANDS[band] <= hi, band)

    def test_the_cut_lengths_are_resonant_in_their_reference_set_up(self):
        # docs/audit/scripts/efhw-bands/solve_lengths.py: X = 0 near antiresonance (R > 1 kOhm)
        import efhw_matrix as MX
        kw = dict(ret="R1", cp_ft=13.0, cp_route="ground", choke_rs="k9yc", coax_ft=25.0, soil=M.SOILS["avg"])
        for band, e in (("30 m", E.EFHW(E.BANDS["30 m"], "sloper_low", feed_ft=5.0, end_ft=29.0, wire_ft=MX.MONO_FT["30 m"], seg_ft=0.5, **kw)),
                        ("6 m", E.EFHW(E.BANDS["6 m"], "vert", feed_ft=29.0 - MX.MONO_FT["6 m"], wire_ft=MX.MONO_FT["6 m"], seg_ft=0.25, **kw))):
            z = E.zin(e)
            self.assertGreater(z.real, 1000.0, band)
            self.assertLess(abs(z.imag), 0.02 * z.real, band)
            longer = E.zin(replace(e, wire_ft=e.wire_ft * 1.02, **({"feed_ft": 29.0 - e.wire_ft * 1.02} if e.shape == "vert" else {})))
            self.assertLess(longer.imag, -100.0, band)      # past antiresonance a longer wire turns capacitive

    def test_a_single_band_wire_gets_the_wider_length_axis(self):
        import efhw_imp as I
        import efhw_matrix as MX
        e = E.EFHW(E.BANDS["12 m"], "horiz", feed_ft=10.0, top_ft=10.0, end_ft=10.0, wire_ft=MX.MONO_FT["12 m"], ret="R4", seg_ft=0.25)
        off = [x for x in I.points("12 m", e) if x[0] == "offset"]
        self.assertEqual([round(100 * (x[2] / e.wire_ft - 1), 3) for x in off], list(I.OFFSETS_MONO_PCT))
        self.assertTrue(all(x[3] is not None for x in off))


if __name__ == "__main__":
    unittest.main()
