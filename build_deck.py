#!/usr/bin/env python3
"""Generate portable-verticals-club-talk.pptx from the settled content in
portable-vertical-reference.md. Every number here is traceable to that document."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
DIA  = os.path.join(ROOT, "build", "diagrams")
IMG  = os.path.join(ROOT, "research", "sources", "images")

PAPER=RGBColor(0xFB,0xFA,0xF7); INK=RGBColor(0x1C,0x1C,0x1A); INK_MID=RGBColor(0x55,0x53,0x4E)
INK_SOFT=RGBColor(0x8A,0x87,0x81); ACCENT=RGBColor(0xB0,0x44,0x2A); COOL=RGBColor(0x2F,0x5D,0x78)
GOOD=RGBColor(0x4A,0x6B,0x3C); WARN=RGBColor(0x9A,0x6B,0x1E); WHITE=RGBColor(0xFF,0xFF,0xFF)
FONT="DejaVu Sans"
SW, SH = 13.333, 7.5

prs = Presentation()
prs.slide_width  = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]

def new(bg=PAPER):
    s = prs.slides.add_slide(BLANK)
    f = s.background.fill; f.solid(); f.fore_color.rgb = bg
    return s

def tb(s, x, y, w, h, align=PP_ALIGN.LEFT):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    tf.paragraphs[0].alignment = align
    return tf

def put(tf, text, size, color=INK_MID, bold=False, first=False, space=6, italic=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.text = text
    p.space_after = Pt(space)
    for r in p.runs:
        r.font.size=Pt(size); r.font.color.rgb=color; r.font.bold=bold
        r.font.name=FONT; r.font.italic=italic
    return p

def title(s, text, color=INK, sub=None):
    tf = tb(s, 0.62, 0.34, 12.1, 1.1)
    put(tf, text, 30, color, True, first=True, space=2)
    if sub:
        t2 = tb(s, 0.62, 1.22, 12.1, 0.6)
        put(t2, sub, 15.5, INK_MID, first=True)
    return s

def bullets(s, items, x=0.62, y=1.95, w=6.0, size=17):
    """items: list of str, or (str, colour), or (str, colour, bold)"""
    tf = tb(s, x, y, w, SH-y-0.7)
    for i, it in enumerate(items):
        if isinstance(it, str): txt, col, bd = it, INK_MID, False
        elif len(it)==2:        txt, col, bd = it[0], it[1], False
        else:                   txt, col, bd = it
        if txt == "": 
            put(tf, "", size//2, INK_MID, first=(i==0), space=2); continue
        put(tf, txt, size, col, bd, first=(i==0), space=9)
    return s

def image(s, path, x, y, w, h, credit=None):
    """Fit image inside the box, centred, preserving aspect."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    iw, ih = Image.open(path).size
    scale = min(w/(iw/96), h/(ih/96))
    dw, dh = (iw/96)*scale, (ih/96)*scale
    s.shapes.add_picture(path, Inches(x+(w-dw)/2), Inches(y+(h-dh)/2), Inches(dw), Inches(dh))
    if credit:
        tf = tb(s, x, y+h+0.04, w, 0.3)
        put(tf, credit, 9, INK_SOFT, first=True)
    return s

def dia(s, name, x=6.7, y=1.75, w=6.1, h=5.0):
    return image(s, os.path.join(DIA, name+".png"), x, y, w, h)

def notes(s, text):
    s.notes_slide.notes_text_frame.text = text
    return s

def rule(s, y=1.72, x=0.62, w=12.1, color=INK):
    from pptx.enum.shapes import MSO_SHAPE
    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(1.5))
    ln.fill.solid(); ln.fill.fore_color.rgb = color; ln.line.fill.background()
    ln.shadow.inherit = False
    return s

def band(s, y, h, color, alpha_note=None):
    from pptx.enum.shapes import MSO_SHAPE
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.62), Inches(y), Inches(12.1), Inches(h))
    r.fill.solid(); r.fill.fore_color.rgb = color
    r.line.color.rgb = color; r.line.width = Pt(1.5); r.shadow.inherit=False
    return r

def optional(s):
    """Mark a slide as trimmable for a 30-minute slot."""
    tf = tb(s, 12.0, 0.12, 1.2, 0.3, PP_ALIGN.RIGHT)
    put(tf, "OPTIONAL", 8, INK_SOFT, True, first=True)
    return s

def table(s, rows, x, y, w, col_w=None, size=16, hi_row=None, hi_color=None):
    """rows[0] is the header row. col_w is a list of relative column widths."""
    nr, nc = len(rows), len(rows[0])
    gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w),
                            Inches(0.42 * nr)).table
    if col_w:
        tot = float(sum(col_w))
        for c, cw in enumerate(col_w):
            gt.columns[c].width = Emu(int(Inches(w) * cw / tot))
    for r, row in enumerate(rows):
        gt.rows[r].height = Inches(0.42)
        for c, val in enumerate(row):
            cell = gt.cell(r, c)
            cell.margin_left = Inches(0.10); cell.margin_right = Inches(0.10)
            cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            f = cell.fill; f.solid()
            f.fore_color.rgb = INK if r == 0 else PAPER
            tf = cell.text_frame; tf.word_wrap = False
            para = tf.paragraphs[0]
            para.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.RIGHT
            run = para.add_run(); run.text = str(val)
            fnt = run.font; fnt.name = FONT; fnt.size = Pt(size)
            if r == 0:
                fnt.bold = True; fnt.color.rgb = WHITE
            elif hi_row is not None and r == hi_row:
                fnt.bold = True; fnt.color.rgb = hi_color or ACCENT
            else:
                fnt.color.rgb = INK_MID
    return gt


# ============================================================ TITLE
s = new(INK)
tf = tb(s, 1.0, 2.3, 11.3, 2.4)
put(tf, "Portable HF Antennas", 46, WHITE, True, first=True, space=8)
put(tf, "Performance tradeoffs for field verticals and end-fed wires", 22, RGBColor(0xC9,0xC6,0xBF), space=26)
put(tf, "Measurements, NEC-2 modeling, and practical field setup", 15, RGBColor(0x9A,0x97,0x92), italic=True)
notes(s, "Welcome. This talk walks through measured and modeled performance tradeoffs for portable HF "
         "antennas — primarily quarter-wave and loaded verticals, plus 5/8-wave verticals and end-fed half-wave "
         "wires.\n\nTwo companion handouts are available: a Build Bench sheet and a Field Deploy card, "
         "which summarize the reference numbers and setup steps.")

# ============================================================ 2 overview
s = new(); title(s, "Key engineering tradeoffs", ACCENT,
                 sub="Summary of the main measurements and modeling results.")
bullets(s, [
  ("Every portable HF antenna involves measurable tradeoffs.", INK, True),
  ("Portability, setup time, band coverage, and efficiency pull in opposite", INK),
  ("directions. Knowing the numbers lets you pick the right compromise for a site.", INK),
  "",
  ("A 1:1 SWR does not guarantee an efficient antenna.", ACCENT, True),
  ("A broad, flat SWR curve on a short vertical often reflects resistive loss.", ACCENT),
  ("A tuner can match one load across 3.9% to 86% internal loss while showing", ACCENT),
  ("1:1 throughout, and feedline loss lowers the SWR seen at the radio.", ACCENT),
  "",
  ("Two distinct vertical regimes: full-size vs. loaded.", COOL, True),
  ("A whip set to λ/4 on 20/15/10 m needs no coil and is fairly efficient.", COOL, True),
  ("A short loaded whip on 40/80 m has low R_rad and is far more loss-sensitive.", COOL, True),
  "",
  ("Individual improvements are under one S-unit — combined, up to ~6.6 dB.", GOOD, True),
  ("That represents roughly a 4.6× power ratio (5 W behaving like ~23 W).", GOOD, True),
], w=12.4, size=15)
notes(s, "This slide summarizes the four main takeaways.\n\nFirst, portable antennas always involve "
         "tradeoffs between weight, setup time, band coverage, and radiated signal. Quantifying each "
         "term helps decide where effort actually pays off.\n\nSecond, SWR measures impedance match, "
         "not radiation efficiency. On a short vertical, resistive loss broadens and flattens the SWR "
         "curve; a T-network tuner can match the same load at anywhere from 3.9% to 86% loss while "
         "reading 1:1; and coax loss always makes SWR look better at the radio.\n\nThird, a telescoping "
         "whip behaves as two different antennas depending on band: a full quarter-wave on 20, 15, and "
         "10 m (no coil needed), versus a shortened, coil-loaded vertical on 40 and 80 m.\n\nFourth, no "
         "single adjustment adds a full 6 dB S-unit, but combining good ground, choke, and feedline "
         "practices stacks up to roughly 6.6 dB — about a 4.6x power ratio.")

s = new(); title(s, "Topics covered", sub="Core questions addressed in this presentation.")
bullets(s, [
  ("When a horizontal wire outperforms a vertical — and when a vertical fits better", INK, True),
  ("Ground-system efficiency: elevated radials vs. on-ground radials and screens", INK, True),
  ("Why transmit loss is often invisible on receive at HF", INK, True),
  ("Mechanical reliability, thread standards, and hardware part verification", INK, True),
  "",
  ("Baseline figure for a base-loaded 17 ft whip on 40 m: R_rad ≈ 6 Ω.", ACCENT, True),
  ("Compared to 36.6 Ω for a full-size quarter wave, this low radiation resistance", INK_MID),
  ("explains why coil and ground-system losses dominate on the lower bands.", INK_MID),
], w=11.8, size=18)
notes(s, "Here is the roadmap for the talk.\n\nWe will look at propagation angles and antenna selection, "
         "ground-system measurements, transmit vs. receive noise physics, mechanical/hardware pitfalls, "
         "and a comparison with 5/8-wave verticals and EFHW wires.\n\nKeep one reference number in mind: "
         "about 6 ohms (5.8 ohms by the ARRL formula, 6.2 to 6.8 by Sevick and NEC). That is the radiation "
         "resistance of a base-loaded 17 ft whip on 40 m, roughly one-sixth of a full-size quarter wave's "
         "36.6 ohms.")

# ============================================================ 3 should you even
s = new(); title(s, "Vertical vs. horizontal wire by band", ACCENT,
                 sub="Arrival angles differ sharply between 40 m and 20 m.")
bullets(s, [
  ("On 40 m a horizontal wire usually wins. On 20 m the tradeoff is closer.", INK, True),
  "",
  ("40 m: regional signals arrive high (45–90°), where a 20 ft wire is strongest.", GOOD, True),
  ("20 m: signals arrive below ~45°; a 25 ft wire still leads broadside down to ~12°.", ACCENT, True),
  "",
  ("Where supports and rules allow, an EFHW or dipole is light and fast to deploy.", GOOD, True),
  "",
  ("Where a vertical fits on 20 m: omnidirectional coverage, low DX angles, no tree.", COOL, True),
  "Those are practical operational advantages — rather than higher peak gain than",
  "a broadside wire — and they define when a vertical is the right tool.",
], w=11.8, size=17)
notes(s, "Before building or tuning a vertical, it helps to check whether a vertical fits the band and "
         "site.\n\nNVIS requires operating below foF2, the critical frequency (above 7.15 MHz for 40 m, "
         "above 14.2 MHz for 20 m). In a 2015–2026 sample of mid-latitude GIRO ionosonde readings, daytime "
         "foF2 has a median near 7.8 MHz (max near 11 MHz) and nighttime median near 4.8 MHz. So 40 m "
         "commonly supports high-angle NVIS by day, while 20 m almost always has a skip zone.\n\nWith foF2 "
         "at 6 MHz, the minimum skip distance on 20 m is about 900 miles at 18 degrees elevation (even at "
         "10 MHz, about 385 miles at 42 degrees). On 40 m at 6 MHz it is 244 miles at 55 degrees, and by "
         "day often zero.\n\nModelled in absolute terms, a half-wave wire at 25 ft still beats a full-size "
         "vertical broadside above roughly 12 degrees on 20 m. The vertical's advantages are omnidirectional "
         "coverage (no end nulls), stronger low-angle radiation below ~10 degrees, and self-supporting "
         "deployment without trees.\n\nSporadic E can shorten 20 m hops (about 130 miles at foEs = 10 MHz), "
         "though it is intermittent.")

# ============================================================ 5 siting tree
s = new(); title(s, "The decision, as a tree",
                 sub="POTA has no antenna rule — the land manager does, and it varies by park unit, not by agency.")
dia(s, "D15-siting-tree", x=0.9, y=1.6, w=11.5, h=5.3)
notes(s, "One sentence on rules, then move on — this talk is about building an efficient antenna, "
         "not park regulations. POTA has no antenna rule; it defers to the land manager, and the answer "
         "varies by unit rather than by agency — Zion prohibits attaching to trees, Great Smoky permits it "
         "with straps. Stakes are usually governed separately from tree attachment. Check the specific unit. "
         "That is all anyone needs from me on the subject.\n\nThen walk the tree quickly — thirty seconds. Trees and allowed, put a wire up. Trees but not allowed, "
         "free-standing mast. No trees, vertical.\n\nThen the support question: vehicle or on foot. The "
         "car is a mast support you already carried in.\n\nDon't dwell. This is a reference slide; it's on "
         "the handout.")

# ============================================================ 6-8 commercial
s = new(); title(s, "Commercial portable vertical kits", COOL,
                 sub="Pre-built options share the same basic RF architecture.")
bullets(s, [
  ("Wolf River Coils · Gabil GRA-1899T · Chameleon MPAS · JPC-12 · MFJ-1979", INK, True),
  "",
  "Each uses a telescoping whip, a loading coil for lower bands, and a compact",
  "radial set — with the ground system usually being the main RF limitation.",
  "",
  ("Advantages of buying a kit:", INK, True),
  "Proven mechanical hardware · fast setup · repeatability · vendor support",
  "",
  ("Common limitation across stock kits:", ACCENT, True),
  ("Stock radials are typically laid on the ground, which costs significant", ACCENT),
  ("efficiency on 40 m unless supplemented or elevated.", ACCENT),
], x=0.62, w=6.6, size=16)
image(s, os.path.join(IMG,"slot11_jpc12_deployed_field.jpg"), 7.6, 1.85, 5.2, 4.4,
      credit="Photo: Ian Renton, ianrenton.com")
