#!/usr/bin/env python3
"""Prove every sweep test bites: re-introduce the defect each test exists to catch
(by editing the module's SOURCE in memory and re-executing it in place), run the
test, and require it to FAIL. Then restore and require it to pass again.

    .venv/bin/python sweep/tests/prove_bites.py
"""
import importlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import test_sweep as T   # noqa: E402

# (module, original snippet, mutated snippet, test)
MUTATIONS = [
    ("options", "if not flat and tipv > fh:", "if False:",
     "TestExpansion.test_tip_above_feed_skipped"),
    ("options", "if val != 1.0 and not (flat or tipv == 2.0):", "if False:",
     "TestExpansion.test_short_long_radials_only_on_subset"),
    ("options", "fh - tipv < L * math.sin", "fh - tipv < 2 * L * math.sin",
     "TestExpansion.test_drop_constraint_45deg"),
    ("options", "if n != 4:", "if False:",
     "TestExpansion.test_quarter_wave_loaded_only_with_four"),
    ("options", 'and applies(r["applies_to"], band, loaded)', "",
     "TestExpansion.test_applies_to"),
    ("store", "h.update(fh.read())", "pass",
     "TestCacheKey.test_key_changes_when_code_changes"),
    ('store', '"canary": round(canary_R, 4), ', "",
     "TestCacheKey.test_key_covers_segmentation_canary_and_tolerances"),
    ("models", "(lin * (np.sin(th) * wt)[:, None])", "(lin * (wt)[:, None])",
     "TestAGT.test_integral_of_known_patterns"),
    ("score", "gc = g - agt_db", "gc = g",
     "TestAGT.test_score_subtracts_agt"),
    # the solver has TWO guards (bracket |R| filter and the root's own |R| check);
    # removing both is the defect, so both are mutated together
    ("models", ["if z0.imag < 0 <= z1.imag and abs(z0.real) < r_max and abs(z1.real) < r_max:",
                "if abs(zfun(r).real) < r_max:"],
     ["if (z0.imag < 0) != (z1.imag < 0):", "if True:"],
     "TestCoilSolver.test_rejects_parallel_resonance_real_nec"),
    ("models", ["if z0.imag < 0 <= z1.imag and abs(z0.real) < r_max and abs(z1.real) < r_max:",
                "if abs(zfun(r).real) < r_max:"],
     ["if z0.imag < 0 <= z1.imag:", "if True:"],
     "TestCoilSolver.test_rejects_high_R_crossing_synthetic"),
    ("score", "return complex(x / qu if x > 0 else 0.0, x)", "return complex(0.0, x)",
     "TestStationLosses.test_lnet_hand_computed"),
    ("score", "return complex(x / qu if x > 0 else 0.0, x)", "return complex(x / qu, x)",
     "TestStationLosses.test_lnet_hand_computed"),
    ("score", "return 10 * math.log10((a * a - p * p) / (a * (1 - p * p)))",
     "return 10 * math.log10((a * a - p) / (a * (1 - p)))",
     "TestStationLosses.test_extra_coax_loss_matches_coax_loss_py"),
    ("score", "gi = g * 10 ** (-ml_db / 10.0)", "gi = g * 10 ** (-2 * ml_db / 10.0)",
     "TestStationLosses.test_extra_coax_loss_matches_coax_loss_py"),
    ("score", "alpha_l = ml_db / (20 * math.log10(math.e))", "alpha_l = ml_db / (10 * math.log10(math.e))",
     "TestStationLosses.test_line_transform_agrees_with_swr_at_radio"),
    ("score", "L, st, n, _ = M.scan_then_bisect(zf, *M.COIL_L_RANGE, 2000, M.TOL[\"r_max_root\"], 60)",
     "L = None if (zf(M.COIL_L_RANGE[0]).imag > 0 or zf(M.COIL_L_RANGE[1]).imag < 0) else "
     "M.scan_then_bisect(zf, *M.COIL_L_RANGE, 2000)[0]",
     "TestStationLosses.test_base_coil_above_self_resonance"),
    ("compute", "coil_min = L0 is None and surrogate", "coil_min = False and surrogate",
     "TestCoilAtMinimum.test_40m_long_radials_shorten_the_whip"),
    ("options", "if kind == \"sym\" and val == 1.0:", "if False:",
     "TestEpsSubset.test_eps_rows_only_on_subset"),
    # ---- result paths (code review F9), feed match (F7), 60 m (F1), choke (F3), F5, F8, F10
    ("models", 'out["G"] = G[::-1, :]', 'out["G"] = G', "TestResultPaths.test_elevation_axis_orientation"),
    ("models", "return (10 * math.log10(per_az.min()), 10 * math.log10(per_az.mean()),\n            10 * math.log10(per_az.max())",
     "return (10 * math.log10(per_az.max()), 10 * math.log10(per_az.mean()),\n            10 * math.log10(per_az.min())",
     "TestResultPaths.test_window_worst_mean_aimed_and_linear_weighting"),
    ("models", "per_az = (10 ** (G[m, :] / 10)).mean(axis=0)", "per_az = 10 ** (G[m, :].mean(axis=0) / 10)",
     "TestResultPaths.test_window_worst_mean_aimed_and_linear_weighting"),
    ("models", "return replace(self, soil=None, coil_Q=0.0, loss=False)", "return replace(self, soil=None, loss=False)",
     "TestResultPaths.test_agt_twin_is_lossless"),
    ("models", 'return sky + L["lumped_frac"], L["shield_frac"]', 'return sky, L["shield_frac"]',
     "TestResultPaths.test_agt_energy_balance_with_a_lossy_choke"),
    ("models", "        return replace(self, soil=None, coil_Q=0.0, loss=False)",
     "        ch = self.coax_choke\n        if ch:\n            ch = complex(0.0, abs(ch))\n"
     "        return replace(self, soil=None, coil_Q=0.0, loss=False, coax_choke=ch)",
     "TestResultPaths.test_agt_twin_is_lossless"),        # plan 1.9: v3 no longer resonates at the 15 m point
    ("score", "loss = coax + atu + fmd + base_db", "loss = coax + atu + fmd",
     "TestResultPaths.test_base_coil_loss_charged"),
    ("score", "atu, _, _, _ = lnet(z_at_radio(zf, f, feet, ml), qu)", "atu = 0.0",
     "TestResultPaths.test_internal_atu_loss_charged"),
    ("score", "fmd, _, _, _ = lnet(zf, qu)", "fmd = 0.2",
     "TestResultPaths.test_feedpoint_match_loss_is_computed_and_flagged"),
    ("score", 'hw = 1 if match == "feedpoint match" else 0', "hw = 0",
     "TestResultPaths.test_feedpoint_match_loss_is_computed_and_flagged"),
    ("score", "HAZ = lambda tip: 2 if tip <= 3 else (1 if tip < 8 else 0)", "HAZ = lambda tip: 0",
     "TestResultPaths.test_tip_hazard_orders_ties"),
    ("score", '"rank_dBW": 10 * math.log10(p_used) + gc - loss,', '"rank_dBW": p_dbw + gc - loss,',
     "TestResultPaths.test_60m_rank_is_delivered_eirp_under_the_cap"),
    ("score", "        if not ok:\n            continue\n        c = json.loads(js)\n        if eps_r",
     "        c = json.loads(js)\n        if eps_r",
     "TestResultPaths.test_headline_rows_drop_agt_failures_and_take_the_better_point"),
    ("score", 'if (b["agt_xcheck"], -b["rank"]) > (cand["agt_xcheck"], -cand["rank"]):', "if False:",
     "TestResultPaths.test_headline_rows_drop_agt_failures_and_take_the_better_point"),
    ("score", 'reg[k][r["gkey"]] = max(reg[k][r["gkey"]]', 'reg[k][r["gkey"]] = min(reg[k][r["gkey"]]',
     "TestResultPaths.test_robust_is_minimax_regret"),
    ("compute", "return _gamma(complex(z.real * agt, z.imag))", "return _gamma(z)",
     "TestResultPaths.test_min_swr_objective_uses_agt"),
    ("models", "return [a0, a0 + math.pi / 2]", "return [a0, a0 + math.pi]",
     "TestResultPaths.test_pair90_and_shield_route"),
    ("models", "return start + g / 2", "return start", "TestResultPaths.test_pair90_and_shield_route"),
    ("models", "y = CHOKE_Q * (f_mhz / f0 - f0 / f_mhz)",
     "y = CHOKE_Q * (f0 / f_mhz - f_mhz / f0)", "TestResultPaths.test_k9yc_choke_model"),
    # round 2: the pilot's misreading of K9YC (5 kOhm as the PARALLEL R_C)
    ("models", "return complex(rs, -y * rs)", "return complex(rs) / complex(1, y)",
     "TestResultPaths.test_k9yc_choke_model"),
    ("compute", 'coax_ft=float(cfg.get("coax_ft", 25.0))', "coax_ft=25.0",
     "TestResultPaths.test_coax_length_and_radio_end_reach_nec"),
    ("models", "c.geometry_complete(1 if a.coax_choke is not None else 0)", "c.geometry_complete(0)",
     "TestResultPaths.test_coax_length_and_radio_end_reach_nec"),
    ("models", "ns = nseg(stub, a.seg_ft, RG400_SHIELD_R, kk, 5)", "ns = 5",   # v3 (plan 1.9): the run stub
     "TestResultPaths.test_stub_is_refined_with_the_segmentation"),
    ("compute", 'r["lumped_frac"] <= M.ENERGY_MAX', 'r["lumped_frac"] <= 1e9',
     "TestResultPaths.test_energy_check_flags_rows"),
    ("score", 'agt_ok = abs(agt_db) <= tol_db and bool(op.get("energy_ok", 1))',
     'agt_ok = abs(agt - 1) <= 0.25 and bool(op.get("energy_ok", 1))',
     "TestResultPaths.test_agt_tolerance_is_symmetric_in_dB"),
    ("score", 'agt_ok = abs(agt_db) <= tol_db and bool(op.get("energy_ok", 1))',
     "agt_ok = abs(agt_db) <= tol_db", "TestResultPaths.test_energy_check_flags_rows"),
    ("score", 'supports = (1 if c["feed_ft"] >= 8 else 0) + (c["n"] if tip >= TALL_SUPPORT_FT else 0)',
     'supports = c["n"] + (1 if c["feed_ft"] >= 8 else 0)', "TestResultPaths.test_tall_tip_supports_count"),
    ("options", "if fh in bracket and (not flat or n != 3 or loaded):", "if False:",
     "TestResultPaths.test_height_bracket_subset"),
    ("compute", 'w0 = _whip_for_coil_min(a, f, w0, 0.52 * lam - under, res, "5/8")', "pass",
     "TestResultPaths.test_6m_five_eighths_whip_shortened_for_coil_minimum"),
    ("options", 'msgs.append(f"{sheet}/{var} = {val!r} is enabled but NOT IMPLEMENTED by the sweep code")', "pass",
     "TestWorkbookAudit.test_unknown_row_is_reported_and_contradiction_raises"),
    ("options", 'if lay == "pair90" and n != 2:', "if False:",
     "TestExpansion.test_pair90_only_two_radials_and_base_loading_has_no_nec_q"),
    # round 2: an empty GEN block was never matched, so --check passed on a report without tables
    ("report_gen", 'rf"(<!-- GEN:{name} -->\\n)(.*?)\\n?(<!-- /GEN:{name} -->)"',
     'rf"(<!-- GEN:{name} -->\\n)(.*?)\\n(<!-- /GEN:{name} -->)"',
     "TestReportGen.test_empty_block_is_filled"),
    ("options", 'for q in (q_list if ld != "base" else [None]):', "for q in q_list:",
     "TestExpansion.test_pair90_only_two_radials_and_base_loading_has_no_nec_q"),
    ("score", "if swr_radio <= 1.5:", "if swr_radio < 1.6:",
     "TestStationLosses.test_match_classes"),
    ("score", "tx_cap = float(cap) / 10 ** ((peak - loss - DBD) / 10)",
     "tx_cap = float(cap) / 10 ** ((peak - loss) / 10)",
     "TestStationLosses.test_60m_power_for_cap"),
    ("score", "if d <= tie:", "if d <= 2 * tie:",
     "TestReportingRule.test_classes"),
    ("score", "r[\"cls\"] = \"real\" if holds else \"large here, sign not robust\"", "r[\"cls\"] = \"real\"",
     "TestReportingRule.test_classes"),
    # ---- plan item 1.3 (2026-10-19): the staged segmentation rule, the height caveat, the hygiene report
    ("segrule", '"legacy": {"kernel_k": 0.0, "choke_at": "junction"}',
     '"legacy": {"kernel_k": KERNEL_K, "choke_at": "junction"}',
     "TestSegRule.test_segrule_legacy_reproduces_engine"),
    ("segrule", '"v2": {"kernel_k": KERNEL_K, "choke_at": "stub_end"}',
     '"v2": {"kernel_k": KERNEL_K, "choke_at": "junction"}',
     "TestSegRule.test_v2_choke_off_the_source_junction"),
    ("segrule", '"v2": {"kernel_k": KERNEL_K, "choke_at": "stub_end"}',
     '"v2": {"kernel_k": KERNEL_K, "choke_at": "junction"}',
     "TestSegRule.test_v2_converges_where_legacy_does_not"),
    ("segrule", "        n = min(n, max(1, math.floor(length_m / (kernel_k * radius_m))))", "        pass",
     "TestSegRule.test_v2_thin_wire_floor"),
    ("segrule", "        M.build = orig\n", "        pass\n",
     "TestSegRule.test_active_restores_the_engine_builder"),
    ("analyse", 'if c["feed_ft"] > HT_CAL_MAX_FT:', 'if c["feed_ft"] > 2 * HT_CAL_MAX_FT:',
     "TestHeightCaveat.test_flag_above_4ft_only"),
    # ---- plan item 1.6 (2026-10-19): v2 promoted, the coil wire, the grounded drop (since plan 1.9 the
    # engine's rule is v3 = v2 with the choke on a straight run, so these mutate the v3 entry)
    ("models", '"legacy": {"kernel_k": 0.0, "choke_at": "junction", "coil_r": COIL_R_LEGACY, "coil_seg": "one",', '"legacy": {"kernel_k": 0.0, "choke_at": "junction", "coil_r": None, "coil_seg": "one",',
     "TestEnginePromotion.test_legacy_rule_is_the_old_builder"),
    ("models", '"legacy": {"kernel_k": 0.0, "choke_at": "junction", "coil_r": COIL_R_LEGACY, "coil_seg": "one",', '"legacy": {"kernel_k": 0.0, "choke_at": "stub_end", "coil_r": COIL_R_LEGACY, "coil_seg": "one",',
     "TestEnginePromotion.test_legacy_rule_is_the_old_builder"),
    ("models", '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"}', '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": COIL_R_LEGACY, "coil_seg": "grid", "end_seg": "floor"}',
     "TestEnginePromotion.test_coil_wire_closes_the_power_budget"),
    ("models", '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"}', '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "one", "end_seg": "floor"}',
     "TestEnginePromotion.test_coil_wire_closes_the_power_budget"),
    ("models", "loss += float(np.sum(np.abs(I[idx]) ** 2)) * rc", "loss += float(np.abs(I[idx[0]]) ** 2) * rc",
     "TestEnginePromotion.test_coil_wire_closes_the_power_budget"),
    ("models", "        zc = zc / nc                                    # spread equally",
     "        zc = zc * 1.0                                   # spread equally",
     "TestEnginePromotion.test_coil_wire_closes_the_power_budget"),
    ("models", 'self.n = n = max(1, int(info.get("coil_nseg") or 1))', "self.n = n = 1",
     "TestEnginePromotion.test_surrogate_exact_with_the_load_spread"),
    ("models", '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"}', '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "grid"}',
     "TestEnginePromotion.test_grounded_drop_at_the_kernel_floor"),
    ("models", '"v3": {"kernel_k": KERNEL_K, "choke_at": "run", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"}', '"v3": {"kernel_k": KERNEL_K, "choke_at": "junction", "coil_r": None, "coil_seg": "grid", "end_seg": "floor"}',
     "TestEnginePromotion.test_choke_off_the_source_junction"),
    ("models", "        n = min(n, max(1, math.floor(length_m / (kernel_k * radius_m))))", "        pass",
     "TestEnginePromotion.test_thin_wire_floor"),
    ("models", "        ENGINE_RULE = keep[0]\n", "        pass\n",
     "TestEnginePromotion.test_using_restores_the_engine_rule"),
    # ---- plan item 1.9 (2026-10-19): the choke on a straight run, the AGT at the row's share, the closure guard
    ("models", '"v3": {"kernel_k": KERNEL_K, "choke_at": "run",', '"v3": {"kernel_k": KERNEL_K, "choke_at": "stub_end",',
     "TestClosureGuard.test_every_lumped_load_closes"),            # the old choke segment, beside the bend
    ("models", "    out.update(agt=T1 + s * (shield_frac - c1), slope=s)", "    out.update(slope=s)",
     "TestClosureGuard.test_agt_parts_evaluates_the_line_at_the_rows_share"),
    ("models", "    if abs(s01 - s12) > max(LINE_ABS, LINE_REL * abs(s12)) or not (c0 - reach <= shield_frac <= c2 + reach):",
     "    if False:", "TestClosureGuard.test_agt_parts_falls_back_where_the_line_is_not_linear"),
    ("closure", 'LOAD_TOL = {"coil": 0.04, "choke": 0.01, "probe": 0.01}',
     'LOAD_TOL = {"coil": 0.04, "choke": 0.05, "probe": 0.01}', "TestClosureGuard.test_guard_fails_the_v2_choke"),
    ("closure", "        err = m / t0\n", "        err = 0.0 * m / t0\n", "TestClosureGuard.test_guard_fails_the_v2_choke"),
    ("closure", '            raise ClosureFailure(f"lossy LD card {ld} has no role in the closure guard; add it, do not skip it")',
     "            pass", "TestClosureGuard.test_guard_refuses_a_load_it_does_not_know"),
    ("closure", "        cd = clean_deck(deck, segs[place[0]][0])\n", "        cd = dict(deck, src=(1, 1))\n",
     "TestClosureGuard.test_every_lumped_load_closes"),          # no clean feed: the junction's error is charged
    # ---- builder revision 4 (2026-11-14): the mount and stack, conductor loss, the two chokes, rms scaling, 5/8
    ("models", 'nseg(cl * IN, a.seg_ft, cr, kk, 2 if FEATURES["mount"] else 1)', "nseg(cl * IN, a.seg_ft, cr, kk)",
     "TestEnginePromotion.test_coil_wire_closes_the_power_budget"),   # the 8 in coil wire as one segment
    ("models", 'nseg(cl * IN, a.seg_ft, cr, kk, 2 if FEATURES["mount"] else 1)', "nseg(cl * IN, a.seg_ft, cr, kk)",
     "TestClosureGuard.test_every_lumped_load_closes"),
    ("models", "MOUNT_IN = 1.0 ", "MOUNT_IN = 0.0 ", "TestRevision4.test_mount_and_stack_lengths"),
    ("models", "MO3_STACK_IN = 56.25 ", "MO3_STACK_IN = 54.0 ", "TestRevision4.test_mount_and_stack_lengths"),
    ("models", "ext = (MOUNT_IN + (COIL_STACK_IN if a.base_coil else 0.0)) * IN", "ext = MOUNT_IN * IN",
     "TestRevision4.test_mount_and_stack_lengths"),
    ("models", 'if FEATURES["loss"] and a.loss and a.soil is not None:', "if False:",
     "TestRevision4.test_conductor_loss_on_real_ground_only"),
    ("models", 'if FEATURES["loss"] and a.loss and a.soil is not None:', 'if FEATURES["loss"]:',
     "TestRevision4.test_conductor_loss_on_real_ground_only"),
    ("models", '(1.0 if FEATURES["cm_rms"] else math.sqrt(2))', "math.sqrt(2)",
     "TestRevision4.test_common_mode_current_is_rms_at_100_w"),
    ("models", "return 16 if f_mhz < CHOKE_16T_BELOW_MHZ else 13", "return 13", "TestResultPaths.test_k9yc_choke_model"),
    ("models", "CHOKE_F0 = {13: 11.0, 16: 3.5}", "CHOKE_F0 = {13: 7.0, 16: 3.5}", "TestResultPaths.test_k9yc_choke_model"),
    ("models", "        FEATURES.clear(); FEATURES.update(keep)", "        pass", "TestResultPaths.test_k9yc_choke_model"),
    ("compute", "w0 = 0.625 * lam - under", "w0 = 0.625 * lam", "TestRevision4.test_five_eighths_is_bracket_to_tip"),
    ("compute", "base_coil=post_coil(cfg))", "base_coil=False)", "TestRevision4.test_five_eighths_is_bracket_to_tip"),
    ("options", 'if band == "80 m" and n == 1 and val < 24.0:', "if False:", "TestExpansion.test_counts_by_hand"),
]


