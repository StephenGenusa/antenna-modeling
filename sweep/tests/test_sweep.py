#!/usr/bin/env python3
"""Tests for the sweep engine. Each test exists to catch one specific defect;
sweep/tests/prove_bites.py re-introduces that defect into the source and requires
the test to FAIL (recurring-mistakes: "guards that pass rather than bite").

    .venv/bin/python -m unittest sweep/tests/test_sweep.py -v
    .venv/bin/python sweep/tests/prove_bites.py
"""
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SWEEP = os.path.dirname(HERE)
ROOT = os.path.dirname(SWEEP)
sys.path.insert(0, SWEEP)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import numpy as np

import models as M
import options as O
import score as SC
import store as ST

OPTS = O.read()
SYM = {"20 m": 17.3, "10 m": 8.6, "6 m": 4.8, "30 m": 24.0, "17 m": 13.4, "15 m": 11.5, "12 m": 9.8}


def replace_whip(a, w):
    from dataclasses import replace
    return replace(a, whip_ft=w)


def write(p, text):
    with open(p, "w") as fh:
        fh.write(text)


def fake_sym(brow, n):
    return SYM.get(brow["band"])


def expand(bands, soils=("avg",)):
    return O.expand(OPTS, fake_sym, band_filter=bands, mode_filter=["CW"], soil_filter=list(soils))


class TestExpansion(unittest.TestCase):
    """Constraint expansion against the PLAN's constraint list."""

    def test_tip_above_feed_skipped(self):
        cfgs, skipped = expand(["20 m"])
        self.assertFalse([c for c in cfgs if c["tip_ft"] is not None and c["tip_ft"] > c["feed_ft"]])
        self.assertTrue([s for s in skipped if s["feed_ft"] == 3 and s["tip"] == "4"
                         and s["reason"] == "tip above feedpoint"])

    def test_short_long_radials_only_on_subset(self):
        """Every length other than 1.00 x sym (revision 4: 0.85, 0.925, 1.075, 1.15): flat or 2 ft tips, at
        EVERY feed height (review F10d; revision 4 heights 1 to 12 ft)."""
        cfgs, skipped = expand(["20 m"])
        sub = [c for c in cfgs if c["radial_factor"] != 1.0]
        self.assertTrue(sub)
        for c in sub:
            self.assertIn(c["tip_ft"], (None, 2.0))
        self.assertEqual({c["radial_factor"] for c in sub}, {0.85, 0.925, 1.075, 1.15})
        self.assertEqual({c["feed_ft"] for c in sub}, {1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0})
        self.assertTrue([s for s in skipped if s["reason"].startswith("0.85/1.15")])

    def test_drop_constraint_45deg(self):
        cfgs, skipped = expand(["6 m"])
        # sym 4.8 ft: drop 3 ft < 4.8 sin 45 = 3.39 passes; 0.85 x 4.8 = 4.08 -> 2.88 < 3 fails
        ok = [c for c in cfgs if c["feed_ft"] == 5 and c["tip_ft"] == 2.0]
        self.assertTrue(ok)
        self.assertTrue(all(c["radial_factor"] != 0.85 for c in ok))
        self.assertTrue([s for s in skipped if s.get("radial_ft") == round(0.85 * 4.8, 3)
                         and s["reason"].startswith("drop 3")])
        self.assertFalse([c for c in cfgs if c["feed_ft"] - (c["tip_ft"] or c["feed_ft"])
                          >= c["radial_ft"] * math.sin(math.radians(45))])

    def test_quarter_wave_loaded_only_with_four(self):
        cfgs, skipped = expand(["40 m"])
        q = [c for c in cfgs if c["radial_kind"] == "quarter"]
        self.assertTrue(q)
        self.assertEqual({c["n"] for c in q}, {4})
        self.assertAlmostEqual(q[0]["radial_ft"], 983.571 / 4 / 7.0625, places=3)

    def test_applies_to(self):
        c20, _ = expand(["20 m"])
        self.assertEqual({c["whip_mode"] for c in c20}, {"1/4"})
        self.assertEqual({c["eps_r"] for c in c20}, {3.0, 3.5, 4.5})
        c10, _ = expand(["10 m"])
        self.assertEqual({c["whip_mode"] for c in c10}, {"1/4", "5/8"})
        self.assertEqual({c["eps_r"] for c in c10}, {3.5})
        c6, _ = expand(["6 m"])
        self.assertEqual({c["whip_mode"] for c in c6}, {"1/4", "5/8", "3/4"})
        c80, _ = expand(["80 m"])
        # revision 4: one Q. The Q 47 row predicts Q 25 and 100 to 0.04 dB (docs/audit/scripts/rerun-proposal/qrule.txt)
        self.assertEqual({c["coil_Q"] for c in c80 if c["loading"] == "mo3"}, {47.0})
        self.assertEqual({c["loading"] for c in c80}, {"mo3", "base"})

    def test_counts_by_hand(self):
        """Hand count, revision 4 (mandate 5c). Feeds 1/2/3/4/5/6/8/10/12 ft with tips {2,3,4,5,8,10} below
        the feed plus flat: 1+1+2+3+4+5+5+6+7 = 34 tip choices. Arrangements: n1, n2 opposed, n2 at 90 deg, n3, n4.
        20 m (sym 17.3 ft, no 45 deg skip): 1.00 x sym 34 x 5 = 170; each of the four other lengths flat at 9 feeds
        plus a 2 ft tip at the 7 feeds above 2 ft = 16, x 4 x 5 = 320; 490 per soil, four soils.
        80 m: ten fixed lengths, less 16 and 20 ft with one radial (beyond the coil): 8 + 10 + 10 + 10 + (10 + lambda/4)
        = 49; x 34 tips; MO-3 at Q 47 and base loading = 2 -> 3332 per soil. 40 m keeps all ten with one radial: 51 ->
        3468 per soil at eps_r 3.5."""
        four = ("good", "mid", "avg", "poor")
        cfgs, _ = expand(["20 m"], soils=four)
        self.assertEqual({c["soil_name"] for c in cfgs}, set(four))
        self.assertEqual(len([c for c in cfgs if c["eps_r"] == 3.5]), 4 * 490)
        cfgs, sk = expand(["80 m"], soils=four)
        self.assertEqual(len(cfgs), 4 * 3332)
        self.assertFalse([c for c in cfgs if c["n"] == 1 and c["radial_ft"] < 24.0])
        self.assertTrue([x for x in sk if x["reason"].startswith("80 m, one radial shorter than 24 ft")])
        cfgs, _ = expand(["40 m"], soils=four)
        self.assertEqual(len([c for c in cfgs if c["eps_r"] == 3.5]), 4 * 3468)
        self.assertTrue([c for c in cfgs if c["n"] == 1 and c["radial_ft"] == 16.0])

    def test_pair90_only_two_radials_and_base_loading_has_no_nec_q(self):
        c40, sk = expand(["40 m"])
        p = [c for c in c40 if c["layout"] == "pair90"]
        self.assertTrue(p and all(c["n"] == 2 for c in p))
        self.assertTrue([s for s in sk if s["reason"] == "pair90 layout only with 2 radials"])
        b = [c for c in c40 if c["loading"] == "base"]
        self.assertTrue(b and all(c["coil_Q"] is None for c in b))
        self.assertTrue(all(c["choke_ohm"] == "k9yc" for c in c40))
        self.assertTrue(all(c["coax_ft"] == 25.0 and c["radio_end"] == "ground" for c in c40))


class TestWorkbookAudit(unittest.TestCase):
    """Review F8: every enabled workbook row is read or checked; nothing is silently ignored."""

    def test_no_enabled_row_is_unimplemented(self):
        self.assertEqual(OPTS["not_implemented"], [])

    def test_unknown_row_is_reported_and_contradiction_raises(self):
        import copy
        o = copy.deepcopy(OPTS)
        o["station"]["mystery_knob"] = 3
        self.assertTrue(any("mystery_knob" in m for m in O.audit_rows(o)))
        o = copy.deepcopy(OPTS)
        o["station"]["radio_foldback"] = "50 W above 2:1"
        with self.assertRaises(ValueError):
            O.audit_rows(o)


class TestCacheKey(unittest.TestCase):
    def test_key_changes_when_code_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "models.py")
            write(p, "X = 1\n")
            h1 = ST.code_hash([p])
            k1 = ST.cache_key({"a": 1}, 0.5, 43.6172, h1, {}, {})
            write(p, "X = 2\n")
            h2 = ST.code_hash([p])
            k2 = ST.cache_key({"a": 1}, 0.5, 43.6172, h2, {}, {})
        self.assertNotEqual(h1, h2)
        self.assertNotEqual(k1, k2)

    def test_key_covers_segmentation_canary_and_tolerances(self):
        base = ST.cache_key({"a": 1}, 0.5, 43.6172, "h", {"w": 1}, {"t": 1})
        self.assertNotEqual(base, ST.cache_key({"a": 1}, 0.25, 43.6172, "h", {"w": 1}, {"t": 1}))
        self.assertNotEqual(base, ST.cache_key({"a": 1}, 0.5, 40.7996, "h", {"w": 1}, {"t": 1}))
        self.assertNotEqual(base, ST.cache_key({"a": 1}, 0.5, 43.6172, "h", {"w": 2}, {"t": 1}))
        self.assertNotEqual(base, ST.cache_key({"a": 1}, 0.5, 43.6172, "h", {"w": 1}, {"t": 2}))

    def test_engine_imports_are_hashed(self):
        """Every project module the engine imports (in a fresh interpreter) is in the cache key's
        code hash, and nothing else is (round 2: tools/radial_flat.py was hashed but never imported)."""
        import subprocess
        code = ("import os, sys; sys.path[:0] = [%r, %r]; import models, compute, options, store, runner; "
                "print('\\n'.join(sorted(m.__file__ for m in list(sys.modules.values()) "
                "if getattr(m, '__file__', None) and m.__file__.startswith(%r) and '.venv' not in m.__file__)))"
                % (SWEEP, os.path.join(ROOT, "tools"), ROOT))
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(sorted(out), sorted(ST.CODE_FILES))
        self.assertIn(os.path.join(SWEEP, "models.py"), ST.CODE_FILES)


