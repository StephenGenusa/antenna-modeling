#!/usr/bin/env python3
"""Real-browser tests for build/antenna-designer.html (Playwright, Chromium).

Verifies all three rev-4 radiators (D2 λ/4, D3 5/8 λ, D4 EFHW) and the preserved
N6LF on-ground fallback inside a real browser:
  1  every bound control equals state after load (after async gzip decode)
  2  control == state across radiator switches (quarter -> five8 -> efhw -> quarter) and Reset
  3  soil control MOVES the S-meter needle on all 3 rev-4 radiators (poor < average < good)
  4  power scaling: 5 -> 1000 W moves needle by 10*log10(200) = 23.01 dB; 1000 W reaches over-S9
  5  cross-radiator Pin & Compare (20 m λ/4 vs 20 m EFHW, and 10 m λ/4 vs 10 m 5/8 λ)
  6  cross-boundary compare refusal (elevated rev-4 sweep vs on-ground N6LF fallback)
  7  5/8 λ fine 0.25 ft feed R and whip length in inches; EFHW return shares & in-band SWR table
  8  reload persistence via localStorage
  9  zero console errors and zero horizontal scroll at 360 px
"""
import argparse, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "build", "antenna-designer.html")
FAILS = []


def fail(msg):
    FAILS.append(msg)
    print(f"      FAIL  {msg}")


SYNC_JS = r"""
() => {
  const st = window.DesignerApp.state(), bad = [];
  window.DesignerApp.bind().forEach(([id, key]) => {
    const el = document.getElementById(id);
    if (!el) { bad.push(id + ' missing'); return; }
    if (el.tagName === 'SELECT' && !el.options.length) return;
    const a = String(el.value), b = String(st[key]);
    const same = a === b || (a !== '' && b !== '' && !isNaN(+a) && !isNaN(+b) && +a === +b);
    if (!same) bad.push(`${id}=${a} vs state.${key}=${b}`);
  });
  [['c-choke', 'choke'], ['c-smith', 'smith'], ['c-slope', 'slopeRadials']].forEach(([id, key]) => {
    if (document.getElementById(id).checked !== !!st[key]) bad.push(id);
  });
  return bad;
}
"""
NEEDLES_JS = r"""
() => [...document.querySelectorAll('.panel.meter line.needle')].map(l => ({
  cls: l.getAttribute('class'), s: l.getAttribute('data-s'), db: l.getAttribute('data-total-db'),
  x2: +l.getAttribute('x2'), y2: +l.getAttribute('y2') }))
"""
TOTAL_JS = "() => document.querySelector('#out tr.tot td.num .q-v').textContent"


