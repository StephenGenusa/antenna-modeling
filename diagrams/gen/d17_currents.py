#!/usr/bin/env python3
"""D17 - where the current is on each of the three radiators, drawn to scale from NEC-2 currents.

Three radiators as equals, each over its own return, each drawn in wavelengths so the shapes compare:
  the lambda/4 whip and the 5/8 lambda whip on 10 m (28.15 MHz), two radials flat at 5 ft, average soil, K9YC choke,
  25 ft coax (the Q-A1 model of sweep/fiveeighths_run.py, 0.25 ft grid);
  the end-fed half wave as the 17 m vertical lambda/2 wire on the 29 ft mast with the R1 return (13 ft counterpoise
  along the ground, K9YC choke at the box), 25 ft coax, average soil (its matrix row's stored inputs, 0.25 ft grid).
No 10 m EFHW vertical exists in the matrix (the 4010 is a 63 ft wire), so the EFHW panel is the 17 m wire: the panels
share a scale in wavelengths, not a band. MODELLED, unvalidated on the antenna side.

    .venv/bin/python diagrams/gen/d17_currents.py --run     # NEC (three solves, under a minute), writes d17_currents.json
    .venv/bin/python diagrams/gen/d17_currents.py           # draws diagrams/D17-current-distribution.svg from the JSON
    .venv/bin/python diagrams/gen/d17_currents.py --check   # re-models the three panels (NEC, under a minute) and
                                                            # compares the JSON and SVG directly against today's rev-4
                                                            # engine (exit 1 on any difference)
"""
import json, math, os, re, sqlite3, sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
JSON = os.path.join(HERE, "d17_currents.json")
SVG = os.path.join(ROOT, "diagrams", "D17-current-distribution.svg")
EFHW_LABEL = "M | 17 m | 17 m vertical, 29 ft mast | R1 cp 13 ft ground choke k9yc | coax 25 | avg"
SEG = 0.25

PAPER = "#fbfaf7"; INK = "#1c1c1a"; INK_MID = "#55534e"; INK_SOFT = "#8a8781"
RULE = "#d5d2cb"; ACCENT = "#b0442a"; ACCENT_SOFT = "#e8d5cd"; COOL = "#2f5d78"; COOL_SOFT = "#d3e0e8"
GOOD = "#4a6b3c"; FONT = "DejaVu Sans, Liberation Sans, sans-serif"


# ------------------------------------------------------------------ NEC
def run(write=True):
    sys.path[:0] = [os.path.join(ROOT, "sweep"), ROOT, os.path.join(ROOT, "tools")]
    import numpy as np
    import models as M
    import efhw_models as E
    import fiveeighths_run as F58
    from runner import pin_or_die
    canary = pin_or_die()
    out = {"canary_R": canary, "grid_ft": SEG, "panels": {}}

    def vertical(whip):
        a = F58.ant("10 m", "2 x sym flat at 5 ft", "avg", SEG, whip_ft=(None if whip == "5/8" else F58.QW[("10 m", 2)]))
        c, info = M.build(a)
        c.xq_card(0)
        lam = M.C0 / a.f_mhz
        sc = c.get_structure_currents(0)
        I = np.array(sc.get_current()); tags = np.array(sc.get_current_segment_tag())
        z = np.array(sc.get_current_segment_center_z()) * lam
        nw = len(M.whip_sections(a.whip_ft, a.whip, a.seg_ft))
        m = (tags >= 1) & (tags <= nw)
        h = (z[m] - a.feed_ft * M.FT) / lam                   # height above the feed, wavelengths
        i = np.abs(I[m]); o = np.argsort(h)
        h, i = h[o], i[o]
        return dict(f_mhz=a.f_mhz, length_lambda=float(a.whip_ft * M.FT / lam), whip_ft=float(a.whip_ft),
                    feed_ft=a.feed_ft, h=[round(float(x), 5) for x in h], I=[round(float(x / i.max()), 5) for x in i],
                    I_feed_over_max=float(i[0] / i.max()), I_feed_over_base=1.0,
                    I_min_over_base=None if whip != "5/8" else float(F58.whip_currents(a)["I_min"]),
                    z_min_ft=None if whip != "5/8" else float(F58.whip_currents(a)["z_min_ft"]))

    out["panels"]["1/4"] = vertical("1/4")
    out["panels"]["5/8"] = vertical("5/8")
    con = sqlite3.connect(f"file:{os.path.join(ROOT, 'sweep', 'efhw_matrix.sqlite')}?mode=ro", uri=True)
    inp = con.execute("select inputs_json from run where label = ? and seg_ft = ?", (EFHW_LABEL, SEG)).fetchone()[0]
    d = json.loads(inp)
    for k in ("insul", "cp_insul", "soil"):
        if d.get(k) is not None:
            d[k] = tuple(d[k])
    e = E.EFHW(**d)

    def efhw(e):
        c, info = E.build(e)
        c.xq_card(0)
        sc = c.get_structure_currents(0)
        lam = M.C0 / e.f_mhz
        I = np.array(sc.get_current()); tags = np.array(sc.get_current_segment_tag())
        z = np.array(sc.get_current_segment_center_z()) * lam
        rad = set(info["tags"]["rad"])
        m = np.array([int(t) in rad for t in tags])
        h = (z[m] - e.feed_ft * M.FT) / lam
        i = np.abs(I[m]); o = np.argsort(h)
        return h[o], i[o]
    h, i = efhw(e)
    hf, i_f = efhw(replace(e, seg_ft=SEG / 2))     # review 3.4 m18: the feed fraction at a second grid
    out["panels"]["efhw"] = dict(f_mhz=e.f_mhz, length_lambda=float(h.max() + h.min()), feed_ft=e.feed_ft,
                                 h=[round(float(x), 5) for x in h], I=[round(float(x / i.max()), 5) for x in i],
                                 I_feed_over_max=float(i[0] / i.max()), I_feed_over_max_fine=float(i_f[0] / i_f.max()),
                                 label=EFHW_LABEL)
    if not write:
        return out
    json.dump(out, open(JSON, "w"), indent=1)
    print(f"canary {canary:.4f} FIXED; wrote {JSON}")
    for k, p in out["panels"].items():
        print(f"  {k}: {len(p['h'])} segments, I_feed / I_max {p['I_feed_over_max']:.3f}")