class TestAGT(unittest.TestCase):
    def grid(self, fn):
        th = np.radians(np.arange(M.N_TH) * M.D_TH)
        return np.repeat((10 * np.log10(np.maximum(fn(th), 1e-30)))[:, None], M.N_PH, axis=1)

    def test_integral_of_known_patterns(self):
        # Uniform 2 (3.01 dBi) over the half-space integrates to 1.
        self.assertAlmostEqual(M.integrate_pattern(self.grid(lambda t: 2 + 0 * t)), 1.0, places=3)
        # 6 cos^2(theta): integral = 6 * (2 pi / 3) / 4 pi = 1 -- needs the sin(theta) weight.
        self.assertAlmostEqual(M.integrate_pattern(self.grid(lambda t: 6 * np.cos(t) ** 2)), 1.0, places=3)
        # 3 sin^2(theta): half-space integral of sin^2 is 2 pi (2/3) = 4 pi / 3, so 1
        self.assertAlmostEqual(M.integrate_pattern(self.grid(lambda t: 3 * np.sin(t) ** 2)), 1.0, places=3)

    def test_nec_lossless_monopole_integrates_to_one(self):
        # 17 ft monopole on perfect ground, independent of build()
        from PyNEC import nec_context
        c = nec_context(); g = c.get_geometry()
        g.wire(1, 35, 0, 0, 0, 0, 0, 17 * M.FT, M.R18, 1, 1); c.geometry_complete(1)
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0); c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
        c.fr_card(0, 1, 14.0, 0)
        c.rp_card(0, M.N_TH, M.N_PH, 0, 0, 0, 0, 0.0, 0.0, M.D_TH, M.D_PH, 0, 0)
        G = np.array(c.get_radiation_pattern(0).get_gain()).reshape(M.N_TH, M.N_PH)
        self.assertAlmostEqual(M.integrate_pattern(G), 1.0, delta=0.02)

    def test_score_subtracts_agt(self):
        G = np.zeros((M.N_TH, M.N_PH))                       # 0 dBi everywhere
        cfg = {"f_mhz": 14.075, "band": "20 m", "whip_mode": "1/4", "loaded": False}
        op = {"R": 50 / 1.1, "X": 0.0, "agt": 1.1}           # R x AGT = 50: SWR 1
        rows = SC.score_op(cfg, op, G, OPTS["station"], OPTS["scoring"])
        dx = [r for r in rows if r["window"] == "DX" and r["az_rule"] == "mean"][0]
        self.assertAlmostEqual(dx["G_corr"], -10 * math.log10(1.1), places=6)
        self.assertAlmostEqual(dx["swr_feed"], 1.0, places=6)