notes(s, "Commercial kits offer solid mechanical hardware and quick deployment. Their main RF limitation "
         "is simply that a vendor cannot know your operating site in advance, so most kits ship with a small "
         "set of radials intended to lie on the ground. Upgrading or elevating the radial system is the "
         "easiest way to improve any commercial kit.")

s = new(); title(s, "Three kits, compared on the same axes", COOL,
                 sub="dB · ounces · dollars · minutes.")
bullets(s, [
  ("Wolf River Silver Bullet / TIA  \u2014  coil $75, TIA packages $175\u2013270", INK, True),
  "Durable coil with selectable taps. Stock radial kit is three 33 ft wires (a half wave on 20 m).",
  "",
  ("Gabil GRA-1899T", INK, True),
  "Light, telescopic, M10×1.0 thread — verify adapters if mixing with 3/8-24 hardware.",
  "",
  ("Chameleon MPAS Lite  \u2014  $360\u2013390", INK, True),
  "Modular design with heavier-duty mechanical components and counterpoise options.",
  "",
  ("All three ship radials meant for ground deployment: \u22125.19 dB vs. four", ACCENT, True),
  ("radials elevated at 48 inches (N6LF, measured on a full-size 34 ft vertical).", ACCENT, True),
  ("Adding or elevating wire radials addresses the largest loss in stock kits.", ACCENT, True),
  "",
  ("Whip length note: stepping from a 17 ft whip to a 25 ft whip on the Chameleon", GOOD, True),
  ("is a $5 option and models +1.6 to +3.0 dB higher efficiency on 40 m.", GOOD, True),
], w=11.8, size=15); optional(s)
notes(s, "OPTIONAL SLIDE — can be skipped for a 30-minute slot.\n\n"
         "Prices are from vendor pages as listed in August 2026 and are shown for relative comparison "
         "only. The 25 ft whip improvement is modeled in NEC across 5 to 25 ohms of ground loss and "
         "coil Q 100 to 300 (about 2.5 dB over a typical elevated radial system).")

s = new(); title(s, "Buy vs. build: what actually changes", COOL)
bullets(s, [
  ("Buy: faster to get on the air, repeatable mechanics, vendor support.", INK, True),
  ("Build: lower cost, customizable weight, direct control over parts and specs.", INK, True),
  "",
  ("In either case, the ground system depends on your site and band.", ACCENT, True),
  "Radial count, length, and elevation cannot be fixed at the factory —",
  "they have to match the ground and space available where you set up.",
  "",
  ("Because both commercial and home-built verticals share the same ground physics,", INK, True),
  ("most of this talk focuses on the return path and matching losses.", INK, True),
], w=11.8, size=18); optional(s)
notes(s, "OPTIONAL — can be combined with the previous slide in one sentence.\n\nWhether you buy a kit "
         "or build from parts, the antenna's efficiency on the lower bands is governed by the same "
         "return-path physics.")

# ============================================================ 9-12 watts
s = new(); title(s, "Every vertical is two halves", sub="The radiator and the return path form one series circuit.")
dia(s, "D01-anatomy", x=0.9, y=1.6, w=11.5, h=5.3)
notes(s, "A monopole is only half of the antenna; the radials or ground system are the other half. "
         "Because the feed current passes through both in series, losses in the return path directly "
         "reduce radiated power.")

s = new(); title(s, "Where the RF goes: near-field vs. far-field ground loss", ACCENT,
                 sub="Over average inland soil (0.005 S/m), roughly 65–70 W of a 100 W vertical heats the earth.")
table(s, [
  ["100 W into 20 m elevated λ/4", "Power", "Fixable?"],
  ["Coax + tuner / mismatch", "~10 W", "Partly (shorter coax)"],
  ["Near-field soil (< 0.5 λ)", "~15–20 W", "YES — radials"],
  ["Far-field reflection (> 0.5 λ)", "~45–50 W", "No (inland soil)"],
  ["Radiated to sky (skywave)", "~26–30 W", "Reaches ionosphere"],
], x=0.62, y=2.05, w=7.25, col_w=[2.75, 1.05, 1.85], size=14.5, hi_row=3)
bullets(s, [
  ("Modelled: rev-4 NEC-2 Sommerfeld (4 radials at 4 ft, 25 ft RG-400, average soil, Ga ≈ −5.3 dBi).", INK_SOFT),
  ("Closed-budget Poynting-flux partitions confirm ~0.208 within 0.5 λ and ~0.50 beyond 0.5 λ.", INK_SOFT),
  ("Full derivation and references in GROUND_LOSS_INFO.md.", INK_SOFT),
], x=0.62, y=4.65, w=7.25, size=11.5)
bullets(s, [
  ("1. Near-field loss (< 0.5 λ)", GOOD, True),
  ("Return currents and intense fields right under the antenna.", INK_MID),
  ("50–80%+ on short loaded whips or on-ground radials; elevating radials cuts this sharply.", INK_MID),
  "",
  ("2. Far-field reflection (> 0.5 λ)", ACCENT, True),
  ("Roughly half the wave heads downward. Near the pseudo-Brewster angle (~15°), lossy soil absorbs ~50% across the Fresnel zone (1–30 λ out).", INK_MID),
  "",
  ("Saltwater recovery is directional:", COOL, True),
  ("Seawater reflects in phase (Brewster ~1–2°), adding +5 to +8 dB at low angles only toward the water.", COOL),
], x=8.1, y=1.95, w=4.7, size=13.2)
notes(s, "Before looking at individual dB tweaks, it is worth seeing the full 100-watt power budget of "
         "an HF vertical over real earth. Even on a full-size 20 m vertical with four elevated radials "
         "at 4 ft over average soil (0.005 S/m, eps_r 13), roughly 26 to 30 watts actually escape into "
         "the upper hemisphere to reach the ionosphere, while roughly 65 to 70 watts end up as heat in "
         "the earth.\n\nTwo completely different mechanisms cause that loss, and only the first one is "
         "controllable with radials:\n\n1. Near-field ground loss (within about half a wavelength of the "
         "antenna): return currents and intense reactive fields directly beneath the radiator and radials. "
         "On a short loaded whip or on-ground radials this can consume 50 to 80% of transmitter power. "
         "Elevating radials and lengthening the radiator cut this sharply (down to ~15–20% on a full-size "
         "elevated vertical, and ~2% on a 5/8-wave).\n\n2. Far-field reflection absorption (beyond half a "
         "wavelength, across the Fresnel zone tens to hundreds of yards away): half of the antenna's energy "
         "propagates downward. Over real inland dirt, vertical polarization hits the pseudo-Brewster dip "
         "around 15 degrees elevation and ~45 to 50% of total power is absorbed instead of reflected. No "
         "portable radial system fixes this.\n\nOnly high-conductivity ground across the Fresnel zone — "
         "such as seawater, where the pseudo-Brewster angle drops to 1–2 degrees — reflects that downward "
         "wave in phase for a +5 to +8 dB low-angle boost, and only in azimuths looking out over the water. "
         "The earth does not feel warm because 65 W spread across tens of thousands of square feet is "
         "milliwatts per square foot, but electromagnetically it is where the missing 5 dB goes.")

s = new(); title(s, "Cutting near-field loss: on-ground vs. elevated radials", GOOD,
                 sub="Raising the radials decouples them from lossy soil — tip height is what matters most.")
table(s, [
  ["Band", "0.03 λ (min)", "0.05 λ (rec.)", "0.1 λ (1 radial)"],
  ["40 m", "4.1 ft", "6.9 ft", "14 ft"],
  ["20 m", "2.1 ft", "3.5 ft", "7.0 ft"],
  ["15 m", "1.4 ft", "2.3 ft", "4.6 ft"],
  ["10 m", "1.0 ft", "1.7 ft", "3.5 ft"],
], x=0.62, y=2.05, w=6.5, col_w=[1.0, 1.4, 1.4, 1.65], size=14.5, hi_row=2)
bullets(s, [
  ("Target radial TIP height above soil (for 2–4 radials; single radial uses 0.1 λ).", INK_SOFT),
  ("Preview — radial count, length, geometry, and height are covered in detail later in the slides.", COOL, True),
], x=0.62, y=4.75, w=6.5, size=12)
bullets(s, [
  ("On-ground radials (fallback):", WARN, True),
  ("Sit in parallel with lossy soil. Four 33 ft wires on the ground lose −5.19 dB vs. four elevated at 48 in (N6LF); need 8–16+ short wires to recover.", INK_MID),
  "",
  ("Elevated radials (decoupled):", GOOD, True),
  ("Four radials at 48 in came within 0.2 dB of 64 on-ground radials (N6LF, 7.2 MHz) — far less wire to pack and deploy.", INK_MID),
  "",
  ("How high off the ground must the radials be?", ACCENT, True),
  ("Radial tip height (0.03–0.05 λ) does the decoupling; raising the feedpoint/base adds only ~0.5 dB (base at ground, tips at 48 in: −0.47 dB).", INK_MID),
], x=7.45, y=1.95, w=5.35, size=13.4)
notes(s, "This slide previews the practical tradeoff between on-ground and elevated radials — we will "
         "return to radial count, length, geometry, and height in detail later in the ground-system section "
         "of the talk.\n\nOn the ground, radials are in parallel with lossy soil: N6LF measured four 33 ft "
         "radials lying on the ground at −5.19 dB relative to four elevated at 48 inches. On-ground setups "
         "need 8 to 16+ shorter wires to bring near-field loss down.\n\nRaising just 2 to 4 radials above "
         "the earth decouples the return path: four elevated radials at 48 inches came within 0.2 dB of "
         "64 on-ground radials on 40 m.\n\nHow high off the ground do the radials need to be? Target "
         "0.03 to 0.05 wavelength at the radial TIPS (where RF voltage is highest) — roughly 4 to 7 ft on "
         "40 m and 2 to 3.5 ft on 20 m (0.1 wavelength if running a single radial). Keeping the base near "
         "ground level while raising only the radial tips to 48 inches cost just 0.47 dB in N6LF's measurements, "
         "meaning radial tip height does almost all of the decoupling. Full charts and geometry tradeoffs "
         "appear later in the slides.")

s = new(); title(s, "Reference scale: what a decibel is worth", COOL,
                 sub="One S-unit = 6 dB (IARU Region 1 Rec. R.1). Key adjustments plotted on one meter.")
dia(s, "D16-s-meter", x=0.75, y=1.75, w=8.4, h=5.4)
bullets(s, [
  ("No SINGLE move here reaches", INK, True),
  ("one S-unit:", INK, True),
  "",
  ("Radials off ground   0.87 S", GOOD),
  ("1 \u2192 4 elevated       0.56 S", GOOD),
  ("0 \u2192 64 radials       0.43 S", COOL),
  ("50 ft RG-58 on 10 m  0.20 S", WARN),
  "",
  ("COMBINED, THEY STACK.", ACCENT, True),
  "",
  ("Unoptimized vs. optimized:", ACCENT, True),
  ("up to 6.6 dB \u2014 a power ratio of 4.6", ACCENT, True),
  "",
  ("5 W  behaves like  23 W", GOOD, True),
  ("100 W behaves like 459 W", GOOD, True),
  "",
  ("(upper estimate: individual rows", WARN, True),
  ("come from different experiments)", WARN, True),
], x=9.3, y=1.8, w=3.8, size=12.2)
notes(s, "Setting a realistic scale up front helps interpret every dB number in the rest of the talk.\n\n"
         "By IARU Region 1 Rec. R.1, one S-unit is 6 dB. The three needles show S4, S4 + 1.8 dB, and "
         "S4 + 5.2 dB (elevating radials in N6LF's best case — still under one full S-unit).\n\n"
         "No single change transforms a dead band, and small gains matter most on marginal contacts, "
         "low power (QRP), or heavily shortened antennas.\n\nHowever, improvements combine. Comparing "
         "an unoptimized deployment (base-loaded whip, on-ground long radials, no choke, 50 ft RG-58) "
         "against an optimized one spans up to ~6.6 dB — an upper estimate since the components come "
         "from separate experiments, corresponding to roughly a 4.6x power ratio.")

s = new(); title(s, "Two vertical regimes: full-size vs. loaded", ACCENT,
                 sub="A 17 ft telescoping whip needs no loading coil on 20, 15, or 10 m.")
table(s, [
  ["", "Configuration A", "Configuration B"],
  ["Bands",      "20, 15, 10 m",      "40, 80 m"],
  ["Whip",       "telescoping, \u03bb/4",  "17 ft, short"],
  ["Coil",       "NONE",              "required"],
  ["R_rad",      "36.6 \u03a9",           "5.8 \u03a9 / 1.6 \u03a9"],
  ["Main loss",  "ground system",     "coil Q + ground"],
  ["Published data", "applies directly", "needs a caveat"],
], x=1.5, y=2.2, w=10.3, col_w=[1.3,1.5,1.5], size=17, hi_row=3)
bullets(s, [
  ("A 17 ft whip is within inches of a QUARTER WAVE on 20 m (~14.4 MHz on elevated radials).", ACCENT, True),
  ("Over elevated radials, set whip length near 246/f: 15 m 11.6 ft, 10 m 8.7 ft.", INK),
  ("Above 20 m, an extended 17 ft whip is already inductive; adding coil moves away from resonance.", WARN, True),
  "",
  ("Configuration A is a full-size λ/4 monopole — the same class as N6LF's test vertical.", GOOD, True),
  ("Published full-size ground-system data transfers directly to Config A.", GOOD, True),
], x=0.62, y=5.15, w=12.2, size=15)
notes(s, "Separating these two regimes clears up a lot of confusion in portable vertical discussions.\n\n"
         "Over elevated radials, a 17 ft whip resonates near 14.4 MHz — essentially a full quarter wave "
         "on 20 m with no loading coil needed. On 15 m and 10 m, you collapse the whip to roughly 246/f "
         "(11.6 ft on 15 m, 8.7 ft on 10 m). The familiar 234/f formula includes ~5% end-effect shortening "
         "for a whip over a large ground plane; over elevated radials, resonance sits closer to 246/f. "
         "Left fully extended on 10 m, a 17 ft whip is near 0.49 wavelength (high feed impedance).\n\n"
         "Because Configuration A is a full-size quarter-wave monopole, published measurements from "
         "N6LF's 34 ft test vertical transfer directly. Configuration B (shortened and coil-loaded on "
         "40 and 80 m) has much lower radiation resistance, which amplifies every series loss.")

