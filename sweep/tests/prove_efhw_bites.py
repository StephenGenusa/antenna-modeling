"""Prove each sweep/tests/test_efhw.py test bites: re-introduce its defect into efhw_models' SOURCE in memory,
re-execute the module in place, run the test, require FAIL; restore, require PASS. One mutant per invariant."""
import importlib, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # review F17: this clone's tree
sys.path.insert(0, os.path.join(ROOT, "sweep")); sys.path.insert(0, os.path.join(ROOT, "sweep", "tests"))
import efhw_models as E
import efhw_run as RN
import efhw_report as RP
import test_efhw as T
assert os.path.dirname(E.__file__) == os.path.join(ROOT, "sweep"), f"efhw_models imported from {E.__file__}, not {ROOT}"

SRC = open(E.__file__).read()
SRC_RUN = open(RN.__file__).read()
SRC_REP = open(RP.__file__).read()
MUTANTS = [
    ("radiator 10 % short on the slopers", "return [F, F + x * math.sqrt(L * L - dz * dz) + z * dz]",
     "return [F, F + x * math.sqrt((0.9 * L) ** 2 - dz * dz) + z * dz]", "TestGeometry.test_wire_counts_and_lengths"),
    ("shield run at 0.2 ft, below the validated span", "    zl = LOW_FT * FT\n    h = J[2]", "    zl = 0.2 * FT\n    h = J[2]",
     "TestGeometry.test_no_wire_below_half_foot"),
    ("choke segment twice its neighbours (a length step beside the load)", "            pC = pA + u * d\n",
     "            pC = pA + u * 2 * d\n", "TestGeometry.test_choke_never_beside_a_bend_junction_or_step"),
    ("choke on the stub's first segment, beside the junction", "        s_choke = STUB_M / 2\n",
     "        s_choke = STUB_M / 10\n", "TestGeometry.test_choke_never_beside_a_bend_junction_or_step"),
    ("place_choke's guard removed", "    if nA < 2:\n        raise PlacementError(f\"choke {s_local:.3f} m into",
     "    if nA < 0:\n        raise PlacementError(f\"choke {s_local:.3f} m into", "TestGeometry.test_placement_refuses_a_choke_beside_a_bend"),
    ("AGT twin keeps the real soil", "        return replace(self, soil=None)", "        return replace(self)",
     "TestAGTTwin.test_twin_is_perfect_ground_and_keeps_only_the_choke"),
    ("AGT twin drops the choke's dissipation", "    return r[\"sky\"] + r[\"choke_frac\"], (r[\"choke_frac\"]",
     "    return r[\"sky\"], (r[\"choke_frac\"]", "TestAGTTwin.test_twin_is_perfect_ground_and_keeps_only_the_choke"),
    # revision after review (2026-10-19)
    ("B1: the old COAX-EXT substitution (ground run = coax_ft when the coax cannot reach the ground)",
     "    if run >= MIN_RUN_M:\n", "    if run < MIN_RUN_M:\n        run = total\n    if True:\n", "TestGeometry.test_coax_axis_is_monotonic"),
    ("B1: the COAX-EXT length probe (shield length checked on every row)", "    if run >= MIN_RUN_M:\n",
     "    if run < MIN_RUN_M:\n        run = 2 * total\n    if True:\n", "TestGeometry.test_wire_counts_and_lengths"),
    ("B4: CP-SHORT route normalisation removed", "self.cp_route != \"vertical\":", "self.cp_route == \"never\":",
     "TestGeometry.test_cp_short_routes_are_one_row"),
    ("D3: the source gap scales with the grid", "    g = e.gap_m\n", "    g = e.gap_m * e.seg_ft / 0.5\n",
     "TestGeometry.test_source_gap_is_fixed_and_graded"),
    ("gap probe: the 100 W scale loses its 1/sqrt(2) (the engine's defect)", "    s = math.sqrt(100.0 / P) / math.sqrt(2)",
     "    s = math.sqrt(100.0 / P)", "TestRowOutputs.test_100W_identity"),
    ("B2: the potential read at 8 radii, no extrapolation to the surface",
     "    return complex(np.linalg.lstsq(A, np.array(vals), rcond=None)[0][0])", "    return complex(vals[-1])",
     "TestRowOutputs.test_end_potentials_against_the_source"),
    ("B3: the AGT acceptance disabled", "    if reasons:\n        flags.append(\"NO-AGT\")",
     "    if False:\n        flags.append(\"NO-AGT\")", "TestRowOutputs.test_agt_acceptance_rejects_a_resonant_twin"),
]
MUTANTS.append(("revised (f): counterpoise default back at the shield radius", "    cp_r: float = R16 ",
                "    cp_r: float = RG400_SHIELD_R ", "TestGeometry.test_counterpoise_default_is_the_thin_wire"))