class TestResultPaths(unittest.TestCase):
    """Review F9: the paths that decide results, each with a test that bites."""

    def test_elevation_axis_orientation(self):
        """A vertical over perfect ground is strongest at the horizon and nulls overhead:
        G[0] (elevation 0-5 deg) must exceed G[85]."""
        a = M.Antenna(14.0, 4, 5.0, 17.3, whip_ft=17.3, whip="thin", insul=None, soil=None)
        G = M.solve(a)["G"]
        self.assertGreater(G[3].mean(), G[85].mean() + 10)

    def test_window_worst_mean_aimed_and_linear_weighting(self):
        G = np.zeros((M.N_TH, M.N_PH))
        G[:, 0] = 3.0                       # one azimuth stronger
        G[:, 36] = -3.0                     # one weaker
        worst, mean, aimed, iaz = M.window(G, 5, 20)
        self.assertAlmostEqual(worst, -3.0, places=9)
        self.assertAlmostEqual(aimed, 3.0, places=9)
        self.assertEqual(iaz, 0)
        H = np.zeros((M.N_TH, M.N_PH))
        H[10:16, :] = -10.0                  # elevations 10-15: 6 of 16 degrees at -10 dB
        self.assertAlmostEqual(M.window(H, 5, 20)[1], 10 * math.log10((10 + 6 * 0.1) / 16), places=9)

    def test_agt_twin_is_lossless(self):
        a = M.Antenna(3.55, 2, 5.0, 24.25, loaded=True, coil_Q=47, coil_uH=20, coax_choke=complex(3000, 2000))
        t = a.perfect_lossless()
        self.assertIsNone(t.soil)
        self.assertEqual(t.coil_Q, 0.0)
        self.assertEqual(t.coax_choke, complex(3000, 2000))      # kept; its dissipation is added back

    def test_agt_energy_balance_with_a_lossy_choke(self):
        """80 m stack with a 1 kOhm choke dissipating most of the power over perfect ground:
        without the choke's I^2 R the 'AGT' would read ~0.06; with it, it stays near the
        ideal-choke value (within the +0.7 dB the shield junction itself adds)."""
        from dataclasses import replace
        a = M.Antenna(3.55, 2, 5.0, 24.25, loaded=True, coil_uH=23.7, coil_Q=47)
        ideal = M.agt(a)
        lossy = M.agt(replace(a, coax_choke=M.choke_z(3.55, 1000.0)))
        self.assertLess(M.solve(replace(a, coax_choke=M.choke_z(3.55, 1000.0)).perfect_lossless(),
                                pattern=True)["sky"], 0.3)   # the choke really does take most of the power
        self.assertGreater(lossy, 0.9)
        self.assertLess(abs(10 * math.log10(lossy / ideal)), 0.8)

    def test_agt_twin_no_resonance_on_15m(self):
        """The first twin (choke -> lossless reactance of the same magnitude) resonated with a
        ~lambda/2 shield on 15 m (AGT 1e-101 to 591 across the first grid). With the K9YC R_S
        choke and the radio end open it still gives 0.45 here; the energy-balance twin 1.28 (legacy).
        Rule v3 (plan 1.9) moves the choke to the centre of a 0.75 m stub: the twin reads 0.983 here
        (v2: 1.096), and the old lossless-|Z| twin no longer resonates at this point (0.95; at most
        1.24 over 25-26.2 ft of coax), so the mutant that restores it is now caught by
        test_agt_twin_is_lossless (the twin must keep the choke's complex impedance); this test keeps
        the twin within 0.5 dB of 1 at a near-lambda/2 shield."""
        lam = M.LAMBDA_FT / 21.1
        a = M.Antenna(21.1, 2, 8.0, 0.245 * lam, whip_ft=0.245 * lam, radial_r=M.R_UL1015,
                      coax_choke=M.choke_z(21.1, "k9yc"), radio_end="open")
        self.assertGreater(M.agt(a), 10 ** -0.05)
        self.assertLess(M.agt(a), 10 ** 0.05)

    def cfg(self, **k):
        c = {"f_mhz": 28.15, "band": "10 m", "whip_mode": "1/4", "loaded": False}
        c.update(k)
        return c

    def dx(self, rows):
        return [r for r in rows if r["window"] == "DX" and r["az_rule"] == "mean"][0]

    def test_base_coil_loss_charged(self):
        G = np.zeros((M.N_TH, M.N_PH))
        r = self.dx(SC.score_op(self.cfg(whip_mode="5/8"), {"R": 72.0, "X": -239.0, "agt": 1.0}, G,
                                OPTS["station"], OPTS["scoring"], q=47.0))
        L, rc = SC.base_coil(28.15, -239.0, 47.0, R_ant=72.0)
        self.assertAlmostEqual(r["base_coil_dB"], 10 * math.log10((72 + rc) / 72), places=9)
        self.assertGreater(r["base_coil_dB"], 0.2)
        self.assertAlmostEqual(r["net_dB"], -(r["coax_dB"] + r["atu_dB"] + r["base_coil_dB"]), places=9)

    def test_internal_atu_loss_charged(self):
        G = np.zeros((M.N_TH, M.N_PH))
        r = self.dx(SC.score_op(self.cfg(), {"R": 22.0, "X": 0.0, "agt": 1.0}, G, OPTS["station"],
                                OPTS["scoring"]))
        self.assertEqual(r["match_class"], "internal ATU")
        ml = SC.matched_loss_db(28.15, 25)
        want = SC.lnet(SC.z_at_radio(complex(22, 0), 28.15, 25, ml), 50)[0]
        self.assertAlmostEqual(r["atu_dB"], want, places=9)
        self.assertGreater(r["atu_dB"], 0.02)
        self.assertAlmostEqual(r["net_dB"], -(r["coax_dB"] + r["atu_dB"]), places=9)

    def test_feedpoint_match_loss_is_computed_and_flagged(self):
        """Review F7: SWR > 3 at the radio -> an L-network at the feed, its loss computed from Z
        with Qu 50, the line matched, and the row flagged as hardware not in the kit."""
        G = np.zeros((M.N_TH, M.N_PH))
        r = self.dx(SC.score_op(self.cfg(), {"R": 8.0, "X": 0.0, "agt": 1.0}, G, OPTS["station"],
                                OPTS["scoring"]))
        self.assertEqual(r["match_class"], "feedpoint match")
        self.assertAlmostEqual(r["feed_match_dB"], SC.lnet(complex(8, 0), 50)[0], places=9)
        self.assertEqual(r["feed_net_hw"], 1)
        self.assertAlmostEqual(r["coax_dB"], SC.matched_loss_db(28.15, 25), places=9)
        c = {"n": 1, "radial_ft": 5.0, "feed_ft": 5.0, "tip_ft": None}
        c2 = {"n": 4, "radial_ft": 20.0, "feed_ft": 5.0, "tip_ft": None}
        self.assertGreater(SC.practicality(c, "feedpoint match"), SC.practicality(c2, "internal ATU"))

    def test_tip_hazard_orders_ties(self):
        a = {"n": 2, "radial_ft": 17.0, "feed_ft": 5.0, "tip_ft": 3.0}
        b = {"n": 2, "radial_ft": 17.0, "feed_ft": 5.0, "tip_ft": 4.0}
        self.assertGreater(SC.practicality(a, "direct"), SC.practicality(b, "direct"))

    def test_tall_tip_supports_count(self):
        """Round 2 (N7): flat radials at a 12 ft feed need a 12 ft support at every tip; the old
        key counted only the mast and so preferred the four-support layout."""
        flat12 = {"n": 3, "radial_ft": 17.0, "feed_ft": 12.0, "tip_ft": None}
        slope12 = {"n": 3, "radial_ft": 17.0, "feed_ft": 12.0, "tip_ft": 2.0}
        self.assertGreater(SC.practicality(flat12, "direct"), SC.practicality(slope12, "direct"))
        self.assertEqual(SC.practicality(flat12, "direct")[2], 4)

    def test_60m_rank_is_delivered_eirp_under_the_cap(self):
        """Review F1. Two antennas 2 dB apart in efficiency, same pattern shape: both reach the
        9.15 W ERP cap on less than 100 W, so they deliver the SAME window EIRP."""
        G = np.zeros((M.N_TH, M.N_PH))
        G[:30, :] = 0.0
        G[30:, :] = -6.0
        c = {"f_mhz": 5.359, "band": "60 m", "whip_mode": "1/4", "loaded": True, "erp_cap_W": 9.15}
        good = self.dx(SC.score_op(c, {"R": 50.0, "X": 0.0, "agt": 1.0}, G, OPTS["station"], OPTS["scoring"]))
        bad = self.dx(SC.score_op(c, {"R": 50.0, "X": 0.0, "agt": 1.0}, G - 2.0, OPTS["station"],
                                  OPTS["scoring"]))
        self.assertAlmostEqual(good["net_dB"] - bad["net_dB"], 2.0, places=6)
        self.assertLess(bad["tx_for_cap_W"], 100)
        self.assertAlmostEqual(good["rank_dBW"], bad["rank_dBW"], places=6)
        # an uncapped band ranks on 10 log P + net
        self.assertAlmostEqual(self.dx(SC.score_op(self.cfg(), {"R": 50.0, "X": 0.0, "agt": 1.0}, G,
                                                   OPTS["station"], OPTS["scoring"]))["rank_dBW"],
                               20 + self.dx(SC.score_op(self.cfg(), {"R": 50.0, "X": 0.0, "agt": 1.0}, G,
                                                        OPTS["station"], OPTS["scoring"]))["net_dB"], places=9)

    def test_headline_rows_drop_agt_failures_and_take_the_better_point(self):
        import json, sqlite3, tempfile
        with tempfile.TemporaryDirectory() as d:
            con = ST.connect(os.path.join(d, "t.sqlite"))
            cfg = {"band": "20 m", "mode": "CW", "soil_name": "avg", "loaded": False, "coil_Q": None,
                   "n": 2, "feed_ft": 5.0, "tip_ft": None, "radial_length": "1.00 x sym", "whip_mode": "1/4",
                   "eps_r": 3.5, "radial_ft": 17.3, "layout": "even", "loading": None}
            con.execute("INSERT INTO scoring_pass(id) VALUES (1)")
            for cid in (1, 2):
                con.execute("INSERT INTO config(id, key, inputs_json, kind) VALUES (?,?,?, 'grid')",
                            (cid, str(cid), json.dumps({**cfg, "n": cid + 1})))
            rows = [  # (config, op, net, agt_ok, xcheck)
                (1, "X0", -1.0, 1, 0), (1, "minSWR", -0.8, 1, 0),      # better tuning wins
                (2, "X0", +5.0, 0, 0), (2, "X0_u6", -2.0, 1, 1)]       # AGT failure replaced by cross-check
            for cid, op, net, ok, x in rows:
                con.execute("INSERT INTO score(pass_id, config_id, op, window, az_rule, net_dB, agt_ok, "
                            "match_class, rank_dBW, score_dBW, agt_xcheck) VALUES (1,?,?,'DX','worst',?,?,"
                            "'direct',?,?,?)", (cid, op, net, ok, 20 + net, 20 + net, x))
            h = {r["config_id"]: r for r in SC.headline_rows(con, 1)}
        self.assertAlmostEqual(h[1]["net"], -0.8)
        self.assertEqual(h[1]["op"], "minSWR")
        self.assertAlmostEqual(h[2]["net"], -2.0)
        self.assertTrue(h[2]["agt_xcheck"])

    def test_robust_is_minimax_regret(self):
        R = []
        for soil, nets in (("avg", {"A": 0.0, "B": -0.3}), ("poor", {"A": -2.0, "B": -1.0})):
            for g, v in nets.items():
                R.append({"band": "20 m", "mode": "CW", "soil": soil, "q": None, "gkey": g, "net": v})
        rb = SC.robust(R)[("20 m", "CW", None)]
        self.assertEqual(rb[0], (0.3, "B"))

    def test_min_swr_objective_uses_agt(self):
        import compute
        self.assertAlmostEqual(compute.corr_gamma(complex(40, 0), 1.25), 0.0, places=12)

    def test_pair90_and_shield_route(self):
        a = M.Antenna(14.0, 2, 5.0, 17.0, layout="pair90")
        az = [math.degrees(x) for x in M.radial_azimuths(a)]
        self.assertEqual(az, [0.0, 90.0])
        self.assertAlmostEqual(math.degrees(M.shield_azimuth(a)) % 360, 225.0, places=9)
        self.assertIn(round(math.degrees(M.shield_azimuth(M.Antenna(14.0, 2, 5.0, 17.0))) % 360, 6), (90.0, 270.0))

    def test_k9yc_choke_model(self):
        """Revision 4 (mandate 5a): the real part is K9YC's spreadsheet R_S (research/sources/
        k9yc-chokes-2r4in-rg400.csv), the 16-turn row below 4.5 MHz and the 13-turn row above; 6 m is ASSUMED 500 ohm.
        The reactance is zero where each row's R_S peaks (3.5 and 11 MHz), inductive below, capacitive above.
        With the 'choke' switch off: round 2 (N3), the cookbook's text table the stored grid was run with ('80-20M:
        5KOhm all four bands', '40-15M: 4.8KOhm 40-30M, 5KOhm 20M, 4.8KOhm 15M'; the pilot gave 3.7 kOhm at 3.55 MHz)."""
        for f, rs in ((3.5, 8087.0), (4.0, 7831.0), (7.0, 5132.0), (10.0, 5501.0), (14.0, 5379.0), (21.0, 3311.0),
                      (28.0, 1759.0), (50.0, 500.0)):
            self.assertAlmostEqual(M.choke_z(f, "k9yc").real, rs, places=6)
        self.assertEqual([M.choke_turns(f) for f in (3.55, 3.9, 5.36, 7.06, 28.15)], [16, 16, 13, 13, 13])
        self.assertAlmostEqual(M.choke_z(3.5, "k9yc").imag, 0.0, places=6)      # at the 16-turn row's peak
        self.assertAlmostEqual(M.choke_z(11.0, "k9yc").imag, 0.0, places=6)     # at the 13-turn row's peak
        self.assertGreater(M.choke_z(7.06, "k9yc").imag, 0)        # inductive below resonance
        self.assertLess(M.choke_z(14.1, "k9yc").imag, 0)           # capacitive above
        self.assertLess(M.choke_z(3.9, "k9yc").imag, 0)
        self.assertAlmostEqual(M.choke_z(3.55, 1000.0).real, 1000.0, places=9)   # brackets are R_S too,
        self.assertAlmostEqual(M.choke_z(7.06, 1000.0).imag / 1000.0,            # with the table's reactance shape
                               M.choke_z(7.06, "k9yc").imag / M.choke_z(7.06, "k9yc").real, places=9)
        self.assertIsNone(M.choke_z(3.55, None))
        self.assertEqual(M.choke_z(3.55, 0), 0j)
        with M.features(choke=False):
            for f, rs in ((3.55, 5000.0), (7.0, 4800.0), (10.12, 4800.0), (14.1, 5000.0), (21.0, 4800.0)):
                self.assertAlmostEqual(M.choke_z(f, "k9yc").real, rs, delta=30.0)
            self.assertGreater(M.choke_z(3.55, "k9yc").imag, 0)
            self.assertLess(M.choke_z(14.1, "k9yc").imag, 0)
        self.assertTrue(M.FEATURES["choke"])                       # features() restores the switch

    def test_coax_length_and_radio_end_reach_nec(self):
        """Round 2 (N6, N2): the workbook's coax length is the shield length NEC models, and the
        radio end is grounded (current flows into the soil) unless 'open' (100 kOhm probe)."""
        import compute
        from PyNEC import nec_context  # noqa: F401
        for L in (25.0, 66.0):
            a = compute.antenna_of(dict(f_mhz=14.075, n=2, feed_ft=5.0, radial_ft=17.3, tip_ft=None, eps_r=3.5,
                                        soil=[0.005, 13.0], loaded=False, coil_Q=None, choke_ohm="k9yc", coax_ft=L,
                                        radio_end="ground"))
            self.assertEqual(a.coax_ft, L)
            c, info = M.build(replace_whip(a, 17.3))
            c.xq_card(0)
            sc = c.get_structure_currents(0)
            tags = list(sc.get_current_segment_tag())
            seg = list(sc.get_current_segment_length())
            first = info["stub_tags"][0]               # v2 splits the stub: the choke is on its outer tag
            total = sum(l for t, l in zip(tags, seg) if first <= t <= info["end_tag"])
            lam_m = M.C0 / 14.075                       # NEC reports segment lengths in wavelengths
            self.assertAlmostEqual(total * lam_m / M.FT, L, delta=0.05)
        g = M.solve(M.Antenna(14.075, 2, 5.0, 17.3, whip_ft=17.3, coax_choke=0j, radio_end="ground"))
        o = M.solve(M.Antenna(14.075, 2, 5.0, 17.3, whip_ft=17.3, coax_choke=0j, radio_end="open"))
        self.assertGreater(g["cm_I_end_A"], 20 * o["cm_I_end_A"])
        self.assertIn("cm_V_end", o)
        self.assertNotIn("cm_V_end", g)

    def test_stub_is_refined_with_the_segmentation(self):
        """Round 2 (N4): the stub carrying the choke was fixed at 2 segments. Rule v3 (plan item 1.9): the
        0.75 m stub in an odd number (>= 5) of equal segments, refined with the grid."""
        for seg, n in ((0.5, 5), (0.25, 9), (0.125, 19)):
            c, info = M.build(M.Antenna(3.55, 2, 5.0, 24.25, loaded=True, coil_uH=23.0, coax_choke=0j, seg_ft=seg))
            c.xq_card(0)
            tags = list(c.get_structure_currents(0).get_current_segment_tag())
            self.assertEqual(sum(tags.count(t) for t in info["stub_tags"]), n)

    def test_energy_check_flags_rows(self):
        """Round 2 (N4): an operating point whose lumped losses exceed the input power is invalid
        (base-loaded choke rows reached 102-122 % and passed the AGT tolerance)."""
        import compute
        from unittest import mock
        a = M.Antenna(14.0, 2, 5.0, 17.3, whip_ft=17.3)
        fake = {"Z": complex(30, 0), "G": np.zeros((M.N_TH, M.N_PH)), "sky": 0.3, "lumped_frac": 1.12}
        parts = {"agt": 1.0, "agt_twin": 1.0, "slope": None, "c_twin": None}
        with mock.patch.object(compute.M, "solve", return_value=fake), mock.patch.object(compute.M, "agt_parts",
                                                                                        return_value=parts):
            self.assertEqual(compute._oppoint(a, "X0")["energy_ok"], 0)
            fake["lumped_frac"] = 0.6
            self.assertEqual(compute._oppoint(a, "X0")["energy_ok"], 1)
        G = np.zeros((M.N_TH, M.N_PH))
        cfg = {"f_mhz": 14.075, "band": "20 m", "whip_mode": "1/4", "loaded": False}
        bad = SC.score_op(cfg, {"R": 50.0, "X": 0.0, "agt": 1.0, "energy_ok": 0}, G, OPTS["station"], OPTS["scoring"])
        self.assertFalse(bad[0]["agt_ok"])

    def test_agt_tolerance_is_symmetric_in_dB(self):
        """F6 round 2: the tolerance is +/-1.0 dB, not linear +/-0.25 (which admitted -1.25 dB)."""
        G = np.zeros((M.N_TH, M.N_PH))
        cfg = {"f_mhz": 14.075, "band": "20 m", "whip_mode": "1/4", "loaded": False}
        ok = lambda agt: SC.score_op(cfg, {"R": 50.0, "X": 0.0, "agt": agt}, G, OPTS["station"],
                                     OPTS["scoring"])[0]["agt_ok"]
        self.assertTrue(ok(10 ** (0.9 / 10)))
        self.assertFalse(ok(10 ** (1.1 / 10)))
        self.assertFalse(ok(0.77))                 # -1.14 dB: the old linear rule accepted it
        self.assertTrue(ok(10 ** (-0.9 / 10)))

    def test_height_bracket_subset(self):
        """Revision 4 (owner, 2026-11-14: 12 ft is the highest feed used): the 16 and 20 ft bracket rows are
        disabled in the workbook, so the grid has none. The bracket rule stays in the code; it is tested on a copy
        of the options with the two rows enabled again."""
        import copy
        c20, sk = expand(["20 m"])
        self.assertFalse([c for c in c20 if c["feed_ft"] > 12.0])
        opts = copy.deepcopy(OPTS)
        rows = [r for r in opts["geometry"] if r["variable"] == "feedpoint_height_ft" and r["value"] in (16, 20)]
        self.assertEqual(len(rows), 2)
        for r in rows:
            r["enabled"] = "Y"
        c20, _ = O.expand(opts, fake_sym, band_filter=["20 m"], mode_filter=["CW"], soil_filter=["avg"])
        hb = [c for c in c20 if c["feed_ft"] in (16.0, 20.0)]
        self.assertTrue(hb)
        self.assertTrue(all(c["n"] == 3 and c["tip_ft"] is None and c["radial_factor"] == 1.0
                            and c["layout"] == "even" for c in hb))
        c40, _ = O.expand(opts, fake_sym, band_filter=["40 m"], mode_filter=["CW"], soil_filter=["avg"])
        self.assertFalse([c for c in c40 if c["feed_ft"] in (16.0, 20.0)])

    def test_6m_five_eighths_whip_shortened_for_coil_minimum(self):
        """Review F5: 6 m, one 5.45 ft radial at 5 ft: 0.625 lambda needs only ~j130 (< the
        coil's j200 at 0.6 uH), so the whip must come down until 0.6 uH resonates it."""
        import compute
        cfg = dict(band="6 m", mode="CW", f_mhz=50.05, seg_lo=50.0, seg_hi=50.1, loaded=False, erp_cap_W=None,
                   n=1, feed_ft=5.0, tip_ft=None, radial_ft=5.449, radial_length="1.15 x sym", radial_kind="sym",
                   radial_factor=1.15, whip_mode="5/8", eps_r=3.5, coil_Q=None, soil_name="avg",
                   soil=[0.005, 13.0], offsets_pct=[], choke_ohm=None, layout="even", loading=None)
        r = compute.run_config(cfg, sweep=False)
        self.assertEqual(r["solver_status"], "5/8_whip_shortened_base_coil_at_min")
        op = r["ops"][0]
        xmin = M.coil_z(50.05, M.COIL_L_RANGE[0], 0, M.COIL_C_PF).imag
        self.assertAlmostEqual(op["X"], -xmin, delta=1.0)
        self.assertLess(op["whip_ft"], 0.625 * M.LAMBDA_FT / 50.05)