s = new(); title(s, "Configuration A \u2014 full-size \u03bb/4 (no coil)", GOOD,
                 sub="20 / 15 / 10 m, whip set to a quarter wave. R_rad = 36.6 \u03a9 (ARRL Vol 1).")
table(s, [
  ["Ground loss", "Efficiency", "Cost", "S-units"],
  ["2 \u03a9",  "95%", "\u22120.23 dB", "0.04"],
  ["5 \u03a9",  "88%", "\u22120.56 dB", "0.09"],
  ["10 \u03a9", "79%", "\u22121.05 dB", "0.17"],
  ["25 \u03a9", "59%", "\u22122.26 dB", "0.38"],
], x=0.9, y=2.25, w=6.4, col_w=[1.2,1.1,1.1,1], size=17, hi_row=3)
bullets(s, [
  ("A full-size \u03bb/4 vertical is already", INK, True),
  ("fairly efficient.", INK, True),
  "",
  ("10 \u03a9 of ground loss costs about", GOOD, True),
  ("1.05 dB \u2014 roughly a sixth of an S-unit.", GOOD, True),
  "",
  ("N6LF measured 0 \u2192 64 radials on", COOL, True),
  ("this antenna class: +2.6 dB", COOL, True),
  ("(under half an S-unit total).", COOL),
  "",
  ("On 20/15/10 m, feedline loss is the", WARN, True),
  ("same order as ground-system loss:", WARN, True),
  ("50 ft of RG-58 on 10 m costs 1.2 dB.", WARN, True),
], x=7.7, y=2.15, w=5.2, size=14)
notes(s, "Configuration A starts from a strong baseline: 36.6 ohms of radiation resistance and no coil "
         "loss. Ten ohms of ground loss costs only 1.05 dB (about 0.17 S-units).\n\nN6LF's measurements "
         "on a full-size quarter wave showed +2.6 dB going all the way from a single ground stake to "
         "64 radials.\n\nConsequently, on 20, 15, and 10 m, feedline attenuation is comparable in size "
         "to ground-system improvements: 50 ft of RG-58 on 10 m loses 1.2 dB, more than 10 ohms of "
         "ground resistance on a full-size whip.")


s = new(); title(s, "Configuration B \u2014 the loaded whip", WARN,
                 sub="40 and 80 m. A quarter wave is 34 ft and 66 ft, so a 17 ft whip must be inductively loaded.")
table(s, [
  ["Band", "\u03bb/4", "17 ft is", "R_rad", "10 \u03a9 costs"],
  ["40 m", "34.4 ft", "0.124 \u03bb", "5.8 \u03a9", "\u22124.35 dB"],
  ["80 m", "65.6 ft", "0.065 \u03bb", "1.6 \u03a9", "worse still"],
  ["", "", "", "", ""],
  ["Config A", "\u2014", "0.25 \u03bb", "36.6 \u03a9", "\u22121.05 dB"],
], x=0.9, y=2.2, w=7.0, col_w=[1,1.1,1.1,1,1.3], size=16, hi_row=1)
bullets(s, [
  ("Same 10 \u03a9 of ground loss:", INK, True),
  ("1.05 dB on Config A.", GOOD, True),
  ("4.35 dB on Config B.", ACCENT, True),
  "",
  ("Loading coil adds series loss too", ACCENT, True),
  ("(R_coil = X_L / Q, at ~400 \u03a9):", ACCENT, True),
  "",
  ("Q=100 \u2192 4.00 \u03a9 \u2192 \u22122.28 dB", WARN, True),
  ("Q=300 \u2192 1.33 \u03a9 \u2192 \u22120.90 dB", WARN, True),
  "",
  ("Because R_rad is only ~5.8 \u03a9 on 40 m,", INK, True),
  ("ground and coil losses dominate", INK, True),
  ("the efficiency budget here.", INK, True),
], x=8.2, y=2.1, w=4.8, size=14)
notes(s, "On 40 and 80 m, a 17 ft whip is electrically short (0.124 lambda on 40 m, 0.065 lambda on 80 m). "
         "Radiation resistance drops to roughly 5.8 ohms on 40 m and 1.6 ohms on 80 m.\n\nThe same 10 ohms "
         "of ground loss that costs 1.05 dB on Config A costs 4.35 dB here. On top of that, the loading "
         "coil adds R_coil = X_L / Q in series — at 400 ohms reactance and Q = 100, that is another 4 ohms "
         "of loss resistance, comparable to the radiation resistance itself.\n\nThis is why ground-system "
         "care pays off much more strongly on 40 and 80 m than on 20 through 10 m.")

s = new(); title(s, "What SWR does — and does not — measure", ACCENT,
                 sub="On a short vertical, a broad flat SWR curve often reflects resistive loss.")
bullets(s, [
  ("An efficient short vertical has a narrow, sharp SWR dip.", GOOD, True),
  "Low radiation resistance and high stored reactive energy create a high-Q",
  "circuit with narrow bandwidth.",
  "",
  ("Adding resistive loss damps the resonance, making the dip wider and shallower.", ACCENT, True),
  "",
  ("A flat 1.2:1 curve across 40 m is not by itself evidence of high efficiency.", ACCENT, True),
  ("A sharper 2:1 minimum can correspond to a much better radiating antenna.", INK, True),
  "",
  ("A tuner at the radio improves the match seen by the rig; it does not remove antenna loss.", ACCENT, True),
], w=11.8, size=17)
notes(s, "Two antennas can show similar SWR while differing by several dB in efficiency — and the more "
         "efficient one can show the higher SWR.\n\nExample on a 17 ft whip on 40 m with a Q = 100 coil: "
         "over 25 ohms of ground loss it reads 1.44:1 SWR with 7.8 dB of loss; over perfect ground it "
         "reads 5.1:1 SWR with only 2.3 dB of loss.\n\nSWR measures impedance match, not radiation "
         "efficiency (a 50-ohm dummy load reads 1.0:1). Minimizing SWR is still useful for transmitter "
         "loading, but it should not be used alone to judge antenna efficiency.")


s = new(); title(s, "Feedline attenuation by cable and band", COOL,
                 sub="% of power lost in coax, shown as 25 ft / 50 ft (matched, ARRL Vol 3 Table 23.4).")
table(s, [
  ["Cable", "80 m", "40 m", "20 m", "15 m", "10 m"],
  ["LMR-400", "1/3",  "2/4",  "3/5",  "3/6",  "4/7"],
  ["RG-213",  "2/4",  "3/6",  "4/8",  "6/11", "7/13"],
  ["RG-8X",   "4/8",  "6/11", "8/15", "9/18", "10/20"],
  ["RG-58",   "5/9",  "7/13", "9/18", "11/21","13/24"],
  ["RG-174",  "8/16", "11/21","16/30","20/35","22/40"],
], x=0.85, y=2.15, w=7.2, col_w=[1.5,1,1,1,1.05,1.1], size=16, hi_row=5)
bullets(s, [
  ("At 50 ft on 10 m, cable loss alone", ACCENT, True),
  ("spans 7% to 40% of transmitter power.", ACCENT, True),
  ("On 80 m, the same span is 3% to 16%.", INK),
  ("Coax loss grows quickly on high bands.", ACCENT, True),
  "",
  ("RG-174 is a weight-vs-loss tradeoff:", WARN, True),
  ("ARRL notes it for QRP specifically", WARN, True),
  ("\u201cbecause of its low weight.\u201d", WARN, True),
  ("Fine on 80/40 m; costly on 15/10 m.", WARN, True),
  "",
  ("Shortening the run is the simplest fix:", GOOD, True),
  ("Halving length halves dB loss.", GOOD, True),
  ("25 ft RG-58 beats 50 ft RG-8X.", GOOD, True),
], x=8.3, y=2.05, w=4.7, size=14)
notes(s, "These matched-line figures come from ARRL Antenna Book Vol 3, Table 23.4 (Frank Donovan W3LPL), "
         "tabulated directly at amateur band frequencies.\n\nNotice how strongly loss scales with "
         "frequency: 50 ft of RG-174 loses 16% on 80 m but 40% on 10 m. For ultralight QRP on 40/80 m "
         "it can be a very reasonable weight trade; on 10 m the cost is substantial.\n\nLength is often "
         "overlooked because cable is sold in 50 ft reels: 25 ft of RG-58 on 20 m (0.42 dB) has less "
         "loss than 50 ft of RG-8X (0.70 dB) and weighs less.\n\nSWR compounds line loss: 50 ft of RG-58 "
         "on 20 m increases from 0.85 dB matched to 1.30 dB at 3:1 SWR.")

s = new(); title(s, "Does the length matter? Two answers", COOL,
                 sub="Because coax has two conductors: the inside, and the outside of the shield.")
bullets(s, [
  ("INSIDE \u2014 no. A matched line is Z0 at any length.", GOOD, True),
  ("The \u201ccut it to a multiple of \u03bb/2\u201d rule is a MYTH \u2014 Maxwell,", INK),
  ("Reflections III. Length changes what your TUNER sees,", INK),
  ("not what your antenna radiates.", INK),
  "",
  ("OUTSIDE \u2014 yes. ARRL Vol 3: worst-case common-mode", ACCENT, True),
  ("impedance is when the path to ground is a multiple of \u03bb/2.", ACCENT, True),
  ("That path is in AIR: free-space \u03bb, NO velocity factor.", WARN, True),
  "",
  ("25 ft sits 7.8% from 15 m \u03bb/2. 50 ft \u2014 the standard reel \u2014", WARN, True),
  ("sits 3.8% from 10 m 3\u03bb/2. Both common lengths are near one.", WARN, True),
  "",
  ("But a 5 kΩ choke swamps the low impedance of a resonant path.", GOOD, True),
  ("Order: choke quality, then length for LOSS, then this.", GOOD, True),
  ("Earthed radio: portable 28–30 ft · shack 60 ft · avoid 35, 45, 50, 100.", GOOD, True),
], y=1.88, w=12.2, size=15)
notes(s, "Someone always asks this, so here is the honest answer, and it has two halves.\n\n"
         "Inside the coax, length does not matter. A matched line presents its characteristic "
         "impedance at any length. The rule that you must cut coax to a multiple of a half wavelength "
         "is not a refinement, it is a myth \u2014 Walt Maxwell lists it explicitly among misdirected "
         "concepts in Reflections III. What length does change is the impedance your tuner sees, "
         "because a mismatched line transforms the load. That is why Wolf River's Silver Bullet 1000 "
         "instruction sheet says lengthening the coax by as little as five feet sometimes makes a band "
         "easier to tune. Easier to tune is not the same as more efficient.\n\n"
         "Maxwell also explains why the myth survives: when you measure resonance at the input of a "
         "feedline, you are measuring the antenna and the line together, and that moves every time you "
         "change the length. People see it move and blame the length.\n\n"
         "Outside the shield is a different conductor and it does have resonances. ARRL Volume 3 gives "
         "the worst case: when the whole path to ground is a multiple of a half wavelength. Note the "
         "words 'to ground' — that assumes an earthed radio. A portable radio that floats leaves "
         "that end roughly open, and the bad lengths move toward odd quarter waves instead. Real "
         "portable stations sit somewhere in between.\n\n"
         "Here is the detail that catches people. That path is on the outside, in air. So it is "
         "free-space wavelength \u2014 the velocity factor printed on the jacket applies to the inside "
         "only. Which means the lengths to avoid are not the ones a velocity-factor calculation gives.\n\n"
         "And the uncomfortable bit: twenty-five feet is within eight percent of fifteen metres\u2019 half "
         "wave, and fifty feet, which is how coax is sold, is within four percent of ten metres\u2019 three "
         "halves. In the earthed case, both of the lengths we all carry are near a resonance.\n\n"
         "Before anyone rushes off to re-cut their coax \u2014 a resonant path presents a low impedance. "
         "No source I can find puts a number on it; tens to a few hundred ohms is the plausible range. "
         "K9YC\u2019s five thousand ohm choke target is well above that, so a good choke dominates the "
         "path. That is exactly why the target is set so high. Get the choke right and this becomes "
         "a third-order effect.\n\n"
         "So: choke quality first, length for loss second, length for resonance third. If you already "
         "own a 25 foot lead, fit a good choke and stop worrying. Do not buy cable to fix a "
         "third-order problem.")

s = new(); title(s, "How coax attenuation masks antenna SWR", COOL,
                 sub="The reflected wave travels the feedline twice, reducing the SWR seen at the radio.")
bullets(s, [
  ("|\u0393 at radio| = |\u0393 at antenna| \u00d7 10^(\u2212L/10)", INK, True),
  "",
  ("Through 50 ft of RG-58 on 20 m (0.85 dB):", INK, True),
  ("   3:1 at the antenna reads 2.40:1 at the radio", ACCENT, True),
  "",
  ("Through 100 ft of RG-58 on 10 m (2.4 dB):", INK, True),
  ("   10:1 at the antenna reads 2.78:1 at the radio", ACCENT, True),
  "",
  ("In the limit, a sufficiently lossy line approaches 1.00:1", WARN, True),
  ("regardless of the load connected at the far end.", WARN, True),
  "",
  ("Because coax loss always improves the reading at the radio,", ACCENT, True),
  ("measure antenna SWR at the feedpoint when diagnosing issues.", ACCENT, True),
], w=11.8, size=17)
notes(s, "Because both the forward wave and the reflected wave are attenuated by the coax, SWR measured "
         "at the radio is always lower than SWR at the antenna feedpoint.\n\nThrough 50 ft of RG-58 on "
         "20 m, 3:1 at the feedpoint reads 2.40:1 at the rig; through 100 ft on 10 m, 10:1 reads 2.78:1. "
         "When checking an antenna's true match, measure directly at the feedpoint or account for cable loss.")

s = new(); title(s, "Ten ways to tune one antenna", ACCENT,
                 sub="Every one of them reads a perfect 1:1. Hallas, The ARRL Guide to Antenna Tuners, Table 4-1 \u2014 a 57.5 ft random wire fed against ground, at 3.7 MHz.")