MUTANTS_RUN = [
    ("B5: NOT-CONV reads only the gains", 'OTHERS = ("cp_re", "sh_re", "choke_W", "V_near_soil", "V_far_soil")', "OTHERS = ()",
     "TestConvergenceFlags.test_not_conv_reads_every_quantity"),
    ("B5: the halving (slow-drift) test removed", "            ok = False                         # slow drift",
     "            ok = True                          # slow drift", "TestConvergenceFlags.test_not_conv_reads_every_quantity"),
    # the report's rules (review F17)
    ("D2: budget_correction applied at every residual", '    if abs(flux["residual_agt"]) <= 0.01:\n        return None',
     '    if abs(flux["residual_agt"]) <= -1.0:\n        return None', "TestReportRules.test_budget_correction_rules"),
]
MUTANTS_REP = [
    ("gain(): the twin's correction dropped", '        return m[q] + (c if kind == "agt" else 0.0)', "        return m[q]",
     "TestReportRules.test_gain_rule"),
    ("F1: a twin above the 2 % limit still corrects", '        if abs(res) > BUDGET_LIMIT:\n            return ("fail"',
     '        if abs(res) > 1.0:\n            return ("fail"', "TestReportRules.test_gain_rule"),
    ("F4: the fallback stake not enforced", '        if m["agt_reject"] or stake_db(m) > FALLBACK_STAKE:\n            return None\n        return m[q] + ',
     '        if m["agt_reject"]:\n            return None\n        return m[q] + ', "TestReportRules.test_gain_rule"),
    ("F8: bracket(): members without the central's correction", '(self.mgain(base, v, q) for v in ("P3", "EX5"))',
     '((self.member(base, v) or {}).get(q) for v in ("P3", "EX5"))', "TestReportRules.test_brackets_hold_their_central"),
    ("F13: NO-AGT quantities scaled with the rejected AGT", '            k = m["agt"] / budget_sum', "            k = 1.0",
     "TestReportRules.test_noagt_scaling"),
    ("conv(): the unquoted voltage counted", 'drop = {"NOT-CONV:V_near_soil"} if "V-NONQS-NEAR" in o["flags"] else set()',
     "drop = set()", "TestReportRules.test_conv_drop_and_finer_grid"),
    ("F15: a NOT-CONV row printed at the coarse grid", "        if b in FINER and self.nc(base, v) and", "        if False and",
     "TestReportRules.test_conv_drop_and_finer_grid"),
    ("F5: the cell-count check removed", "            elif k != n:", "            elif False:", "TestReportRules.test_table_shape"),
    ("F11: numbers in words pass", " or WORDNUM.search(line):", ":", "TestReportRules.test_prose_rules"),
    ("F11: a hand-written GEN block passes", "        if nm not in BLOCKS:", "        if False:", "TestReportRules.test_prose_rules"),
    ("F8: the printed-bracket check removed", "            if x and not (float(lo) <= float(c[4]) <= float(hi)):",
     "            if False:", "TestReportRules.test_printed_bracket_check"),
]

def run(test):
    importlib.reload(T)
    s = unittest.TestLoader().loadTestsFromName(test, T)
    r = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(s)
    return r.wasSuccessful()

def exec_src(src, mod=None):
    mod = mod or E
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)

bad = 0
for name, old, new, test in MUTANTS:
    assert SRC.count(old) >= 1, f"snippet not found: {name}"
    exec_src(SRC.replace(old, new, 1))
    caught = not run(test)
    exec_src(SRC)
    clean = run(test)
    bad += (not caught) or (not clean)
    print(f"{'CAUGHT' if caught else 'MISSED'} / restored {'pass' if clean else 'FAIL'}: {name} -> {test}")
for name, old, new, test in MUTANTS_RUN:
    assert SRC_RUN.count(old) >= 1, f"snippet not found: {name}"
    exec_src(SRC_RUN.replace(old, new, 1), RN)
    sys.modules["efhw_run"] = RN
    caught = not run(test)
    exec_src(SRC_RUN, RN)
    clean = run(test)
    bad += (not caught) or (not clean)
    print(f"{'CAUGHT' if caught else 'MISSED'} / restored {'pass' if clean else 'FAIL'}: {name} -> {test}")
for name, old, new, test in MUTANTS_REP:
    assert SRC_REP.count(old) == 1, f"snippet not found once: {name}"
    exec_src(SRC_REP.replace(old, new, 1), RP)
    caught = not run(test)
    exec_src(SRC_REP, RP)
    clean = run(test)
    bad += (not caught) or (not clean)
    print(f"{'CAUGHT' if caught else 'MISSED'} / restored {'pass' if clean else 'FAIL'}: {name} -> {test}")
import efhw_provenance as PV
SRC_PV = open(PV.__file__).read()
MUTANTS_PV = [
    ("F12: the per-row producer check removed", "            if h != want:", "            if False:", "TestReportRules.test_provenance_per_row"),
    ("F12: the manifest comparison removed", "        if now.get(f) != h:", "        if False:", "TestReportRules.test_provenance_per_row"),
]
for name, old, new, test in MUTANTS_PV:
    assert SRC_PV.count(old) == 1, f"snippet not found once: {name}"
    exec_src(SRC_PV.replace(old, new, 1), PV)
    caught = not run(test)
    exec_src(SRC_PV, PV)
    clean = run(test)
    bad += (not caught) or (not clean)
    print(f"{'CAUGHT' if caught else 'MISSED'} / restored {'pass' if clean else 'FAIL'}: {name} -> {test}")
n = len(MUTANTS) + len(MUTANTS_RUN) + len(MUTANTS_REP) + len(MUTANTS_PV)
print(f"{n - bad}/{n} mutants caught")
sys.exit(1 if bad else 0)
