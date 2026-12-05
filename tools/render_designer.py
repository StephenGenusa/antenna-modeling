#!/usr/bin/env python3
"""Render build/antenna-designer.html in headless Chromium and measure live DOM invariants.

Asserts:
  1. Zero console errors and zero uncaught page errors.
  2. Zero horizontal body scroll at 360, 768 and 1280 px.
  3. Reading order: h1, intro, S-unit framing and legend all appear above #controls and #out.
  4. Every rendered text node holding a digit carries data-tag or data-prose across
     all three radiators (λ/4 full-size & loaded, 5/8 λ, EFHW) and the on-ground fallback.
  5. Pin-and-compare works both across radiators/soils on the absolute dBi scale AND
     for diminishing returns (4 -> 8 -> 16) on the preserved on-ground N6LF fallback.
"""
import argparse, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "antenna-designer.html")
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print(f"      FAIL  {msg}")


UNTAGGED_JS = r"""
() => {
  const bad = [];
  const NOT_RENDERED = { SCRIPT: 1, STYLE: 1, TITLE: 1, TEMPLATE: 1, HEAD: 1 };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      for (let el = n.parentElement; el; el = el.parentElement) {
        if (NOT_RENDERED[el.tagName]) return NodeFilter.FILTER_REJECT;
      }
      return NodeFilter.FILTER_ACCEPT;
    }
  });
  let n;
  while ((n = walk.nextNode())) {
    const t = n.nodeValue;
    if (!/\d/.test(t) || !t.trim()) continue;
    let el = n.parentElement, ok = false;
    while (el && el !== document.body) {
      if (el.hasAttribute('data-tag') || el.hasAttribute('data-prose')) { ok = true; break; }
      if (el.id === 'controls') { ok = true; break; }
      el = el.parentElement;
    }
    if (!ok) bad.push(t.trim().slice(0, 80));
  }
  return bad;
}
"""