table(s, [
  ["Output cap", "Inductor", "Loss", "Power lost"],
  ["5 pF",    "130.6 \u00b5H", "8.5 dB",  "85.9%"],
  ["30 pF",   "34.4 \u00b5H",  "2.4 dB",  "41.7%"],
  ["100 pF",  "12.8 \u00b5H",  "0.9 dB",  "18.4%"],
  ["500 pF",  "4.7 \u00b5H",   "0.3 dB",  "6.8%"],
  ["5000 pF", "2.6 \u00b5H",   "0.17 dB", "3.9%"],
], x=0.85, y=2.2, w=7.0, col_w=[1.3, 1.2, 1, 1.2], size=16, hi_row=1)
bullets(s, [
  ("Same antenna. Same feedline.", INK, True),
  ("Same perfect 1:1 on the meter.", INK, True),
  "",
  ("8.3 dB between best and worst.", ACCENT, True),
  "",
  ("The 8.5 dB row turns 1290 W of a", WARN, True),
  ("1500 W transmitter into heat", WARN, True),
  ("inside the tuner.", WARN, True),
  "",
  ("Rule: reach resonance with the", GOOD, True),
  ("SMALLEST inductance that will.", GOOD, True),
  ("Then FEEL the tuner. A tuner", GOOD, True),
  ("doing its job stays cool.", GOOD, True),
], x=8.2, y=2.15, w=4.8, size=14)
notes(s, "This is the evidence for the previous slide, and it is the best single piece of evidence in "
         "the whole talk. Take your time.\n\n"
         "Joel Hallas, W1ZR, in the ARRL Guide to Antenna Tuners. The load he picks is the kind a short "
         "antenna presents \u2014 a 57 and a half foot random wire fed against ground. At 3.7 MHz it presents "
         "25.6 ohms resistive in series with 100 ohms of capacitive reactance. A 10 to 1 SWR.\n\n"
         "A high-pass T network has infinitely many combinations that will match that. He tabulates ten of "
         "them. Read the loss column down: 8.5 dB, 2.4, 0.9, 0.3, 0.17.\n\n"
         "Now the sentence that matters, and it is his, not mine: all combinations will provide a 1:1 "
         "match to the transmitter which will happily pump power into the system.\n\n"
         "Every one of those rows reads 1:1 on your meter. Same antenna, same coax, 8.3 dB between the "
         "best and the worst setting. The top row throws away 1290 watts out of 1500 as heat inside the "
         "tuner. Hallas says the tuner would likely melt before your eyes. He also says some of those "
         "values would likely not be realisable at 3.7 MHz — the 5 pF row is the obvious one — so "
         "call 8.3 dB the computed spread of the method, not a setting your tuner will necessarily find.\n\n"
         "So what do you do about it? The pattern in the table is that the lowest inductance setting is "
         "usually the most efficient. But the honest field test is not electrical, it is physical: after a "
         "long transmission, put your hand on the tuner. If it is warm, that warmth is your signal.\n\n"
         "If someone asks about an L network: Hallas matched the same load with one at 0.11 dB, 2.5 "
         "percent. Fewer degrees of freedom, fewer ways to get it wrong.")

# ============================================================ 13-17 TX/RX
s = new(); title(s, "Transmit and receive are the same antenna", COOL,
                 sub="But what the loss COSTS you is completely different in each direction.")
bullets(s, [
  ("Reciprocity: gain and pattern are identical both ways. That is a theorem, not a rule of thumb.", INK, True),
  ("A 3 dB lossy antenna is 3 dB lossy in both directions.", INK_MID),
  "",
  ("But on receive you are not listening to your antenna.", ACCENT, True),
  ("You are listening to the RATIO of signal to noise — and on the low bands both arrive", INK_MID),
  ("through the same lossy antenna and are attenuated together.", INK_MID),
  "",
  ("Cut both by 6 dB and the ratio is unchanged.", GOOD, True),
], w=11.8, size=18)
notes(s, "Set this up carefully — it's the most counterintuitive idea in the talk and it explains "
         "something everyone in the room has experienced.\n\nDon't rush to the punchline. Make them "
         "sit with 'the ratio is unchanged' for a beat.")

s = new(); title(s, "What 6 dB of antenna loss actually costs you", COOL,
                 sub="Computed from ITU-R P.372-17, the international radio-noise standard.")
bullets(s, [
  ("On 40 m, quiet rural site:", INK, True),
  ("      Transmit:  you lose the full 6 dB", ACCENT, True),
  ("      Receive:   a few tenths of a dB — nothing you can hear", GOOD, True),
  "",
  ("On 10 m, quiet site (the galactic noise floor):", INK, True),
  ("      Transmit:  you lose the full 6 dB", ACCENT, True),
  ("      Receive:   1.4 to 4.8 dB, depending on the rig — some of it is real", ACCENT, True),
  "",
  ("In a city, on any HF band, receive loss is essentially zero.", INK_SOFT),
], w=11.8, size=18)
notes(s, "The 40 m row is the important one. Six decibels gone on transmit, essentially nothing on "
         "receive.\n\nThat asymmetry is not a curiosity. It is the direct explanation for the single most "
         "common complaint in portable operating, which is the next slide.\n\n"
         "If someone asks why: on 40 m the band noise is far above your receiver's own noise. Attenuate "
         "signal and noise together and the receiver never becomes the limit.\n\n"
         "The 10 m figure depends on your receiver's noise figure, which nobody has measured for your "
         "rig, so it is a range: about 2.5 dB with a 14 dB noise figure, 1.4 to 4.8 dB across 10 to 22 dB.")

s = new(); title(s, '"I can hear them fine, but they can\'t hear me"', ACCENT)
bullets(s, [
  ("Common portable symptom on 40 m and 80 m:", INK, True),
  ("Strong received signals paired with weak reports on transmit.", INK_MID),
  "",
  ("The physical cause is the transmit/receive noise asymmetry:", ACCENT, True),
  "Antenna loss attenuates your transmitted signal directly (full dB cost),",
  "while on noise-limited bands it attenuates signal and band noise together.",
  "",
  ("Result: ground and coil losses are largely hidden on receive,", INK, True),
  ("but fully reduce your signal at the distant receiver.", INK, True),
  "",
  ("Improving the radial system directly recovers those lost transmit dB.", GOOD, True),
], w=11.8, size=19)
notes(s, "This noise asymmetry explains a very common field experience on 40 m and 80 m: strong signals "
         "in the headphones, but difficulty getting through on transmit.\n\nBecause external band noise "
         "dominates on the lower bands, 6 dB of antenna loss barely changes receive SNR, while taking a "
         "full 6 dB off the transmitted signal. Improving the ground system directly addresses this gap.")

s = new(); title(s, "Where the receive-noise rule breaks down", WARN)
bullets(s, [
  ('Standard rule: "HF is externally noise limited, so efficiency does not matter', INK_MID),
  ('on receive." RSGB places the typical crossover near 100 MHz.', INK_MID),
  "",
  ('RSGB notes an important caveat:', INK, True),
  ('"unless the receiving antenna is extremely inefficient."', ACCENT, True),
  "",
  ("Quiet sites on the upper HF bands approach that limit:", ACCENT, True),
  ("On 10 m at a quiet park or summit, the galactic noise floor is ~18.6 dB —", INK, True),
  ("close enough to a receiver's 10–22 dB noise figure that antenna loss", INK, True),
  ("costs 1.4 to 4.8 dB of real receive sensitivity.", WARN, True),
], w=11.8, size=16)
notes(s, "The external-noise-limited rule holds well on 80 and 40 m and in urban/suburban environments. "
         "At quiet parks and summits on 10 m, however, the external floor is galactic noise (~18.6 dB), "
         "close to typical receiver noise figures (10 to 22 dB). Under those conditions, 6 dB of antenna "
         "loss costs 1.4 to 4.8 dB of receive SNR as well as 6 dB on transmit.")

s = new(); title(s, "Your feedline is an antenna unless you stop it", ACCENT)
bullets(s, [
  ("Without a choke, the OUTSIDE of your coax", INK, True),
  ("shield is a conductor running past your battery,", INK, True),
  ("your charger, laptop, and the radio's own supply.", INK, True),
  "",
  ("Target 5,000 Ω — not the 500 Ω people assume.", ACCENT, True),
  ("K9YC: 6 dB less noise for every doubling of impedance.", INK_MID),
  ("500 Ω → 5,000 Ω: up to 20 dB, once the choke dominates.", GOOD, True),
  "",
  ("The recipe, from K9YC's 2018 Choke Cookbook:", INK, True),
  ("One 2.4 in Fair-Rite #31 toroid, p/n 2631803802", GOOD, True),
  ("13 turns RG400 → ≥5 kΩ on 80 / 40 / 30 / 20 m", GOOD, True),
], x=0.62, w=6.0, size=15.5)
dia(s, "D08-choke-shield-surfaces", x=6.6, y=2.1, w=6.4, h=4.2)
notes(s, "The precision matters here and it's almost always taught wrong.\n\n"
         "A choke does NOT isolate the shield from the radials — it must not, because that connection "
         "IS the return path. Skin effect makes the inside and outside of the shield two separate "
         "conductors. The inside carries your return current. The choke stops current on the OUTSIDE.\n\n"
         "Not isolation. Traffic control on the outside of the shield.\n\n"
         "The cookbook recipe is on the build sheet. One toroid, thirteen turns, covers 80 through 20.\n\n"
         "Be careful with the twenty dB. K9YC's six-dB-per-doubling rule holds once the choke's "
         "impedance dominates the common-mode path. On a path that is already low impedance a 500 ohm "
         "choke may not dominate it, so the first step from nothing can be worth less than the "
         "arithmetic says. Up to twenty dB — better than three S-units — on noise that arrives via "
         "the feedline.\n\nThe diagram shows a second choke at the radio. That is optional for a "
         "portable station: fit it if you are chasing receive noise from your own gear.")

# ============================================================ 18-21 coils
s = new(); title(s, "What a better loading coil actually buys you", WARN,
                 sub="R_coil = X_L / Q. On 40 m the whip needs about +j400 Ω, so a coil of quality Q adds 400/Q ohms of loss.")
dia(s, "D11-coil-q", x=0.9, y=1.75, w=11.5, h=5.1)
notes(s, "Left panel: where the ohms go. Only the dark segment radiates. Everything else is heat.\n\n"
         "Right panel is the point. Tripling coil Q buys 1.4 dB over perfect ground — and only 0.35 dB "
         "over a poor one.\n\nW8JI computed the same shape independently: doubling Q gives 2.8 dB over "
         "perfect ground, 0.8 over bad.\n\nSo: a high-Q coil over a bad ground system is money spent on the "
         "wrong 0.3 dB.")

s = new(); title(s, "Base loading versus centre loading", WARN)
bullets(s, [
  ("A coil at the TRUE CENTRE raises radiation resistance 1.8 to 2.3 times (ARRL, 8 ft whip),", INK, True),
  ("because the section below the coil carries near-full current and radiates.", INK_MID),
  ("It costs more inductance — so more coil loss. Three feet up OUR 17 ft whip: 1.36× (NEC).", INK_MID),
  "",
  ("Net benefit on 40 m:", INK, True),
  ("ARRL, 8 ft mobile whip, coil at TRUE centre:  +0.31 dB (no ground loss)", INK_MID),
  ("    …and over 10.65 Ω of car-body loss:      +2.44 dB", INK_MID),
  ("Our 17 ft whip, coil 3 ft up (NEC):  +0.1–0.2 dB, perfect ground · ~+1 dB, poor", GOOD, True),
  "",
  ("Notice that runs the OPPOSITE way to coil Q.", ACCENT, True),
  "",
  ("And Sevick measured something better than either, all at about 19 ft:", INK, True),
  ("base 7.5 Ω · midpoint 16.5 · three-quarter point 22 · TOP HAT 23.5 Ω.", GOOD, True),
  ("A top hat is a few ounces of aluminium wire and has no coil losses at all.", GOOD),
], w=11.8, size=16)
notes(s, "Coil Q pays off when your ground is GOOD. Centre loading pays off when your ground is BAD.\n\n"
         "That's not a contradiction — it's two different mechanisms. With a lot of fixed loss, doubling "
         "the useful resistance helps a lot. With little fixed loss, the coil's own loss dominates and "
         "Q matters more.\n\nSet up the next slide: both of them point at the same place.")

s = new(); title(s, "Both coil tradeoffs point back to the radials", GOOD)
bullets(s, [
  ("Higher coil Q pays off most once ground loss is already low.", INK, True),
  ("Raising the coil pays off most when ground loss is still high.", INK, True),
  "",
  ("Comparing hardware upgrades against radial wire:", INK, True),
  ("1 → 4 elevated radials:          +0.77 to +3.34 dB    two ounces of wire", GOOD, True),
  ("Raising the coil 3 ft:           +0.1 to +1.0 dB      six ounces and $55", WARN),
  ("Elevating radials off ground:    +1.8 to +5.2 dB      0 oz on a riser", GOOD, True),
  ("(1\u21924 row is NEC on a full-size vertical, by direction)", INK_SOFT),
  "",
  ("Improving the radial system yields larger gains per ounce and dollar", ACCENT, True),
  ("than coil upgrades. Dense 32/64-radial tables apply to ON-GROUND", INK_MID),
  ("installations; on an elevated riser, four radials capture most of the gain.", INK_MID),
], w=11.8, size=17)
notes(s, "Comparing the coil and radial numbers side by side shows where effort has the highest return: "
         "getting radials off the ground and using 2–4 elevated radials gives larger gains at lower weight "
         "and cost than upgrading the coil or riser.")

# ============================================================ 22-31 return path
s = new(); title(s, "Elevated radials vs. on-ground radials", COOL,
                 sub="Why broadcast stations bury 120 radials while portable elevated setups work well with 4.")
bullets(s, [
  ("On-ground radials work by shunting current away from lossy soil.", INK, True),
  ("Because the wires lie in PARALLEL with the soil, many radials are needed", INK_MID),
  ("so the wire network carries most of the return current.", INK_MID),
  "",
  ("Elevated radials form an insulated return path above the soil.", INK, True),
  ("Because soil is not in direct parallel contact with the wires, far fewer", INK_MID),
  ("radials (typically 2 to 4) are needed for high return-path efficiency.", INK_MID),
  "",
  ("This distinction reconciles broadcast radial practice with portable field data.", ACCENT, True),
], w=11.8, size=18)
notes(s, "This distinction explains why two seemingly contradictory guidelines in the literature are both "
         "correct. On-ground radials sit in parallel with lossy soil and require dense copper coverage; "
         "elevated radials carry the return current directly without soil shunting them in parallel.")

