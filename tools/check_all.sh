#!/bin/bash
# Mechanical verification gate (docs/project-mandate.md §5, Revision 2, 2026-11-28).
# Exit non-zero if any active stage fails.
#
# Usage:
#   ./tools/check_all.sh            Default (pre-commit): rev-4 engine/EFHW tests, D1 table
#                                   integrity, D5 practical lookup check, and the designer.
#   ./tools/check_all.sh --docs     D7 deliverables gate: master reference, cut chart PDF,
#                                   NEC prose checks, and D17 diagram.
#   ./tools/check_all.sh --all      Run both default and --docs stages.
#
# Historical Oct-2026 audit snapshots (2026-10-04-sweep-results.md, 2026-10-19-sweep-hygiene.md,
# 2026-10-19-efhw-results.md) are frozen records of pass 6/8 and are detached from live rev-4 DB checks.
cd "$(dirname "$0")/.."
PY=.venv/bin/python
FAIL=0
LOG=$(mktemp)

MODE="default"
case "${1:-}" in
  "")       MODE="default" ;;
  --docs)   MODE="docs" ;;
  --all)    MODE="all" ;;
  *)        echo "Usage: $0 [--docs|--all]" >&2; rm -f "$LOG"; exit 2 ;;
esac

run () {   # run <label> <command...>
  echo "════ $1"; shift
  if "$@" > "$LOG" 2>&1; then
    tail -3 "$LOG" | sed 's/^/  /'
  else
    FAIL=1; echo "  FAILED:"; tail -25 "$LOG" | sed 's/^/  /'
  fi
}

# PyPI's PyNEC 2.3.4 carries three unfixed Sommerfeld ground bugs. Every
# real-ground result in this package depends on having the rebuilt library.
run "tools/pynec_pin.py"                       $PY tools/pynec_pin.py

if [ "$MODE" = "default" ] || [ "$MODE" = "all" ]; then
  # ---- Designer build & boundary guards
  run "tools/export_designer_data.py"            $PY tools/export_designer_data.py
  run "tools/pack_sweep_data.py"                 $PY tools/pack_sweep_data.py
  run "build_designer.py"                        $PY build_designer.py

  # ---- Rev-4 sweep engine & EFHW unit/mutation/closure suites
  run "sweep/tests/test_sweep.py (unittest)"      $PY -m unittest sweep/tests/test_sweep.py
  run "sweep/tests/prove_bites.py"                $PY sweep/tests/prove_bites.py
  run "sweep/tests/test_efhw.py (unittest)"       $PY -m unittest sweep/tests/test_efhw.py
  run "sweep/tests/prove_efhw_bites.py"           $PY sweep/tests/prove_efhw_bites.py
  run "sweep/efhw_closure.py"                     $PY sweep/efhw_closure.py 4

  # ---- D1 data-layer integrity against the current rev-4 databases
  run "tools/sweep_table.py --check (D1)"              $PY tools/sweep_table.py --check
  run "tools/sweep_table_loaded.py --check (D1)"       $PY tools/sweep_table_loaded.py --kind loaded --check
  run "tools/sweep_table_loaded.py --kind 5/8 --check" $PY tools/sweep_table_loaded.py --kind 5/8 --check
  run "tools/efhw_table.py --check (D1)"               $PY tools/efhw_table.py --check

  # ---- Designer audits, browser tests & mutation proof
  run "tools/export_designer_data.py --self-test" $PY tools/export_designer_data.py --self-test
  run "build_designer.py --check-only"            $PY build_designer.py --check-only
  run "tools/check_designer_layout.py"            $PY tools/check_designer_layout.py

  PWPY=""
  for cand in python3 "$PY"; do
    if command -v "$cand" > /dev/null 2>&1 && \
       "$cand" -c "import playwright" > /dev/null 2>&1; then PWPY="$cand"; break; fi
  done
  if [ -n "$PWPY" ]; then
    run "tools/render_designer.py  ($PWPY)"       "$PWPY" tools/render_designer.py
    run "tools/test_designer_browser.py ($PWPY)"  "$PWPY" tools/test_designer_browser.py
  else
    echo "════ tools/render_designer.py / test_designer_browser.py"
    echo "  FAILED: no interpreter here can import playwright"; FAIL=1
  fi
  run "tools/prove_designer_bites.py"             $PY tools/prove_designer_bites.py

  if command -v node > /dev/null 2>&1; then
    run "tools/test_designer_dom.js"              node tools/test_designer_dom.js
    run "tools/test_designer_app.js"              node tools/test_designer_app.js
    # D5 (mandate §4.1): practical buildable-antenna lookup accuracy (>= 99 % of unflagged points).
    run "tools/test_lookup.js --strict 0.99 (D5)" node tools/test_lookup.js --strict 0.99
  else
    echo "════ node not found -- designer JS and D5 lookup tests FAILED"
    FAIL=1
  fi
fi

if [ "$MODE" = "docs" ] || [ "$MODE" = "all" ]; then
  # ---- D7 living derived deliverables (aligned after D2-D4)
  run "tools/export_designer_data.py"            $PY tools/export_designer_data.py
  for t in tools/verify_tables.py tools/factcheck.py tools/check_claims.py; do
    run "$t" $PY "$t"
  done
  run "tools/verify_nec.py --self-test"          $PY tools/verify_nec.py --self-test
  run "tools/check_cutchart_pdf.py --self-test"  $PY tools/check_cutchart_pdf.py --self-test
  run "diagrams/gen/d17_currents.py --check"     $PY diagrams/gen/d17_currents.py --check
fi

rm -f "$LOG"
echo
[ $FAIL -eq 0 ] && echo "ALL CHECKS PASS" || echo "CHECKS FAILED"
exit $FAIL