class TestCoilSolver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = M.CoilSurrogate(M.Antenna(3.55, 2, 5.0, 24.25, loaded=True, coil_Q=47))

    def test_rejects_parallel_resonance_real_nec(self):
        """80 m, 2 x 24.25 ft: plain bisection on 45-160 uH lands on the coil-whip
        PARALLEL resonance (~140 uH, ~90 kOhm); the solver must refuse it. (With the coil wire at
        the MO-3's 0.25 in radius, 2026-10-19. The 0.8 in wire put the series root at 23.71 uH and
        the parallel resonance near 89 uH; both scale by the same 1.57.) Revision 4: the owner's measured stack,
        56.25 in to the base of an 8 in coil drawn in two segments, puts the series root at 37.33 uH (37.60 with the
        54 in MO-3 and a 4.5 in coil; drawn as ONE 8 in segment it read 39.09).)"""
        Lp = M.plain_bisect(lambda L: self.s.z_of_L(L).imag, 45, 160)
        self.assertGreater(self.s.z_of_L(Lp).real, 10000)            # the hazard is real
        L, st, n, _ = M.scan_then_bisect(self.s.z_of_L, 45, 160, 500)
        self.assertIsNone(L)
        L, st, n, _ = M.scan_then_bisect(self.s.z_of_L, 0.6, 100, 2000)
        self.assertAlmostEqual(L, 37.33, delta=0.05)
        self.assertLess(abs(self.s.z_of_L(L).real), 500)

    def test_rejects_high_R_crossing_synthetic(self):
        # a -X -> +X crossing at R = 2000 ohm (not a series resonance of interest)
        z = lambda x: complex(2000.0, x - 10.0)
        self.assertIsNone(M.scan_then_bisect(z, 0, 20, 50)[0])
        z2 = lambda x: complex(30.0, x - 10.0)
        self.assertAlmostEqual(M.scan_then_bisect(z2, 0, 20, 50)[0], 10.0, places=6)

    def test_surrogate_is_exact(self):
        a = M.Antenna(3.55, 2, 5.0, 24.25, loaded=True, coil_Q=47, coil_uH=19.3)
        self.assertLess(abs(self.s.z_of_L(19.3) - M.zin(a)), 1e-6)