s = new(); title(s, "Radial LENGTH is the biggest lever you have", ACCENT)
bullets(s, [
  ("N6LF shortened four on-ground radials and measured the signal. Nothing else changed:", INK, True),
  "",
  ("   33 ft (0.24 wl)   feed 135 ohm    0 dB", INK_MID),
  ("   ~23 to 18 ft      feed 57-67 ohm  about +2.8 dB measured (+3.1 to +3.6 in other runs)", ACCENT, True),
  "",
  ("The radials got SHORTER and the antenna got BETTER.", ACCENT, True),
  "",
  ("Soil loads a wire lying on it, so a 33 ft radial is resonant well below 40 m.", INK_MID),
  ("His measured optimum is a plateau, about 0.13 to 0.17 wavelength PHYSICAL \u2014 not a quarter wave.", INK_MID),
  "",
  ("Compare (Severns, NEC, ELEVATED radials at each count's best length):", INK, True),
  ("1 to 16 radials spans about 0.9 dB. Length spans about 3 dB, measured.", ACCENT, True),
], w=11.8, size=17)
notes(s, "This is the single most actionable finding in the package and it was missing from "
         "earlier editions.\n\nN6LF, QEX Jan/Feb 2009 Part 2, Table 2. Measured feed-point "
         "impedance, 34 ft vertical, 7.2 MHz, four radials on the ground.\n\nThe mechanism is "
         "in his own words: 'we are tuning the radials to resonance to compensate for the "
         "loading effect of the soil in close proximity to the radial wire.'\n\n"
         "Be careful with the comparison line. The 0.9 dB count figure is Severns' NEC model of "
         "ELEVATED radials, each count at its own best length. On the ground, count matters more when "
         "the radials are long: four to sixteen 33 ft radials measured +3.8 dB. With 21 ft radials the "
         "same step was +0.9 dB. Length first, then count.\n\nThe 2.8 dB is the measured signal change "
         "in the run that recorded the impedances. The ratio of the feed resistances would say about "
         "3.7 dB, but that assumes the radiation resistance stayed put while the system detuned, so "
         "do not quote it as measured.")

s = new(); title(s, "Go long and you fall off a cliff", WARN)
bullets(s, [
  ("Severns models average gain against radial length (QEX 3/2012 Fig 12, NEC-4,", INK, True),
  ("elevated radials at 8 ft, 80 m).", INK, True),
  ("Below the optimum, shorter costs almost nothing.", GOOD, True),
  ("Above it, a NOTCH: about 2 dB below peak with 8 radials, 4.5–5 dB with 4, nearly 6 with 2.", WARN, True),
  ("It sits at 0.46 to 0.48 wavelength. A HALF WAVE.", WARN, True),
  "",
  ("Why: a half-wave radial presents a high impedance at the feed point.", INK_MID),
  ("Current cannot get into it, so the ground system stops working.", INK_MID),
  "",
  ("33 ft is a quarter wave on 40 m \u2014 and a HALF WAVE on 20 m.", ACCENT, True),
  ("The same wire that is ideal on one band is the worst case one band up.", ACCENT, True),
  "",
  ("The rule: going SHORT is cheap. Going LONG is what costs you.", GOOD, True),
], w=11.8, size=17)
notes(s, "Severns states the best length as about 0.28 wavelength with four radials and 0.35 "
         "with sixteen, and says the maximum is 'very broad' \u2014 so anything from there "
         "downwards is nearly free.\n\nMore radials do not buy much gain; what they buy is "
         "TOLERANCE. They push the notch to longer lengths and make it shallower.\n\n"
         "If someone has read 'as deep as minus seven dB' in the paper: that is the absolute average "
         "gain at the bottom of the eight-radial curve, read against peaks near minus five. The dip "
         "below each curve's own peak is what the slide shows.")

s = new(); title(s, "When you cannot lay a full circle", COOL)
bullets(s, [
  ("Every park has a wall, a path, or a picnic table. N6LF measured that too.", INK, True),
  ("On-ground 33 ft radials, against a full 32-radial fan (QEX 1/2010 Part 7):", INK_MID),
  "",
  ("   90 degrees missing                          \u22120.44 dB", GOOD, True),
  ("   180 degrees missing                         \u22121.91 dB", WARN),
  ("   ...plus 16 MORE radials on the good side    \u22121.39 dB", WARN),
  ("   ...plus 15 HALF-LENGTH radials into the gap −0.34 dB", GOOD, True),
  "",
  ("A quarter of the circle missing costs almost nothing.", GOOD, True),
  ("Half the circle costs about 2 dB \u2014 and worse on the higher bands.", INK),
  "",
  ("The cure is putting SOME wire back into the gap, even half-length pieces.", ACCENT, True),
  ("Piling more onto the side that already has radials barely helps.", INK_MID),
], w=11.8, size=17)
notes(s, "Measured away from the receiving station, which is the worst direction: \u22121.91 dB "
         "on 40 m rising to \u22123.23 dB on 10 m.\n\nAnd the surprise from the same series: "
         "with NO radials at all, a single 4 ft ground stake measured 2.67 dB BETTER than four "
         "33 ft radials. On his good soil \u2014 stakes do far less on dry ground, and he says "
         "so. But four long radials on the ground are a poor ground system, not a baseline.\n\n"
         "The half-length radials in the gap were 17 ft. Quarter-length ones, 8.5 ft, recovered only "
         "0.4 dB, so do not take 'short' too far.")

s = new(); title(s, "Why on-ground radials want to be SHORT", COOL)
bullets(s, [
  ("Radials fan out from a point, so the spacing between them grows with radius.", INK, True),
  ("Past the radius where neighbours are too far apart to catch the current between", INK_MID),
  ("them, more length stops helping.", INK_MID),
  "",
  ("Sixty radials, 160 m, average soil: under 1.3% of the ground loss is left at 19 ft —", INK, True),
  ("but about 37% at 130 ft, where the wires are 13 ft apart. Purely from wire spreading.", INK, True),
  "",
  ("N6LF measured +3.08 dB going from four 33 ft radials ON THE GROUND", GOOD, True),
  ("to four 21 ft radials — better, using 36% LESS wire.", GOOD, True),
  ("8 × 12 ft beats 4 × 25 ft, by roughly 1.5 to 2 dB, for the same total wire.", ACCENT, True),
  "",
  ("Careful: this slide, and the famous 8/16/32/64 tables, are for radials lying on the GROUND.", INK_MID),
  ("On a riser you are in the elevated case: four elevated at 48 in came within 0.2 dB of", INK_MID),
  ("sixty-four on the ground (N6LF, QST 3/2010, full-size quarter wave). Four is plenty.", INK_MID),
], w=11.8, size=16)
notes(s, "This is the best row in the ledger for portable operators, and it is completely "
         "counterintuitive.\n\nShorter and more numerous is not a compromise. It is better AND lighter. "
         "Three decibels for less wire.\n\nHow many? For radials lying ON THE GROUND, N6LF: four radials "
         "has 'very minimal performance.' Eight minimum, sixteen gets you most of what's available. "
         "Elevated is a different case — there, four is plenty.\n\n"
         "If someone asks about longer radials being wasted rather than harmful — that's the classic "
         "analysis, and Part 2 of his series specifically refutes it. Resonances in a sparse screen can "
         "amplify the radial current and INCREASE loss.")

s = new(); title(s, "And it is worth more to you than to anyone else", GOOD,
                 sub="N6LF measured the improvement from a single ground stake to 64 radials at 7.2 MHz.")
bullets(s, [
  ("Full-size quarter-wave vertical:                    +2.6 dB", INK_MID),
  ("Eighth-wave base-loaded vertical (~17 ft):      +3.4 dB", GOOD, True),
  ("40 m mobile whip, coil-loaded (~7.5 ft):        nearly +6 dB", INK_MID),
  "",
  ("The middle row is your antenna: about 17 ft, base-loaded, on 40 m.", ACCENT, True),
  "",
  ("The shorter and more heavily loaded the radiator, the more the ground system", INK, True),
  ("is worth. Which is the same conclusion slide 13 reached from radiation resistance,", INK, True),
  ("now measured in a field instead of derived on paper.", INK, True),
], w=11.8, size=18)
notes(s, "Point at the MIDDLE row. N6LF's eighth-wave vertical was resonated to 7.2 MHz with a base "
         "inductor — about seventeen feet, which is exactly our loaded-whip configuration. It gained "
         "3.4 dB from one ground stake to sixty-four radials, against 2.6 for the full-size quarter wave.\n\n"
         "The bottom row, nearly six dB, is a seven and a half foot mobile whip — a much shorter "
         "antenna than ours. Do not quote it as yours. What it shows is the trend: the shorter and more "
         "heavily loaded the radiator, the more the ground system is worth.\n\n"
         "Connect it back explicitly to slide 13 — radiation resistance predicted this on paper, and "
         "here it is measured in a field.")

s = new(); title(s, "Why the SECOND radial is worth so much", GOOD,
                 sub="And why one signal report cannot tell you whether your radials are working.")
bullets(s, [
  ("A radial carries the return current. A wire carrying current RADIATES.", INK, True),
  "",
  ("With ONE radial that radiation is uncancelled \u2014 it adds a horizontal", ACCENT, True),
  ("component and tilts the pattern away from the radial.", ACCENT, True),
  "",
  ("Put the second radial IN LINE with the first, opposite side:", GOOD, True),
  ("the two currents oppose in space, their radiation CANCELS,", GOOD, True),
  ("and the vertical goes back to radiating like a vertical.", GOOD, True),
  "",
  ("So if you carry only two \u2014 OPPOSITE each other, not at 90\u00b0.", GOOD, True),
  "",
  ("Same trick upside down: a T-top is two opposed horizontal wires", COOL),
  ("whose radiation cancels while their capacitance does the loading.", COOL),
], w=12.2, size=16)
notes(s, "This is the why behind the numbers, and it is the bit people actually remember.\n\n"
         "A radial carries the return current. A wire carrying current radiates \u2014 there is nothing "
         "special about calling it a radial. With one radial, that radiation has nothing to cancel it. "
         "It adds a horizontally polarised component and it tilts the pattern away from the radial.\n\n"
         "Now add the second radial in line with the first, on the opposite side. The currents in the "
         "two radials flow in opposite directions in space, so their radiation cancels, and what is "
         "left is the vertical radiating like a vertical.\n\n"
         "That gives you a specific instruction instead of a vague one. If you can only carry two "
         "radials, put them opposite each other. Two in line cancel. Two at ninety degrees do not.\n\n"
         "And if that sounds familiar it should: a T-top or capacitance hat is exactly the same "
         "arrangement flipped upside down. Two opposed horizontal wires whose radiation cancels while "
         "their capacitance does the loading. Same physics, different job.")

s = new(); title(s, "Single-radial pattern skew vs. peak gain", ACCENT,
                 sub="Why a single on-air signal report can miss the effect of adding a second radial.")
table(s, [
  ["Radials", "Max gain, short loaded vertical"],
  ["1", "1.7 dBi"],
  ["2", "1.6 dBi"],
  ["4", "1.8 dBi"],
], x=1.0, y=2.3, w=5.6, col_w=[1,2.0], size=16)
bullets(s, [
  ("Peak gain varies by only 0.2 dB", INK, True),
  ("across 1, 2, and 4 radials —", INK, True),
  ("because the pattern shifts instead.", INK, True),
  "",
  ("Same source: the second radial", GOOD, True),
  ("\u201creduces the DEAFNESS on the left", GOOD, True),
  ("side of the far field pattern.\u201d", GOOD, True),
  "",
  ("N6LF, full-size vertical (NEC):", ACCENT, True),
  ("  toward the radial   \u22120.77 dB", ACCENT),
  ("  AWAY from it        \u22123.34 dB", ACCENT, True),
  "",
  ("Peak gain stays nearly flat while", WARN, True),
  ("the opposite azimuth drops ~3.3 dB.", WARN, True),
], x=6.9, y=2.2, w=6.0, size=14)
notes(s, "This table from Buddipole in the Field shows modeled peak gain for 1, 2, and 4 radials on a "
         "short loaded vertical: 1.7, 1.6, and 1.8 dBi — flat within 0.2 dB.\n\nAs the author notes on "
         "the same page, the second radial reduces the null on the opposite side of the pattern. That "
         "matches N6LF's full-size vertical NEC data: a single radial loses 0.77 dB toward the wire but "
         "3.34 dB away from it.\n\nAn A/B test with a single station in the direction of the radial will "
         "show almost no change; comparing feedpoint resistance at resonance or checking multiple azimuths "
         "reveals the real difference.")

s = new(); title(s, "How high do elevated radials need to be?", GOOD,
                 sub="Tip height is what decouples you. Feedpoint height is a refinement worth about half a dB.")
dia(s, "D12-elevation-chart", x=0.9, y=1.75, w=11.5, h=5.1)
notes(s, "Three wavelength fractions: 0.03, 0.05 and 0.1 lambda. Be honest that they are fractions, "
         "not thresholds anyone has measured. What is measured is N6LF at 48 inches, which is 0.035 "
         "lambda on 40 m, and W8JI uses 0.05.\n\nOn 40 m that's 4 ft, 7 ft, 14 ft.\n\nThe distinction that matters: TIP "
         "height decouples you. FEEDPOINT height is worth about half a decibel. People conflate them and "
         "then build an unnecessarily tall mast.\n\nRunning a single radial? Use the 0.1 lambda column — "
         "there's nothing to average the ground coupling out.")

s = new(); title(s, "Geometry matters far less than height", GOOD)
dia(s, "D03-radial-geometry", x=0.7, y=1.6, w=11.9, h=4.6)
tf = tb(s, 0.7, 6.35, 11.9, 0.8)
put(tf, "Getting the wire off the ground is worth about 5 dB. Which shape you use to do it is worth well under 1 dB.",
    17, ACCENT, True, first=True)
notes(s, "Five configurations from N6LF's Table 4.\n\nThe practical one is the second: base at ground "
         "level, tips raised. Costs you about half a decibel versus fully elevated, and it's far "
         "easier to deploy.\n\nThe third — half-length radials with an inductor — is the row the popular "
         "summaries leave out entirely, and it's arguably the most useful one here: nearly all the "
         "performance at half the wire.\n\nTwo corrections worth stating: that minus 5.19 dB is FOUR "
         "radials on the ground, not 'everything on the ground.' And 64 on-ground radials came within "
         "two tenths of a decibel of 4 elevated ones — indistinguishable in that experiment.\n\nSo: use whatever shape your site allows. Keep the "
         "slope shallow, tips up.")

