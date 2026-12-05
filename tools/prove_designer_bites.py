#!/usr/bin/env python3
"""Prove every designer test bites: re-introduce realistic defects in a scratch copy,
rebuild, run the named check, and REQUIRE it to fail.

Covers all three rev-4 radiators (D2 λ/4, D3 5/8 λ, D4 EFHW), cross-radiator &
cross-boundary comparison, soil response, coil Q scaling, EFHW n/q honesty,
provenance tagging, layout invariants, and app/browser wiring.
"""
import os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")
PY = VENV_PY if os.path.exists(VENV_PY) else sys.executable
PW = "python3"

CHECKS = {
    "dom":     ["node", "tools/test_designer_dom.js"],
    "app":     ["node", "tools/test_designer_app.js"],
    "browser": [PW, "tools/test_designer_browser.py"],
    "render":  [PW, "tools/render_designer.py"],
    "layout":  [PY, "tools/check_designer_layout.py"],
}
FILES = [
    "designer/app.js", "designer/designer.css", "designer/designer.html",
    "designer/lookup.js", "designer/model.js", "designer/sweep_engine.js",
    "designer/view.js", "build/designer-data.js", "build/sweep-bundle.js",
    "build_designer.py", "tools/test_designer_dom.js", "tools/test_designer_app.js",
    "tools/test_designer_browser.py", "tools/render_designer.py",
    "tools/check_designer_layout.py",
]

M = "designer/model.js"
SE = "designer/sweep_engine.js"
V = "designer/view.js"
A = "designer/app.js"
C = "designer/designer.css"

MUTATIONS = [
    # ---- S-meter, chain, and view provenance
    ("M01-needle-flip", "S-meter needle sign flipped", "dom",
     [(V, "var p = pt(off ? 0 : fracOfReading(sv), RO - 10);",
          "var p = pt(off ? 0 : fracOfReading(2 * REFS - sv), RO - 10);")]),
    ("M02-untagged-digit", "untagged digit injected in view", "dom",
     [(V, "h('h2', {}, 'Signal budget'),",
          "h('h2', {}, 'Signal budget 99'),")]),
    ("M03-s-units-x6", "S-units multiplied by 6 instead of divided", "dom",
     [(SE, "totalSQ = q(total / dbS, sgn(total / dbS, 2), 'S-units'",
           "totalSQ = q(total * dbS, sgn(total * dbS, 2), 'S-units'")]),
    ("M04-feed-sign", "feedline loss added instead of subtracted", "dom",
     [(SE, "var feedQ = q(-st.ml, sgn(-st.ml, 2), 'dB'",
           "var feedQ = q(st.ml, sgn(st.ml, 2), 'dB'")]),
    ("M05-power-ignored", "TX power frozen at 100 W", "dom",
     [(SE, "var pDb = db(c.powerW / REF.power_w.v);",
           "var pDb = db(100 / REF.power_w.v);")]),

    # ---- D2: quarter-wave vertical sweep, soil, and coil Q
    ("M06-soil-frozen", "soil frozen to average in sweep lookup", "dom",
     [(SE, "if (c.soil && SWEEP_SOILS[c.soil]) return SWEEP_SOILS[c.soil].sigma;",
           "if (c.soil && SWEEP_SOILS[c.soil]) return 0.005;")]),
    ("M07-coil-q-ignored", "MO-3 coil Q adjustment zeroed out", "dom",
     [(SE, "deltaQDb = db(res.R / Rp);",
           "deltaQDb = 0;")]),
    ("M08-base-q-ignored", "base/5/8 coil Q adjustment zeroed out", "dom",
     [(SE, "deltaQDb = -(coilLossQDb - c47);",
           "deltaQDb = 0;")]),
    ("M09-coil-range-off", "coil inductance range refusal removed", "dom",
     [(SE, "else if (res.coil_uH !== null && (res.coil_uH < lMin - 0.05 || res.coil_uH > lMax + 0.05)) {",
           "else if (false && res.coil_uH !== null) {")]),

    # ---- D3: 5/8 lambda fine grid & inches
    ("M10-58-no-inches", "5/8 lambda whip inches dropped from ftInStr", "dom",
     [(SE, "return wholeFt + ' ft ' + remIn.toFixed(1) + ' in (' + (ft * 12).toFixed(1) + ' in)';",
           "return wholeFt + ' ft';")]),

    # ---- D4: EFHW n/q honesty & unun ratio
    ("M11-efhw-nq-hidden", "unquotable EFHW row reported as 0 dBi instead of n/q", "dom",
     [(SE, "var nq = !noData && res.dx_mean === null;",
           "var nq = false; if (res && res.dx_mean === null) res.dx_mean = 0;")]),
    ("M12-efhw-ratio-off", "EFHW unun ratio hardcoded to 49", "dom",
     [(SE, "var ratio = Number(c.efhwRatio) || 49;",
           "var ratio = 49;")]),

    # ---- Mandate §3 boundary & cross-radiator compare
    ("M13-cross-boundary-allowed", "cross-boundary compare allowed between NEC-2 dBi and N6LF relative", "dom",
     [(M, "var crossBoundary = !!(now.scale && pinned.scale && now.scale !== pinned.scale);",
          "var crossBoundary = false;")]),
    ("M14-delta-flipped", "compare delta sign flipped", "dom",
     [(M, "var dt = ok ? now.total.v - pinned.total.v : null;",
          "var dt = ok ? pinned.total.v - now.total.v : null;")]),
    ("M15-onground-to-sweep", "on-ground radials routed into NEC-2 sweep (violates mandate §3)", "dom",
     [(SE, "if (c.placement !== 'elevated') return false;",
           "if (false) return false;")]),
    ("M16-unval-badge-removed", "unvalidated badge removed from banner", "dom",
     [(SE, "validationBadge: D.sweep_meta.validation[core.radiator],",
           "validationBadge: 'validated',")]),

    # ---- App wiring & layout
    ("M17-stale-repin", "re-pin keeps the first pinned configuration", "app",
     [(A, "      pinnedControls = JSON.parse(JSON.stringify(state));\n      pinned = M.computeModel(pinnedControls, D, tables);",
          "      if (!pinned) { pinnedControls = JSON.parse(JSON.stringify(state)); pinned = M.computeModel(pinnedControls, D, tables); }")]),
    ("M18-five8-band-not-switched", "switching to five8 leaves invalid 20m band", "app",
     [(A, "if (!bandOf(state.band).has_five8) state.band = '10m';",
          "/* no band switch */"),
      (A, "return state.radiator !== 'five8' || x.has_five8;",
          "return true;"),
      (M, "if (o.radiator === 'five8' && !bandById(D, o.band).has_five8) o.band = '10m';",
          "/* no normalise guard */")]),
    ("M19-body-overflow", "body overflow-x:hidden removed", "layout",
     [(C, "html,body{margin:0;padding:0;overflow-x:hidden}",
          "html,body{margin:0;padding:0}")]),
]