# ------------------------------------------------------------------ SVG
W, H = 1500, 1010
TOP, BOT = 170, 760                      # y of 0.625 lambda and of the feed
SCALE = (BOT - TOP) / 0.625              # px per wavelength (vertical)
WMAX = 120                               # px of current envelope at the maximum


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(data):
    P = data["panels"]
    o = []; a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g font-family="{FONT}">')
    a(f'<text x="{W // 2}" y="56" font-size="30" font-weight="700" fill="{INK}" text-anchor="middle">'
      'Where the current is, and what the ground system must do</text>')
    a(f'<text x="{W // 2}" y="90" font-size="17" fill="{INK_MID}" text-anchor="middle">'
      'Current magnitude along each radiator from NEC-2, to one scale in wavelengths. The envelope width is |I| / |I max|.</text>')
    # wavelength grid
    for k in range(0, 6):
        lam = k * 0.125
        y = BOT - lam * SCALE
        a(f'<line x1="120" y1="{y:.1f}" x2="{W - 60}" y2="{y:.1f}" stroke="{RULE}" stroke-width="1"/>')
        a(f'<text x="108" y="{y + 5:.1f}" font-size="14" fill="{INK_MID}" text-anchor="end">{lam:.3f} λ</text>')
    a(f'<text x="60" y="{TOP - 30}" font-size="14" fill="{INK_MID}">height above the feed</text>')
    cols = [("1/4", "λ/4 whip, 10 m", COOL, COOL_SOFT), ("5/8", "5/8 λ whip, 10 m", COOL, COOL_SOFT),
            ("efhw", "End-fed half wave, 17 m vertical wire", ACCENT, ACCENT_SOFT)]
    xs = [370, 790, 1210]
    jobs = {
        "1/4": ["Ground system: carries the whole base", "current back; it is most of the loss."],
        "5/8": ["Ground system: the same job, at a lower", "base current per watt; the coil at the", "feed carries the full base current."],
        "efhw": ["Return: a small current for the transformer,", "on a counterpoise or the coax shield;", "the soil loss sits under the current maximum."],
    }
    for (k, title, col, soft), x in zip(cols, xs):
        p = P[k]
        pts_r, pts_l = [], []
        for h, i in zip(p["h"], p["I"]):
            y = BOT - h * SCALE
            pts_r.append(f"{x + i * WMAX:.1f},{y:.1f}")
            pts_l.append(f"{x - i * WMAX:.1f},{y:.1f}")
        poly = " ".join(pts_r + pts_l[::-1])
        a(f'<polygon points="{poly}" fill="{soft}" stroke="{col}" stroke-width="1.75"/>')
        ytop = BOT - p["length_lambda"] * SCALE
        a(f'<line x1="{x}" y1="{BOT}" x2="{x}" y2="{ytop:.1f}" stroke="{INK}" stroke-width="3.5"/>')
        a(f'<circle cx="{x}" cy="{BOT}" r="7" fill="{col}"/>')
        a(f'<text x="{x}" y="{TOP - 40}" font-size="19" font-weight="700" fill="{INK}" text-anchor="middle">{esc(title)}</text>')
        a(f'<text x="{x}" y="{TOP - 16}" font-size="14" fill="{INK_MID}" text-anchor="middle">'
          f'{p["length_lambda"]:.3f} λ long, feed at the bottom</text>')
        a(f'<text x="{x + 14}" y="{BOT + 26}" font-size="14" fill="{INK}">feed: {p["I_feed_over_max"]:.2f} of the maximum</text>')
        if k == "5/8":
            hm = p["z_min_ft"] / 3.28084 * p["f_mhz"] / 299.792458
            ym = BOT - hm * SCALE
            a(f'<line x1="{x - 150}" y1="{ym:.1f}" x2="{x - 8}" y2="{ym:.1f}" stroke="{INK_MID}" stroke-width="1"/>')
            a(f'<text x="{x - 155}" y="{ym - 6:.1f}" font-size="14" fill="{INK}" text-anchor="end">minimum,</text>')
            a(f'<text x="{x - 155}" y="{ym + 12:.1f}" font-size="14" fill="{INK}" text-anchor="end">'
              f'{p["I_min_over_base"]:.2f} of the base</text>')
        # ground line and the job
        a(f'<line x1="{x - 170}" y1="{BOT + 50}" x2="{x + 170}" y2="{BOT + 50}" stroke="{GOOD}" stroke-width="2.5"/>')
        for j, line in enumerate(jobs[k]):
            a(f'<text x="{x}" y="{BOT + 86 + 22 * j}" font-size="16" fill="{INK}" text-anchor="middle">{esc(line)}</text>')
    foot = ["MODELLED (NEC-2, FIXED Sommerfeld ground, average soil, 0.25 ft grid), unvalidated on the antenna side.",
            "λ/4 and 5/8 λ: two radials flat at 5 ft, K9YC choke, 25 ft coax. EFHW: R1 return (13 ft counterpoise, K9YC at the box).",
            "The panels share a scale in wavelengths, not a band: the 4010 is a 63 ft wire, and the only EFHW vertical modelled is",
            f"the 17 m λ/2 wire. EFHW feed fraction at the 0.125 ft grid: {P['efhw']['I_feed_over_max_fine']:.2f}. "
            "Generator: diagrams/gen/d17_currents.py."]
    for j, t in enumerate(foot):
        a(f'<text x="60" y="{H - 82 + 19 * j}" font-size="13" fill="{INK_SOFT}">{esc(t)}</text>')
    a('</g></svg>')
    return "\n".join(o) + "\n"