s = new(); title(s, "Window screen as a ground plane", WARN)
image(s, os.path.join(IMG,"window-screen-ground-kb9vbr-01-cropped.jpg"), 0.62, 1.7, 7.0, 5.0,
      credit="Photo: Michael Martens KB9VBR, Ham Radio Q&A")
bullets(s, [
  ("A solid screen is the limiting case of a radial fan:", INK, True),
  ("effectively continuous radial density.", INK, True),
  "",
  ("Per square foot it provides a very low-impedance return path.", GOOD),
  "",
  ("Its practical limit is total footprint area.", ACCENT, True),
  "",
  ("Aluminium screen: roughly 2.4 mΩ per square at 7 MHz.", INK_MID),
  "",
  ("Check the label: FIBREGLASS window screen is non-conductive", ACCENT, True),
  ("(32% glass, 68% PVC) and looks identical on the roll.", ACCENT),
], x=8.0, w=4.9, size=15)
notes(s, "Metal window screen works well per unit area; the practical question is how much total area "
         "you can carry, which the next slides quantify. Verify aluminium vs. fibreglass at the store "
         "since the rolls look identical.")

s = new(); title(s, "Faraday cloth as a ground plane", WARN)
image(s, os.path.join(IMG,"slot2_kb9vbr_faraday_cloth_3.jpg"), 0.62, 1.7, 7.0, 5.0,
      credit="Photo: Michael Martens KB9VBR, Ham Radio Q&A")
bullets(s, [
  ("Conductive fabric — silver, nickel or copper plated ripstop.", INK, True),
  "",
  ("Shieldex Nora Dell:      < 0.009 Ω/square", INK_MID),
  ("Chameleon CHA FSR:    < 0.05 Ω/square", INK_MID),
  "",
  ("5 to 7 ounces. Packs compactly without creasing.", GOOD, True),
  "",
  ("Skin-depth check shows sheet resistance is not the", ACCENT, True),
  ("limiting factor at HF — footprint area is (see next slides).", ACCENT),
], x=8.0, w=4.9, size=15)
notes(s, "Conductive ripstop fabric offers major packing advantages over aluminium screen: 5 to 7 ounces "
         "folded compactly without tearing or creasing.")

s = new(); title(s, "Ground-screen gain vs. radius", WARN,
                 sub="Checking the 'magic carpet' S-unit claim (N0AX, DXE 2023) against ARRL Vol 1 Fig 3.19.")
table(s, [
  ["Screen radius", "Efficiency", "Gain"],
  ["0.01 \u03bb",  "\u22122.8 dB", "\u2014"],
  ["0.125 \u03bb (\u03bb/8)", "\u22121.3 dB", "+1.5 dB"],
  ["0.25 \u03bb",  "\u22120.7 dB", "+2.1 dB"],
  ["0.5 \u03bb",   "0 dB",     "+2.8 dB"],
], x=0.85, y=2.3, w=5.9, col_w=[1.5,1.1,1], size=16, hi_row=4)
bullets(s, [
  ("One S-unit is 6 dB.", INK, True),
  "",
  ("On a full-size \u03bb/4 whip, the entire", ACCENT, True),
  ("ARRL ground-screen curve (0.01\u03bb \u2192 0.5\u03bb)", ACCENT, True),
  ("spans 2.8 dB (0.47 S-units).", ACCENT, True),
  "",
  ("A full S-unit (6 dB) exceeds the entire", ACCENT, True),
  ("available gain curve on Config A.", ACCENT, True),
  "",
  ("On a 17 ft whip on 40 m (h\u22480.125\u03bb),", GOOD, True),
  ("the full curve spans ~5.2 dB — still", GOOD, True),
  ("under one S-unit even at 0.5\u03bb radius.", GOOD, True),
  "",
  ("Only a very short whip (h=0.05\u03bb) has", WARN, True),
  (">6 dB available, and a small mat captures", WARN, True),
  ("only the initial portion of that curve.", WARN, True),
], x=7.1, y=2.05, w=5.8, size=13)
notes(s, "Ground screens are sometimes cited as adding an S-unit or more (e.g., reported in DX "
         "Engineering's 2023 blog). Checking ARRL Antenna Book Vol 1 Figure 3.19 puts firm bounds on "
         "that expectation.\n\nFor a quarter-wave vertical, going from 0.01 lambda to a full 0.5 lambda "
         "radius buys 2.8 dB total — less than half an S-unit. For a 17 ft whip on 40 m (~0.125 lambda), "
         "the full curve is about 5.2 dB. Only a very short whip (~0.05 lambda) has more than 6 dB "
         "available across the full curve, and a portable mat captures only part of it.")

s = new(); title(s, "How much screen area is needed by band?", ACCENT)
dia(s, "D07-screen-area-squares", x=0.7, y=1.6, w=11.9, h=5.4)
notes(s, "Return current density falls as 1/r, making the ground-loss integral logarithmic — so each "
         "equal increment of improvement requires roughly 4x the area.\n\nTo reach a 0.1-wavelength "
         "radius takes 1.5 cloths (4x6 ft) on 10 m, 6 on 20 m, 25 on 40 m, and 90 on 80 m. That "
         "explains why portable screens work well on 10–15 m and contribute much less on 40–80 m.\n\n"
         "Note that on a loaded whip, near-field loss concentrates closer to the base: the log law "
         "estimates ~40% of near-field loss captured by one cloth on 40 m, while N6LF's Brown-based "
         "curve estimates ~70%.")

s = new(); title(s, "Footprint is the limiter, not material", ACCENT)
bullets(s, [
  ("Conductive fabric's sheet resistance sits 2 to 4 orders of magnitude", INK, True),
  ("below soil impedance — it is not the limiting term.", INK, True),
  "",
  ("Skin-depth check against manufacturer areal density:", INK, True),
  ("the copper plating is about 4 µm thick; skin depth at 7 MHz is about 25 µm.", GOOD, True),
  ("Because the conductor is thinner than one skin depth, skin effect does not", GOOD, True),
  ("increase its HF resistance above DC.", GOOD, True),
  "",
  ("Aluminium screen has lower sheet resistance, while conductive cloth is lighter", INK, True),
  ("and packs smaller. Choose based on portability and maximize usable footprint.", INK, True),
], w=11.8, size=15.5)
notes(s, "At 7 MHz, skin depth in copper is about 25 micrometres while the fabric plating is around 4 "
         "micrometres, so current uses the full conductor thickness and RF resistance stays near DC "
         "sheet resistance — orders of magnitude below soil impedance.\n\nThe choice between aluminium "
         "screen and Faraday cloth is therefore primarily mechanical (weight and packability) rather "
         "than electrical.\n\nGap in the literature: no calibrated field-strength comparison of "
         "conductive cloth versus wire radials appears to have been published.")

s = new(); title(s, "Trimming: fold, do not cut", GOOD)
dia(s, "D05-fold-back", x=0.7, y=1.6, w=11.9, h=5.4)
notes(s, "Cut two to three percent long, deploy at final geometry, then fold to resonance. Folding is "
         "reversible; cutting is not.\n\nThe published guidance differs from the folklore in one "
         "important way: fold the tail back PARALLEL, one to two centimetres clear. Do NOT twist it "
         "around the wire — tighter spacing increases capacitance and coupling, it chafes insulation, and it locks your tuning to "
         "that one geometry.\n\nAnd never coil it. A coiled tail is a series inductor and it moves "
         "resonance the wrong way.\n\nHow far an inch moves it: on 40 m about 9 kHz with one radial, 6 with two, 3 with "
         "four \u2014 folded off every radial. A radial is only half the antenna, so the whole-wire "
         "rule of 17 kHz per inch overstates it two to five times.")

# ============================================================ 32-36 mechanical
s = new(); title(s, "The mast: stiffness is E times I", COOL,
                 sub="PVC's Young's modulus is 400 ksi. Aluminium's is 10 Msi — 25 times stiffer as a material.")
dia(s, "D14-riser-stiffness", x=0.9, y=1.75, w=11.5, h=5.1)
notes(s, "PVC only competes by being fat.\n\nThe step that matters: 1-1/2 inch is 3.55 times stiffer than "
         "1 inch, for nine tenths of a pound, and sway goes down by exactly that ratio. With a 17 ft "
         "whip on an unguyed 5 ft riser, that is about an inch of tip sway in a 20 mph wind against "
         "three and a half, and about four inches at 40 mph against fifteen. Compare them at the same "
         "wind speed; an earlier version of this talk did not.\n\nAluminium is stiffer AND lighter — the catch is the last "
         "column. An aluminium riser below the feedpoint is a conductor in your near field. Bonded to "
         "the shield it extends the counterpoise downward; floating it's a parasitic. That's a tradeoff "
         "to make deliberately, not an error — a drive-on mount with a metal mast is exactly this and it "
         "works fine.")

s = new(); title(s, "Reducing mast sway before upgrading materials", GOOD)
bullets(s, [
  ("1.  Guy the top of the riser.", GOOD, True),
  "A guy set turns an unguyed cantilever into a compression strut,",
  "greatly reducing base bending at minimal weight.",
  "",
  ("2.  Keep the riser height modest.", GOOD, True),
  "Radial tip height drives ground decoupling; feedpoint height is ~0.5 dB.",
  "A 4 ft riser instead of 8 ft halves the bending moment for little RF cost.",
  "",
  ("Material stiffness matters most only after guying and height are set.", ACCENT, True),
], w=11.8, size=17)
notes(s, "An unguyed mast acts as a cantilever whose tip deflection scales with length cubed over stiffness. "
         "Adding light guy lines at the top of the riser converts it into a compression strut, and keeping "
         "the riser to 4–5 ft cuts the bending moment substantially while preserving radial tip height.")

s = new(); title(s, "Where PVC risers actually break", WARN)
dia(s, "D09-top-assembly", x=0.7, y=1.6, w=11.9, h=5.4)
notes(s, "A single bolt hole through a thin PVC wall, levered by a whip in wind, is a textbook stress "
         "concentration. PVC is notch-sensitive and it embrittles in the cold — which is exactly when "
         "you're doing a winter activation.\n\nThe fix is the plug: a hardwood plug driven into the pipe "
         "end, with the stud passing THROUGH it and a big washer and nut underneath. The bending moment "
         "becomes a couple spread over inches of wall — square inches of bearing, against about 0.07 square "
         "inches for one bolt on one hole. Seal it with epoxy first or it swells and splits the pipe.\n\n"
         "Note the extension tube: aluminium rather than steel all-thread. Don't build one — buy a Hustler "
         "MO-3, which is 3/8-24 male on both ends, aluminium tube, 5.9 ounces, about $55. Against steel "
         "all-thread that's ten and a half ounces off the top of your mast and a tenth to two thirds of a decibel, depending on the ground. "
         "Get the MO-3 specifically: the MO-1 and MO-2 fold, which is the last thing you want under a "
         "coil.\n\nBut check the ledger first — going from one elevated radial to four costs two "
         "ounces of wire and buys more than this does. The coil riser is the LAST thing you buy, not the first. Zinc "
         "plating is only a tenth to a sixth of a skin depth at 7 MHz, so the current runs in the steel "
         "underneath, and steel is ferromagnetic. The penalty is worst over a GOOD ground system — same "
         "logic as the coil-Q slide.")

s = new(); title(s, "Mixed thread standards within one brand", ACCENT,
                 sub="Thread pitch belongs to the individual part, not the brand — and one kit can contain both.")
table(s, [
  ["Gabil product", "Thread, per the vendor"],
  ["GRA-CFS10 whip",        "3/8-24"],
  ["GRA-AT330T/TC",         "3/8-24 mount"],
  ["GRA-CFP2600 whip",      "M10\u00d71.0P"],
  ["GRA-CF5200 whip",       "M10\u00d71.0P AND 3/8-24"],
  ["GRA-M105 whip",         "M10-1.0P with 3/8-24 adapter"],
  ["GRA-RPG antenna",       "3/8-24 mount, INCLUDES M10 whip"],
], x=1.1, y=2.2, w=8.2, col_w=[1.4,2.0], size=15, hi_row=6)
bullets(s, [
  ("Do not assume a single", ACCENT, True),
  ("thread per manufacturer.", ACCENT, True),
  "",
  ("Gabil sells 3/8-24 parts,", GOOD, True),
  ("M10×1.0 parts, and kits", GOOD, True),
  ("like the GRA-RPG that", GOOD, True),
  ("ship both with an adapter.", GOOD, True),
  "",
  ("Keep track of adapters", WARN, True),
  ("in the field. If a thread", WARN, True),
  ("binds, stop immediately.", WARN, True),
], x=9.6, y=2.1, w=3.4, size=14)
notes(s, "Antenna brands are often associated with a single thread standard, but vendor listings show "
         "that threads belong to the individual part. Gabil sells 3/8-24 hardware, M10x1.0 hardware, "
         "and kits such as the GRA-RPG that pair a 3/8-24 mount with an M10 whip via an included adapter.\n\n"
         "Keep track of adapters in your field kit, and stop immediately if a joint starts to bind.")

s = new(); title(s, "Four common threads compared to scale", ACCENT)
dia(s, "D06-thread-pitch", x=1.4, y=1.55, w=10.5, h=5.5)
notes(s, "Drawn to true scale. Three pairs will cross-thread and damage a mount; the closest match is "
         "3/8-24 against M10x1.0 (5% apart in diameter, 6% in pitch), which can engage a turn or two "
         "before seizing.\n\nNote that M10x1.25 is not documented by antenna vendors: Gabil M10 parts use "
         "M10x1.0 and generic Chinese telescopic whips commonly use M10x1.5. Always verify pitch, not "
         "just 'M10'.")