ORDER_JS = r"""
() => {
  const y = s => {
    const e = document.querySelector(s);
    return e ? e.getBoundingClientRect().top + window.scrollY : null;
  };
  return { h1: y('h1'), sub: y('.sub'), creed: y('.creed'), legend: y('.legend'),
           controls: y('#controls'), out: y('#out') };
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", metavar="DIR", help="write PNG screenshots here")
    a = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(f"\n  playwright not importable by this interpreter ({sys.executable})")
        return 1

    if not os.path.exists(OUT):
        raise SystemExit(f"nothing to render: {OUT} (run build_designer.py)")

    url = "file://" + OUT
    print(f"\nDESIGNER RENDER  ({os.path.relpath(OUT, ROOT)})\n")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        errors, console_errors = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console",
                lambda mm: console_errors.append(mm.text) if mm.type == "error" else None)
        page.goto(url, wait_until="load")
        page.wait_for_selector("#out .panel.meter", timeout=15000)
        page.evaluate("() => window.DesignerApp.ready")

        print("  1 CONSOLE       zero page errors, zero console errors")
        if errors:
            fail(f"{len(errors)} uncaught page error(s): {errors[0][:160]}")
        if console_errors:
            fail(f"{len(console_errors)} console error(s): {console_errors[0][:160]}")
        if not errors and not console_errors:
            print("      clean")

        print("  2 WIDTHS        document scrollWidth == viewport at 360 / 768 / 1280 px")
        for w in (360, 768, 1280):
            page.set_viewport_size({"width": w, "height": 900})
            page.wait_for_timeout(80)
            got = page.evaluate("() => ({d: document.documentElement.scrollWidth, "
                                "b: document.body.scrollWidth, w: window.innerWidth})")
            ok = got["d"] <= got["w"] and got["b"] <= got["w"]
            print(f"      {w:>5} px   document {got['d']}   body {got['b']}   "
                  f"{'ok' if ok else 'FAIL'}")
            if not ok:
                fail(f"horizontal body scroll at {w} px (document {got['d']} > viewport {got['w']})")

        page.set_viewport_size({"width": 1280, "height": 900})
        page.wait_for_timeout(60)
        print("  3 READING ORDER title, intro, S-unit framing and legend before the controls")
        o = page.evaluate(ORDER_JS)
        missing = [k for k, v in o.items() if v is None]
        if missing:
            fail(f"element(s) not found: {', '.join(missing)}")
        else:
            bad_order = False
            for key, label in (("h1", "title"), ("sub", "intro"),
                               ("creed", "S-unit framing"), ("legend", "provenance legend")):
                if o[key] >= o["controls"]:
                    bad_order = True
                    fail(f"the {label} renders at y={o[key]:.0f}, at or below controls y={o['controls']:.0f}")
            if o["controls"] >= o["out"]:
                bad_order = True
                fail("controls render at or below outputs")
            if not bad_order:
                print(f"      h1 {o['h1']:.0f} < intro {o['sub']:.0f} < framing "
                      f"{o['creed']:.0f} < legend {o['legend']:.0f} < controls "
                      f"{o['controls']:.0f} < outputs {o['out']:.0f}")

        print("  4 PROVENANCE    every rendered number tagged across all 3 radiators + fallback")
        script = [
            ("default 20 m λ/4 sweep", None),
            ("poor soil", lambda: page.select_option("#c-soil", "poor")),
            ("good soil", lambda: page.select_option("#c-soil", "good")),
            ("40 m loaded MO-3", lambda: page.select_option("#c-band", "40m")),
            ("40 m base coil", lambda: page.select_option("#c-loading", "base")),
            ("coil Q 100", lambda: page.select_option("#c-coilq", "100")),
            ("Smith chart on", lambda: page.check("#c-smith")),
            ("5/8 λ on 10 m", lambda: page.select_option("#c-radiator", "five8")),
            ("5/8 λ on 6 m", lambda: page.select_option("#c-band", "6m")),
            ("EFHW on 20 m", lambda: (page.select_option("#c-radiator", "efhw"),
                                      page.select_option("#c-band", "20m"))),
            ("EFHW R4 vendor", lambda: page.select_option("#c-efhw-ret", "R4")),
            ("EFHW 56:1 unun", lambda: page.select_option("#c-efhw-ratio", "56")),
            ("back to λ/4 on-ground", lambda: (page.select_option("#c-radiator", "quarter"),
                                               page.select_option("#c-band", "40m"),
                                               page.select_option("#c-placement", "ground"))),
            ("on-ground 16 radials", lambda: page.select_option("#c-radials", "16")),
            ("RG-174 1000 W", lambda: (page.select_option("#c-cable", "RG-174"),
                                       page.select_option("#c-power", "1000"))),
        ]
        total_cells = 0
        for label, act in script:
            if act:
                act()
                page.wait_for_timeout(40)
            bad = page.evaluate(UNTAGGED_JS)
            cells = page.evaluate("() => document.querySelectorAll('[data-tag]').length")
            total_cells += cells
            if bad:
                fail(f'after "{label}": {len(bad)} untagged number(s), e.g. {bad[:3]}')
        print(f"      {len(script)} interactions, {total_cells} tagged elements seen, none untagged")

        print("  5 PIN & COMPARE cross-radiator absolute delta + on-ground diminishing returns")
        page.click("#b-reset")
        page.wait_for_timeout(60)
        # Cross-radiator pin: 20 m λ/4 -> 20 m EFHW
        page.click("#b-pin")
        page.select_option("#c-radiator", "efhw")
        page.wait_for_timeout(60)
        d_efhw = page.locator("#out tr.tot td.delta .q-v").first.inner_text()
        if not d_efhw or d_efhw == "not comparable" or d_efhw == "—":
            fail(f"cross-radiator pin produced invalid delta: {d_efhw!r}")
        else:
            print(f"      cross-radiator 20 m λ/4 -> EFHW: Δ = {d_efhw} dB")

        # On-ground diminishing returns (preserved N6LF path)
        page.click("#b-reset")
        page.select_option("#c-placement", "ground")
        page.select_option("#c-radiallen", page.evaluate(
            "() => { const o=[...document.querySelectorAll('#c-radiallen option')];"
            "  const q=o.find(x=>/0\\.25/.test(x.textContent)) || o[Math.floor(o.length/2)];"
            "  return q.value; }"))
        page.select_option("#c-radials", "4")
        page.wait_for_timeout(60)
        before = page.evaluate("() => document.querySelectorAll('#out td.delta').length")
        page.click("#b-pin")
        page.wait_for_timeout(60)
        after = page.evaluate("() => document.querySelectorAll('#out td.delta').length")
        if not (before == 0 and after > 0):
            fail(f"pin did not add a delta column ({before} -> {after} cells)")
        deltas = []
        for n in ("8", "16"):
            page.select_option("#c-radials", n)
            page.wait_for_timeout(60)
            deltas.append(page.evaluate(
                "() => { const r = document.querySelector('#out tr.row-ground td.delta .q-v');"
                " return r ? r.textContent : null; }"))
        nums = []
        for d in deltas:
            try:
                nums.append(float((d or "").replace("−", "-").replace("+", "")))
            except ValueError:
                nums.append(None)
        if None in nums:
            fail(f"could not read on-ground delta column: {deltas}")
        elif not (nums[0] > 0 and nums[1] > nums[0] and nums[1] - nums[0] < nums[0]):
            fail(f"on-ground diminishing returns failed: {nums}")
        else:
            print(f"      on-ground 4→8 buys {nums[0]:.2f} dB, 8→16 buys {nums[1] - nums[0]:.2f} dB — diminishing returns, visibly")

        if a.shots:
            os.makedirs(a.shots, exist_ok=True)
            page.click("#b-reset")
            page.wait_for_timeout(100)
            for w in (360, 1280):
                page.set_viewport_size({"width": w, "height": 1100})
                page.wait_for_timeout(120)
                path = os.path.join(a.shots, f"designer-{w}.png")
                page.screenshot(path=path, full_page=True)
                print(f"      wrote {path}")
        browser.close()

    print()
    if FAILS:
        print(f"{len(FAILS)} RENDER FAILURE(S):")
        for f_ in FAILS:
            print(f"  {f_}")
        return 1
    print("Renders clean at 360 px: no horizontal body scroll, no untagged number, no console error.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