class TestCoilAtMinimum(unittest.TestCase):
    def test_40m_long_radials_shorten_the_whip(self):
        """Owner decision 2026-10-04. 40 m, 2 x 50 ft at 5 ft: already inductive at the
        coil's 0.6 uH minimum with 25 ft of whip. The old code returned
        'coil_out_of_range' and dropped the row; now the coil sits at 0.6 uH and the
        whip is shortened (collapsed from the top) to resonance."""
        import compute
        cfg = dict(band="40 m", mode="CW", f_mhz=7.0625, seg_lo=7.0, seg_hi=7.125, loaded=True,
                   erp_cap_W=None, n=2, feed_ft=5.0, tip_ft=None, radial_ft=50.0, radial_length="50 ft",
                   radial_kind="fixed", radial_factor=50.0, whip_mode="1/4", eps_r=3.5, coil_Q=47.0,
                   soil_name="avg", soil=[0.005, 13.0], offsets_pct=[])
        r = compute.run_config(cfg, sweep=False)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["solver_status"], "coil_at_min_whip_shortened")
        op = r["ops"][0]
        self.assertEqual(op["coil_uH"], M.COIL_L_RANGE[0])
        self.assertLess(op["whip_ft"], M.WHIP_MAX_FT - 1)
        self.assertLess(abs(op["X"]), 0.5)


class TestEpsSubset(unittest.TestCase):
    def test_eps_rows_only_on_subset(self):
        """Owner decision 2026-10-04: eps_r 3.0/4.5 rows only off 1.00 x sym (revision 4: 0.85, 0.925, 1.075
        and 1.15; loaded: feed 5 ft, flat or 2 ft tips)."""
        c20, _ = expand(["20 m"])
        sens = [c for c in c20 if c["eps_r"] != 3.5]
        self.assertTrue(sens)
        self.assertEqual({c["radial_factor"] for c in sens}, {0.85, 0.925, 1.075, 1.15})
        c40, _ = expand(["40 m"])
        sens = [c for c in c40 if c["eps_r"] != 3.5]
        self.assertTrue(sens)
        self.assertTrue(all(c["feed_ft"] == 5.0 and c["tip_ft"] in (None, 2.0) for c in sens))


class TestStationLosses(unittest.TestCase):
    def test_lnet_hand_computed(self):
        """Hand computation, 12.5 ohm resistive to 50 ohm, inductor Qu 50, lossless C:
        lossless design Q = sqrt(50/12.5 - 1) = 1.732, series X_L = 21.65 ohm,
        R_s = X_L/50 = 0.433 ohm. The tuner re-matches the 12.933 ohm it now sees:
        Q = sqrt(50/12.933 - 1) = 1.693, X_L = 21.90, R_s = 0.438 ohm,
        efficiency 12.5/12.938 = 0.9661 -> 0.150 dB. 200 ohm (dual): 0.150 dB."""
        self.assertAlmostEqual(SC.lnet(complex(12.5, 0), 50)[0], 0.150, delta=0.002)
        self.assertAlmostEqual(SC.lnet(complex(200, 0), 50)[0], 0.150, delta=0.002)
        self.assertLess(SC.lnet(complex(12.5, 0), 1e9)[0], 1e-6)       # lossless inductor
        self.assertGreater(SC.lnet(complex(12.5, 0), 20)[0], SC.lnet(complex(12.5, 0), 50)[0])

    def test_extra_coax_loss_matches_coax_loss_py(self):
        import coax_loss as C
        for cable in ("RG-58", "RG-213"):
            for f in (3.6, 14.2, 28.4):
                ml = C.matched_loss(cable, f, 25)
                for s in (1.0, 1.5, 2.0, 3.0, 6.0):
                    self.assertAlmostEqual(SC.total_loss_db(ml, s), C.total_loss(cable, f, 25, s), places=12)
                    self.assertAlmostEqual(SC.swr_at_radio(s, ml), C.swr_at_radio(s, cable, f, 25), places=12)

    def test_line_transform_agrees_with_swr_at_radio(self):
        ml = SC.matched_loss_db(14.075, 25)
        for zl in (complex(15, 10), complex(30, 0), complex(72, -40)):
            self.assertAlmostEqual(M.swr(SC.z_at_radio(zl, 14.075, 25, ml)),
                                   SC.swr_at_radio(M.swr(zl), ml), places=9)

    def test_rg400_extrapolation(self):
        self.assertAlmostEqual(SC.matched_loss_db(14.0, 100), 0.37 * math.sqrt(14.0), places=12)

    def test_base_coil_above_self_resonance(self):
        """10 m 5/8 wave: X = -239 ohm. 49.2 uH with 1 pF is past self-resonance (capacitive)
        at 28 MHz, so an end-bracket check finds no root; the true one is 1.30 uH."""
        L, rc = SC.base_coil(28.15, -239.18, 47.0, R_ant=72.0)
        self.assertIsNotNone(L)
        self.assertAlmostEqual(M.coil_z(28.15, L, 47.0).imag, 239.18, places=6)
        w, C = 2 * math.pi * 28.15e6, 1e-12            # lossless closed form with self-C:
        self.assertAlmostEqual(L, 239.18 / (w * (1 + 239.18 * w * C)) * 1e6, delta=0.01)   # 1.30 uH
        self.assertGreater(M.coil_z(28.15, 49.2, 47.0).imag, -1e9)   # defined
        self.assertLess(M.coil_z(28.15, 49.2, 47.0).imag, 0)         # capacitive: the trap

    def test_match_classes(self):
        self.assertEqual(SC.match_class(1.5, 3), "direct")
        self.assertEqual(SC.match_class(1.51, 3), "internal ATU")
        self.assertEqual(SC.match_class(3.01, 3), "feedpoint match")

    def test_60m_power_for_cap(self):
        G = np.full((M.N_TH, M.N_PH), DBD := SC.DBD)            # peak = dipole gain
        cfg = {"f_mhz": 5.359, "band": "60 m", "whip_mode": "1/4", "loaded": True, "erp_cap_W": 9.15}
        op = {"R": 50.0, "X": 0.0, "agt": 1.0}
        r = SC.score_op(cfg, op, G, OPTS["station"], OPTS["scoring"])[0]
        loss = r["coax_dB"] + r["atu_dB"]
        self.assertAlmostEqual(r["tx_for_cap_W"], 9.15 * 10 ** (loss / 10), places=9)
        self.assertIn("NVIS", {x["window"] for x in SC.score_op(cfg, op, G, OPTS["station"], OPTS["scoring"])})


class TestReportingRule(unittest.TestCase):
    def rows(self):
        R = []
        for soil, nets in (("avg", {"A": 0.0, "B": -0.4, "C": -0.8, "D": -1.5, "E": -1.2}),
                           ("poor", {"A": -3.0, "B": -3.2, "C": -3.5, "D": -4.5, "E": -2.9})):
            for g, v in nets.items():
                R.append({"band": "20 m", "mode": "CW", "soil": soil, "q": None, "gkey": g, "net": v})
        return SC.classify(R)

    def test_classes(self):
        c = {(r["soil"], r["gkey"]): r["cls"] for r in self.rows()}
        self.assertEqual(c[("avg", "B")], "tied")
        self.assertEqual(c[("avg", "C")], "marginal")
        self.assertEqual(c[("avg", "D")], "real")                   # A beats D on both soils
        self.assertEqual(c[("avg", "E")], "large here, sign not robust")   # E beats A on poor


class TestReportGen(unittest.TestCase):
    """report_gen fills the report's GEN blocks. Round 2 found that an EMPTY block (open marker
    directly followed by the close marker) was never matched, so the tables were never written and
    --check passed on a report with no tables in it."""

    def render(self, text):
        import report_gen as RG
        saved = RG.BLOCKS
        RG.BLOCKS = {"t": lambda D: "| a |\n|---|\n| 1 |\n"}
        try:
            return RG.render(text, None)
        finally:
            RG.BLOCKS = saved

    def test_empty_block_is_filled(self):
        out = self.render("x\n<!-- GEN:t -->\n<!-- /GEN:t -->\ny")
        self.assertEqual(out, "x\n<!-- GEN:t -->\n| a |\n|---|\n| 1 |\n<!-- /GEN:t -->\ny")

    def test_filled_block_is_replaced_and_render_is_idempotent(self):
        out = self.render("<!-- GEN:t -->\nstale\n<!-- /GEN:t -->")
        self.assertNotIn("stale", out)
        self.assertEqual(self.render(out), out)