s = new(); title(s, "Two commonly mis-listed hardware part numbers", ACCENT)
bullets(s, [
  ("B0785MC7VH — frequently listed as an SO-239 stud mount", INK, True),
  ("Actually a Workman QRCS3 quick-release mirror mount (~$28).", ACCENT, True),
  ("Confirmed across regional Amazon listings and price-history records.", INK_SOFT),
  "",
  ("B082YS61HB — frequently listed as the aluminium CamJam XT", INK, True),
  ("Actually the plastic CamJam 4-pack, rated for light loads with no", ACCENT, True),
  ("published working load limit.", ACCENT, True),
  ("The aluminium CamJam XT (280 lb WLL) is ASIN B00KSKY0KS.", GOOD, True),
  "",
  ("Verified part numbers are listed on the Build Bench reference sheet.", INK_SOFT),
], w=11.8, size=17)
notes(s, "Two ASINs that frequently appear in online vertical build lists point to different items than "
         "described: B0785MC7VH is a mirror mount rather than a stud mount, and B082YS61HB is the "
         "plastic CamJam pack rather than the 280 lb aluminium XT (B00KSKY0KS). Verify part numbers "
         "directly on the product page before ordering.")

# ============================================================ 37-40 field
s = new(); title(s, "Precut the radials. Tune with the whip.", GOOD,
                 sub="Radials SLOPING from a 5–6 ft feedpoint to ends ~20 in up (KJ6ER, 4NEC2). Flat radials want 246/f instead.")
table(s, [
  ["Band", "Whip", "Radial", "whip vs 234/f", "radial vs 234/f"],
  ["40 m", "33.3 ft", "33.0 ft", "+3%",  "+2%"],
  ["20 m", "17.1 ft", "16.5 ft", "+4%",  "0%"],
  ["15 m", "11.9 ft", "10.2 ft", "+9%",  "\u22127%"],
  ["10 m", "9.8 ft",  "6.4 ft",  "+19%", "\u221222%"],
], x=0.75, y=2.3, w=7.6, col_w=[1,1,1,1.3,1.35], size=15, hi_row=4)
bullets(s, [
  ("Sloped like this, 40/30/20 m", GOOD, True),
  ("radials ARE 234/f, ±2%. From", GOOD, True),
  ("17 m up they run SHORTER —", ACCENT, True),
  ("only 78% on 10 m.", ACCENT, True),
  ("Run them FLAT at 5 ft and they", WARN, True),
  ("land on 246/f: 8 ft 7.5 in on 10 m.", WARN, True),
  "",
  ("Radials are AWKWARD to adjust;", INK, True),
  ("the whip is telescopic — waist", INK),
  ("height, one hand, continuous.", INK),
  "",
  ("So make the RADIALS the fixed", ACCENT, True),
  ("part and the WHIP the variable", ACCENT, True),
  ("part. Precut a set per band, and", ACCENT, True),
  ("write down the whip length.", GOOD, True),
], x=8.6, y=2.15, w=4.4, size=13)
notes(s, "This is the practical payoff of the last two slides, and it is the thing people most often "
         "get backwards.\n\nThose numbers are Greg Mihran, KJ6ER \u2014 the POTA PERformer \u2014 modelled in "
         "4NEC2 including the tripod, two elevated radials, feedpoint five or six feet up, and the radial "
         "ends pegged down at 18 to 21 inches — so the radials slope. "
         "Independently corroborated: Buddipole\u2019s own documentation gives sixteen feet six inches "
         "for a twenty metre elevated radial, the same number.\n\nTwo things in that table worth "
         "noticing. The radials are not the same length as the whip, and the gap widens as you go up "
         "in frequency \u2014 ninety-nine percent on forty, sixty-six percent on ten. And the whips are "
         "LONGER than the old 234 over frequency rule, by three percent on forty rising to nineteen "
         "on ten. The reason is the geometry: the tripod and the pegged radial ends stay put while the "
         "wavelength shrinks, so on 10 m the same tripod is a genuinely elevated ground plane with "
         "radials sloping steeply down. It is a different antenna on each band.\n\n"
         "And this table belongs to that sloped geometry. In two slides you will see radials run FLAT "
         "at five feet land on the free-space quarter wave, 246 over f, on every band — on 10 m the flat "
         "radial is a third longer than this sloped one. Decide the geometry before you cut.\n\n"
         "On whether the radials are a quarter wave: on forty, thirty and twenty they essentially are \u2014 within two percent of 234 over f, which is what a ham means by quarter wave. Seventeen and up they are deliberately shorter, down to seventy-eight percent on ten. Watch the wording though: 234 over f already has a five percent shortening built in. Buddipole calls 16 foot 6 a full quarter wave on twenty, and by that convention it is exactly right \u2014 but it is only about ninety-five percent of a free-space quarter wave. Same words, five percent apart.\n\nBut here is the part that saves your afternoon. Do not tune the radials in the field. Tune "
         "the whip.\n\nThink about which one is easier to change. The radials are wire lying in grass, "
         "there are two of them, they have to stay matched, and you can shorten them but you cannot "
         "lengthen them. The whip is telescopic, it is at waist height, it takes one hand, and it "
         "moves resonance immediately.\n\nSo precut a labelled radial set per band, clip the right one "
         "on, and walk the resonance in with the whip and an analyser. Seconds.\n\nAnd then write the "
         "whip length down. That one habit turns every future deployment from a tuning session into a "
         "recall. KJ6ER\u2019s own note: ten metres is the top four sections only, twenty metres is fully "
         "extended.")

s = new(); title(s, "Why one radial is nearly FIVE TIMES as twitchy", COOL,
                 sub="The same 1/N averaging that dilutes ground loss also dilutes detuning.")
table(s, [
  ["Radials", "System shift when ONE radial moves 25%", "vs four"],
  ["1",  "25%  — the full amount", "4.7×"],
  ["2",  "11.1%", "2.1×"],
  ["4",  "5.3%",  "1×"],
  ["8",  "2.6%",  "0.49×"],
  ["16", "1.3%",  "0.24×"],
], x=1.0, y=2.3, w=8.0, col_w=[1,2.6,1], size=16, hi_row=1)
bullets(s, [
  ("N radials sit in", INK, True),
  ("PARALLEL. One over a", INK, True),
  ("bad patch moves the", INK, True),
  ("system by its own", INK, True),
  ("shift divided by N.", INK, True),
  "",
  ("ONE radial has NO", ACCENT, True),
  ("averaging. It IS the", ACCENT, True),
  ("return path.", ACCENT, True),
  "",
  ("This is why 10\u201312", GOOD, True),
  ("radials are called", GOOD, True),
  ("\u201cpredictable\u201d \u2014 you are", GOOD, True),
  ("buying immunity,", GOOD, True),
  ("not decibels.", GOOD, True),
], x=9.3, y=2.2, w=3.7, size=13.5)
notes(s, "Someone will make this leap on their own, so get there first.\n\nIf a four-radial fan detunes "
         "when the soil under it changes, what does a one-radial system do? Worse \u2014 and you can put a "
         "number on it.\n\nThe radials sit in parallel across the feedpoint. If one of them lies over an "
         "anomalous patch and its own impedance shifts, the system only moves by roughly that shift "
         "divided by N. That is the same one-over-N averaging that dilutes ground loss in the "
         "appendix, applied to reactance instead of resistance. Same parallel network, same maths.\n\n"
         "So: four radials give you roughly a quarter of the sensitivity of one, and sixteen roughly a "
         "sixteenth — exactly that for a small disturbance, and a bit better than that for a big one. "
         "With the 25 percent disturbance on the slide, one radial moves the system 4.7 times as far as "
         "four do. "
         "And one radial gives you none at all \u2014 the system moves exactly as much as that one wire "
         "does, because that one wire IS the return path.\n\nThat is the real reason N6LF moved to ten "
         "or twelve. At that point you are not buying decibels. You are buying immunity to whatever "
         "happens to be underneath any one of your wires.\n\nBe honest if asked: this is derived, not "
         "measured. No source in this package measures a one-radial system against varying soil. But both N6LF and "
         "the ARRL Antenna Book say qualitatively that few-radial systems are hit or miss, and this is "
         "the mechanism that explains why.")

s = new(); title(s, "Do elevated radials stay tuned in the field?", COOL,
                 sub="Height and radial count dominate detuning; soil shift is secondary (NEC-2 ground-plane model).")
table(s, [
  ["Radials", "at 0.5 ft", "at 1 ft", "at 2 ft", "at 5 ft"],
  ["1",  "\u22124.5%", "\u22122.9%", "\u22121.6%", "\u22120.4%"],
  ["2",  "\u22122.2%", "\u22121.2%", "\u22120.5%", "+0.1%"],
  ["4",  "\u22120.4%", "0.0%",  "+0.3%",  "+0.4%"],
], x=0.85, y=2.25, w=7.2, col_w=[1.2,1.1,1.1,1.1,1.1], size=15, hi_row=1)
bullets(s, [
  ("40 m ground plane, average soil:", INK_SOFT),
  ("resonant length vs perfect", INK_SOFT),
  ("ground (NEC-2, Sommerfeld).", INK_SOFT),
  "",
  ("Low radials resonate short by", ACCENT, True),
  ("a few percent (not 10%), mainly", ACCENT, True),
  ("with 1 or 2 radials.", ACCENT, True),
  "",
  ("HEIGHT dominates:", GOOD, True),
  ("0.5 \u2192 5 ft moves one radial", GOOD, True),
  ("~5% (~350 kHz on 40 m).", GOOD, True),
  "",
  ("SOIL is secondary:", WARN, True),
  ("under 1% at 0.5 ft,", WARN, True),
  ("under 0.5% at 5 ft.", WARN, True),
], x=8.3, y=2.15, w=4.7, size=13.5)
notes(s, "On-ground radials do not need to be tuned — they act as a shorting network over lossy soil. "
         "Elevated radials, however, form the other half of the resonant antenna.\n\nNote on N6LF's "
         "QEX March 2012 Figure 5 (often quoted as 10% shortening at 0.5 ft): that curve is for a low "
         "horizontal dipole, not a ground plane. Modeled as a ground plane over Sommerfeld soil, low "
         "radials shorten by a few percent with 1–2 radials and very little with 4.\n\nHeight is the "
         "dominant variable (~5% / ~350 kHz from 0.5 to 5 ft on 40 m with 1 radial), while soil changes "
         "are under 1%. Cut slightly long, fold back, and tune at your working height.")

s = new(); title(s, "Five minutes, in the order that matters", GOOD)
dia(s, "D10-setup-sequence", x=0.7, y=1.6, w=11.9, h=5.4)
notes(s, "The order is the whole trick. The ground system goes down BEFORE you touch the analyser.\n\n"
         "Adding radials or a screen raises the antenna's capacitance to a much better ground plane, "
         "which lowers feedpoint impedance and shifts resonance. Tune first and you tune twice.\n\n"
         "Pack-down is the same list backwards. Count your stakes before you leave — Leave No Trace "
         "includes the hardware.")

s = new(); title(s, "When the SWR misbehaves, in this order", ACCENT)
dia(s, "D13-troubleshooting-tree", x=0.9, y=1.6, w=11.5, h=5.3)
notes(s, "Four tests, ordered by how common the cause actually is.\n\nMove the coax — if SWR shifts, "
         "that's common-mode current and you need a choke.\n\nTouch a radial — if that shifts it, you "
         "don't have enough radials.\n\nThose two are far more common than people expect, and both are "
         "cheap to fix.\n\nNote test four is greyed out deliberately. 'Needs more coil than expected "
         "means bad ground' is widely repeated, no source measures it, and the physical argument is "
         "weaker than it looks. I've left it in because you'll hear it — but treat it as a hint, never a "
         "diagnosis.")

s = new(); title(s, "Fewer radials is not just fewer decibels", ACCENT,
                 sub="Radial tip voltage, V RMS. V goes as √power, and as 1/N in the radial count.")
table(s, [
  ["Radials", "5 W", "100 W", "1000 W"],
  ["1",   "416",  "1,860",  "5,880"],
  ["2",   "208",    "930",  "2,940"],
  ["3",   "139",    "620",  "1,960"],
  ["4",   "104",    "465",  "1,470"],
], x=0.85, y=2.15, w=6.3, col_w=[1.5, 1, 1.2, 1.3], size=17, hi_row=1)
bullets(s, [
  ("ARRL Antenna Book Vol 1, Fig 3.27 \u2014 plotted at 3.5 MHz, 1500 W,", INK_SOFT),
  ("radials 8 ft high and 69.7 ft long. 4-radial curve peaks at ~1800 V.", INK_SOFT),
  ("Rows 1–3 extrapolate below the plotted range (4, 12, 32): an order of", INK_SOFT),
  ("magnitude, not a reading — the error could run either way.", INK_SOFT),
  ("RMS \u2014 peak is 1.41\u00d7 higher. A short loaded whip is worse, not better.", INK_SOFT),
], x=0.85, y=4.68, w=6.7, size=11)
bullets(s, [
  ("ONE radial at 100 W is ~1,860 V —", ACCENT, True),
  ("the same territory as FOUR radials", ACCENT, True),
  ("at the full legal limit.", ACCENT, True),
  "",
  ("The QRP operator on a single wire is", INK, True),
  ("not in a gentler regime than the", INK, True),
  ("contest station.", INK, True),
  "",
  ("If 104 V at 5 W sounds wrong: a", WARN, True),
  ("half-wave DIPOLE at 5 W sits at", WARN, True),
  ("~200 V on its tips. That is just", WARN, True),
  ("what a resonant open wire does.", WARN, True),
  "",
  ("Insulator at every tip. Solder ball", GOOD, True),
  ("over the end. Rope off the tips.", GOOD, True),
], x=7.9, y=1.92, w=5.1, size=14)
notes(s, "This is the slide that earns the safety section its time. Do not rush it.\n\n"
         "The anchor is the ARRL Antenna Book Volume 1, Figure 3.27. Be precise about what it shows, "
         "because the conditions matter: 3.5 MHz, 1500 watts, radials eight feet up and 69.7 feet "
         "long \u2014 a full-size quarter wave on 80 meters. The four-radial curve peaks at the tip at "
         "about 1800 volts.\n\n"
         "Two laws scale it. Voltage goes as the square root of power \u2014 ARRL says that outright. And "
         "voltage goes as one over the number of radials, because the base current divides among them. "
         "That second one is confirmed by the figure itself: at twelve radials, 1800 times four over "
         "twelve is 600 volts, and 600 is exactly what the twelve-radial curve reads.\n\n"
         "Now the hundred watt column. One radial, about 1,860 volts \u2014 the same territory as four "
         "radials at the full legal limit. The room will assume QRP is the safe case. It is not.\n\n"
         "If someone challenges the 5 watt number, and they should, give them the dipole check: a "
         "resonant half-wave dipole fed with five watts sits at roughly 200 volts on its tips. Hundreds "
         "of volts at QRP is just what a resonant open-ended wire does. Low power, but an enormous "
         "impedance at the open end.\n\n"
         "Be honest about the limits. Rows one through three are extrapolated below the plotted range, "
         "and the error could run either way. A single radial makes the system an asymmetric dipole, "
         "which should raise the feedpoint resistance and lower the voltage. But measured feedpoint "
         "resistances for a few raised radials run as low as 19 to 21 ohms, against the 36.6 the "
         "scaling assumes, which would mean more current and higher voltage. Treat them as an order of "
         "magnitude. These are RMS, peak is 1.4 times higher. And it is 80 meters at eight feet; other "
         "bands differ. A short loaded whip draws more base current for the same radiated power, which "
         "pushes the voltages up, not down.\n\nIf an engineer in the room says the ARRL figure looks "
         "high: simple models do give lower numbers, a transmission-line estimate about 830 volts for "
         "the four-radial case. The table is anchored on the published figure deliberately, because it "
         "is the safe direction and nobody has measured it for this antenna.\n\n"
         "The fix is cheap. A real insulator at the tip, a ball of solder over the wire end so it "
         "cannot form a corona point, and put the tips where people and dogs do not go.")