def run(test):
    suite = unittest.defaultTestLoader.loadTestsFromName(test, T)
    res = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
    return res.wasSuccessful()


def main():
    missed = 0
    for mod, old, new, test in MUTATIONS:
        m = importlib.import_module(mod)
        src = open(m.__file__).read()
        olds, news = (old, new) if isinstance(old, list) else ([old], [new])
        if any(o not in src for o in olds):
            print(f"SETUP FAIL: snippet not found in {mod}: {olds!r}")
            missed += 1
            continue
        mutated = src
        for o, n in zip(olds, news):
            mutated = mutated.replace(o, n, 1)
        if not run(test):
            print(f"SETUP FAIL: {test} fails BEFORE mutation")
            missed += 1
            continue
        exec(compile(mutated, m.__file__, "exec"), m.__dict__)
        try:
            bit = not run(test)
        finally:
            exec(compile(src, m.__file__, "exec"), m.__dict__)
        restored = run(test)
        missed += (not bit) or (not restored)
        print(f"  {'bites ' if bit else 'MISSED'}{'' if restored else ' (NOT RESTORED)'}  {mod}: "
              f"{olds[0][:48]!r} -> {news[0][:40]!r}   [{test}]")
    print(f"\n{len(MUTATIONS) - missed}/{len(MUTATIONS)} mutations caught")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
