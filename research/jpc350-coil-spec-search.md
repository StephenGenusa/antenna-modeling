# JPC-350 slider coil: search for a published inductance range

**Date:** 2026-10-19. **Question (owner):** "My measurement of the coil inductance could be wrong. Do
we have any specs available online for this coil?" The owner's measurement is in
`research/measurements/2026-10-03-jpc350-coil-nanovna.md`: **0.6–49.2 µH**, about 1 pF, two NanoVNA
calibrations agreeing (49.8–50.5 µH apparent at 0.1–3.5 MHz; a 49.2 µH + 1 pF fit reproduces
3.5–10 MHz to 0.5 %).

## 1. Result in one paragraph

**No manufacturer or reseller publishes an inductance for the JPC-350 coil.** Every vendor page,
manual and listing found gives only frequency coverage (80–6 m), SWR ≤ 1.5, 50 Ω, 100 W SSB, the
material (1.0 mm 304 stainless wire on a nylon form, M10 ends) and the box dimensions
(4.5 × 1.6 × 1.6 in). The only published inductance in the family is KA7OEI's for the **smaller
JPC-7/12 coil**: "a bit over 20 µH", 32–34 turns of 1 mm stainless, about 4 Ω DC. Two independent
physical cross-checks on the JPC-350 itself (§3) put its full-coil inductance at **about 46–55 µH**,
which brackets the owner's 49.2 µH. **The owner's inductance measurement stands.** What remains
unmeasured is the coil's Q at HF, which was never in doubt as a problem.

## 2. Where we looked (recorded per recurring mistake #3)

| Source | Saved as | Inductance? |
|---|---|---|
| JPC-350 instruction sheet (alicdn PDF) | `research/sources/jpc350-instructions.{pdf,txt}` | No. Band marks and counterpoise lengths only |
| GOOZEEZOO coil listing, Amazon B0F7X9KM8M | `research/sources/amazon-B0F7X9KM8M-jpc350-coil.{html,txt}` | No. 4.5 × 1.6 × 1.6 in, 50 Ω |
| GOOZEEZOO antenna page, goozeezoo.net | `research/sources/goozeezoo-jpc350-antenna.{html,txt}` | No |
| manuals.plus mirrors (B0F7X9KM8M, B0F5GJ366P, AE 1005008064133709) | `research/sources/manualsplus-*.html` | No (JS-rendered shells; 80 words each) |
| eBay listings 146692195673, 357151215422, 297381998156, 286999046036 (search snippets) | not saved | No. "1.0 mm 304 stainless steel wire", nylon skeleton |
| Amazon UK B0G62QPJV3 (search snippet) | not saved | No |
| chelegance.com (JPC-7/12 maker) search for JPC-350 | `research/sources/chelegance-search-jpc350.{html,txt}` | No product match |
| DO1HFS, "JPC-12/PAC-12 Cheat-Sheet 80m with the JPC-350 Coil" (2025) | `research/sources/do1hfs-pac12-jpc350-80m-cheatsheet.{pdf,txt}` | No. Slider "about 9 clicks from the bottom" for 80 m with the 5.6 m whip |
| KA7OEI, "Observations, analysis and modifications of the JPC-12" (2024) | `research/sources/ka7oei-jpc12-observations.{html,txt}` | JPC-7/12 coil only: >20 µH, 32–34 turns, 1 mm stainless, ~4 Ω DC |
| KA7OEI, "Rewinding the stainless steel coils … JPC-7 and JPC-12" (2024) | `research/sources/ka7oei-jpc-coil-rewind-silver.{html,txt}` | JPC-7/12 only: ~22 µH at the 40 m mark, Qu 47 |
| K4FMH, "Get a load of this" (2025) | cited in the measurement note | Q at 200 kHz only, no L |
| templaro.com, "A loading coil for 80m" | `research/sources/templaro-80m-loading-coil.{html,txt}` | A home-made coil, not the JPC-350 |
| pseudovoice.com 80 m coil for the JPC-12 | not reachable (DNS) | — |
| Web searches (five, 2026-10-19): "JPC-350 loading coil inductance µH specification"; "JPC-12 … slider coil inductance measured uH"; "KA7OEI JPC coil rewind inductance"; "\"JPC-350\" coil 3.5-50MHz adjustable inductor antenna specs turns"; "\"JPC-350\" coil nanovna OR LCR measured inductance uH 80m" | — | No JPC-350 figure anywhere |

Not searched: the Calibre library (a 2024 Chinese portable-antenna coil will not be in an antenna
book) and vendor correspondence.

## 3. Physical cross-checks (DERIVED)

**3.1 Turn count from the product photographs.** `research/sources/images/jpc350-coil-amazon-{1,2,3}.jpg`
(Amazon B0F7X9KM8M). A brightness profile along the winding on the 1500 px image, in two strips
clear of the slider rod, counts **58 and 60 wire crests**, with an autocorrelation period of 15 px
over a 905 px winding, i.e. **60 turns**. The 268 px image gives 58 crests. Scale from the box
length: body 1180 px = 4.5 in, so 262 px/in; winding length **3.45 in (88 mm)**, body diameter
430 px = **1.64 in**, pitch 15.1 px = **1.46 mm** for 1.0 mm wire (the wire sits in a moulded
spiral groove, as on the JPC-12).

**3.2 Wheeler's formula** for a single-layer solenoid, L(µH) = d²n²/(18d + 40l), inches:

| mean diameter | 58 turns | 60 turns |
|---|---|---|
| 1.50 in | 45.9 µH | 49.1 µH |
| 1.55 in | 48.7 µH | 52.1 µH |
| 1.60 in | 51.6 µH | 55.3 µH |

The owner's 49.2 µH sits inside the table. Calibration of the method on the sibling coil: KA7OEI's
JPC-12 coil, 34 turns on about 1.65 in mean diameter over 2.7 in, gives 22.8 µH by Wheeler against
his measured "a bit over 20 µH".

**3.3 The band marks against the antenna's own whip.** The coil's printed marks sit at about 91 %
(80 m), 29 % (40 m) and 11 % (20–12 m) of the turns from the top end (image 3). Wheeler for those
sections gives about 46, 10.6 and 2.4 µH. A thin-wire estimate of the base loading the kit's own
5.6 m whip needs (X = −Z₀ cot kh, Z₀ = 60[ln(2h/a) − 1], a = 4 mm): **42 µH at 3.55 MHz and 8.5 µH
at 7.1 MHz**. Both marks land within 10–25 % of the physics, in the direction a mount's stray
capacitance and the counterpoise would move them. The 20–12 m mark is not a loading case: a 5.6 m
whip is already past a quarter wave at 14.2 MHz, and the kit shortens the whip there. A coil of
80–90 µH, which a close-wound 80-turn winding would give, would put the 80 m mark near the middle
of the coil, not 91 % down it.

## 4. Conclusion and what would settle it further

- The **0.6–49.2 µH range is consistent with the coil's construction** to within the ±10 % a
  photo-based turn count allows. Nothing online contradicts it, and nothing online states it.
- **To confirm on the bench without a VNA:** count the turns on the physical coil (expect 58–60) and
  measure the winding length and form diameter with calipers; the table in §3.2 then reads off the
  inductance. That check is independent of the NanoVNA fixture the measurement note flagged.
- **Still open, and more consequential than L:** the coil's Q at 3.5–7 MHz and at 24.9/28.5 MHz for
  the 5/8 λ work (`docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md` §3 item 1), by
  the series-resonance method the measurement note specifies.