class TestSegRule(unittest.TestCase):
    """Plan item 1.3 (docs/audit/2026-10-19-sweep-hygiene.md): the staged segmentation rule v2 in
    sweep/segrule.py. The 10 m rows at the 5 ft feed did not converge because the choke loaded the stub
    segment touching the source junction and no wire had a thin-wire floor."""

    SHIELDED = dict(f_mhz=28.15, n_radials=2, feed_ft=5.0, radial_ft=8.627, whip_ft=8.63, insul=M.UL1015,
                    radial_r=M.R_UL1015, coax_choke=M.choke_z(28.15, "k9yc"))

    def test_segrule_legacy_reproduces_engine(self):
        """segrule.build is a copy of the engine's builder as it was; under the legacy rule it must give
        models.build_legacy's Z exactly (since the promotion, 2026-10-19), or the copy has drifted."""
        import segrule as SR
        from dataclasses import replace
        cases = [M.Antenna(**self.SHIELDED),
                 M.Antenna(3.55, 3, 12.0, 35.0, loaded=True, coil_uH=19.0, coil_Q=47, insul=M.UL1015,
                           radial_r=M.R_UL1015, coax_choke=M.choke_z(3.55, "k9yc"), radio_end="open"),
                 M.Antenna(7.2, 4, 0.25, 35, whip_ft=34, whip="uniform25.4", rise_to_ft=4.0),
                 M.Antenna(50.05, 2, 5.0, 4.82, whip_ft=12.3, coax_choke=0j, layout="pair90")]
        for a in cases:
            for seg in (0.5, 0.125):
                b = replace(a, seg_ft=seg)
                c, _ = SR.build(b, rule="legacy")
                c.xq_card(0)
                cl, _ = M.build_legacy(b)
                cl.xq_card(0)
                self.assertEqual(complex(c.get_input_parameters(0).get_impedance()[0]),
                                 complex(cl.get_input_parameters(0).get_impedance()[0]), f"{a.f_mhz} MHz at {seg} ft")

    def test_v2_choke_off_the_source_junction(self):
        """v2 puts the choke on the stub's OUTER segment: at every segmentation its centre is at least
        0.2 m from the feed junction (legacy: seg/2, 9.5-76 mm, closing on the source gap)."""
        import segrule as SR
        from dataclasses import replace
        a = M.Antenna(**self.SHIELDED)
        h = a.feed_ft * M.FT
        for seg in (0.5, 0.25, 0.125, 0.0625):
            _, info = SR.build(replace(a, seg_ft=seg), rule="v2")
            x, y, z = info["choke_xyz"]
            self.assertGreater(math.dist((x, y, z), (0.0, 0.0, h)), 0.2, f"seg {seg}")
            self.assertEqual(info["rule"]["choke_at"], "stub_end")

    def test_v2_thin_wire_floor(self):
        """Under v2 no multi-segment whip section has segments shorter than KERNEL_K x its radius
        (legacy: delta/a 3.8 on the 20 mm section at 0.125 ft)."""
        import segrule as SR
        from dataclasses import replace
        a = replace(M.Antenna(**self.SHIELDED), seg_ft=0.125, whip_ft=21.84)
        c, info = SR.build(a, rule="v2")
        c.xq_card(0)
        tags = list(c.get_structure_currents(0).get_current_segment_tag())
        secs = M.whip_sections(a.whip_ft, a.whip, a.seg_ft)
        for k, (L, r) in enumerate(secs):
            n = tags.count(1 + k)                    # unloaded: whip sections are tags 1..len(secs)
            if n > 1:
                self.assertGreaterEqual(L / n, 0.999 * SR.KERNEL_K * r, f"section {k}: {n} segments")

    def test_v2_converges_where_legacy_does_not(self):
        """The reason for the rule, in NEC: the 10 m lambda/4 row at the 5 ft feed over two radials
        (K9YC choke, avg soil, whip fixed at 8.63 ft). Legacy's AGT-corrected 5-20 deg gain moves
        about 0.4 dB from 0.25 to 0.125 ft; v2's moves less than 0.05 dB."""
        import segrule as SR
        from dataclasses import replace

        def g(rule, seg):
            a = replace(M.Antenna(**self.SHIELDED), soil=M.SOILS["avg"], seg_ft=seg)
            with SR.active(rule):
                r = M.solve(a)
                agt = M.agt(a)
            return M.window(r["G"], 5, 20)[1] - 10 * math.log10(agt)
        d_v2 = g("v2", 0.125) - g("v2", 0.25)
        d_legacy = g("legacy", 0.125) - g("legacy", 0.25)
        self.assertLess(abs(d_v2), 0.05)
        self.assertGreater(abs(d_legacy), 0.2)

    def test_active_restores_the_engine_builder(self):
        import segrule as SR
        orig = M.build
        try:
            with SR.active("v2"):
                self.assertIsNot(M.build, orig)
            self.assertIs(M.build, orig)
        finally:
            M.build = orig          # a broken active() must not leak into the other tests


class TestEnginePromotion(unittest.TestCase):
    """Plan item 1.6 (docs/audit/2026-10-19-sweep-promotion.md): rule v2 promoted into models.build, the
    coil wire at the MO-3's radius with its load spread over its segments, and the shield's grounded drop
    at the kernel floor. build_legacy() is the old builder, kept for regression."""

    SHIELDED = dict(f_mhz=28.15, n_radials=2, feed_ft=5.0, radial_ft=8.627, whip_ft=8.63, insul=M.UL1015,
                    radial_r=M.R_UL1015, coax_choke=M.choke_z(28.15, "k9yc"))
    STACK = dict(f_mhz=3.55, n_radials=2, feed_ft=5.0, radial_ft=24.25, loaded=True, coil_Q=47.0,
                 insul=M.UL1015, radial_r=M.R_UL1015)

    @staticmethod
    def z(c):
        c.xq_card(0)
        return complex(c.get_input_parameters(0).get_impedance()[0])

    def test_legacy_rule_is_the_old_builder(self):
        """build(a, rule='legacy') must equal build_legacy() (the pre-promotion engine, verbatim) exactly,
        or 'legacy' no longer means what the 2026-10-04 grid and the pilot were run with. Revision 4: with every
        switch in models.FEATURES off, which is what 'as it stood' means; with them on the two must differ."""
        from dataclasses import replace
        cases = [M.Antenna(**self.SHIELDED),
                 M.Antenna(3.55, 3, 12.0, 35.0, loaded=True, coil_uH=19.0, coil_Q=47, insul=M.UL1015,
                           radial_r=M.R_UL1015, coax_choke=M.choke_z(3.55, "k9yc"), radio_end="open"),
                 M.Antenna(7.2, 4, 0.25, 35, whip_ft=34, whip="uniform25.4", rise_to_ft=4.0),
                 M.Antenna(50.05, 2, 5.0, 4.82, whip_ft=12.3, coax_choke=0j, layout="pair90")]
        with M.features(**dict.fromkeys(M.FEATURES, False)):
            for a in cases:
                for seg in (0.5, 0.125):
                    b = replace(a, seg_ft=seg)
                    self.assertEqual(self.z(M.build(b, rule="legacy")[0]), self.z(M.build_legacy(b)[0]),
                                     f"{a.f_mhz} MHz at {seg} ft")
        self.assertNotEqual(self.z(M.build(cases[0], rule="legacy")[0]), self.z(M.build_legacy(cases[0])[0]))
        self.assertEqual(M.FEATURES, dict.fromkeys(M.FEATURES, True))        # features() restored every switch

    def _budget(self, seg):
        """Perfect ground, 80 m stack, Q 47, at its own series root: NEC-2's power budget
        (sky + coil I^2R) / sky(lossless twin), and k = coil I^2R / (1 - eta), eta = sky / sky(lossless)
        (the pattern's own coil loss; eta is the same for every coil-wire model tested)."""
        from dataclasses import replace
        a = M.Antenna(**self.STACK, soil=None, seg_ft=seg)
        s = M.CoilSurrogate(a)
        L = M.scan_then_bisect(s.z_of_L, *M.COIL_L_RANGE, 400)[0]
        a = replace(a, coil_uH=L)
        r = M.solve(a, currents=True)
        sky0 = M.agt(a)                                  # lossless twin, perfect ground
        eta = r["sky"] / sky0
        coil = r["lumped_frac"] / sky0
        return (r["sky"] + r["lumped_frac"]) / sky0, coil / (1 - eta), L

    def test_coil_wire_closes_the_power_budget(self):
        """The 0.8 in one-segment coil wire left 27 % of P_in unaccounted for over perfect ground
        (budget 0.73, k 0.65, L 23.6 uH). At the MO-3's radius, 4.5 in long, one segment at 0.5 ft and two at
        0.25 ft (load spread): budget 1.022 / 1.027, k 1.029 / 1.036. Revision 4, the measured 8 in coil: as ONE
        segment at 0.5 ft the budget is 1.056 and k 1.075; in two segments at 0.5 ft and three at 0.25 ft, budget
        1.017 / 1.033 and k 1.023 / 1.045. The grid's own 0.5 ft is held to 2.5 % and 3 %, the finer grid to 4 % and
        5 %."""
        for seg, bmax, kmax in ((0.5, 0.025, 0.03), (0.25, 0.04, 0.05)):
            budget, k, L = self._budget(seg)
            self.assertLess(abs(budget - 1), bmax, f"seg {seg}: budget {budget:.3f}, L {L:.2f}")
            self.assertLess(abs(k - 1), kmax, f"seg {seg}: k {k:.3f}")

    def test_surrogate_exact_with_the_load_spread(self):
        """The coil's load is spread over its segments (revision 4: two at the grid's 0.5 ft, three at 0.25 ft):
        Z_in is then a degree-n rational function of the load, not bilinear, and a 3-point fit is wrong by ohms."""
        from dataclasses import replace
        for seg, n in ((0.5, 2), (0.25, 3)):
            a = M.Antenna(**self.STACK, seg_ft=seg)
            s = M.CoilSurrogate(a)
            self.assertEqual(s.n, n)
            for L in (5.0, 30.0, 38.0):
                self.assertLess(abs(s.z_of_L(L) - M.zin(replace(a, coil_uH=L))), 1e-5, f"seg {seg}, L {L}")

    def test_grounded_drop_at_the_kernel_floor(self):
        """The shield's drop into the soil at the radio end is segmented at the thin-wire floor at every
        grid (7 x 0.87 in). The reason, in NEC: the 10 m lambda/4 at a 12 ft feed over three radials
        (K9YC choke, grounded end, whip fixed) moved 0.21 dB from 0.5 to 0.125 ft with the drop on the
        grid; at the floor it moves under 0.1 dB."""
        from dataclasses import replace
        a = M.Antenna(28.15, 3, 12.0, 8.654, whip_ft=8.574, insul=M.UL1015, radial_r=M.R_UL1015,
                      coax_choke=M.choke_z(28.15, "k9yc"))
        for seg in (0.5, 0.25):
            _, info = M.build(replace(a, seg_ft=seg))
            self.assertEqual(info["end_nseg"], math.floor(0.5 * M.FT / (M.KERNEL_K * M.RG400_SHIELD_R)))

        def g(seg):
            b = replace(a, seg_ft=seg)
            r = M.solve(b)
            return M.window(r["G"], 5, 20)[1] - 10 * math.log10(M.agt(b))
        self.assertLess(abs(g(0.125) - g(0.5)), 0.1)

    def test_choke_off_the_source_junction(self):
        """v2 (promoted): the choke's centre is at least 0.2 m from the feed junction at every grid."""
        from dataclasses import replace
        a = M.Antenna(**self.SHIELDED)
        h = a.feed_ft * M.FT
        for seg in (0.5, 0.25, 0.125, 0.0625):
            _, info = M.build(replace(a, seg_ft=seg))
            self.assertGreater(math.dist(info["choke_xyz"], (0.0, 0.0, h)), 0.2, f"seg {seg}")

    def test_thin_wire_floor(self):
        """No multi-segment whip section has segments shorter than KERNEL_K x its radius (promoted v2)."""
        from dataclasses import replace
        a = replace(M.Antenna(**self.SHIELDED), seg_ft=0.125, whip_ft=21.84)
        c, info = M.build(a)
        c.xq_card(0)
        tags = list(c.get_structure_currents(0).get_current_segment_tag())
        secs = M.whip_sections(a.whip_ft, a.whip, a.seg_ft)
        secs[0] = (secs[0][0] + M.MOUNT_IN * M.IN, secs[0][1])     # revision 4: the mount is part of the first section
        self.assertGreater(max(tags.count(1 + k) for k in range(len(secs))), 1)
        for k, (L, r) in enumerate(secs):
            n = tags.count(1 + k)
            if n > 1:
                self.assertGreaterEqual(L / n, 0.999 * M.KERNEL_K * r, f"section {k}: {n} segments")

    def test_using_restores_the_engine_rule(self):
        keep = M.ENGINE_RULE
        with M.using("legacy"):
            self.assertEqual(M.rule_of()["choke_at"], "junction")
        self.assertEqual(M.ENGINE_RULE, keep)
        self.assertEqual(M.rule_of()["choke_at"], "run")