# ------------------------------------------------------------------ check
def check():
    bad = []
    if not os.path.exists(JSON):
        print("FAILED: no d17_currents.json (run --run first; a missing input fails, it does not skip)")
        sys.exit(1)
    data = json.load(open(JSON))
    if data.get("grid_ft") != SEG:
        bad.append(f"grid {data.get('grid_ft')} is not {SEG}")
    for k, p in data["panels"].items():
        if len(p["h"]) != len(p["I"]) or max(p["I"]) != 1.0:
            bad.append(f"panel {k}: arrays malformed")
    fresh = run(write=False)                          # re-model: the figures D17 prints must come from today's rev-4 engine
    for k, p in data["panels"].items():
        q = fresh["panels"][k]
        if abs(q["I_feed_over_max"] - p["I_feed_over_max"]) > 0.002 or \
                abs(q.get("I_feed_over_max_fine", 0) - p.get("I_feed_over_max_fine", 0)) > 0.002 or abs(q["length_lambda"] - p["length_lambda"]) > 0.002:
            bad.append(f"panel {k}: re-modelled I_feed/I_max {q['I_feed_over_max']:.3f}, length {q['length_lambda']:.3f} lambda; "
                       f"the JSON holds {p['I_feed_over_max']:.3f}, {p['length_lambda']:.3f}")
        if k == "5/8":
            if abs(q["I_min_over_base"] - p["I_min_over_base"]) > 0.002 or abs(q["z_min_ft"] - p["z_min_ft"]) > 0.02:
                bad.append(f"panel 5/8 minimum: re-modelled {q['I_min_over_base']:.3f} at {q['z_min_ft']:.2f} ft; "
                           f"JSON holds {p['I_min_over_base']:.3f} at {p['z_min_ft']:.2f} ft")
    if not os.path.exists(SVG) or open(SVG, encoding="utf-8").read() != svg(data):
        bad.append("D17 SVG is not the render of d17_currents.json (re-run the generator)")
    if bad:
        print("FAILED:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print("D17: JSON matches rev-4 engine, SVG current")


if __name__ == "__main__":
    if "--run" in sys.argv:
        run()
    elif "--check" in sys.argv:
        check()
    else:
        open(SVG, "w", encoding="utf-8").write(svg(json.load(open(JSON))))
        print(f"wrote {SVG}")
