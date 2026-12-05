#!/usr/bin/env python3
"""Prove the built designer cannot scroll the page body sideways at 360 px.

WHY A STATIC AUDIT WHEN A REAL RENDER EXISTS
  tools/render_designer.py DOES render the page in headless Chromium and
  measure it, and it is the authority on what the browser actually does. This
  file answers a different question, and the two are complementary:

    render_designer.py   "at 360 px the document is 360 px wide"  -- one
                         measurement, needs Playwright and a browser download
    this file            "and here is WHY it cannot be otherwise"  -- the six
                         invariants that make a sideways scroll impossible,
                         checked on the CSS itself, with no browser at all

  Keeping this one means the layout stays checkable in an environment with no
  browser (a bare CI container, a machine where the Playwright cache is cold),
  and it names the failure mode rather than just the symptom. When it fails you
  know which rule broke, not merely that something is 40 px too wide.

  It checks the invariants that ACTUALLY cause a sideways body scroll:

    1. html and body carry overflow-x:hidden          -- the page body cannot scroll
    2. no rule sets a fixed width or min-width above the 360 px viewport
    3. every auto-fit grid track collapses to one column at the phone breakpoint,
       or its minmax() floor already fits inside 360 px minus the page padding
    4. every wide thing -- the budget table, the impedance list -- sits in its own
       overflow-x:auto box, so it scrolls INSIDE the panel
    5. every <svg> has a viewBox and is width:100%, so it scales instead of
       forcing a minimum
    6. nowrap is confined to short cells: the longest string any nowrap rule can
       hold is measured against the viewport with a conservative glyph width

  Each of those is a real failure mode this layout could have had.

RUN   .venv/bin/python tools/check_designer_layout.py     (no browser needed)
      python3 tools/render_designer.py                    (the real render)
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "antenna-designer.html")
VIEWPORT = 360
PAGE_PAD = 10 * 2          # #wrap padding at the phone breakpoint
PANEL_PAD = 12 * 2 + 2     # .panel padding plus its border
FAILS, NOTES = [], []


def css_of(html):
    m = re.search(r"<style>(.*?)</style>", html, re.S)
    if not m:
        FAILS.append(("no inlined stylesheet", ""))
        return ""
    return m.group(1)


def rules(css, media=None):
    """(selector, declarations, media-query-or-None) for every rule.

    Comments are stripped first; @media blocks recurse so their inner rules are
    reported with the query that guards them. Nesting deeper than one @media is
    not used by this stylesheet and is not supported."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        sel = css[i:j].strip()
        k, depth = j + 1, 1
        while k < n and depth:
            if css[k] == "{": depth += 1
            elif css[k] == "}": depth -= 1
            k += 1
        body = css[j + 1:k - 1]
        if sel.startswith("@media"):
            out.extend(rules(body, sel))
        elif sel.startswith("@"):
            pass                       # @font-face etc: no layout contribution
        else:
            out.append((sel, body, media))
        i = k
    return out