class TestRevision4(unittest.TestCase):
    """Builder revision 4 (docs/project-mandate.md section 7a; docs/audit/2026-11-14-builder-revision-4.md): conductor
    loss, the owner's measured mount and stack, the rms scaling of the common-mode current, the 5/8-wave length.
    sweep/ladder.py proves the same switches against the stored results; these catch each one being undone."""

    QW = dict(f_mhz=14.075, n_radials=2, feed_ft=5.0, radial_ft=17.3, whip_ft=17.0, insul=M.UL1015, radial_r=M.R_UL1015)

    @staticmethod
    def top_in(a):
        """Height of the highest point of the vertical wires above the feed, inches (NEC reports wavelengths)."""
        c, info = M.build(a)
        c.xq_card(0)
        sc = c.get_structure_currents(0)
        lam = M.C0 / a.f_mhz
        vert = set(info["whip_tags"]) | {info["mo3_tag"], info["coil_tag"]}
        tops = [(z + l / 2) * lam for t, z, l in zip(sc.get_current_segment_tag(), sc.get_current_segment_center_z(),
                                                     sc.get_current_segment_length()) if t in vert]
        return (max(tops) - a.feed_ft * M.FT) / M.IN, info

    def test_mount_and_stack_lengths(self):
        """Owner's measurements (mandate 5b): the whip starts 1 in above the bracket; with the MO-3, the coil starts
        at 56.25 in and the whip at 64.25 in; a base coil puts its 8 in and the mount's 1 in under the whip."""
        w = 17.0 * 12
        self.assertAlmostEqual(self.top_in(M.Antenna(**self.QW))[0], w + 1.0, delta=0.01)
        self.assertAlmostEqual(self.top_in(M.Antenna(**self.QW, base_coil=True))[0], w + 9.0, delta=0.01)
        top, info = self.top_in(M.Antenna(**dict(self.QW, f_mhz=3.55, whip_ft=25.0), loaded=True, coil_uH=37.0))
        self.assertAlmostEqual(top, 300.0 + 64.25, delta=0.01)
        self.assertEqual(info["coil_nseg"], 2)
        self.assertAlmostEqual(M.mo3_in() + M.coil_in(), 64.25)
        with M.features(mount=False):
            self.assertAlmostEqual(self.top_in(M.Antenna(**self.QW))[0], w, delta=0.01)

    def test_conductor_loss_on_real_ground_only(self):
        """Loss adds series resistance over real soil (0.2 to 1.6 ohm on the ladder's rows) and must not touch
        the perfect-ground AGT twin, or the AGT would no longer measure NEC's own power error."""
        from dataclasses import replace
        a = M.Antenna(**self.QW)
        with M.features(loss=False):
            z0, t0 = M.zin(a), M.zin(a.perfect_lossless())
        dz = M.zin(a) - z0
        self.assertGreater(dz.real, 0.1)
        self.assertLess(dz.real, 2.5)
        self.assertEqual(M.zin(a.perfect_lossless()), t0)
        self.assertEqual(M.zin(replace(a, soil=None)), t0)          # perfect ground: no LD 5, whatever the flag
        self.assertEqual(M.zin(replace(a, loss=False)), z0)

    def test_common_mode_current_is_rms_at_100_w(self):
        """NEC's currents are peak phasors at 1 V: the rms current at 100 W into the feed is |I| sqrt(100 / (|I_feed|^2 R)).
        Until revision 4 it was divided by sqrt(2) again."""
        a = M.Antenna(**self.QW, coax_choke=0j)
        r = M.solve(a)
        c, info = M.build(a)
        c.xq_card(0)
        sc = c.get_structure_currents(0)
        I, tags = np.array(sc.get_current()), np.array(sc.get_current_segment_tag())
        z = complex(c.get_input_parameters(0).get_impedance()[0])
        p_real = 0.5 * abs(I[0]) ** 2 * z.real                     # watts, peak phasors
        foot = abs(I[np.where(tags == info["foot_tag"])[0][0]]) / math.sqrt(2)      # rms amps at p_real watts
        self.assertAlmostEqual(r["cm_I_foot_A"], foot * math.sqrt(100.0 / p_real), places=9)

    def test_five_eighths_is_bracket_to_tip(self):
        """0.625 lambda is the radiator from the bracket to the tip: the whip is shorter by the mount's 1 in and the
        base coil's 8 in (10 m, where the whip is not shortened further for the coil's minimum)."""
        import compute
        cfg = dict(band="10 m", mode="CW", f_mhz=28.15, seg_lo=28.0, seg_hi=28.3, loaded=False, erp_cap_W=None,
                   n=2, feed_ft=5.0, tip_ft=None, radial_ft=8.6, radial_length="1.00 x sym", radial_kind="sym",
                   radial_factor=1.0, whip_mode="5/8", eps_r=3.5, coil_Q=None, soil_name="avg",
                   soil=[0.005, 13.0], offsets_pct=[], choke_ohm=None, layout="even", loading=None)
        r = compute.run_config(cfg, sweep=False)
        self.assertEqual(r["solver_status"], "fixed_5/8_base_coil_post_NEC")
        self.assertAlmostEqual(r["ops"][0]["whip_ft"] * 12 + 9.0, 0.625 * M.LAMBDA_FT / 28.15 * 12, delta=0.01)
        self.assertTrue(compute.antenna_of(cfg).base_coil)

    def test_five_eighths_stores_a_wide_whip_length_axis(self):
        """A 5/8 wave whip is set, not tuned, and feed R moves about 1.4 ohm per inch of it: every 5/8 row stores its
        impedance from 8 % short to 4 % long beside the grid's own +/-2 %; a quarter wave stores the grid's only."""
        import compute
        cfg = dict(band="10 m", mode="CW", f_mhz=28.15, seg_lo=28.0, seg_hi=28.3, loaded=False, erp_cap_W=None,
                   n=2, feed_ft=5.0, tip_ft=None, radial_ft=8.6, radial_length="1.00 x sym", radial_kind="sym",
                   radial_factor=1.0, whip_mode="5/8", eps_r=3.5, coil_Q=None, soil_name="avg",
                   soil=[0.005, 13.0], offsets_pct=[-2, -1, -0.5, 0.5, 1, 2], choke_ohm=None, layout="even", loading=None)
        r = compute.run_config(cfg)
        w0 = r["ops"][0]["whip_ft"]
        off = sorted(round(100 * (i["whip_ft"] / w0 - 1), 3) for i in r["imp"] if i["kind"] == "offset")
        self.assertEqual(off, [-8.0, -6.0, -4.0, -3.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0, 3.0, 4.0])
        R = {round(100 * (i["whip_ft"] / w0 - 1), 3): i["R"] for i in r["imp"] if i["kind"] == "offset"}
        self.assertGreater(R[-8.0], R[-2.0]); self.assertGreater(R[-2.0], R[2.0]); self.assertGreater(R[2.0], R[4.0])
        self.assertGreater(R[-8.0] - R[4.0], 30.0)             # R falls as the whip lengthens away from the half wave
        q = compute.run_config(dict(cfg, whip_mode="1/4"))
        self.assertEqual(sum(1 for i in q["imp"] if i["kind"] == "offset"), 6)


