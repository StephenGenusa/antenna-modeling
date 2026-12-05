# Radiator contrast: what the books say

*Book research for the radiator contrast expansion (mandate
`docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md`, brief
`docs/superpowers/plans/2026-10-19-book-research-brief.md`). Written 2026-10-19. The research used only the
local corpus and one exact-phrase Calibre search. It ran no models and computed nothing beyond
reading numbers off pages.*

**How to read the citations.** Every quotation gives the book, edition, the PDF page as
`tools/bookgrep.py` reports it ("PDF p.N"), and the printed page or section where the page shows one.
The ARRL *Antenna Book* 25th edition ebook PDFs have no printed page numbers in their text layer, so
they are cited by PDF page and section. Text in [square brackets] is mine. "OCR" marks a reading taken
from a scanned page's text layer and checked against the rendered page where it mattered. The
evidence tags follow `docs/recurring-mistakes.md` #13: MEASURED, MODELLED, DERIVED, VENDOR,
OPERATOR REPORT, UNSOURCED. A theoretical figure from a published calculation is tagged MODELLED.

**Sources used, with editions**

| Short name | Full citation |
|---|---|
| ARRL V1–V4 | *The ARRL Antenna Book for Radio Communications*, 25th ed., Vols 1–4, ARRL, © 2023 (ebook PDFs) |
| Compendium V1 | *The ARRL Antenna Compendium, Volume 1*, ed. G. L. Hall, ARRL, 1985 (Calibre id 37287; PDF page = printed page for the Reynolds article) |
| Compendium V2 | *The ARRL Antenna Compendium, Volume 2*, ed. G. L. Hall and R. D. Straw, ARRL, © 1989 |
| Warnick | *Practical Antenna Handbook*, 6th ed., K. F. Warnick (after Carr), McGraw Hill, © 2025 |
| RSGB RCH | *Radio Communication Handbook*, 9th ed., ed. M. Dennison, RSGB, 2007 |
| RSGB TT | *Technical Topics Scrapbook* (1985–89), P. Hawker G3VA, RSGB |
| Laport | E. A. Laport, *Radio Antenna Engineering*, McGraw-Hill, © 1952 |
| Reflections III | M. W. Maxwell W2DU, *Reflections III*, 3rd ed., CQ Communications, © 2010 |
| Orr RAAH | W. I. Orr W6SAI, *The Radio Amateur Antenna Handbook*, 1st ed., Radio Publications, 1978 |
| Orr & Cowan | W. I. Orr and S. D. Cowan, *Simple, Low-Cost Wire Antennas for Radio Amateurs*, 2nd ed., 6th printing, 1988 (© 1972) |
| Sevick 2003 | J. Sevick W2FMI, *Understanding, Building, and Using Baluns and Ununs*, CQ Communications, 2003 |
| Parker | P. Parker VK3YE, *Hand-carried QRP antennas*, 2016 |
| W8JI printout | "Antennas for Receiving and Transmitting", a PDF printout of w8ji.com pages dated 11/25/2007 (local book file `Antennas for Receiving and Tran - Unknown.pdf`) |
| W8JI 5/8 page | `research/sources/w8ji-5-8-mobile-vs-quarter.txt` (current w8ji.com page, saved) |
| W8JI GP page | `research/sources/w8ji-ground-plane-verticals.txt` (saved) |
| AA5TB | `research/sources/aa5tb-efha-wrk.html`, S. Yates AA5TB, "How to Make An End Fed Half Wave Antenna Work" (saved) |
| MyAntennas | `research/sources/myantennas-about-counterpoise.txt`, `research/sources/myantennas-efhw-4010-1k-icas.txt` (VENDOR, saved) |
| K9YC | `research/sources/k9yc-rfi-ferrites-common-mode-chokes.txt` (saved) |

---

## Part 1. One-page summary

**What the books settle**

- **The 3 dB figure is theory for a lossless 5/8 λ over a perfect, infinite ground, measured
  on that plane.** Its origin is Ballantine (1924). ARRL V1 Table 2.3 (5.14 against 8.14 dBi,
  "calculated", "no loading"), Maxwell (3.03 dB, his own pattern integration gives 3.029 dB at
  0.6346 λ) and Reynolds ("almost exactly 3.0 dB") agree. Each states the condition. Reynolds
  states it most sharply: the figure holds only when the ground plane is infinite and perfectly
  conducting, *and* the observer is on that plane.