def copy_tree(dst):
    for rel in FILES:
        src = os.path.join(ROOT, rel)
        out = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(src, out)


def main():
    t0 = time.time()
    print(f"\nDESIGNER MUTATION SUITE  ({len(MUTATIONS)} seeded defects)\n")
    survived = []
    setup_err = []
    with tempfile.TemporaryDirectory(prefix="des-mut-") as base:
        for mid, desc, chk, edits in MUTATIONS:
            work = os.path.join(base, mid)
            copy_tree(work)
            ok_edit = True
            for rel, old, new in edits:
                p = os.path.join(work, rel)
                txt = open(p, encoding="utf-8").read()
                cnt = txt.count(old)
                if cnt != 1:
                    print(f"  SETUP ERR  {mid} ({desc}): pattern count={cnt} in {rel}")
                    setup_err.append(mid)
                    ok_edit = False
                    break
                open(p, "w", encoding="utf-8").write(txt.replace(old, new, 1))
            if not ok_edit:
                continue
            if chk in ("browser", "render", "layout"):
                b = subprocess.run([PY, "build_designer.py"], cwd=work, capture_output=True, text=True)
                if b.returncode != 0:
                    print(f"  SETUP ERR  {mid}: build_designer.py failed")
                    setup_err.append(mid)
                    continue
            r = subprocess.run(CHECKS[chk], cwd=work, capture_output=True, text=True)
            if r.returncode != 0:
                first_fail = next((l.strip() for l in (r.stdout + "\n" + r.stderr).splitlines()
                                   if "FAIL" in l or "Error" in l), "exited non-zero")
                print(f"  bites   {mid:28s} [{chk:7s}] -> {first_fail[:75]}")
            else:
                print(f"  SURVIVED  {mid:28s} [{chk:7s}]  {desc}")
                survived.append(mid)

    dt = time.time() - t0
    caught = len(MUTATIONS) - len(survived) - len(setup_err)
    print(f"\n{caught}/{len(MUTATIONS)} mutations caught  ({dt:.0f} s)")
    if survived or setup_err:
        if setup_err:
            print("SETUP ERRORS:", ", ".join(setup_err))
        if survived:
            print("SURVIVED:", ", ".join(survived))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