class TestClosureGuard(unittest.TestCase):
    """Plan item 1.9 (docs/audit/2026-10-19-choke-load-fix.md): every lumped load in a sweep model books
    its own dissipation right (sweep/closure.py), and the AGT a shielded row gets is the twin line at the
    row's own shield share (models.agt_parts). The K9YC choke beside the v2 stub's bend was booked 2.6-3.7 %
    high in its clean-fed chain and the review's 8.7 % at the gate pin was that plus the feed junction."""

    _SET = None

    @classmethod
    def models(cls):
        import closure as CL
        if cls._SET is None:
            cls._SET = CL.reference_set()
        return cls._SET

    def test_every_lumped_load_closes(self):
        """The coil (Q 47), the K9YC choke and the AGT line on the reference set (80 / 40 m stack with the
        choke, 20 m with the choke, 60 m stack with the ideal choke), at the grid's 0.5 ft and at 0.25 ft:
        each load's booking error within its stated tolerance (choke 1 %, coil 4 %), or immaterial; the twin linear
        in the shield share. Revision 4: the 8 in coil in two segments books +1.9 % at the grid's 0.5 ft, held here to
        2.5 % (as one segment it booked +7.5 %); +3.85 % at 0.25 ft."""
        import closure as CL
        from dataclasses import replace
        for lab, a in self.models().items():
            for seg in (0.5, 0.25):
                b = replace(a, seg_ft=seg)
                for name, d in CL.load_closure(b).items():
                    self.assertTrue(d["ok"], f"{lab} at {seg} ft: {name} booking error {100 * d['error']:+.2f} %")
                    if name == "coil" and seg == 0.5:
                        self.assertLess(abs(d["error"]), 0.025, f"{lab}: coil booking error at the grid's own 0.5 ft")
                if b.coax_choke:
                    s14, s416, corr, ok = CL.agt_line(b, M.solve(b)["shield_frac"])
                    self.assertTrue(ok, f"{lab} at {seg} ft: AGT line slopes {s14:+.4f} / {s416:+.4f}")

    def test_guard_fails_the_v2_choke(self):
        """The guard can fail for its reason: with the choke back on the v2 stub's outer segment (beside the
        bend) it must refuse the 80 m and 40 m rows (measured: +2.6 % and +3.5 % at 0.5 and 0.25 ft)."""
        import closure as CL
        for lab in ("80 m stack, K9YC choke", "40 m stack, K9YC choke"):
            with M.using("v2"):
                d = CL.load_closure(self.models()[lab])
            self.assertFalse(d["choke"]["ok"], f"{lab}: v2 choke error {100 * d['choke']['error']:+.2f} %")

    def test_guard_refuses_a_load_it_does_not_know(self):
        """A lossy LD card with no role in the guard (a future transformer or L-network loss card, until it is
        given one) must fail the guard, not pass silently."""
        import closure as CL
        a = self.models()["20 m 2 x 17.3 ft, K9YC choke"]
        deck = CL.deck_of(a.perfect_lossless())
        deck["ld"].append((4, 1, 3, 3, 5.0, 10.0, 0))
        with self.assertRaises(CL.ClosureFailure):
            CL.load_roles(a, deck)
        deck["ld"][-1] = (0, 1, 3, 3, 5.0, 1e-6, 0)
        with self.assertRaises(CL.ClosureFailure):
            CL._deck_loads(deck)

    def test_agt_parts_evaluates_the_line_at_the_rows_share(self):
        """models.agt_parts: the AGT applied to a shielded row is T(c), the twin at the choke's R x 1, 4 and 16,
        evaluated at the row's own shield share (80 m gate pin: +0.04 dB against the single twin's +0.15 dB);
        recomputed here from three independent twin runs."""
        from dataclasses import replace
        a = self.models()["80 m stack, K9YC choke"]
        sf = M.solve(a)["shield_frac"]
        p = M.agt_parts(a, sf)
        zc = complex(a.coax_choke)
        pts = sorted(M.agt_twin(replace(a, coax_choke=complex(s * zc.real, zc.imag)))[::-1] for s in (1, 4, 16))
        (c0, t0), (c1, t1), (c2, t2) = pts
        s = (t1 - t0) / (c1 - c0) if sf <= c1 else (t2 - t1) / (c2 - c1)
        self.assertAlmostEqual(p["agt"], t1 + s * (sf - c1), places=9)
        self.assertAlmostEqual(p["agt_twin"], M.agt_twin(a)[0], places=12)
        self.assertLess(p["agt"], 0.99 * p["agt_twin"])     # the row takes about half the twin's share
        self.assertGreater(sf, 0.3)

    def test_agt_parts_falls_back_where_the_line_is_not_linear(self):
        """Where T(c) is not linear (6 m, the shield near resonance) agt_parts must not extrapolate: it returns
        the single twin. Pilot rows reached +0.74 dB of extrapolated 'correction' there before this rule."""
        from dataclasses import replace
        lam = M.LAMBDA_FT / 50.15
        a = M.Antenna(50.15, 2, 5.0, 0.2425 * lam, whip_ft=0.2425 * lam, radial_r=M.R_UL1015,
                      coax_choke=M.choke_z(50.15, "k9yc"), soil=M.SOILS["poor"])
        p = M.agt_parts(a, M.solve(a)["shield_frac"])
        self.assertIsNone(p["slope"])
        self.assertEqual(p["agt"], p["agt_twin"])


class TestHeightCaveat(unittest.TestCase):
    """Plan item 1.3: every row at a feed above 4 ft carries HT-UNCAL (no calibration with a stated
    geometry above 48 in), in the flags and in the rendered report."""

    def test_flag_above_4ft_only(self):
        import analyse as A
        mk = lambda feed: {"cfg": {"feed_ft": feed, "tip_ft": None, "loaded": False, "whip_mode": "1/4",
                                   "n": 2, "layout": "even"}, "band": "20 m", "soil": "avg"}
        self.assertIn("HT-UNCAL", A.flags(mk(5.0)))
        self.assertIn("HT-UNCAL", A.flags(mk(12.0)))
        self.assertNotIn("HT-UNCAL", A.flags(mk(4.0)))
        self.assertNotIn("HT-UNCAL", A.flags(mk(3.0)))

    def test_rendered_report_carries_the_caveat_on_every_5ft_row(self):
        """Reads the shipped report: every row of GEN:rec5 and GEN:station (both at a 5 ft feed) has
        HT-UNCAL in its Flags column, and the 5 ft columns of GEN:height / kitref / gain are marked."""
        import re
        text = open(os.path.join(ROOT, "docs", "audit", "2026-10-04-sweep-results.md"), encoding="utf-8").read()
        for blk in ("rec5", "station"):
            body = re.search(rf"<!-- GEN:{blk} -->\n(.*?)<!-- /GEN:{blk} -->", text, re.S).group(1)
            rows = [l for l in body.splitlines() if l.startswith("| ") and not l.startswith("| Band")]
            self.assertTrue(rows)
            for l in rows:
                self.assertIn("HT-UNCAL", l.rstrip(" |").split("|")[-1], l[:40])
            self.assertIn("HT-UNCAL, ‡: feed above 4 ft", body)
        for blk, mark in (("height", "| 5 ft ‡ |"), ("kitref", "Kit at 5 ft ‡"), ("gain", "Kit at 5 ft ‡")):
            body = re.search(rf"<!-- GEN:{blk} -->\n(.*?)<!-- /GEN:{blk} -->", text, re.S).group(1)
            self.assertIn(mark, body, blk)


if __name__ == "__main__":
    unittest.main()