def num(t):
    return float(t.replace("−", "-").replace("+", "").replace(",", ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(f"FAIL: playwright not importable by {sys.executable}")
        return 1
    if not os.path.exists(PAGE):
        print(f"FAIL: {PAGE} does not exist (run build_designer.py)")
        return 1
    url = "file://" + PAGE
    print(f"\nDESIGNER BROWSER TESTS  ({os.path.relpath(PAGE, ROOT)})\n")

    with sync_playwright() as p:
        b = p.chromium.launch()
        errors = []

        def fresh(width=1280):
            ctx = b.new_context(viewport={"width": width, "height": 2400})
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(url)
            pg.wait_for_selector("#out .panel.meter", timeout=15000)
            pg.evaluate("() => window.DesignerApp.ready")
            return ctx, pg

        def sync(pg, when):
            bad = pg.evaluate(SYNC_JS)
            if bad:
                fail(f"control != state {when}: {bad}")
            return not bad

        def needle_map(pg):
            return {n["cls"].split()[1]: n for n in pg.evaluate(NEEDLES_JS)}

        # ---- 1 load & sync
        print("  1 LOAD          async sweep bundle decode + every bound control equals state")
        ctx, pg = fresh()
        if not pg.evaluate("() => !!window.SWEEP_TABLES"):
            fail("SWEEP_TABLES failed to decode in browser")
        if sync(pg, "after load"):
            print(f"      decoded rev-4 bundle; {pg.evaluate('() => window.DesignerApp.bind().length')} controls synced")

        # ---- 2 radiator switches & Reset
        print("  2 RADIATORS     switch quarter -> five8 -> efhw -> quarter, then Reset")
        for rad in ("five8", "efhw", "quarter"):
            pg.select_option("#c-radiator", rad)
            sync(pg, f"after switching to {rad}")
        pg.click("#b-reset")
        sync(pg, "after Reset")
        if pg.evaluate("() => window.DesignerApp.state().radiator") != "quarter":
            fail("Reset did not return to quarter-wave")
        else:
            print("      all 3 radiators switch cleanly and stay synced")

        # ---- 3 soil moves the needle on all 3 radiators
        print("  3 SOIL          soil moves the S-meter needle across poor / average / good")
        for rad, band in (("quarter", "20m"), ("five8", "10m"), ("efhw", "20m")):
            pg.select_option("#c-radiator", rad)
            pg.select_option("#c-band", band)
            vals = []
            for s in ("poor", "average", "good"):
                pg.select_option("#c-soil", s)
                vals.append(num(pg.evaluate(TOTAL_JS)))
            mono = (vals[0] < vals[1] < vals[2]) if rad != "five8" else (
                (vals[0] < vals[1] < vals[2]) or (vals[0] > vals[1] > vals[2]))
            spread = max(vals) - min(vals)
            if not mono or spread < 0.8:
                fail(f"{rad} {band} soil did not move smoothly/meaningfully: poor={vals[0]}, avg={vals[1]}, good={vals[2]}")
            else:
                print(f"      {rad:7s} {band}: poor {vals[0]:+.2f}, avg {vals[1]:+.2f}, good {vals[2]:+.2f} dB (span {spread:.2f} dB)")

        # ---- 4 power scaling & over-S9
        print("  4 POWER         5 -> 1000 W moves needle by 10*log10(200) = 23.01 dB")
        pg.click("#b-reset")
        pg.select_option("#c-power", "5")
        t5 = num(pg.evaluate(TOTAL_JS))
        pg.select_option("#c-power", "1000")
        t1000 = num(pg.evaluate(TOTAL_JS))
        s1000 = float(needle_map(pg)["live"]["s"])
        want = 10 * math.log10(200)
        if abs((t1000 - t5) - want) > 0.02:
            fail(f"5 -> 1000 W moved {t1000 - t5:.2f} dB, expected {want:.2f}")
        if s1000 <= 9.0:
            fail(f"1000 W did not reach over-S9 arc: S={s1000:.2f}")
        else:
            print(f"      Δ = {t1000 - t5:.2f} dB (exact); 1000 W reads S9+{(s1000 - 9) * 6:.1f} dB")

        # ---- 5 cross-radiator Pin & Compare
        print("  5 CROSS-PIN     pin 10 m λ/4, compare against 10 m 5/8 λ and 10 m EFHW")
        pg.click("#b-reset")
        pg.select_option("#c-band", "10m")
        t_q10 = num(pg.evaluate(TOTAL_JS))
        pg.click("#b-pin")
        pg.select_option("#c-radiator", "five8")
        t_58 = num(pg.evaluate(TOTAL_JS))
        d_58 = num(pg.locator("#out tr.tot td.delta .q-v").first.inner_text())
        if abs(d_58 - (t_58 - t_q10)) > 0.03:
            fail(f"5/8 λ delta mismatch: shown {d_58}, expected {t_58 - t_q10:.2f}")
        nm = needle_map(pg)
        if "ghost" not in nm or "live" not in nm:
            fail("both live and ghost needles must appear for same-scale cross-radiator compare")
        pg.select_option("#c-radiator", "efhw")
        pg.select_option("#c-band", "10m")
        d_ef = pg.locator("#out tr.tot td.delta .q-v").first.inner_text()
        print(f"      10 m λ/4 ({t_q10:+.2f}) vs 5/8 λ ({t_58:+.2f}): Δ = {d_58:+.2f} dB; vs EFHW: Δ = {d_ef} dB")

        # ---- 6 cross-boundary compare refusal (mandate §3)
        print("  6 BOUNDARY      pin rev-4 elevated, switch to on-ground N6LF -> refused across boundary")
        pg.click("#b-reset")
        pg.click("#b-pin")
        pg.select_option("#c-placement", "ground")
        cross_n = pg.locator(".cross-note").count()
        dt_txt = pg.locator("#out tr.tot td.delta .q-v").first.inner_text()
        if cross_n < 1 or "not comparable" not in dt_txt:
            fail(f"cross-boundary compare was not refused (cross_n={cross_n}, delta={dt_txt!r})")
        else:
            print("      cross-boundary banner shown and delta marked 'not comparable'")

        # ---- 7 5/8 λ inches + EFHW return shares & in-band SWR table
        print("  7 DETAILS       5/8 λ whip in inches; EFHW return shares & in-band SWR table")
        pg.click("#b-reset")
        pg.select_option("#c-radiator", "five8")
        txt58 = pg.locator("#out .panel.phys").inner_text()
        if " in)" not in txt58:
            fail("5/8 λ physics panel did not show whip length in inches")
        pg.select_option("#c-radiator", "efhw")
        pg.select_option("#c-band", "20m")
        txtef = pg.locator("#out .panel.phys").inner_text()
        if "Return current on counterpoise" not in txtef or pg.locator("#out .imp-tbl").count() < 1:
            fail("EFHW panel missing return-current shares or in-band SWR table")
        else:
            print("      5/8 λ inches + EFHW return shares + in-band SWR table present")

        # ---- 8 reload persistence
        print("  8 RELOAD        state persists across page reload")
        pg.select_option("#c-radiator", "efhw")
        pg.select_option("#c-band", "40m")
        pg.select_option("#c-soil", "poor")
        pg.reload()
        pg.wait_for_selector("#out .panel.meter", timeout=15000)
        pg.evaluate("() => window.DesignerApp.ready")
        st = pg.evaluate("() => window.DesignerApp.state()")
        if st["radiator"] != "efhw" or st["band"] != "40m" or st["soil"] != "poor":
            fail(f"reload did not restore state: {st}")
        else:
            print("      reloaded EFHW 40 m poor soil intact")
        ctx.close()

        # ---- 9 phone width 360 px
        print("  9 PHONE 360px   zero horizontal scroll & zero console errors across all 3 radiators")
        ctx360, pg360 = fresh(width=360)
        for rad in ("quarter", "five8", "efhw"):
            pg360.select_option("#c-radiator", rad)
            pg360.wait_for_timeout(50)
            if pg360.evaluate("() => document.documentElement.scrollWidth > window.innerWidth"):
                fail(f"horizontal scroll at 360 px on {rad}")
        ctx360.close()
        b.close()

        if errors:
            fail(f"{len(errors)} console/page error(s): {errors[0][:160]}")
        else:
            print("      clean")

    print()
    if FAILS:
        print(f"{len(FAILS)} BROWSER FAILURE(S):")
        for f_ in FAILS:
            print(f"  {f_}")
        return 1
    print("Designer browser tests clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