s = new(); title(s, "The rest of the safety list", ACCENT)
bullets(s, [
  ("Fold a radial back and the FOLD becomes the new high-voltage end.", ACCENT, True),
  "It inherits every clearance rule on the previous slide.",
  "",
  ("Look UP before you extend a 17 ft whip.", ACCENT, True),
  "It is longer than people instinctively allow for. Power lines do not forgive this.",
  "",
  ("The whip tip is a kilovolt point too.", WARN, True),
  "Site the antenna away from where people walk. Another argument for height.",
  "",
  ("Flag your guy lines. Bleed static before touching the feedpoint in dry wind.", INK, True),
], w=11.8, size=17)
notes(s, "Quick — twenty seconds. The fold-back point is the one people miss, because they think of the "
         "tip as the dangerous end and forget they just moved it.\n\nThe power line one is the one that "
         "actually kills people. A 17 ft whip going up is taller than your instinct says.")

# ============================================================ three radiators (rev-4)
s = new(); title(s, "Three radiators, three ground systems", COOL,
                 sub="Where is the current, what must the ground do, and where does the loss go?")
dia(s, "D17-current-distribution", x=0.55, y=1.78, w=8.3, h=5.3)
bullets(s, [
  ("λ/4 vertical", INK, True),
  "Current peaks at the feed; ground system carries the whole return.",
  "",
  ("5/8 λ vertical (12 / 10 m)", COOL, True),
  "Lower base current per watt, but the base matching coil carries all of it.",
  "",
  ("End-fed half wave (EFHW)", ACCENT, True),
  "Feed near a current minimum (0.18 of peak); loss moves to the transformer (≤0.6 dB) and soil under the wire.",
], x=9.05, y=1.88, w=3.85, size=13.5)
notes(s, "This diagram is D17 — NEC-2 current magnitude along all three radiators to one scale in wavelengths.\n\n"
         "The thesis of this whole talk extends past the quarter-wave vertical: when you lengthen the radiator "
         "beyond a quarter wave, the ground system's job shrinks, and the loss moves somewhere else.\n\n"
         "On the quarter-wave vertical, current peaks at the base, so the radials carry the whole return.\n"
         "On the 5/8-wave vertical on 12 and 10 m, base current per radiated watt drops, but it is not resonant — "
         "so the base matching coil carries the full base current.\n"
         "On the end-fed half wave, the feed sits near a current minimum — 0.18 of the maximum on our 17 m vertical wire — "
         "so the return current is small, and the loss moves into the transformer (vendor bound ≤ 0.6 dB) and the soil "
         "directly under the wire's own current maximum.")

s = new(); title(s, "5/8 λ and EFHW: where the tradeoffs actually land", ACCENT,
                 sub="Modelled over real soil (NEC-2, rev-4) — unvalidated until measured on owner hardware.")
bullets(s, [
  ("5/8 λ vertical on 12 / 10 m (24.7 / 21.8 ft whip + base coil)", COOL, True),
  ("Leads λ/4 by +1.16 to +1.32 dB at 5–20° over average soil (and more over poor soil).", INK_MID),
  ("Over good soil the sign reverses at 5–20° (−0.44 to −0.35 dB) as high-angle lobes shift energy.", WARN, True),
  "",
  ("EFHW return-path rule: the choke goes where the counterpoise ends", ACCENT, True),
  ("R1 (preferred): counterpoise + K9YC choke at the box — 13 ft on 40/20 m, 7 ft on 15/10 m.", GOOD, True),
  ("Single compromise wire: 7 ft avoids near-resonant loops on every band (−0.37 dB on 40 m vs 13 ft).", INK_MID),
  ("NEVER choke at the box with NO counterpoise (R5): puts 57.5 to 61.0 W of 100 W into the choke on 40 m.", ACCENT, True),
  ("SWR alone cannot judge an EFHW return — adding loss moves impedance toward 2,800 Ω and lowers SWR.", WARN, True),
], y=1.82, w=12.1, size=14.5)
notes(s, "Two practical rules fall straight out of the rev-4 three-radiator sweeps.\n\n"
         "First, the 5/8-wave vertical on 12 and 10 metres really does beat the quarter-wave over average and poor soil "
         "at DX angles (+1.16 to +1.32 dB over average soil), mostly because less energy goes into ground loss — "
         "not the textbook perfect-ground 3 dB. Over good soil, the low-angle sign actually reverses (−0.44 to −0.35 dB).\n\n"
         "Second, the EFHW choke-and-counterpoise rule: the outside of the coax shield IS the counterpoise unless you "
         "give the transformer a separate wire. Put the choke where you want the counterpoise to end — at the box WITH "
         "a counterpoise wire (13 ft on 40/20 m, 7 ft on 15/10 m), or 10 ft down the coax with no wire. Never put a choke "
         "at the transformer box with no counterpoise: on 40 m that forces 57.5 to 61.0 W out of 100 W into the choke.")

s = new(); title(s, "Model it before you cut: the offline interactive designer", GOOD,
                 sub="build/antenna-designer.html — single self-contained file, zero network requests.")
bullets(s, [
  ("All three radiators as equals across 80–6 m", INK, True),
  "Switch between λ/4 vertical (full-size & loaded), 5/8 λ vertical (12/10/6 m), and EFHW (R1–R6).",
  "",
  ("One absolute DX horizon-gain scale (0 dBi = S9 at 100 W)", COOL, True),
  "Pin any setup and compare directly across bands, soils (poor to good), ground systems, or radiators.",
  "",
  ("Honest physics boundaries & provenance on every number", ACCENT, True),
  "Hover or focus any readout to see its exact source, tag, and assumptions.",
  "NEC-2 is hard-blocked for on-ground radials (falls back to N6LF published measurements on a separate scale).",
  "Every radiator is explicitly badged MODELLED (unvalidated) until field feed sweeps are recorded.",
], y=1.85, w=12.1, size=15.5)
notes(s, "Everything in this talk and the reference document now lives in one offline HTML file: "
         "build/antenna-designer.html. You can drop it on a USB stick or laptop in the field — zero internet needed.\n\n"
         "It compares the quarter-wave vertical, 5/8-wave vertical, and EFHW on one absolute DX horizon-gain scale "
         "with real soil response, Pin & Compare across radiators, and provenance on every single number. "
         "And it enforces the NEC-2 physics boundary: elevated radials, 5/8-wave, and EFHW run from our rev-4 "
         "Sommerfeld-fixed NEC-2 sweeps, while on-ground radials hard-block NEC-2 and fall back to N6LF's measurements.")

s = new(); title(s, "Putting the dB numbers in context", COOL,
                 sub="Comparing individual adjustments and combined improvements in S-units.")
bullets(s, [
  ("One S-unit is nominally 6 dB.", INK, True),
  "",
  ("The largest single improvement — elevating radials off the ground —", ACCENT, True),
  ("is +1.8 to +5.2 dB: meaningful, yet still under one S-unit.", ACCENT, True),
  "",
  ("Small dB gains matter most on marginal contacts:", GOOD, True),
  ("weak signals, QRP power levels, and heavily shortened whips", GOOD),
  ("(such as a 17 ft whip on 40 m).", GOOD),
  "",
  ("Combined across radials, choke, coax, and coil:", ACCENT, True),
  ("up to ~6.6 dB (~4.6× power ratio — 5 W behaving like ~23 W).", ACCENT, True),
], y=1.85, w=12.2, size=15)
notes(s, "Before reviewing the summary ledger, it helps to keep the dB scale in perspective.\n\n"
         "No single adjustment reaches a full 6 dB S-unit on its own. Combined, however, addressing "
         "radial elevation, count, choking, feedline length, and coil losses can recover up to ~6.6 dB "
         "(an upper estimate across separate experiments), roughly a 4.6x power ratio — most noticeable "
         "on QRP and shortened low-band verticals.")

s = new(); title(s, "Summary ledger: dB, weight, cost, and setup time", ACCENT)
gt = table(s, [
  ["Choice", "dB", "Ounces", "Dollars", "Minutes"],
  ["Get the radials off the ground ¹", "+1.8 to +5.2", "0", "0", "2"],
  ["1 → 4 elevated radials ¹", "+0.77 to +3.34", "+2", "wire", "3"],
  ["Feedpoint choke", "+0.25 to +0.5 TX", "4–8", "one toroid", "1"],
  ["Coil Q 100 → 300, PERFECT ground", "+1.4", "—", "—", "0"],
  ["Coil Q 100 → 300, POOR ground", "+0.35", "—", "—", "0"],
  ["Coil 3–4.5 ft up the whip, POOR ground", "+1.0 to +1.4", "+6", "$55", "3"],
  ["Coil 3–4.5 ft up the whip, PERFECT ground", "+0.1 to +0.2", "+6", "$55", "3"],
  ["1 in → 1-1/2 in PVC riser", "0 (mechanical)", "+14", "—", "0"],
], x=0.62, y=1.62, w=12.1, col_w=[4.3, 2.0, 1.1, 1.4, 1.1], size=14, hi_row=None)
for r in (1, 2):
    for c in range(5):
        for p in gt.cell(r, c).text_frame.paragraphs:
            for run in p.runs:
                run.font.bold = True; run.font.color.rgb = GOOD
bullets(s, [
  ("¹ N6LF, full-size 34 ft vertical at 7.2 MHz. Row 1 measured; row 2 NEC, by direction, and indicative only for a loaded whip.", INK_SOFT),
  ("The largest gains per ounce, dollar, and minute are in the ground system.", ACCENT, True),
], y=5.5, w=12.4, size=13)
notes(s, "This summary ledger collects the key tradeoffs from the talk and handouts.\n\nElevating radials "
         "off the ground (+1.8 to +5.2 dB) and moving from 1 to 4 elevated radials (+0.77 to +3.34 dB "
         "depending on azimuth) offer the highest return for the least weight and cost.\n\nBoth top rows "
         "come from N6LF's full-size 34 ft vertical; elevated radial gains transfer conservatively to "
         "shorter loaded whips, while the 1-to-4 pattern effect is indicative only. Coil and riser "
         "upgrades sit below the radial entries in dB per dollar and per ounce.")

# ============================================================ close
s = new(INK)
tf = tb(s, 1.0, 2.0, 11.3, 1.4)
put(tf, "Questions", 44, WHITE, True, first=True, space=10)
tf2 = tb(s, 1.0, 3.4, 11.3, 3.4)
put(tf2, "Handouts: Build Bench sheet · Field Deploy card", 17, RGBColor(0xC9,0xC6,0xBF), first=True, space=16)
put(tf2, "Sources: Rudy Severns N6LF (QEX/QST ground-system series) · Tom Rauch W8JI · Jim Brown K9YC ·", 12, RGBColor(0x9A,0x97,0x92), space=4)
put(tf2, "Brown, Lewis & Epstein 1937 · Sevick W2FMI · Weber K5IU · Burke & Miller (LLNL) · ARRL Antenna Book ·", 12, RGBColor(0x9A,0x97,0x92), space=4)
put(tf2, "ITU-R P.372-17 · RSGB · RF.Guru · Shieldex and Chameleon datasheets · Firestik · Gabil Radio", 12, RGBColor(0x9A,0x97,0x92), space=16)
put(tf2, "Photographs: Michael Martens KB9VBR · Ian Renton · Wikimedia Commons contributors (CC-BY-SA)", 12, RGBColor(0x9A,0x97,0x92), space=4)
put(tf2, "Diagrams drawn for this talk; all figures traceable to the reference document.", 12, RGBColor(0x9A,0x97,0x92))
notes(s, "Likely questions:\n\n"
         "'What about a counterpoise instead of radials?' — Same physics. A single wire is one radial, "
         "with all the asymmetry problems on the second-radial slides.\n\n"
         "'Do I need a tuner?' — A tuner fixes the match, not the loss. Useful, but it won't rescue a "
         "bad ground system.\n\n"
         "'Which commercial kit should I buy?' — Whichever you'll actually carry. Then spend $10 on "
         "wire for radials, because that's where the decibels are.\n\n"
         "'My vertical works great with four radials' — If they are on the ground, it might well work "
         "better with eight: N6LF measured +0.6 dB going from four to eight 21 ft radials, and +2.3 dB "
         "with 33 ft ones. If they are elevated, four is near the knee, and more buys predictability "
         "rather than decibels. To find out, do not trust one signal report — use the feedpoint "
         "resistance method in the handout: same session, swap the radials, compare the resistance at "
         "resonance.\n\n"
         "If you don't know an answer, say so. The reference document has a section listing exactly "
         "what could not be sourced, and that list is honest.")

out = os.path.join(ROOT, "portable-verticals-club-talk.pptx")
prs.save(out)
sl = list(prs.slides)
missing = [i for i,x in enumerate(sl,1) if not x.notes_slide.notes_text_frame.text.strip()]
print(f"slides: {len(sl)}")
print(f"without speaker notes: {missing if missing else 'none'}")
print(f"saved: {out}")