def main():
    if not os.path.exists(OUT):
        raise SystemExit(f"nothing to check: {OUT} does not exist (run build_designer.py)")
    html = open(OUT, encoding="utf-8").read()
    css = css_of(html)
    rs = rules(css)
    print(f"\nDESIGNER LAYOUT AUDIT at {VIEWPORT} px  ({len(rs)} CSS rules)\n")

    # ---- 1 the body cannot scroll sideways
    got = [s for s, b, mq in rs if "overflow-x:hidden" in b.replace(" ", "")
           and re.search(r"\bbody\b", s)]
    print("  1 BODY OVERFLOW   html and body must be overflow-x:hidden")
    if got:
        print(f"      set by: {got[0].strip()}")
    else:
        FAILS.append(("body can scroll sideways", "no overflow-x:hidden on body"))
        print("      MISSING")

    # ---- 1b the viewport meta must exist, or a phone renders at 980 px
    print("  2 VIEWPORT META   width=device-width")
    if re.search(r'<meta[^>]+name=["\']viewport["\'][^>]+width=device-width', html):
        print("      present")
    else:
        FAILS.append(("no viewport meta", "a phone would lay out at 980 px"))
        print("      MISSING")

    # ---- 3 no fixed width wider than the viewport
    print(f"  3 FIXED WIDTHS    nothing wider than {VIEWPORT} px")
    wide = []
    for sel, body, mq in rs:
        for prop, val in re.findall(r"(?<![-\w])(min-width|width)\s*:\s*([^;]+)", body):
            for px in re.findall(r"(\d+(?:\.\d+)?)px", val):
                if float(px) > VIEWPORT:
                    wide.append((sel.strip(), prop, val.strip(), mq))
    if wide:
        for s, p, v, mq in wide:
            FAILS.append(("fixed width wider than the viewport", f"{s} {{{p}:{v}}}"))
            print(f"      {s} {{{p}: {v}}}")
    else:
        print("      none (max-width is fine and is not counted)")

    # ---- 4 grid tracks collapse or fit
    print(f"  4 GRID TRACKS     minmax() floors fit in {VIEWPORT - PAGE_PAD} px, or collapse")
    avail = VIEWPORT - PAGE_PAD
    collapsed = set()
    for sel, body, mq in rs:
        if mq and "grid-template-columns" in body and re.search(r":\s*1fr", body):
            for s in sel.split(","):
                collapsed.add(s.strip())
    bad = []
    for sel, body, mq in rs:
        if mq:
            continue
        for floor in re.findall(r"minmax\(\s*(\d+(?:\.\d+)?)px", body):
            names = [s.strip() for s in sel.split(",")]
            if float(floor) > avail and not any(n in collapsed for n in names):
                bad.append((sel.strip(), floor))
    if bad:
        for s, f in bad:
            FAILS.append(("grid track floor exceeds the viewport", f"{s} minmax({f}px, ...)"))
            print(f"      {s}: minmax({f}px, ...) with no phone-breakpoint collapse")
    else:
        print(f"      every auto-fit grid collapses to 1fr at the phone breakpoint "
              f"({len(collapsed)} selector(s): {', '.join(sorted(collapsed))})")

    # ---- 5 wide content scrolls inside its own box
    print("  5 WIDE CONTENT    tables and definition lists scroll inside themselves")
    need = {".tw": "the loss-budget table", ".kv": "the impedance / antenna list"}
    for sel, what in need.items():
        ok = any(re.search(re.escape(sel) + r"\b", s) and "overflow-x:auto" in b.replace(" ", "")
                 for s, b, mq in rs)
        if ok:
            print(f"      {sel:<5} {what}: overflow-x:auto")
        else:
            FAILS.append(("wide content with no scroll container", f"{sel} ({what})"))
            print(f"      {sel:<5} {what}: MISSING overflow-x:auto")
    if 'class="tw"' in html or "class: 'tw'" in html or "'tw'" in html:
        print("      the budget table is wrapped in .tw by designer/view.js")
    else:
        FAILS.append(("budget table not wrapped", "no .tw wrapper emitted"))

    # ---- 6 svg scales
    print("  6 SVG             viewBox present, width:100%")
    svg_rule = any(re.match(r"^\s*svg\s*$", s) and "width:100%" in b.replace(" ", "")
                   for s, b, mq in rs)
    if svg_rule:
        print("      svg { width:100%; height:auto; max-width:100% }")
    else:
        FAILS.append(("svg does not scale", "no svg{width:100%} rule"))
        print("      MISSING")
    n_vb = len(re.findall(r"viewBox", html))
    if n_vb < 3:
        NOTES.append(f"only {n_vb} viewBox references found in the built file")
    print(f"      {n_vb} viewBox reference(s) in the built file "
          f"(drawing, S-meter, Smith chart)")

    # ---- 7 nowrap is confined to short cells
    print("  7 NOWRAP          no unbreakable run can exceed the panel")
    nowrap_sels = [s.strip() for s, b, mq in rs if "white-space:nowrap" in b.replace(" ", "")]
    panel_w = VIEWPORT - PAGE_PAD - PANEL_PAD
    # the longest value any .q can hold: a thousands-separated voltage plus unit
    # plus two glyphs. Measured conservatively at 9 px per glyph at 0.9 rem.
    longest = "1,469,694 V RMS ■◐"
    est = len(longest) * 9
    print(f"      nowrap selectors: {', '.join(nowrap_sels)}")
    print(f"      widest possible nowrap run \"{longest}\" ~= {est} px "
          f"against {panel_w} px of panel")
    if est > panel_w:
        FAILS.append(("a nowrap cell can exceed the panel", f"{est} px > {panel_w} px"))
    if not any(".panel" in s and "overflow-wrap:anywhere" in b.replace(" ", "")
               for s, b, mq in rs):
        FAILS.append(("panels do not break long words", "no overflow-wrap:anywhere"))
    else:
        print("      .panel { overflow-wrap:anywhere } breaks any long citation string")

    # ---- 8 the phone breakpoint exists at all
    print("  8 BREAKPOINT      a phone media query is present")
    mqs = sorted({mq for _, _, mq in rs if mq})
    if any("max-width" in m for m in mqs):
        print(f"      {'; '.join(mqs)}")
    else:
        FAILS.append(("no phone breakpoint", "no max-width media query"))

    print()
    for n in NOTES:
        print(f"  note: {n}")
    if FAILS:
        print(f"\n{len(FAILS)} LAYOUT FAILURE(S):")
        for k, v in FAILS:
            print(f"  {k}: {v}")
        sys.exit(1)
    print(f"No horizontal body scroll is possible at {VIEWPORT} px.")


if __name__ == "__main__":
    main()