- **The figure does not survive a finite ground plane. That has been *measured*, at VHF.**
  Reynolds (*Compendium* V1, 1985) measured patterns on a University of Washington range. On a
  ground plane λ/2 in diameter, "there appears to be very little to choose between the 1/4-wave
  and 5/8-wave whips … the 3-dB gain factor has been entirely lost." This is MEASURED, at 2 m,
  with whips. It is the external measurement the package has lacked. It does not transfer to HF
  over soil without the modelling phase (#11).
- **The 5/8 λ base impedance depends on thickness, and the books bracket it.** For thin wire,
  Maxwell gives 63.09 − j329.1 Ω (King's tables). For VHF whips over a ground plane of λ/2 or more,
  Reynolds gives about 50 Ω resistive with −j50 to −j150. DeMaw gives about −j165 for "a
  full-size 5/8-wave radiator", next to a VHF mobile figure. Maxwell says plainly that thick whips
  sit "considerably less than 300 ohms." The gap between DeMaw's −j165 and NEC's thin-wire
  −j250 to −j300 is therefore a diameter effect. Two books say so; it is not an error to hunt
  down. Every book that describes a match uses a series base coil, a coil tapped to ground, or
  a coaxial stub.
- **The ARRL counterpoise and choke rules are confirmed verbatim, with their pages.** The
  mandate quotes V2 §12.1.2 correctly (PDF p.530). V3 §19.1.1 repeats its first half but **leaves
  out** the "few feet of wire / elevated feed" sentence. V3 §24.6.2 is quoted correctly (PDF
  p.830). Every source treats the counterpoise as the return for the antenna-end current and
  as a way to stabilise the feed impedance. None of them treats it as a loss-reducing ground
  system for an EFHW.
- **The EFHW's end impedance has a book range.** ARRL V2 §11.1.4 gives "often in the neighborhood
  of 3000–5000 Ω". ARRL V3 §19.1.1 gives "around … 2,500 Ω" for a half-wave random wire. W8JI's
  printout gives an EZNEC 3300 − j66 Ω at 7.08 MHz, and "a few hundred to several thousand ohms,
  depending on conductor diameter". Reynolds gives 1000–2000 Ω for VHF λ/2 whips.

**What they contradict (details in Part 4)**

- The mandate tags the 2 kΩ end of R_f "MODELLED". ARRL V3 prints about 2,500 Ω for a λ/2 wire
  end, so the low end also has a book figure.
- The mandate says a net peak-gain loss appears in W8JI's model "only" far above earth. W8JI's
  own prose allows "no gain or a very slight loss" in the real world, and Reynolds measured a
  5/8 λ whip below a λ/2 whip on a hand-held (VHF).
- Laport gives the ground system of a tall "antifading" radiator a second job. Besides
  reducing loss, it is a reflecting surface for the fields that cancel the high-angle lobe. This
  qualifies §1.1's statement that far-field reflection alone sets the low-angle pattern.
- Outside §1.1:
  - "Limiting power to 100 W or less" is in V3 §19.1.1, not §19.4.
  - DeMaw gives the 45° pitch only for his λ/4 sloper, not for the 5/8 λ.
  - The §1 table's 5/8 λ current minimum of 15–18 % sits below Reynolds's figure for even his
    thinnest wire (about 20 % at radius 0.0001 λ, rising with thickness).
  - Warnick never says his 1600 Ω is a parallel-equivalent resistance. The formulas that would
    settle it are missing from this PDF.

**What the books do not hold**

- **No measured insertion loss or efficiency for any 49:1, 56:1 or 64:1 EFHW transformer.**
  Every ratio Sevick 2003 treats is 1:16 or below. The ARRL 49:1 project gives a power rating but
  no loss. W8JI's printout says his measured data was "pulled". The ARRL cites Owen Duffy VK1OD,
  whose article is not in the corpus. The search log proves the absence (Q-B2).
- No dB figure for an EFHW end near foliage or soil. The books give only keep-clear advice.
- No touch rule specific to a 5/8 λ base coil. They give only the general warning about high
  voltage near the base of verticals taller than λ/4.
- No HF measurement of 5/8 λ against λ/4 over real soil. DeMaw's 40 m A/B is an operator report.

---

## Part 2. Answers by question

### Q-A1. Base impedance and matching of a 5/8 λ monopole

**Answer.** The books give three impedance regimes. Thin-wire theory gives about 63 − j329 Ω
(Maxwell, King's tables, perfect ground). For practical VHF whips over a ground plane of λ/2 or
more, Reynolds gives about 50 Ω with −j50 to −j150, depending on diameter, and DeMaw gives about
−j165 for an unspecified "full-size" radiator. Maxwell confirms the trend: thick whips are
"considerably less than 300 ohms." The mandate calls DeMaw's −j165 a "larger discrepancy" with
NEC's thin-wire −j250 to −j300. It is the diameter dependence the books describe, not an
anomaly. Warnick's "about 1600 Ω" is called "the input resistance". Nothing in the text calls it
a parallel equivalent. His formulas for the stub lengths are missing from this PDF (pages
1791–1793 render blank), so the mandate's reading can be neither confirmed nor rejected from the
book. As a reading it is DERIVED, not quoted. Every matching description in the corpus is one of
three networks: a series base inductor that cancels the capacitive reactance; the same coil
grounded at its foot with the feed tapped up it; or a coaxial series section with a shorted stub.

**Quotations**

- DeMaw W1FB, "Some Experiments with HF and MF 5/8-Wave Antennas", *Compendium* V2, PDF p.63,
  printed p.54 (OCR, "Q" read as Ω): "A full-size 5/8-wave radiator presents a capacitive
  reactance of approximately 165 Ω. Therefore, it becomes beneficial to insert an inductive
  reactance of equal value at the feed point in order to make the antenna resistive." The same
  page goes on: "The coil may be tapped (shunt feed) to provide a 50-Ω match to RG-8 or RG-58 feed
  line (illustrated in Fig 1)." The caption of Fig 1 reads: "Example of a typical 5/8-wave VHF
  mobile antenna. L1 actually resonates the system by canceling capacitive reactance at the feed
  point." *Conditions:* no frequency, diameter or ground stated; the passage sits beside a VHF
  mobile figure. UNSOURCED (no measurement or calculation given).
- DeMaw, same article, PDF p.64, printed p.55, Fig 3 caption (single-band coax feed of his
  1.9 MHz 5/8 λ inverted-L): "L1 consists of 75 turns (close wound) of no. 14 enamel wire on a
  1-inch OD low-loss coil form. Winding length is 4 inches. The tap on L1 is chosen
  experimentally to provide a match to 50-Ω coaxial line." *Conditions:* 160 m wire inverted-L
  over 22 buried radials. A builder's value, OPERATOR REPORT.
- Maxwell, *Reflections III*, §20.5, PDF p.233, printed p.20-15: "half of the EDZ terminal
  impedance of 126.18 – j658.2 ohms is 63.09 – j329.1 ohms for the 5/8 vertical. However, this
  capacitive reactance of 329.1 ohms was determined for a thin radiator, while the whips used in
  our mobile applications are not thin". Continued on PDF p.234, printed p.20-16: "So the actual
  reactance at these frequencies will be considerably less than 300 ohms." On matching, same
  page: "Common practice is to simply insert an inductor having a reactance equal to the
  capacitive reactance of the antenna in series with the antenna … leaving only the 63-ohm
  resistance … An alternative method … is to connect the inductor between the antenna and
  ground, and connect the center conductor of the feed line to one of the turns". *Conditions:*
  0.64 λ, interpolated from King's thin-wire tables, image-plane (perfect) ground. MODELLED
  (published theory).
- Reynolds K7DBA, "The 5/8-Wavelength Antenna Mystique", *Compendium* V1, p.105: "The input
  impedance of a 5/8-wave whip above a ground plane 1/2 wavelength or more in diameter has a
  resistive component close to 50 ohms, and a capacitive reactance that depends considerably on
  the whip diameter, typically in the range of 50 to 150 ohms. To match the antenna to 50-ohm
  coaxial cable, an inductor in series with the base should be provided". *Conditions:* VHF
  whips, finite ground plane; the basis is not stated. UNSOURCED in the article, though written
  by an author who ran a measurement range.
- ARRL V1, §2.2.3–2.2.4, PDF p.105, Table 2.3 (an image; read from the extracted figure):
  for h_p = 5/8, h_e = 0.587 λ, 8.14 dBi, R_r 62.9 Ω; for h_p = 1/4, 5.14 dBi, R_r 36.8 Ω. The text
  says: "Table 2.3 gives a variety of calculated values for ground-mounted verticals of various
  lengths from 1/32 to 5/8 wavelengths with no loading." MODELLED, lossless, perfect ground. No
  reactance is given.
- Warnick, *Practical Antenna Handbook* 6th ed., Ch. 11, PDF p.1790 (no printed page in the text
  layer; just before Fig. 11.20 and §11.6): "An alternative is to directly ground the base of the
  radiator and use some form of shunt-feed network to accomplish the proper match. For a 5/8λ
  antenna, the input resistance is about 1600 Ω—certainly not an acceptable match for anything
  but a custom-designed transmission line." It continues: "For a single-band 5/8λ antenna, one
  option is to use a form of stub matching employing unbalanced coaxial cable, such as shown in
  Fig. 11.20. The lengths are given by". The equations that follow are absent: PDF pp.1791–1793
  hold only the word "and", and pdfimages finds no images on PDF pp.1789–1793. Fig. 11.20 (PDF
  p.1794), captioned "Q-section for match feedpoint impedance to line", shows a 5/8 λ radiator, a
  series coax section L1 and a shorted coax stub L2 at the base over drooping radials.
  UNSOURCED (no derivation shown).
- Warnick, §21.3, PDF p.2359: "The 5/8-wavelength antenna is not a good match to any of the
  common forms of coaxial cables. Either a transmission line matching section or an inductor match
  is normally used." (2 m.)
- ARRL V2, §12.4.1, PDF p.579, on the 43 ft vertical: "with a series inductor at the feed point it
  has an easily-matched base impedance and is an efficient radiator … If the EDZ is cut in half
  and placed over a ground plane, it becomes a 5⁄8 λ vertical for 20 meters and the 43-foot
  monopole results." ARRL V2, PDF p.451 (Ch. 11 verticals): "3⁄8-λ and 5⁄8-λ verticals are
  discussed in the Vertical Antennas chapter of ON4UN's Low-Band DXing." **The 25th edition gives
  no 5/8 λ matching values.** All four volumes were searched for both `5/8` and the fraction-slash
  form `5⁄8`.
- RSGB RCH 9th ed., §16 "Half-wave and Five-eighths-wave Antennas", PDF p.574, printed p.16.22:
  "If the radiating element is made 5/8λ long, and a series coil is placed at the ground plane
  end, an input impedance very close to 50 ohms can be obtained." Fig 16.49: "A typical commercial
  5/8λ mobile antenna and mount." (VHF.)
- Orr RAAH, PDF p.110, printed p.108, Fig 15 (read from the rendered page; the text layer has
  "60-40"): "FOR 20-6 METERS L=10 TURNS #12 SPACEWOUND 2" (5 CM) DIAM. FOR 80-40 METERS L=40 TURNS
  AS ABOVE". The caption reads: "Antenna is adjusted for resonance (lowest SWR on transmission
  line) by variable inductor at base of antenna. At least three radials should be used with this
  antenna." The drawing shows RG-58/U tapped on the base coil. UNSOURCED (no measurement).
- Orr & Cowan, PDF p.117, printed p.115 (20 m, 41′6″ radiator): "The coaxial line from the
  T-adapter to the base of the antenna for 20 meter operation is 8'8" long, including the PL-259
  plug. The short circuited line section is 2'1" long … Together, the two lines form an electrical
  quarter-wavelength transformer". This is a series section plus a shorted stub, the same
  topology as Warnick's Fig. 11.20.

**Disagreements.** The reactance runs from −j50 (Reynolds, thick VHF) through −j165 (DeMaw) to
−j329 (Maxwell, thin). The books themselves attribute the spread to diameter. The resistance runs
from about 50 Ω (Reynolds, finite ground plane) to 62.9–63.1 Ω (ARRL Table 2.3 and Maxwell,
perfect ground). Laport gives no 5/8-specific base network in his text; his §2.8–2.9 tuning-coil
description (printed p.141) is generic to broadcast towers.

**Still for the modelling phase.** The 5/8 λ impedance at the owner's 20 → 6 mm taper and on
the reference ground. The coil reactance and current, with the coil's Q measured (the mandate's
gate). Whether Warnick's 1600 Ω matches (R² + X²)/R. The book cannot answer that last point, so it
stays a DERIVED reading.

### 2. The 3 dB: origin and conditions

**Answer.** The 3 dB is Ballantine's 1924 result for a thin, sinusoidally excited radiator over a
perfectly conducting infinite plane, for the same radiated power, at the horizon, with the observer
on the plane. ARRL, Maxwell, Reynolds and the TT/VK2BBF passage all derive or tabulate it under
those conditions, so it is MODELLED wherever it appears. The measured evidence is all VHF or MF:

- Reynolds's range patterns show it lost on a λ/2-diameter ground plane and on a hand-held.
- Laport's broadcast history records the 225° tower's large high-angle lobe and the move to 190°
  for antifading over land.
- RSGB says the gain "may not always be realised" and cites no measurement.

At HF over soil the only figures are W8JI's models, as the mandate already records. The amateur
handbooks (Orr 1978, Orr & Cowan) state 3 dB "over a ground plane" with no conditions. One of them
also claims the 5/8 λ "eliminates the need for the horizontal radials", which every other source
contradicts, including the same authors' own construction article.

**Quotations, with conditions**

- ARRL V1, §2.2.4, PDF p.105: "Table 2.3 includes the lossless gain values for vertical antennas of
  various physical lengths." Table 2.3 gives 5.14 dBi (λ/4) and 8.14 dBi (5/8). *Conditions:*
  perfect infinite ground, lossless, calculated. MODELLED.
- Maxwell, *Reflections III*, §20.5, PDF p.230–231, printed pp.20-12/20-13: Ballantine "discovered
  that there is an optimum height for a vertical radiator that produces the maximum radiation in
  the horizontal, broadside direction. That height is 0.64 λ. The increase in radiation in the
  horizontal direction is 3.03 dB relative to a λ/4 vertical radiator." He continues: "a pattern
  integration yields 0.6346 λ (228.45°) as the true optimum height, furnishing a gain of 8.1898 dBi,
  or 3.029 dB over the λ/4 vertical. The maximum field in the minor lobe, which occurs at 58° in
  elevation, is 9.13 dB below that of the major lobe. The null between the major and minor lobes
  occurs in elevation at 35°." MODELLED, perfect ground. PDF p.232, printed p.20-14: the fading
  fix was "the small reduction of the tower height to 0.528 λ (190°), which nearly eliminated the
  minor lobe, while reducing the radiation level by only 1.03 dB."
- Reynolds, *Compendium* V1, p.102: "The 5/8-wave monopole is seen to give almost exactly 3 dB of
  gain over the 1/4-wave monopole, a fact which was observed by Ballentine." p.102 again: "The
  foregoing predicted radiation patterns and gains occur only when the following two requirements
  are satisfied: 1) The base of the antenna is located on a flat ground plane of infinite extent and
  infinite conductivity. 2) The observer is on the ground plane". p.103 (rendered page checked):
  "There appears to be very little to choose between the 1/4-wave and 5/8-wave whips on the
  1/2-wavelength ground plane. Both patterns are very "fat" compared to the theoretical pattern,
  such that the 3-dB gain factor has been entirely lost." p.104, on the car-top case: "the famous
  3-dB gain of a 5/8-wave monopole over a 1/4-wave monopole cannot be claimed." *Conditions:*
  2 m whips; patterns MEASURED by the turntable method described on p.105 ("using antenna
  measurement facilities at the University of Washington"); relative patterns, not absolute gains.
- RSGB RCH 9th ed., §16, PDF p.574, printed p.16.22: "With correct materials a gain close to 4dBd
  can be achieved from the further increase in effective aperture. The radiation pattern is raised
  more than that of a 1/2λ antenna, so the improved gain of the 5/8λ may not always be realised."
  The same page says: "As the aperture of the antenna has been doubled compared with the 1/4λ whip,
  the gain over the whip approaches 3dB." The Fig 16.50 text reads: "The gain obtained from this
  antenna is typically 1.8dBd" (the reactance-sleeve 5/8λ). *Conditions:* VHF mobile; "Various gain
  figures have been reported"; no source cited. UNSOURCED. On the λ/4, PDF p.573, printed p.16.21:
  "The full 3dB is never realised. Measurement of a 5GHz monopole on an aluminium ground plane of 40
  wavelengths diameter showed a gain of 2.63dBd." That is MEASURED, but for the λ/4 against a
  dipole, not for the 5/8.
- Laport, PDF p.89, printed p.79: "The height that gave the highest field strength (225 degrees) had
  a rather large secondary lobe of high-angle radiation." PDF p.90, printed p.80: "The optimum choice
  for antifading over land was experimentally established at about 190 degrees, or slightly over
  one-half wavelength in height. Over salt water the 225-degree radiator has certain advantages".
  PDF p.89, printed p.79, on the double-taper tower: "The deficiency of the double-taper tower was
  finally verified by field-strength measurements in aircraft and by scale-model measurements of
  current distribution." *Conditions:* MF broadcast over land, with 120-radial ground systems
  (p.82). MEASURED in part ("experimentally established"); Fig. 2.1 (p.80) is sinusoidal theory.
- Laport, PDF p.128, printed p.118: "With high radiators of the antifading type, however, the ground
  system performs another function—that of providing a reflecting surface of high reflectivity for
  those electromagnetic fields which produce cancellation of high-angle radiation. Surface-reflection
  losses cause incomplete wave interference". MF broadcast. See Part 4.
- W8JI GP page: "The “3dB gain” was a rounding off of the theoretical gain over a 1/4 wave vertical,
  when both were installed over flat, infinitely conducting perfect grounds."
- W8JI 5/8 page: "Gain over 1/4 wave is 2.85db assuming NO matching system losses" and "with a
  matching coil Q of 100, the 5/8th wave has 2.6dB gain over the reference 1/4 wave. This is over an
  infinite size perfect ground". Over "good flat soil" on a 1 m plate 5 ft up: "The gain of a 5/8th
  wave over a 1/4 wl antenna at 2 degrees is now 2.19 dB, but the peak gain of the 5/8th wave is
  only .01dB different". Far above earth: "The 5/8 wave antenna also has a net loss over a λ/4
  (quarter wave) ground plane with drooped radials" (8.01 against 7.22 dBi). His real-world summary:
  "anywhere from no gain or a very slight loss up to a maximum of 2dB gain over a 1/4 wave."
  MODELLED (program not named, frequency not stated); the summary is UNSOURCED prose.
- RSGB TT (Hawker, June 1985), PDF p.42 (OCR), quoting G. Fletcher VK2BBF (*Amateur Radio*, 1984):
  "over a perfect ground and for the same total radiated power, the field strength due to an
  antenna of height 0.64λ … exceeds that due to a λ/4 monopole by a factor 1.43 … This corresponds
  to a power gain of 1.43² = 2.03 or 3dB." He then extends it: "Thus a vertical 5λ/8 antenna, whether
  elevated or not, has a built-in advantage for low-angle radiation of 3.07dB over a vertical λ/4
  antenna … If this advantage is not observed in practice, it is almost certainly due to incorrect
  matching of the antennas". The theory is MODELLED; the "whether elevated or not" extension is
  UNSOURCED and outside its regime (#5).
- RSGB TT, PDF p.82, printed p.76 (OCR, fragmented): Brown and Gihring of RCA showed "that the
  vertical radiation pattern of a typical 5/8 antenna … differed significantly from that of a 5/8
  mast-radiator of uniform cross-section, with the result that its coverage area was well below
  expectations." (WCAU tower, scale model; MEASURED as reported.)
- Orr RAAH, PDF p.46, printed p.44: "The absolute gain of the %-wavelength [5/8] antenna over the
  ground plane, then, is the sum of these two figures: 1.8 + 1.2 = 3 decibels." PDF p.110, printed
  p.108: "It provides 3dB gain over a ground plane antenna and, at the same time, removes the area
  of maximum antenna current from the immediate vicinity of the ground (radial) system." UNSOURCED.
  (His Fig. 4, PDF p.26, printed p.24, labels the 5/8 at 3.3 dBi and the ground plane at 0.3 dBi.
  That is the same 3 dB difference on a different absolute reference from ARRL's.)
- Orr & Cowan, PDF p.45, printed p.43: "The extra length of the radiator provides additional power
  gain (a gain of 3.0 decibels over a quarter-wavelength ground plane) and also eliminates the need
  for the horizontal radials." UNSOURCED. Contradicted by their own 20 m design ("Two or three
  16'6" radial wires are used", PDF p.117, printed p.115) and by every other source.
- ARRL V3, §16.1.2, PDF p.218: "With a 5⁄8-λ antenna, more of the transmitted signal is directed at a
  low vertical angle, toward the horizon, offering a gain of about 1 dB over the 1⁄4-λ vertical."
  PDF p.220: "there really isn’t much difference between the radiation patterns of a 1⁄4-, 1⁄2-, or
  5⁄8-λ antenna. In fact, the vehicle in question and the antenna’s mounting location affect the
  pattern more than the style!" VHF mobile; K6MHE models. MODELLED.

**Disagreements.** VK2BBF (via TT) says the 3 dB holds "whether elevated or not", and that any
shortfall is a matching error. Reynolds (measured) and W8JI (modelled) both show that the shortfall
comes from the finite or lossy ground. Their conditions differ: the VK2BBF passage is perfect-ground
theory extended by assertion, while Reynolds measured real whips on finite planes. Orr & Cowan's
"no radials" claim conflicts with ARRL, Laport, W8JI, Reynolds and their own design.

**Still for the modelling phase (Q-A2).** The HF real-soil window gains with a real coil. No book
measures them.

### Q-A6. Voltages near the base, and touch safety

**Answer.** ARRL V1 §3.2.1 says verticals taller than λ/4 "can also have very high voltages near the
base", and warns about RF burns. Laport gives the base-potential relation V = I·Z for a measured base
impedance, which is the arithmetic behind the mandate's derived base and coil voltages. No book gives
a touch distance or guard rule specific to a 5/8 λ base coil. The generic guidance is:

- ARRL V3: keep people away from high-voltage points, and set a safety perimeter at the edge of the
  radial field.
- Ley (*Compendium* V2): any ground-mounted vertical is a burn hazard.
- ARRL V1: elevated radials above head height.

**Quotations**

- ARRL V1, §3.2.1 "Fields Near The Base Of A Vertical", PDF p.139 (the text layer renders λ as
  "l"): "The shorter the antenna and the higher the power level, the higher these voltages will be.
  Verticals taller than λ/4 can also have very high voltages near the base. This is a very real
  safety hazard! Touching a vertical while transmitting can lead to severe RF burns." *Conditions:*
  inferred from Fig. 3.11 (field modelling of ground-mounted verticals). No voltage figure for a
  5/8 λ.
- Laport, §2.9 "Antenna Potential", PDF p.151, printed p.141: "The root-mean-square potential V_a at
  the base of an antenna of measurable impedance Z_a = R_a + jX_a, for a power input of W watts, is
  simply V_a = I_a Z_a … where I_a is the antenna current measured at the accessible terminals". His
  upper-end estimate "may also be used as a rough guide … for antennas of heights from 110 to 225
  degrees" except near "a potential minimum".
- Laport, PDF p.61, printed p.51: the buried radials "also form an electrostatic ground screen to
  shield the ground from the intense electric field near the base of the antenna. At this point the
  antenna potential is high, and the ground screen prevents large dielectric loss in the soil." (LF
  antennas; the mechanism behind E-field loss near high-voltage points.)
- Ley, "A Multiband Loaded Counterpoise for Vertical Antennas", *Compendium* V2, PDF p.54, printed
  p.45: "A potential hazard of RF burns exists with any ground-mounted vertical element, even when
  operated against grounded radials".
- ARRL V3, Ch. 19 sidebar "Basic Safety for Portable Operation", PDF p.380: "Take the necessary
  steps to keep people away from the antenna, particularly any high-voltage points … The edge of
  the radial field is a good point at which to establish a “safety perimeter” with yellow safety
  tape".
- ARRL V1, PDF p.161: "For safety reasons, elevated radial systems are usually placed well above
  head-height, 8 feet or more … the high voltages which are present on the radials, particularly at
  the ends, can cause severe RF burns."

**Still for the modelling phase.** The base and coil voltages at the owner's power levels, from NEC
currents, using V = I·Z.

### Q-B1. The counterpoise: what it is for, how long, at what feed height

**Answer.** All sources agree on the physics: the current into the antenna end must return through
something. That return is a counterpoise wire, the coax shield, or the station's capacitance. They
differ on how much is needed:

| Source | Counterpoise for an EFHW | Conditions |
|---|---|---|
| ARRL V2 §12.1.2 | "a few feet of wire" with the feed near the ground; none with the feed elevated (the shield serves) | — |
| ARRL V3 §19.4 | the operator, the radio, or "a short piece of wire" | QRP, SOTA |
| AA5TB | "at least 0.05 wave lengths"; "no advantage" to λ/4 | tuned, link-coupled coupler set against a test resistor |
| W8JI printout | "the largest counterpoise that can be reasonably implemented", but not single wires "significantly longer than 1/4 wl" | — |
| K9YC | "a significant fraction of a quarter wave" | VHF hand-held |
| MyAntennas | none; the bonded coax shield is the return | VENDOR |

Laport, for MF broadcast counterpoises, puts the requirement as an impedance: enough capacitance
for a "relatively low reactance". That matches the mandate's framing of an impedance that dominates
the split. The RSGB §15 rule that an end-fed needs a low-resistance RF earth in series with R_r is
written for random-length end-fed wires at the ATU. It must not be moved to an EFHW (#5).

**Quotations**

- ARRL V2, §12.1.2, PDF p.530 (confirms the mandate's wording): "The EFHW requires a counterpoise to
  stabilize the feed point impedance. The outer surface of the coaxial feed line often serves as the
  counterpoise, so do not use a feed point choke balun without a counterpoise wire. … In the common
  configuration with the feed point near the ground, a few feet of wire connected to the feed line
  shield will supplement the feed line shield in stabilizing the feed point impedance. If installed
  with the feed point elevated, the feed line shield serves as a counterpoise and a separate wire is
  not used. A ground rod is not necessary for temporary installations." The sentence just before
  the §12.1.2 heading, which belongs to §12.1.1, is on PDF p.527: "If you do use a counterpoise, be
  sure to insulate the unattached end because like all unconnected ends of antennas, there will
  likely be enough RF voltage to cause an RF burn, particularly at 100 W or higher."
- ARRL V3, §19.1.1, PDF p.381: the same first two sentences ("The EFHW requires a counterpoise …
  without a counterpoise wire."). **It does not include** the "few feet of wire" or "feed point
  elevated" sentences.
- ARRL V3, §19.4 "Ultralight Antenna Systems" (contributed by KT5X), PDF p.403: "The impedance at the
  end of an EFHW is high so there is very low RF current. The RF voltage is high and will couple to
  the ground which will affect the impedance and possible ground losses. Nevertheless, this
  eliminates the need for a set of ground radials. The operator, radio, and headphones, or a short
  piece of wire connected to the radio or tuner enclosure are usually sufficient to serve as a type
  of counterpoise." *Conditions:* QRP SOTA, feed at the radio.
- ARRL V2, §11.1.4 "Zepp Antenna", PDF p.417: "Since the feed line is connected at a
  low-current/high-voltage point on the antenna, the feed point impedance is quite high and often
  in the neighborhood of 3000-5000 Ω." *Conditions:* end-fed Zepp with parallel-wire feed; not
  measured. PDF p.418: "End-fed antennas include the feed line’s common-mode path as part of the
  antenna system."
- ARRL V3, §19.1.1 "End-Fed Random Wire", PDF p.382: "One-quarter and one-half-wavelength will present
  the extreme values of impedance of around 35 and 2,500 Ω so they are avoided."
- AA5TB: "Either use a "counterpoise" at least 0.05 wave lengths long (ft = 49.2/MHz, m = 15/MHz)
  or connect the side opposite the antenna to the system ground (return). … There is no advantage to
  making the "counterpoise" a magical 1/4 wave length long." Also: "The most current will flow into
  the counterpoise when it is itself 1/2 wave length long or in someway resonant at the same
  frequency as the antenna." *Conditions:* a parallel-tuned, link-coupled coupler first adjusted to
  1:1 against a resistor (e.g. "10:1, 5000 ohms"); QRP portable. OPERATOR REPORT.
- W8JI printout, PDF p.61: "Current flowing into the antenna's end must be equaled at that same point
  by the same amount of current flowing into a ground or counterpoise of some type." PDF p.62: "The
  end impedance ranges from a few hundred to several thousand ohms, depending on conductor diameter."
  PDF p.228: EZNEC, 7.08 MHz, 100 W, "Impedance = 3300 - J 66.09 ohms", with a 5 ft counterpoise 4 ft
  high (an inverted-L with a 20 ft vertical and a 46.5 ft top at 24 ft). PDF p.230: "Over perfect
  ground the antenna end-impedance almost doubles from that over average ground. Over lossy ground,
  especially when the antenna is low in height, feed resistance decreases even more." From his
  list on the same page: "need to keep the antenna clear of lossy media including the earth" and
  "should use the largest counterpoise that can be reasonably implemented, but avoid small
  counterpoise systems that have wires significantly longer than 1/4 wl". PDF p.231: "I've found
  connecting a counterpoise to earth, say a ground rod, actually reduces antenna efficiency."
  MODELLED for the impedances; OPERATOR REPORT for the last sentence.
- Laport, PDF p.62, printed p.52 (MF counterpoise): "It should have sufficient capacitance to have a
  relatively low reactance at the working frequency so as to minimize counterpoise potentials with
  respect to ground."
- RSGB RCH 9th ed., §15 "End-fed wire antennas", PDF p.506, printed p.15.2: "For an end-fed antenna to
  operate efficiently a good RF earth is required. The resistance of this connection is in series
  with the radiation resistance of the antenna". *Conditions:* random-length wire at the ATU; not
  an EFHW.
- Orr RAAH, PDF p.102, printed p.100, on the W6SAI gamma-loop vertical half-wave: "the usual ground
  plane radials are not required, provided the vertical dipole is mounted above the ground level."
  PDF p.103, printed p.101: the feed "must isolate the outside braid of the coaxial line from the
  influence of the antenna field." UNSOURCED.
- K9YC: "the size of the counterpoise must be a significant fraction of a quarter wave (or larger) so
  that it can "sink" the antenna current." (Said of VHF hand-helds.)
- MyAntennas: "An EFHW antenna does NOT need a counterpoise. … bench tests show no change in VSWR with
  or without a “counterpoise” wire." VENDOR.

**Disagreements.** The required length runs from "a few feet" (ARRL), through 0.05 λ (AA5TB) and "a
significant fraction of a quarter wave" (K9YC, VHF), to "the largest … reasonably implemented" with
single wires kept under λ/4 (W8JI), to none (vendor). The conditions differ:

- AA5TB's feed is a tuned, link-coupled coupler.
- ARRL's figure depends on feed height.
- K9YC is describing a VHF hand-held.
- The vendor is describing a home station with the shield bonded at the entry.

**Still for the modelling phase.** The return-current split between counterpoise and shield, and the
loss it carries, for the owner's geometries (Q-B1, Q-B6).

### Q-B2. Transformer loss: a documented absence

**Answer.** The corpus holds **no measured insertion loss or efficiency for a 49:1, 56:1 or 64:1 EFHW
transformer.** What it does hold:

- The ARRL describes a 49:1 design with power ratings ("up to 1 kW" on one 2.4-inch #43 core) and
  no loss figure.
- Every ratio Sevick 2003 treats is 1:16 or below. A ratio census of his text finds nothing above
  16:1.
- W8JI's printout says his measured EFHW matching data was withdrawn.
- ARRL V2 points to Owen Duffy VK1OD's 8:1 autotransformer article on owenduffy.net. That article
  is not in the corpus. It was not pulled, because this task may write no file other than this one.
  It is the next web pull.
- The vendor's "unmatched average loss of less than 0.6 dB" over 3.5–30 MHz remains the only
  figure (VENDOR).

**Quotations**

- ARRL V2, §11.1.4, PDF p.418: "Owen Duffy, VK1OD, presents an 8:1 autotransformer in his article
  “Small efficient matching transformer for an EFHW” at owenduffy.net."
- ARRL V3, §24 "Project: 49:1 End-Fed Matching Transformer", PDF p.797–798: "Transformers with a 6:1
  (36:1 impedance ratio) and 8:1 (64:1 impedance ratio) are also used. … A type #43 core (2.4-inch
  OD, Fair-Rite 5943003801) is used for power levels up to 1 kW." No loss figure. UNSOURCED rating.
- ARRL V2, §12.1.2, PDF p.529: "A 49:1 impedance transformer (7:1 turns ratio) as shown in Figure 12.6
  is a popular choice, although ratios from 9:1 to 64:1 may work acceptably."
- Sevick 2003, PDF p.7 (preface): "information on TLTs with ratios greater than 1:4; in particular,
  1:9, 1:12, and 1:16 are presented." The highest ratio in the book's text is 16:1 (searches B2-08
  to B2-11 and the census).
- W8JI printout, PDF p.231: "Some of my earlier 2005 measured data disagrees with more recent
  measurements I've made, so I've pulled the data until I have more components to test." The same
  page: "If anyone has any other matching systems that are commonly used or recommended, send me one
  and I'll measure it in my lab and post the data here."
- MyAntennas 4010 page: "Optimized for 3.5–30 MHz with an unmatched average loss of less than 0.6 dB".
  VENDOR.

**Searches that establish the absence.** IDs B2-01 to B2-16 in Part 3. In
`research/.sourceindex.txt`, fixed-string counts were 49:1 15, 1:49 7, 64:1 12, 1:64 6, 56:1 15,
1:56 44 (most of them timestamps), and every ratio context with "loss", "efficien", "dB",
"insertion" or "heat" within about 150 characters was printed. **None** carries a loss figure; the
non-timestamp contexts are vendor listings and blog prose (Part 3, ad hoc searches).

### Q-B3. The high-voltage ends

**Answer.** The ARRL rules are as follows:

- Both ends of an EFHW are high-voltage points; keep them clear of branches and leaves, and out of
  reach.
- Make the feed-end high-voltage point inaccessible to people and pets.
- Insulate a counterpoise's free end.
- Do not wrap the wire round a carbon or metal pole, because it detunes.
- At high power, conductive or woven support lines at wire ends can melt.
- Limiting power to 100 W is "prudent" for a portable EFHW. This is in V3 §19.1.1, not §19.4.

ARRL V4 Ch. 26 gives a NEC-5 exposure analysis for a directly fed end-fed wire at 100 W. W8JI's EZNEC
printout gives the feed voltage: 575 V at 100 W at resonance, and 925 V 5 % off resonance. This is in
line with the mandate's derived 530–600 V. **No source gives a dB cost for an end near foliage or
soil;** the books give only keep-clear advice. That confirms the levers-L10 finding.

**Quotations**

- ARRL V2, §12.1.2, PDF p.529: "Both ends of the antenna will be high voltage points and should be
  kept clear of tree branches and leaves, and away from where they can be touched accidentally."
  ARRL V3 §19.1.1, PDF p.381, has the same sentence.
- ARRL V3, §19.1.1, PDF p.381: "High voltage is present at the ends of any resonant wire antenna.
  Because the EFHW is often installed with its feed point (one end of the antenna) near ground, the
  high-voltage point should be made inaccessible to curious people and pets. Limiting power to 100 W
  or less is also prudent when using an EFHW in a portable or temporary station."
- ARRL V3, §19.4, PDF p.403: "At higher power levels, an EFHW often generates enough common-mode RF
  current on the feed line or equipment to cause problems, but not at the low power levels generally
  used for SOTA activations."
- ARRL V3, §19.5, PDF p.408: "Do not allow antenna wire to wrap around a conductive carbon fiber or
  metal pole. The additional capacitance to ground will detune the antenna."
- ARRL V4, Ch. 25, PDF p.23: "Use of high power approaching and up to the US legal limit of 1500 W may
  cause sufficient leakage current to melt woven or monofilament line directly connected to a wire
  loop at the end of a dipole or similar antenna."
- ARRL V4, Ch. 26 sidebar "Analysis of an End-Fed Wire Antenna", PDF p.100: "In every case, however,
  the occupational compliance distance from the feed point on the tuner was a substantial distance,
  the greatest being 1.4 meters (4.6 feet) on both the 80- and 30-meter bands and the smallest being
  0.3 meters (1 foot) on the 40-meter band." *Conditions:* 20 m wire fed at a second-floor autotuner,
  100 W at 100 % duty, NEC-5; on 40 m the wire is about λ/2. MODELLED.
- W8JI printout, PDF p.228: "Source 1 Voltage = 574.6 V … Impedance = 3300 - J 66.09 ohms, Power = 100
  watts". PDF p.230: "With the non-resonant antenna, we have increased electric fields around the
  feedpoint. Voltage is 925v instead of 575 volts." MODELLED (EZNEC, 7 MHz).

**Still for the modelling phase.** The soil and foliage proximity cost at the ends stays a
measurement question, as the mandate already states.

### Q-B5. Harmonic patterns and band changes

**Answer.** The books describe harmonic patterns qualitatively and give no EFHW harmonic pattern
figure in their text:

- A monopole on its harmonics stays omnidirectional, but its elevation pattern breaks into lobes.
  At 3f a null develops near 20° (ARRL V1).
- For any wire with more than one current maximum, the feed position shapes the pattern (ARRL V2).
- A vertical should not exceed about 3/4 λ at the highest band if low angles are wanted (ARRL V2).
  That bears directly on a vertical EFHW used on its harmonics.
- For the inverted-L EFHW, the vertical leg gives the low angles and the horizontal leg the high
  angles (ARRL V3 §19.4).

For coil-loaded verticals, the books treat a band change as re-tapping or swapping the coil.

**Quotations**

- ARRL V1, §2.2.4 "Directivity for Harmonic Operation", PDF p.106: "A vertical monopole operated on
  its harmonics will remain omnidirectional in azimuth, but the elevation pattern will break up into
  multiple lobes and nulls. … As the operating frequency is raised to 3f, a null will develop at
  about 20 degrees elevation with a wide major lobe just above 45 degrees and a minor lobe at the
  horizon." (Perfect ground plane.)
- ARRL V2, §12.4.1, PDF p.579: "A vertical antenna should not be longer than about 3⁄4 λ at the highest
  frequency to be used, however, if low-angle radiation is wanted."
- ARRL V2, §6.1.3, PDF p.23: "for antennas with more than one current maximum (typically 1 λ or
  longer), the position of the feed point will alter the current distribution on the antenna and
  that will affect the antenna’s radiation pattern. In such cases, modeling will help determine the
  best place to feed the antenna."
- ARRL V3, §19.4, PDF p.403: "There are advantages to deploying the EFHW antenna wire as an
  inverted-L. Low-angle radiation for DX will come from the vertical leg and high-angle radiation for
  regional coverage will come from the horizontal leg." Same page: "A 40-meter EFHW is about 67 feet
  long which is two half-waves on 20 meters, three on 15 meters, and four on 10 meters. It will not
  be perfectly resonant on all four bands, but close enough to be used if a tuner is available."
- ARRL V2, §12.1.2, PDF p.529: "an EFHW for 80 meters will also be useable on 40, 20, 15, and 10
  meters, as well as 30, 17, and 12 meters with a somewhat higher SWR."
- DeMaw, *Compendium* V2, PDF p.64, printed p.55 (OCR, reassembled from column fragments): the 160 m 5/8 λ inverted-L on harmonics "has gain
  and good directivity on the higher harmonics" (12 m reports with W6SAI). OPERATOR REPORT.
- Parker (2016), PDF p.29: "You may need to reset coil tap positions when changing frequency,
  especially within the lower HF bands. Having a loading coil on each side of the dipole makes this
  process fiddlier than with a vertical antenna with only one coil."
- ARRL V3, PDF p.490 (maritime chapter): multiband verticals "come in many forms: multiple traps,
  replaceable upper sections, interchangeable loading coils for each band or motorized tuning of a
  loading coil."
- Orr RAAH, PDF p.102, printed p.100: "The taps on the loading coil are set for low SWR at 3.5 MHz and
  3.8 MHz".

**Still for the modelling phase.** The window gains on 20/15/10 m for the Q-B4a geometries, and the
minutes per band change (a field measurement).

### Q-B6. Choke placement and common mode on an end-fed feedline

**Answer.** The ARRL rule is confirmed verbatim. With the shield as the return, do not choke at the
feed point. Put the choke 10 ft or more down the line, or where the line reaches the ground for an
elevated feed. With a counterpoise wire supplying the return, an isolating transformer can decouple
the line. W8JI states the circuit law behind the rule: a feed-point choke does not remove the return
current, it raises the voltage until the current flows somewhere. Reynolds *measured* what happens
when the coax is the only lower half: a 5/8 λ whip on bare coax became a dipole, with its pattern
lifted and "almost total lack of correspondence" with theory (VHF). The vendor's customer reviews
report RF in the shack cured by coiling the feedline (OPERATOR REPORT).

**Quotations**

- ARRL V2, §12.1.2, PDF p.530 (confirms the mandate): "If it is necessary to reduce common-mode RF
  current on the feed line, a choke balun or “line isolator” can be added 10 feet or more from the
  feed point, or where the feed line reaches ground level if the feed point is elevated." V3 §19.1.1,
  PDF p.381, has the same sentence. V2, PDF p.527: "Feed lines to an end-fed antenna almost always carry
  common-mode current because they are connected at one end and not the middle." The same page:
  "any radiation from a feed line is not “lost” energy and is not necessarily harmful."
- ARRL V3, §24.6.2 "Asymmetrical Routing of the Feed Line", PDF p.830 (confirms the mandate):
  "Common-mode current is guaranteed to flow on the feed line because one conductor of the feed line
  is not attached directly to the antenna. The feed line’s common-mode path, whether on both
  conductors of a parallel-conductor feed line or on the outer shield of coax, is part of the
  antenna. EFHW designs that depend on this common-mode path as part of the radiating element will
  not work properly if a choke is placed on the feed line at the antenna. Some EFHW designs replace
  the common-mode path with an extra counterpoise wire which is simply the “missing” part of the
  antenna, allowing an isolation transformer to decouple the feed line from the antenna current."
- W8JI printout, PDF p.61: "If we add chokes at the feedpoint, voltage across the choking device
  increases until the same end-current flows."
- W8JI GP page: "imagine what happens with an end-fed antenna (even a 1/2 wave antenna) and NO
  radials! In that case all of the antenna current flows over the feed line shield!"
- Reynolds, *Compendium* V1, p.103: with a 5/8 λ whip on coax and no ground plane, "What we have now
  is actually a dipole; the upper element is the 5/8-wave whip, and the lower element is the outer
  conductor of the coaxial cable". He also writes: "in the case of the whip with one wavelength of
  coaxial line below, maximum radiation intensity occurs at an angle of about 25 degrees above the
  horizon, and drops 6 dB below that level in the desired direction". MEASURED, 2 m.
- MyAntennas 4010 page, customer review: "Had lots of RF getting into shack until I made a few loops
  of the feedline." OPERATOR REPORT.

**Still for the modelling phase.** The common-mode current, the choke dissipation and the voltage at
the choke position with the coax modelled (mandate Q-B6). No book gives these numbers.

### Q-C4. DeMaw's A/B, other comparisons, and a weighting rule

**DeMaw in full** (*Compendium* V2, PDF p.63, printed p.54, OCR):

- Set-up: "I erected a 1/4-wave sloping wire (45° pitch) for 40 meters. It was worked against 20
  on-ground radials and matched by means of a broadband transformer to a 50-Ω feed line. I then
  constructed a 5/8-wave sloping antenna with a matching/loading coil. It was used also with 20
  on-ground radials."
- Switching and detuning: "The antenna switch also controlled remote relays that selected inductors
  which detuned the unused antenna when the tests were made."
- Stateside results: "State-side signals received at my Michigan QTH averaged 3-6 dB louder with
  the 5/8-wave antenna, but there were certain times when some signals were equal to or louder …
  while using the 1/4-wave antenna. Antenna comparisons during transmit yielded similar overall
  results."
- DX results: "The story is somewhat different for DX operation. The 1/4-wave radiator had the edge
  75% of the time. The difference in signal reports was on the order of one S unit, favoring the
  1/4-wave antenna. However, there were times when the 5/8-wave radiator was approximately one S
  unit better … The time of day and propagation conditions at that time caused the change in
  antenna effectiveness."

*Conditions:* 40 m (frequency within the band not stated); both antennas sloping wires, but **the
45° pitch is stated only for the λ/4**; 20 on-ground radials each; switched and detuned; S-meter
and signal reports; duration and number of observations not stated. OPERATOR REPORT.

**Other comparisons in the corpus**

- Reynolds, *Compendium* V1, pp.103–104: instrumented range patterns at 2 m. The 1/4 and 5/8 λ were
  equal on a λ/2 ground plane (MEASURED). On a hand-held, "the radiation intensity toward the horizon
  is less for the 5/8-wave whip (about 2 dB) than for the 1/2-wave whip, as predicted" (MEASURED,
  p.104).
- K. Stuart W3VVN, "The Half-Wave Handie Antenna", *Compendium* V2, PDF p.137 (printed p.130,
  inferred from PDF p.136 = p.129; OCR, reassembled from column fragments): "in tests of this antenna, a 1/4-λ whip and a 5/8-λ whip, this
  antenna ‘‘whipped’’ them all." VHF hand-held. OPERATOR REPORT.
- DeMaw, PDF p.63, printed p.54, on 160 m: "I receive better signal-strength reports than I did from
  the 1/4- and 3/8-wave inverted-L antennas." Sequential, not switched. OPERATOR REPORT.
- AA5TB: "When I perform A/B comparisons of this antenna against a similarly orientated, center fed
  through a balun, dipole and I can detect no differences." EFHW against dipole, QRP. OPERATOR REPORT.
- MyAntennas 4010 page, customer review: "2-3 s units above my ground mounted vertical." VENDOR page,
  OPERATOR REPORT, no conditions.

**Proposed rule for weighing an operator A/B against a model.** An operator A/B is evidence about
one installation, one path mix and one time window. The document should cite it with those
conditions and never convert it into a gain figure. It counts *against* a model only when all of
the following hold:

1. The model reproduces the stated geometry: radiator shape, pitch, ground system, matching and
   the detuning of the idle antenna (#10).
2. The model is scored in the elevation window the paths actually used.
3. The model predicts a difference of the opposite sign that is larger than the report's
   resolution. One S unit is nominally 6 dB but uncalibrated, so differences under about one S unit
   are below resolution.

When the report agrees in sign with the model's window gains for that path mix, cite it as
*consistent with* the model, not as confirmation. When the comparison was not switched and
simultaneous, or the idle antenna was not detuned, it is anecdote and carries no weight against a
model. An instrumented measurement such as Reynolds's ranks above both, but only at its own
frequency and ground (#11). On this rule, DeMaw's split (5/8 λ ahead stateside, λ/4 ahead on DX by
about one S unit) is consistent with a raised high-angle lobe. It cannot test a sub-dB modelled
difference.

### 10. Reynolds K7DBA, "The 5/8-Wavelength Antenna Mystique"

**Found.** Calibre (`fts_search '"The 5/8 Wavelength Antenna Mystique"'`) returned *The ARRL
Antenna Compendium, Volume 1* (id 37287), which holds the article, and Volume 2 (id 37289), which
cites it. The article is at Compendium V1 pp.101–106 (PDF pages = printed pages). The copy read was
a scratch copy of that one PDF. Its conclusions:

- p.101: "many amateurs have the misconception that there must be something mysterious and superior
  about this particular length. … I will point out its desirable properties, as well as certain
  applications in which it is not only undesirable, but can considerably degrade the performance of a
  communications system."
- p.101, on the current: "the magnitude of the current does not go to zero at the point 1/2
  wavelength down from the top, but has a minimum value a little less than 1/2 wavelength down. The
  smaller the diameter of the antenna, the lower is this current minimum … if the antenna consists of
  a uniform cylindrical wire whose radius is 0.0001 wavelength, the current minimum is about 20% of
  the maximum value. For a radius of 0.01 wavelength, the minimum current is nearly 50% of the maximum
  value." The base current under the sinusoidal assumption is "0.707 Im". MODELLED (moment methods,
  his refs 3–4, with Morita's measurements cited as agreeing).
- p.102: the two conditions for the 3 dB (quoted under item 2), and "These requirements are not
  satisfied in the five common installations of 5/8-wave monopoles described below, with the result
  that the signal level radiated toward the horizon can be much less than the theoretical value."
- p.103: the λ/2 ground-plane result ("the 3-dB gain factor has been entirely lost"), and: "The
  substitution of four 1/4-wave radials for the solid metal ground plane can be expected to give
  substantially the same performance. It might be a little more degraded by the fact that the four
  radials cannot intercept all of the antenna current flowing out from the outer conductor of the
  coaxial cable".
- p.104: "the famous 3-dB gain of a 5/8-wave monopole over a 1/4-wave monopole cannot be claimed" (car
  top).
- p.105, "Where 5/8-Wavelength Pays Off": "There is one application, however, for which there is no
  controversy. This is the 1-1/4-wave center-driven dipole … Such an antenna can and does deliver the
  3-dB gain figure over a center driven 1/2-wave dipole. … No infinite ground plane is needed".
- p.105, on impedance: the 50 Ω / −j50 to −j150 passage (Q-A1). On SWR: "Lack of reflected power
  indicates only that the antenna input impedance has been matched to the impedance of the coaxial
  line. It does not tell how the radiated power is distributed in space."

*Conditions throughout:* VHF/UHF whips, finite metal ground planes, hand-helds and vehicles;
patterns measured on a University of Washington range. Not HF over soil.

---

## Part 3. Searches run

**Tools.** `tools/bookgrep.py` over `research/booktext/pages/` (116 page files from the 115 PDFs in
`research/sources/books/`). Every pattern is a case-insensitive regex, and every pattern in a row
must match the same page. The book filter is a regex on the file name; "Volume 2" also matches
*Compendium Volume 2*, and the "Where" column shows which books matched. A row lists at most the
first 40 lines of hits per query, and the "Where" column counts only those lines.
**Caveat that changed the method:** the ARRL 25th edition writes fractions with U+2044 (`5⁄8`), so
rows A1-07, A1-08, A1-15 and Q2-15 (`5/8` in ARRL volumes) under-report. They were re-run with `5⁄8`
(ad hoc table).

**Books with no usable text layer.** `Jones Antenna handbook (Fra (z- - Unknown)` (66 pages, empty)
and `file___D__New%20Downloads_Ham_A - Casey` (3 pages, empty). Several others hold under 5 kB of
text (single-page notes and figure-only PDFs). None of the ten questions depended on them. The Jones
handbook is the only one plausibly relevant to the 5/8 λ, and it could not be searched.

### Scripted searches (runner `book-research/run.sh`, queries `q1–q6.tsv`, scratch)

Runner, query files and raw outputs (`r1–r6.txt`) are in the session scratchpad,
`/tmp/claude-1000/-home-stephen-Downloads-portvert/6ab42667-b928-4085-ae96-7a0fe3c7c8af/scratchpad/book-research/`.
That folder is not kept; this table is the record.

| ID | Pattern(s) (case-insensitive regex; all must match one page) | Book filter | Page hits | Where (first 40 lines shown) |
|---|---|---|---|---|
| A1-01 | `5/8` AND `ohm` | `Compendium` | 7 | Compendium V2 7 |
| A1-02 | `approximately 16` | `Compendium` | 0 | — |
| A1-03 | `DeMaw\|W1FB` | `Compendium` | 6 | Compendium V2 6 |
| A1-04 | `5/8` AND `input resistance\|impedance` | `Warnick` | 6 | Warnick 6 |
| A1-05 | `5/8` AND `stub\|shunt` | `Warnick` | 4 | Warnick 4 |
| A1-06 | `5/8` AND `match\|coil\|impedance` | `Volume 2` | 16 | Compendium V2 14; ARRL AB V2 2 |
| A1-07 | `5/8` | `Volume 1` | 1 | ARRL AB V1 1 |
| A1-08 | `5/8` | `Volume 3` | 5 | ARRL AB V3 5 |
| A1-09 | `5/8` | `RSGB Radio Communication` | 10 | RSGB RCH 10 |
| A1-10 | `5/8` | `Radio Amateur Antenna Handb` | 4 | Orr RAAH 4 |
| A1-11 | `5/8\|0\.625\|225°\|225 deg` | `Radio Antenna Engineering` | 9 | Laport 9 |
| A1-12 | `five-eighths\|five eighths\|5/8[- ]?wave` AND `impedance\|ohm\|Ω` | `all books` | 18 | Orr&Cowan 3; Compendium V2 2; Parker 2; Warnick 2; ARRL AB V1 1 |
| A1-13 | `0\.625 ?λ\|0\.625 ?wave\|0\.625-wave` | `all books` | 2 | ARRL AB V3 1; Laport 1 |
| A1-14 | `5/8` | `Small Antennas` | 1 | Modern Small Antennas - Kyoh 1 |
| A1-15 | `5/8` | `Volume 4` | 0 | — |
| Q2-01 | `antifading\|anti-fading` | `Radio Antenna Engineering` | 8 | Laport 8 |
| Q2-02 | `225 degrees\|225°` AND `field` | `Radio Antenna Engineering` | 2 | Laport 2 |
| Q2-03 | `optimum height\|optimum-height` | `Radio Antenna Engineering` | 4 | Laport 4 |
| Q2-04 | `may not always be realised\|not always be realised\|not always be realized` | `RSGB Radio Communication` | 1 | RSGB RCH 1 |
| Q2-05 | `16\.49\|16\.50` | `RSGB Radio Communication` | 1 | RSGB RCH 1 |
| Q2-06 | `Five-eighths\|5/8λ` AND `gain` | `RSGB Radio Communication` | 7 | RSGB RCH 7 |
| Q2-07 | `3 dB\|3-dB\|3 decibel` | `Radio Amateur Antenna Handb` | 16 | Orr RAAH 16 |
| Q2-08 | `5/8[- ]?wave\|five-eighths\|5/8λ\|5/8 wavelength` AND `3 ?dB\|3-dB` | `all books` | 12 | RSGB RCH 5; Orr RAAH 3; ARRL AB V1 1; Hill 1; RSGB TT 1 |
| Q2-09 | `5/8[- ]?wave\|five-eighths\|5/8λ\|5/8 wavelength` AND `measured\|measurement` | `all books` | 9 | Compendium V2 2; RSGB RCH 2; Orr RAAH 2; Laport 1; Orr&Cowan 1 |
| Q2-10 | `five-eighths\|5/8` | `Technical Topics` | 2 | RSGB TT 2 |
| Q2-11 | `5/8\|five-eighths\|FIVE-EIGHTHS` | `Simple Low-Cost` | 6 | Orr&Cowan 6 |
| Q2-12 | `Mystique\|Reynolds` | `Compendium` | 1 | Compendium V2 1 |
| Q2-13 | `Mystique` | `all books` | 2 | Compendium V2 1; W8JI site printout 1 |
| Q2-14 | `Ballantine` | `all books` | 15 | Laport 7; Handbook of Antenna Design,  3; Reflections III 3; The Art and Science of Ultra 2 |
| Q2-15 | `5/8\|five-eighths` | `Volume 2 - Basic` | 5 | ARRL AB V2 5 |
| A6-01 | `3\.2\.1` | `Volume 1, The` | 1 | ARRL AB V1 1 |
| A6-02 | `taller than\|longer than λ/4\|longer than a quarter` AND `voltage` | `Volume 1, The` | 2 | ARRL AB V1 2 |
| A6-03 | `high voltage\|high RF voltage` AND `base` | `Volume 1, The` | 6 | ARRL AB V1 6 |
| A6-04 | `base` AND `coil\|loading coil` AND `burn\|touch\|shock\|contact` | `all books` | 84 | RSGB RCH 11; Compendium V2 4; ARRL Guide to Antenna Tuners 3; More-Wire-Antenna-Classics - 3; RSGB TT 3 |
| A6-05 | `RF burn` | `all books` | 29 | W8JI site printout 3; RSGB RCH 3; US Navy Training Course - El 3; A Fun Magnetic Loop Antenna  2; ARRL AB V1 2 |
| A6-06 | `RF burn\|burns` | `Volume [1-4], The\|Volume 2 - Basic` | 6 | ARRL AB V1 2; ARRL AB V2 2; ARRL AB V3 2 |
| A6-07 | `vertical` AND `(high\|dangerous) voltage` AND `base` AND `(fence\|protect\|children\|people)` | `all books` | 5 | Warnick 2; ARRL AB V1 1; RSGB TT 1; Orr RAAH 1 |
| A6-08 | `potential` AND `base` | `Radio Antenna Engineering` | 20 | Laport 20 |
| B1-01 | `12\.1\.2` | `Volume 2 - Basic` | 1 | ARRL AB V2 1 |
| B1-02 | `11\.1\.4` | `Volume 2 - Basic` | 1 | ARRL AB V2 1 |
| B1-03 | `counterpoise` AND `end[- ]?fed` | `Volume 2 - Basic` | 2 | ARRL AB V2 2 |
| B1-04 | `Zepp` AND `(3\|5) ?k\|kΩ\|kilohm\|ohms` | `Volume 2 - Basic` | 0 | — |
| B1-05 | `19\.1\.1\|19\.4` | `Volume 3, The` | 4 | ARRL AB V3 4 |
| B1-06 | `counterpoise` AND `end[- ]?fed\|EFHW` | `Volume 3, The` | 4 | ARRL AB V3 4 |
| B1-07 | `24\.6\.2` | `Volume 3, The` | 1 | ARRL AB V3 1 |
| B1-08 | `EFHW` | `all books` | 20 | ARRL AB V3 11; ARRL AB V2 6; W8JI site printout 3 |
| B1-09 | `end[- ]?fed\|Zepp` | `RSGB Radio Communication` | 10 | RSGB RCH 10 |
| B1-10 | `end[- ]?fed\|Zepp\|counterpoise` | `Radio Amateur Antenna Handb` | 7 | Orr RAAH 7 |
| B1-11 | `end[- ]?fed half[- ]?wave` AND `counterpoise` | `all books` | 9 | W8JI site printout 3; ARRL AB V3 2; Parker 2; ARRL AB V2 1; Hill 1 |
| B1-12 | `end[- ]?fed` AND `counterpoise\|half[- ]?wave` | `Warnick` | 1 | Warnick 1 |
| B1-13 | `end[- ]?fed\|EFHW` | `Volume 1, The` | 1 | ARRL AB V1 1 |
| B1-14 | `end[- ]?fed\|EFHW` | `Volume 4, The` | 2 | ARRL AB V4 2 |
| B1-15 | `end[- ]?fed\|Zepp\|Fuchs` | `Technical Topics` | 27 | RSGB TT 27 |
| B1-16 | `Fuchs` | `all books` | 4 | Mutual Coupling Between Ante 2; MCGraw-Hill Osborne Antenna  1; Laport 1 |
| B1-17 | `0\.05 ?λ\|0\.05 ?wavelength\|0\.05λ` AND `counterpoise` | `all books` | 0 | — |
| B2-01 | `49 ?: ?1\|1 ?: ?49` | `all books` | 11 | W8JI site printout 5; ARRL AB V2 2; ARRL AB V3 2; Small Antenna Handbook - 4_8 1; The Art and Science of Ultra 1 |
| B2-02 | `64 ?: ?1\|1 ?: ?64` | `all books` | 9 | ARRL AB V2 2; ARRL Guide to Antenna Tuners 2; RSGB TT 2; ARRL AB V3 1; ST-940 Reference Manual - Ca 1 |
| B2-03 | `56 ?: ?1\|1 ?: ?56` | `all books` | 78 | Handbook of Reflector Antenn 24; W8JI site printout 15; Antennas - Rigorous Methods  1 |
| B2-04 | `7 ?: ?1 turns\|turns ratio of 7\|7:1 turns` | `all books` | 4 | ARRL AB V2 2; ARRL AB V3 2 |
| B2-05 | `8 ?: ?1 (turns\|auto)\|turns ratio of 8` | `all books` | 1 | ARRL AB V2 1 |
| B2-06 | `EFHW\|end[- ]?fed half` AND `loss` | `all books` | 12 | ARRL AB V3 5; ARRL AB V2 2; W8JI site printout 2; Parker 2; Hill 1 |
| B2-07 | `EFHW\|end[- ]?fed half` AND `transformer\|unun\|autotransformer` AND `(insertion loss\|efficiency\|dB)` | `all books` | 3 | Parker 2; ARRL AB V2 1 |
| B2-08 | `insertion loss\|efficienc` | `sevick` | 41 | Sevick 2003 38 |
| B2-09 | `end[- ]?fed\|half[- ]?wave\|high[- ]impedance` | `sevick` | 39 | Sevick 2003 38 |
| B2-10 | `1:16\|16:1\|1:9\|9:1\|1:12\|12:1` | `sevick` | 30 | Sevick 2003 30 |
| B2-11 | `ratio` AND `(25\|36\|49\|64)` | `sevick` | 64 | Sevick 2003 38 |
| B2-12 | `FT-?240` AND `(43\|loss\|EFHW\|end)` | `all books` | 4 | Compendium V2 1; ARRL Guide to Antenna Tuners 1; ARRL's Small Antennas for Sm 1; The Underestimated Magnetic  1 |
| B2-13 | `Duffy\|VK1OD\|owenduffy` | `all books` | 12 | ARRL AB V2 2; ARRL AB V3 2; Mutual Coupling Between Ante 2; Phased Array Antenna Handboo 2; Amateur Radio Contesting for 1 |
| B2-14 | `unun` AND `(loss\|efficien\|heat\|temperature)` | `all books` | 73 | Sevick 2003 20; ARRL Guide to Antenna Tuners 7; Hill 5; ARRL AB V3 3; ARRL AB V2 1 |
| B2-15 | `temperature rise` AND `(transformer\|unun\|balun\|core)` | `all books` | 7 | ARRL AB V3 2; RSGB RCH 2; Sevick 2003 2; RSGB TT 1 |
| B2-16 | `24\.33\|Figure 24\.33\|36:1\|1:36` | `Volume 3, The` | 1 | ARRL AB V3 1 |
| B3-01 | `EFHW\|end[- ]?fed` AND `insulator` | `all books` | 37 | Parker 7; Orr&Cowan 5; RSGB RCH 4; RSGB TT 3; Simple and Fun Antennas for  3 |
| B3-02 | `EFHW\|end[- ]?fed half` AND `(foliage\|leaves\|branches\|tree)` | `all books` | 12 | ARRL AB V3 5; Parker 3; ARRL AB V2 2; ARRL AB V4 1; Hill 1 |
| B3-03 | `EFHW\|end[- ]?fed half` AND `(100 W\|100 watts\|power limit\|QRP)` | `all books` | 15 | ARRL AB V3 7; Parker 4; ARRL AB V2 1; ARRL AB V4 1; W8JI site printout 1 |
| B3-04 | `conductive pole\|carbon[- ]fiber\|carbon fibre` | `Volume 3, The` | 3 | ARRL AB V3 3 |
| B3-05 | `end of (the\|a) (half[- ]wave\|dipole\|wire)` AND `(high voltage\|kV\|kilovolt\|thousand volts)` | `all books` | 4 | ARRL AB V4 1; Hill 1; US Navy Training Course - El 1; Wave Propagation Transmissio 1 |
| B3-06 | `end[- ]?fed` AND `(exposure\|compliance)` | `Volume 4, The` | 2 | ARRL AB V4 2 |
| B3-07 | `corona` AND `(wire end\|end of\|antenna end)` | `all books` | 11 | ARRL AB V1 2; MCGraw-Hill Osborne Antenna  2; ARRL AB V3 1; Compendium V2 1; Amateur Radio Operating Manu 1 |
| B5-01 | `EFHW\|end[- ]?fed half` AND `harmonic` | `all books` | 4 | ARRL AB V2 2; ARRL AB V3 1; Parker 1 |
| B5-02 | `end[- ]?fed` AND `(second\|third\|fourth) harmonic\|2nd harmonic\|harmonic(s)? (pattern\|lobe)` | `all books` | 2 | Orr&Cowan 2 |
| B5-03 | `inverted[- ]L` AND `EFHW\|end[- ]?fed` | `Volume 3, The` | 1 | ARRL AB V3 1 |
| B5-04 | `loading coil\|base coil` AND `band chang\|tap` AND `(vertical\|whip)` | `all books` | 38 | W8JI site printout 7; RSGB RCH 5; Compendium V2 4; ARRL AB V3 3; Joe Carrs Receiving Antenna  3 |
| B5-05 | `harmonic` AND `monopole\|vertical` | `Volume 1, The` | 2 | ARRL AB V1 2 |
| B5-06 | `2 ?λ\|two wavelengths\|1 ?λ\|full[- ]wave` AND `end[- ]?fed` AND `pattern` | `all books` | 8 | Parker 2; ARRL AB V2 1; Compendium V2 1; ARRL Guide to Antenna Tuners 1; MCGraw-Hill Osborne Antenna  1 |
| B6-01 | `end[- ]?fed` AND `common[- ]mode` | `all books` | 35 | W8JI site printout 18; ARRL AB V2 7; ARRL AB V3 6; ARRL AB V1 1; ARRL Guide to Antenna Tuners 1 |
| B6-02 | `EFHW` AND `choke` | `all books` | 6 | ARRL AB V3 3; ARRL AB V2 2; W8JI site printout 1 |
| B6-03 | `end[- ]?fed` AND `(line isolator\|choke balun)` | `all books` | 8 | ARRL AB V2 5; ARRL AB V3 2; ARRL AB V1 1 |
| B6-04 | `end[- ]?fed\|EFHW` | `k9yc\|K9YC\|Brown` | 0 | — |
| C4-01 | `A/B\|A-B comparison\|side-by-side\|switched between` AND `vertical` | `all books` | 12 | ARRL AB V3 2; ARRL AB V2 1; Antennas _ From Theory to Pr 1; Basic Antennas Understandin  1; Joe Carrs Receiving Antenna  1 |
| C4-02 | `5/8\|five-eighths\|5⁄8` AND `(compar\|reports\|S unit\|S-unit)` | `all books` | 34 | Compendium V2 9; More-Wire-Antenna-Classics - 5; W8JI site printout 4; RSGB RCH 3; ARRL AB V2 2 |
| C4-03 | `quarter[- ]wave\|1/4[- ]wave\|λ/4` AND `5/8\|five-eighths` AND `(louder\|stronger\|reports)` | `all books` | 2 | Compendium V2 2 |

### Ad hoc searches (run by hand, same tools)

| What | Tool and filter | Result |
|---|---|---|
| `165 ?ohm\|165 ?Ω\|165-ohm` | bookgrep, all books | 0 (the OCR renders Ω as "Q") |
| `\b165\b` | bookgrep `-b Compendium` | 6; DeMaw at PDF p.63 ("165 Q") |
| `1600` | bookgrep `-b Warnick` | 2; the 5/8 λ passage at PDF p.1790; the other is AM-band noise |
| `Figure 11\.20` | bookgrep `-b Warnick` | 1 (caption, PDF p.1794) |
| Warnick PDF pp.1786–1802 | `--page`, `pdftotext -layout`, `pdfimages -list`, rendered pp.1788–1794 | stub-length equations absent (pp.1791–1793 blank; no images) |
| `5/8` | bookgrep `-c`, all books | 162 pages in 34 books |
| `5⁄8` (U+2044) | bookgrep `-c`, then ARRL V1–V4 | 18 pages; 17 in ARRL V2–V4. None in V1. Relevant: V2 PDF p.451, p.579; V3 PDF p.217, p.218, p.220, p.223, p.250 |
| `Table 2\.3`; `2\.2\.4`; `8\.14`; `5\.14`; `Giso\|Table 2\.3\|Gain of Lossless\|Vertical Antennas of` | bookgrep `-b 'Volume 1'` | Table 2.3 cited on PDF p.105; `8\.14` 0 (the table is an image); `5\.14` 3 (irrelevant) |
| Table 2.3 image | `pdfimages -f 105 -l 105` on ARRL V1 | image read: 5/8 → 8.14 dBi, R_r 62.9 Ω; 1/4 → 5.14 dBi, 36.8 Ω; 1/2 → 6.88 dBi, 99.5 Ω |
| `K7DBA` | bookgrep, all books, `-C 4` | 2; *Reflections III* PDF p.234 and ref. 119 (PDF p.419), which spells it "Mistique" |
| `Mystique\|Reynolds` | bookgrep `-b Compendium` | 1; *Compendium* V2 PDF p.137 (W3VVN cites Vol 1 pp.101–106) |
| `Mystique` | bookgrep, all | 2 (the above; W8JI printout "mystique" in prose) |
| `Ballantine` | bookgrep, all (Q2-14) | 15; Laport, *Reflections III*, Rudge |
| `RF burns exists` | bookgrep `-b Compendium`, `-C 3` | 1; Ley, PDF p.54 |
| `coil` AND `(high\|very high) (RF )?voltage` | bookgrep `-b 'Volume 3'` | 1, irrelevant (tuner coils) |
| `43[- ]?(foot\|ft)` | bookgrep `-c`, all | 19 pages; with `20 meters\|14 MHz` and `5/8\|5⁄8\|inductor\|coil`: 2 (ARRL V2 PDF p.579; Compendium V2 PDF p.128, irrelevant) |
| `reset coil tap\|Self-supporting verticals are often` | bookgrep `-b Hand-carried` | 1 (PDF p.29) |
| Sevick ratio census | regex `\b1 ?: ?N\b\|\bN ?: ?1\b` over the Sevick page file | highest ratio 16:1 (1:16); "56:1", "78:1", "44:1", "33:1" are fragments of 1.56:1, 1.78:1, 1.44:1, 1.33:1 |
| `\b(56\|78\|44\|33) ?: ?1\b\|\b1 ?: ?16\b` | bookgrep `-b sevick` | 35 pages; all 1.56:1, 1.78:1 etc. or 1:16 (none EFHW) |
| `research/.sourceindex.txt`, fixed strings | `grep -o -i -F`, counts | 49:1 15; 1:49 7; 64:1 12; 1:64 6; 56:1 15; 1:56 44; "insertion loss" 361; owenduffy 6; VK1OD 6; Reynolds 41; Mystique 4; K7DBA 4 |
| `.sourceindex.txt`, ratio within ±150 characters of `loss\|efficien\|dB\|insertion\|heat`, timestamps excluded | `grep -o -E` | **0 lines with a loss figure**; the four non-timestamp ratio contexts are vendor listings and blog prose |
| `.sourceindex.txt`, `Mystique\|K7DBA` | `grep -n` | only the *Compendium* V2 and *Reflections III* citations (twice each) and the W8JI prose |
| `research/sources/*.txt`: `end[- ]?fed\|EFHW\|counterpoise` | grep in k9yc cookbook, k9yc RFI, ka7oei JPC-12, W8JI GP page | 0; 2 (the counterpoise sentence quoted); 5 (tag index only); 5 (quoted) |
| `research/sources/` for Duffy, K1RF or GNARC files | `ls \| grep` | none: the VK1OD article and the K1RF presentation (both cited by ARRL V2) are not local |
| AA5TB page | HTML stripped to text in scratch, grep `counterpoise\|0\.05\|resistor\|ohm\|loss` | quoted in Q-B1 and Q-C4 |
| Edition pages | `--page N` for N = 1–6 on each cited book | editions as in the source table |

### Calibre

| Phrase | Command | Result |
|---|---|---|
| `"The 5/8 Wavelength Antenna Mystique"` | `calibredb --with-library /media/stephen/D/Calibre fts_search '"The 5/8 Wavelength Antenna Mystique"'` | 2 books: *Antenna Compendium Volume 1* (id 37287, PDF) and *The ARRL Antenna Compendium, Volume 2* (id 37289). The GUI was not open and the search ran |
| same phrase, with `--include-snippets --restrict-to 'id:37287'` | as above | refused for syntax ("must start with either ids: or search:"); no search ran |
| locate the hit's file | `calibredb list --search 'id:37287' -f title,formats` | one PDF; copied to scratch and read at PDF pp.101–107 (`pdftotext`, `-layout`, p.103 rendered) |

No other Calibre query was run.

### Not done, by instruction

- **No web pulls.** The task may write no file except this one, and every pull must be saved to
  `research/sources/` with a line in `_fetchlog.txt`. Two pulls are still owed: Duffy VK1OD's
  "Small efficient matching transformer for an EFHW" (cited ARRL V2 PDF p.418), and K1RF's GNARC
  presentation (cited ARRL V2 PDF p.530).
- No modelling and no new numbers.

---

## Part 4. Statements in the mandate that a quotation contradicts or qualifies

### In §1.1

1. **"the 2 kΩ end is MODELLED".** The low end of R_f also has book figures. ARRL V3 §19.1.1, PDF
   p.382: "One-quarter and one-half-wavelength will present the extreme values of impedance of around
   35 and 2,500 Ω". W8JI printout, PDF p.62: "The end impedance ranges from a few hundred to several
   thousand ohms, depending on conductor diameter." Reynolds p.105 gives "1000 to 2000 ohms" for VHF
   λ/2 whips. None of these is a measurement, so the right tag is "book value (UNSOURCED) and MODELLED"
   rather than MODELLED alone. The range itself stands.
2. **"A net loss in peak gain appears in W8JI's model only far above earth with a small counterpoise
   (4 λ up, −0.8 dB)."** This is accurate for W8JI's *modelled examples* (8.01 against 7.22 dBi).
   It overstates "only" against W8JI's own text: "In the real world the actual gain difference
   between a 1/4 wave antenna and a 5/8th wave can be anywhere from no gain or a very slight loss up
   to a maximum of 2dB gain over a 1/4 wave" (W8JI 5/8 page), and "unless … both … are mounted
   directly over very large, dense, highly conductive ground planes … they operate at a net loss"
   (same page). There is also a measured external case of the 5/8 λ losing at the horizon. It is
   against a λ/2 whip, not a λ/4, and at VHF on a hand-held: "the radiation intensity toward the
   horizon is less for the 5/8-wave whip (about 2 dB) than for the 1/2-wave whip" (Reynolds,
   *Compendium* V1 p.104). Suggested wording: "in W8JI's modelled examples".
3. **"(ii) far-field ground reflection sets the low-angle pattern of every radiator in the table"**,
   read with the §1 table's "the same return-path job as the λ/4" for the 5/8 λ. Laport (printed
   p.118) gives the ground system of a tall radiator a second job: "With high radiators of the
   antifading type, however, the ground system performs another function—that of providing a
   reflecting surface of high reflectivity for those electromagnetic fields which produce
   cancellation of high-angle radiation. Surface-reflection losses cause incomplete wave
   interference". This qualifies the statement rather than refuting it. The conditions are MF
   broadcast with 120 radials of 0.4–0.5 λ. The modelling phase (Q-A2) should test whether the 5/8 λ's
   high-angle suppression is sensitive to the radial system at the owner's scale. Neither §1.1 nor
   the persona's rule that radials do not fix far-field loss says it is.
4. **The §19.4 quotation** ("The RF voltage is high and will couple to the ground which will affect
   the impedance and possible ground losses") is verbatim and correctly located (ARRL V3 PDF p.403).
   Its context should be stated with it. It is a QRP SOTA contribution (KT5X), and its next sentence
   draws the opposite practical conclusion: "Nevertheless, this eliminates the need for a set of
   ground radials." This does not contradict §1.1's use of it, but #11 requires the conditions.
5. **"'3 dB over a quarter wave' is lossless over infinite perfect ground"** is confirmed. Reynolds
   adds a condition §1.1 omits, that the observer must also be on the plane: "2) The observer is on
   the ground plane when measuring the maximum radiated field" (*Compendium* V1 p.102). For
   completeness, one source disputes the premise: TT/VK2BBF (RSGB TT PDF p.42, OCR) claims the 3 dB
   holds "whether elevated or not". That claim is out of regime and contradicted by the measured
   Reynolds patterns, so §1.1 stands.

### Elsewhere in the mandate

6. **Q-B3, "Vol 3 §19.1.1 and §19.4, which also says 'Limiting power to 100 W or less is also
   prudent'".** The sentence is in §19.1.1 (ARRL V3 PDF p.381), not §19.4. §19.4 says only that
   common-mode problems arise "At higher power levels" (PDF p.403).
7. **Q-C4, "both sloping wires at 45°".** DeMaw states the pitch only for the λ/4: "I erected a
   1/4-wave sloping wire (45° pitch) for 40 meters … I then constructed a 5/8-wave sloping antenna
   with a matching/loading coil" (*Compendium* V2 printed p.54). The 5/8 λ's pitch is not given. The
   λ/4 was matched "by means of a broadband transformer", and the idle antenna was detuned by
   relay-switched inductors. A model of the experiment needs both details (#10).
8. **Q-A1, "DeMaw's −j165 Ω is the larger discrepancy (NEC: −j250 to −j300 thin wire)".** The books
   attribute the spread to element diameter. Maxwell (*Reflections III* printed pp.20-15/20-16):
   "this capacitive reactance of 329.1 ohms was determined for a thin radiator … the actual
   reactance … will be considerably less than 300 ohms." Reynolds (p.105): "a capacitive reactance
   that depends considerably on the whip diameter, typically in the range of 50 to 150 ohms." DeMaw's
   figure also sits next to a VHF-mobile figure, and he gives no diameter or frequency. It is not a
   cross-check for a 20 → 6 mm HF whip without stating that regime (#5).
9. **Q-A1 and §7 F12, "Warnick's 1600 Ω is the parallel-equivalent R".** The book calls it "the input
   resistance" (Warnick 6th ed. PDF p.1790). It never calls it parallel-equivalent. The stub-length
   formulas that would show which quantity it is are missing from this PDF (pp.1791–1793). The
   reading is DERIVED; F12's wording states it as fact (#13).
10. **§1 table, 5/8 λ "a current minimum, not a null, of 15–18 %".** Reynolds (*Compendium* V1 p.101):
   "if the antenna consists of a uniform cylindrical wire whose radius is 0.0001 wavelength, the
   current minimum is about 20% of the maximum value. For a radius of 0.01 wavelength, the minimum
   current is nearly 50% … The smaller the diameter of the antenna, the lower is this current minimum".
   The mandate's NEC minimum for "thin wire and 10 mm" at 28.5 MHz is below Reynolds's figure for his
   thinnest wire. The modelling phase should state the wire radius in wavelengths and check
   convergence before D17 uses the number. Maxwell (printed p.20-13) states the sinusoidal idealisation
   ("the current in the radiator reverses direction at a point λ/2 from the top, 0.14 λ above the
   ground"). That agrees with the mandate's 0.14 λ position, not its magnitude.
11. **§1 table, 5/8 λ needs "the same return-path job as the λ/4".** Orr & Cowan (PDF p.45, printed
   p.43) contradict it: the 5/8 λ "also eliminates the need for the horizontal radials". This is
   recorded only so the absence of other support is clear. The claim is UNSOURCED, the authors' own
   20 m design uses "Two or three 16'6" radial wires" (printed p.115), and ARRL, Laport, Orr RAAH
   ("At least three radials should be used", printed p.108), W8JI and Reynolds all contradict it.
   The mandate stands.

---

## Addendum (lead, 2026-10-19): the two owed web pulls

- **Owen Duffy VK1OD, "Small efficient matching transformer for an EFHW":** owenduffy.net answers
  every request with a "We're under construction" placeholder on 2026-10-19
  (`research/sources/owenduffy-search-efhw.html`, `-2.html`). Not retrievable today; retry later or
  via an archive.
- **K1RF, "The End-Fed Half-Wave Antenna" (GNARC slides, 31 pp.):** saved as
  `research/sources/k1rf-gnarc-end-fed-half-wave.{pdf,txt}`. It states transformer efficiencies
  (figures of 70–76 %, 80–85 %, 84–88 % and >90 % appear, by core and winding). Conditions and
  method to be read and tagged by the independent review before any of it is cited.
- Also saved, unread by the research pass: `research/sources/vk4bxi-thoughts-on-end-fed-antennas.{pdf,txt}`
  (8 pp., mentions losses "below 0.5 dB" and return loss into a 2 kΩ-class load) and
  `research/sources/uparc-efhw-build-2022.{pdf,txt}`.

## Addendum 2 (lead, 2026-10-19): what the independent review changed

`docs/audit/2026-10-19-book-research-review.md` verified 62 quoted phrases against their pages (all
on the cited page in the cited words) and found the defects in the *conditions*, not the words:

- **Q-B2's absence is superseded.** The sources saved after this note was written carry measured
  49:1 figures: VK4BXI, two FT240-43 units back to back, 0.38–0.55 dB per unit on 160–20 m
  (MEASURED, operator bench; 15/10 m not measured); NA6O, one #43 core, 0.43/0.49/0.49/0.57 dB at
  7.1/14/21/28 MHz (MEASURED, method unstated); K1RF, 84–88 % for 2× FT240-43 over 80–10 m
  (OPERATOR REPORT, method unstated, not MEASURED). None is the owner's ~56:1 unit or the real
  antenna load. Sevick 2003 p. 89 gives the qualitative loss-versus-impedance mechanism.
- **Part 4 item 2 is withdrawn as evidenced.** W8JI's "no gain or a very slight loss" prose is a VHF
  mobile/repeater summary and continues "The 5/8th wave is never really worse"; Reynolds's hand-held
  result is against a λ/2 whip, not a λ/4.
- **Part 4 item 8 is over-stated.** DeMaw's −j165 Ω gives neither length nor diameter; thickness
  lowers the reactance (Maxwell's line is about VHF/UHF whips) and length moves it more.
- **W8JI's "1 m plate 5 ft up"** is a 1 m-radius VHF vehicle roof. It is a mechanism illustration,
  not an HF real-soil figure; the spec, lever 6 and L8 now say so.
- **Reynolds's "entirely lost"** is his inference from normalised free-space-range patterns.
- Reynolds's 1000–2000 Ω (VHF whips) does not support the HF wire EFHW's R_f lower bound.
- The A/B rule in Q-C4 needs a stated, ASSUMED source for each path's elevation window and a
  default for resolution and sample size before it is usable (review §6).
