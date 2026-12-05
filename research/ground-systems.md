# Ground Systems for Portable HF Verticals — Research Findings

Scope: coil-loaded, electrically short verticals deployed temporarily (POTA/SOTA).
Every claim below carries a source URL. Locally cached copies are in `research/sources/`.

Convention: **[cache: `filename`]** = verbatim local copy of the cited source.

Status legend:
- **CONFIRMED** — read in the primary source, numbers verified against it.
- **DERIVED** — my calculation from sourced inputs; the inputs are cited, the arithmetic is mine.
- **UNSOURCED — do not publish** — no source located.

---

## 1. Citation conflict resolved: the N6LF radial-geometry table

**VERDICT: the table is in QEX Mar/Apr 2009, "Experimental Determination of Ground System
Performance for HF Verticals — Part 3", page 31, Table 4. The "QEX Mar/Apr 2012" attribution is
WRONG.** — CONFIRMED by reading the article.

- Correct citation: Rudy Severns N6LF, "Experimental Determination of Ground System Performance
  for HF Verticals, Part 3 — Comparisons Between Ground Surface and Elevated Radials",
  *QEX* Mar/Apr 2009, pp. 29–32. Table 4 is on p. 31.
  <https://www.antennasbyn6lf.com/ARRL_articles/QEX%20Mar-Apr%202009%20Ground%20systems%20part-3.pdf>
  [cache: `n6lf-qex-2009-marapr-part3.pdf`]
- QEX Mar/Apr 2012 is a **different article**: "A Closer Look at Vertical Antennas With Elevated
  Ground Systems — Part 1". It does not contain this table.
  <https://www.antennasbyn6lf.com/ARRL_articles/QEX%20Mar-Apr%202012%20Elevated%20Gnd%20systems%20part%201.pdf>
  [cache: `n6lf-qex-2012-marapr-elevated-part1.pdf`]
  Part 2 followed in QEX May/Jun 2012.
  <https://www.antennasbyn6lf.com/ARRL_articles/QEX%20May-Jun%202012%20Elevated%20Gnd%20Systems%20part%202.pdf>
  [cache: `n6lf-qex-2012-mayjun-elevated-part2.pdf`]
- Confusion is understandable: both articles are by N6LF, both are QEX Mar/Apr, and both are about
  elevated radials. Only the 2009 Part 3 has the geometry comparison table.

### Table 4 verbatim (QEX Mar/Apr 2009 Part 3, p. 31) — all figures CONFIRMED

Test conditions: 7.2 MHz, 34 ft (10.4 m) vertical, **four** 35 ft (10.7 m) radials except as noted,
common-mode choke in the feed line, soil 0.015 S/m / εr 30. |S21| normalised with configuration 1 = 0 dB.

| Config | \|S21\| norm. (dB) | Zi (Ω) | Configuration |
|---|---|---|---|
| 1 | 0 | 39 + j6.3 | Base and 4 radials elevated at 48 in (1.22 m) — flat elevated fan |
| 2 | −0.47 | 36 + j6.2 | Base at ground level, radial **ends** at 48 in (1.22 m) |
| 3 | −0.65 | 29 − j11 | "Gullwing": base at ground level, radials rise at 45° to 48 in (1.22 m), then run flat |
| 4 | −0.36 | 39 + j0.9 | Base and radials at 48 in (1.22 m), radials shortened to 17.5 ft (5.3 m), resonated with 2.2 µH inductor |
| 5 | −5.19 | 132 + j22 | Base and radials **on the ground surface**, four 35 ft (10.7 m) radials |
| earlier expt. | −1.79 | 51 + j1 | Base and radials on ground surface, four **21 ft** (6.4 m) radials |

**Accuracy of the brief's figures:** the four values quoted in the source material
(0 dB @ 39+j6; −0.47 @ 36+j6; −0.65 @ 29−j11; −5.19 @ 132+j22) are all correct.
Impedances in the brief are rounded from 39+j6.3 and 36+j6.2.

**Three corrections worth carrying into the document:**

1. **Config 5 is not "everything lying on the ground" in general — it is *four* radials lying on
   the ground.** The −5.19 dB is a 4-elevated vs 4-on-ground comparison at constant radial count.
   It is *not* the penalty for a good on-ground radial farm. In the same article, 64 on-ground
   radials came within 0.1 dB of 4 elevated radials (below). Presenting −5.19 dB as "radials on
   the ground cost you 5 dB" would misrepresent the source.
2. The brief omits **config 4** (−0.36 dB, half-length elevated radials + loading inductor), which
   is the single most useful row for portable work — see §3.
3. The last row is from an **earlier experiment on different days with different ground
   conditions** (N6LF flags this explicitly: the site had changed and radial length differed,
   35 ft vs 21 ft). Four 21 ft on-ground radials measured −1.79 dB against four 35 ft on-ground
   radials at −5.19 dB. Do not treat that 3.4 dB gap as a clean length comparison; but it points
   the same direction as the controlled data in §3.

N6LF's own summary of the table: *"radically changing the radial geometry does not seem to have a
major impact on performance"* — configs 1–4 span only 0.65 dB. The large number is config 5.

### Supporting table from the same article (Part 3, Table 1) — on-ground radial count, CONFIRMED

7.2 MHz, 33.5 ft (10.2 m) vertical, 33 ft (10.1 m) #18 AWG insulated radials on the ground surface:

| Radials | Height (in) | Zi (Ω) |
|---|---|---|
| 64 | 0 | 39.7 − j1.2 |
| 32 | 0 | 42.9 + j2.1 |
| 16 | 0 | 56.1 + j6.2 |
| 8 | 0 | 85.5 + j8.0 |
| 4 | 0 | 137 + j14.9 |
| 4 | 6 (152 mm) | 43 + j6.4 |
| 4 | 12 (305 mm) | 40.6 + j0.08 |
| 4 | 48 (1.22 m) | 34.8 − j9.7 |

Note the feedpoint resistance collapse from 137 Ω to 43 Ω on raising four radials from 0 to
6 in (152 mm). Most of the elevated-radial benefit appears in the **first 6 inches**.

---

## 2. On-ground vs. elevated radials — the measured record

### 2.1 N6LF, 40 m, controlled A/B (QEX Mar/Apr 2009 Part 3, Segment One) — CONFIRMED

7.2 MHz, 33.5 ft (10.2 m) vertical, 33 ft (10.1 m) #18 AWG insulated radials.
Reference: four radials lying on the ground surface = 0 dB.

| Ground system | \|S21\| vs. 4 on-ground radials |
|---|---|
| 64 radials lying on ground surface | **+5.8 dB** |
| 4 radials + base elevated 48 in (1.22 m) | **+5.9 dB** |

> "The difference is only 0.1 dB. For any practical purpose, the two ground systems are
> equivalent, which is in accord with NEC predictions."
> — N6LF, QEX Mar/Apr 2009 Part 3, p. 30.
<https://www.antennasbyn6lf.com/ARRL_articles/QEX%20Mar-Apr%202009%20Ground%20systems%20part-3.pdf>
[cache: `n6lf-qex-2009-marapr-part3.pdf`]

Repeated in QST Mar 2010: *"four elevated radials at a height of 48 inches are within 0.2 dB of
64 radials lying on the ground."*
<https://www.antennasbyn6lf.com/ARRL_articles/QST%20March%202010%20Ground%20System%20Experiments.pdf>
[cache: `n6lf-qst-2010-ground-system-experiments.pdf`]

**The height sensitivity is the practical headline for portable ops.** From Part 3 Table 1, four
radials, feedpoint resistance vs. height:

| Height | Zi (Ω) |
|---|---|
| 0 in (on ground) | 137 + j14.9 |
| 6 in (152 mm) | 43 + j6.4 |
| 12 in (305 mm) | 40.6 + j0.08 |
| 48 in (1.22 m) | 34.8 − j9.7 |

N6LF: *"The very large change between 0 inches and 6 inches in elevation … was also predicted by
NEC."* Getting a sparse radial fan **off the dirt at all** captures most of the benefit.

### 2.2 W8JI (Tom Rauch) — measured field strength, and a direct challenge to the "4 ≈ 120" claim

W8JI, "Counterpoise Systems": <https://www.w8ji.com/counterpoise_systems.htm>
[cache: `w8ji-counterpoise-systems.html`]

- *"At my location, 12-15 buried radials (about 400 feet of wire) equals four elevated resonant
  radials (about 120 feet of wire) when .05 wavelengths high on 40 meters. Wire savings is very
  close to 4:1, rather than the falsely implied 30:1."*
- *"At my location a 7 MHz 1/4λ vertical reaches the flat portion of efficiency improvement with
  approximately 20-25 buried radials"* (~600 ft / ~180 m of wire).
- 160 m: *"Field strength … stopped improving with around thirty-five ~1/4λ long ground-contact
  radials."*
- *"Under almost all conditions 40-50 straight radials, each about .2λ long, mitigates nearly all
  'ground' connection loss. Improvements going to 100 radials, or using longer radials, are less
  than 1dB."*
- He calls the claim *"four elevated radials are equivalent to 120-radials on the ground"* **"very
  misleading"**, on the grounds that 120 radials was never the definition of a perfect ground.

**FCC text he quotes** (the actual regulatory language behind the "120 radial" folklore):
> "the ground system should consist of buried radial wires at least one-fourth wave length long.
> There should be as many of these radials evenly spaced as practicable and in no event less than
> 90. (120 radials of 0.35 to 0.4 of a wave length in length and spaced 3° is considered an
> excellent ground system …)"

So 90 is the threshold above which no efficiency proof is required; 120 × 0.35–0.4 λ is
"excellent", not "minimum" and not "perfect".

**Methodological warning from the same page, directly relevant to POTA/SOTA A/B testing:**
> "I've also found base impedance a terrible way to judge efficiency. I've had systems with 60-ohm
> base impedances produce the same efficiency as systems with 36-ohm base impedances. … If we want
> to know field strength change, we must measure field strength."

This matters because the most common portable "test" — watching the SWR or the analyser's R drop
when a ground system is added — is exactly the measurement W8JI says does not track efficiency.
N6LF found the same paradox independently (QEX May/Jun 2009 Part 4): signal strength kept improving
from 32 to 64 radials while measured Rs did not change, because Rr and Rg move in opposite
directions as the ground system changes.

### 2.3 Brown, Lewis & Epstein 1937 — the classic broadcast study

- G. H. Brown, R. F. Lewis and J. Epstein, "Ground Systems as a Factor in Antenna Efficiency",
  *Proceedings of the IRE*, Vol. 25, No. 6, June 1937, pp. 753–787.
  Listed with this exact pagination in N6LF's ground-loss bibliography:
  <https://antennasbyn6lf.com/Misc_notes/ground_loss_study_bibliography.pdf>
  [cache: `n6lf-ground-loss-bibliography.pdf`]
- The paper is behind IEEE paywall; I did not obtain the full text. **The specific radial counts
  and lengths BL&E tested (commonly quoted as 2/15/30/60/113 radials at 0.1–0.5 λ), and their
  measured field-strength values: UNSOURCED — do not publish.** Do not restate BL&E's internal
  numbers from secondary ham-radio summaries; they are inconsistent between sources.
- What *is* safely sourced is that N6LF found the same Rs-vs-signal paradox in his own data and
  attributes its first appearance to BL&E: *"This same paradox shows up in the Brown, Lewis and
  Epstein data taken 70 years ago, and has been the subject of comment ever since."*
  (QEX May/Jun 2009 Part 4, p. 40)
  <https://www.antennasbyn6lf.com/ARRL_articles/QEX%20May-Jun%202009%20Ground%20systems%20part-4.pdf>
  [cache: `n6lf-qex-2009-mayjun-part4.pdf`]

### 2.4 Sevick W2FMI

- Jerry Sevick W2FMI, "The W2FMI Ground-Mounted Short Vertical", *QST* March 1973. ARRL scan:
  <https://www.arrl.org/files/file/History/History%20of%20QST%20Volume%201%20-%20Technology/QS03-73-Sevick_opt.pdf>
  [cache: `sevick-qst-mar1973-ground-mounted-short-vertical.pdf`]
  **The cached PDF is an image scan with no text layer; I did not extract its numeric tables.
  Sevick's specific measured efficiencies vs. radial count: UNSOURCED — do not publish.**
- N6LF describes his own work as partly a replication: *"Some of the material that follows
  represents a redo of Sevick's work with better instrumentation"* (QEX May/Jun 2009 Part 4, p. 38),
  and in QST Mar 2010 credits Sevick's QST articles as the inspiration. Where you need a number,
  cite N6LF's replication rather than Sevick.

---

## 3. Radial count vs. radial length for portable use

### 3.1 Is "the number of radials sets their useful length" supported? — YES, and there is a closed-form basis

**Mechanism, stated in the source:** because radials fan out, the gap between neighbours grows
linearly with radius; beyond the radius where the gap is large compared with the soil's effective
impedance, current stops transferring from soil to wire and extra length buys nothing.

> "The farther from the radiator you go, the greater is the distance between each radial and its
> neighbor and the farther is the distance the current must flow in the soil. There comes a point
> where the distance between the radials is so great that the radials are no longer effective. The
> more radials you use the closer together they will be (at a given radius) and the farther out
> will be the point at which the radial is no longer effective."
> — N6LF, "Vertical Ground Systems", *QST* July 2000
<https://www.antennasbyn6lf.com/ARRL_articles/QST%20July%202000%20Vertical%20Ground%20systems.pdf>
[cache: `n6lf-qst-2000-vertical-ground-systems.pdf`]

Also from that article: *"If you use only a few radials it does no good to make them very long
because the outer portions of the radials pick up very little current"* and *"if we have a limited
amount of wire, we are much better off to use many short radials instead of a few long radials."*

**Quantitative version** — N6LF, "Ground Screen Grid Dimensions"
<https://www.antennasbyn6lf.com/Misc_notes/ground_system_wire_spacing.pdf>
[cache: `n6lf-ground-system-wire-spacing.pdf`], after Frank Abbott, "Design of Optimum
Buried-Conductor RF Ground System", *Proceedings of the IRE*, July 1952, pp. 846–852.

Treat screen and soil as parallel impedances. Soil intrinsic impedance:

    Zs = 376.7 / sqrt( εr − j·σ/(ω·ε0) )

Grid impedance for wire spacing d (metres) and wire radius a:

    Zg = j·f·μ0·d·ln( d / (2πa) )

Current left in the soil: `Is = IT · Zg/(Zg+Zs)`. Loss scales as I², so the residual ground loss
fraction is `|Zg/(Zg+Zs)|²`.

N6LF's worked example — 60 radials, average ground (εr 15, σ 0.005 S/m), 1.83 MHz, #12 wire:

| Radius | Wire spacing | Zg | Residual ground loss vs. no screen |
|---|---|---|---|
| 19.1 ft (5.8 m) | 2 ft (0.61 m) | j6.41 Ω | **< 1.3 %** |
| 130 ft (39.6 m) | 13.6 ft (4.1 m) | j62 Ω | **≈ 37 %** (Is = 0.606 IT) |

That is the claim made numerically: the *same* 60-radial fan is capturing >98 % of the return
current at 19 ft and only ~63 % of it at 130 ft, purely because the wires have spread apart.
Soil impedance at that site/frequency is |Zs| = 52.6 Ω.

**Useful corollary for portable work:** the criterion is a *spacing*, not a length. For N
radials the spacing at radius r is `d = 2πr/N`, so the radius at which a fan degrades to a given
spacing is `r = N·d/(2π)` — **directly proportional to N**. That is exactly "the number of radials
sets their useful length". (DERIVED: the geometry step `d = 2πr/N` is mine; the Zg/Zs criterion
and both worked data points are N6LF's.)

N6LF makes the same point about needing no cross-wires in a radial fan: the H-field forms
concentric circles that already cross the radials at right angles, *"the optimum angle to induce
the maximum current in the radial so you have no need to put in cross-wires."*

### 3.2 Measured: more short radials beat fewer long ones — CONFIRMED

**N6LF, QST March 2010, Table 1.** 7.2 MHz. Signal strength normalised to four 33 ft radials = 0 dB.
33 ft (10.1 m) ≈ λ/4; 21 ft (6.4 m) ≈ 0.15 λ.
<https://www.antennasbyn6lf.com/ARRL_articles/QST%20March%202010%20Ground%20System%20Experiments.pdf>
[cache: `n6lf-qst-2010-ground-system-experiments.pdf`]

| Radials | 33 ft radials (dB) | 21 ft radials (dB) | Change from shortening (dB) |
|---|---|---|---|
| 4 | 0 | **3.08** | **+3.08** |
| 8 | 2.26 | **3.68** | **+1.42** |
| 16 | 3.76 | 3.95 | +0.19 |
| 32 | 4.16 | 4.04 | −0.12 |

Read the wire budget out of that table:

| System | Total wire | Signal |
|---|---|---|
| 4 × 33 ft | 132 ft (40 m) | 0 dB |
| 4 × 21 ft | **84 ft (26 m)** | **+3.08 dB** |
| 8 × 21 ft | 168 ft (51 m) | +3.68 dB |
| 8 × 33 ft | 264 ft (80 m) | +2.26 dB |

**Four 21 ft radials beat four 33 ft radials by 3.08 dB using 36 % less wire.** And eight 33 ft
radials (264 ft) were beaten by four 21 ft radials (84 ft) — three times the wire, 0.8 dB *worse*.

N6LF's explanation: on his soil the 33 ft radials were **resonant below 7.2 MHz** (loaded down by
proximity to the ground), which pushed the current maximum off the base and out onto the radials,
raising ground loss. Measured current distribution put the maximum 10–11 ft (3.0–3.4 m) from the
base, and *"the maximum signal occurs when we have shortened the radial by this amount."*
The effect is gone by 16 radials: *"the excess loss due to radial resonance has pretty much
disappeared by the time you reach 16 radials."*

N6LF's resulting advice, verbatim:
> "rather than trying to determine the optimum radial length, which will vary with every
> installation due to soil differences, just use at least 16 radials. If you are limited by the
> total amount of wire available, you're better off to use a larger number of shorter radials
> rather than a few long ones."

**Second measured confirmation** (QEX May/Jun 2009 Part 4, p. 41): sixteen λ/4 (33 ft) radials vs.
thirty-two λ/8 (17 ft) radials on a top-loaded λ/8 vertical, same total wire —
*"the signal strengths were almost the same"*, but the feedpoint impedances differed substantially
and the vertical had to be lengthened to re-resonate with the 32 short radials.

### 3.3 Is "8 radials × 12 ft beats 4 radials × 25 ft" defensible? — YES, with caveats

The closest modelled equal-wire comparison is N6LF, "Radial System Design And Efficiency In HF
Verticals", September 2008, Figure 5 — a **λ/8-high vertical** (i.e. the loaded-short case that
matches a portable) at 1.8 MHz over average soil (0.005 S/m, εr 13). Dashed lines are constant
total wire. Reference 0 dB = four 0.125 λ radials.
<https://www.antennasbyn6lf.com/Misc_notes/radial_system_design_and_efficiency_in_hf_verticals.pdf>
[cache: `n6lf-radial-system-design-efficiency.pdf`]

Values read off Figure 5 (graph read, ±0.1 dB):

| Total wire | 4 radials | 8 radials | 16 radials | 32 radials |
|---|---|---|---|---|
| 1 λ | 0 dB @ 0.25 λ | **+1.8 dB @ 0.125 λ** | — | — |
| 2 λ | 0 dB @ 0.5 λ | +1.85 dB @ 0.25 λ | **+3.15 dB @ 0.125 λ** | — |
| 4 λ | — | +2.0 dB @ 0.5 λ | +3.3 dB @ 0.25 λ | **+4.3 dB @ 0.125 λ** |

**For the same total wire, halving the length and doubling the count is worth ≈ +1.3 to +1.8 dB**
in the 1–2 λ wire-budget range — which is where portable stations live.

Mapping to the brief's example on 40 m (λ = 136.7 ft / 41.7 m):
- 8 × 12 ft = 96 ft total = 0.70 λ of wire; each radial 0.088 λ
- 4 × 25 ft = 100 ft total = 0.73 λ of wire; each radial 0.183 λ

This is almost exactly the "1 λ total wire" dashed line, comparing 8 short against 4 long.
**Verdict: defensible, and the expected margin is roughly 1.5–2 dB in favour of 8 × 12 ft.**

Caveats that must ship with the claim:
1. The modelled case is 1.8 MHz / λ/8 vertical / average soil, not 7 MHz. N6LF's own 7.2 MHz
   measurements (§3.2) point the same way but the magnitudes differ.
2. Over **very good soil** the advantage shrinks. In Figure 2 of the same report (0.02/30 soil)
   extra length neither helps nor hurts much: *"A few long radials in good soils are a waste of
   copper."*
3. Over **average or poor soil** the effect is partly a resonance artefact (§3.2), so it is
   sensitive to the exact length, the soil, and whether the wire is insulated.
4. N6LF's own summary is the safe form of the claim: *"How you add the copper matters. As we can
   see from graph when only a few radials are used, making them longer is waste. You gain little or
   nothing. In fact as shown earlier you can actually lose."*

### 3.4 Where sources disagree — radial length vs. antenna height

| Source | Position |
|---|---|
| **N6LF** — Radial System Design, Sept 2008, p. 7 | The rule of thumb *"the radials should be the same length as the height of the vertical element"* has "some validity at least until we go to 16 or more wavelengths of wire". For a λ/8 vertical it holds to ≥8 λ of wire; beyond that longer radials win. <https://www.antennasbyn6lf.com/Misc_notes/radial_system_design_and_efficiency_in_hf_verticals.pdf> |
| **W8JI** — Counterpoise Systems | *"We sometimes hear radials or counterpoises need only be as long as the vertical is high. Truth is opposite this myth. Shorter verticals generally require larger and better grounds for peak efficiency."* <https://www.w8ji.com/counterpoise_systems.htm> |

These are less contradictory than they look, and the document should say so: N6LF is answering
*"given a fixed wire budget, what length is optimal?"*, W8JI is answering *"how much ground system
does a short vertical need in absolute terms?"*. Both agree short verticals have **higher** ground
loss and more to gain from a good ground — N6LF measured +2.6 dB (0→64 radials) for a λ/4 vertical,
+3.4 dB for a λ/8 base-loaded vertical, and **nearly +6 dB for a 40 m Hamstick mobile whip**
(QEX May/Jun 2009 Part 4, p. 40). The disagreement is only over whether "as long as the vertical is
high" is a useful rule, and for a wire-limited portable station N6LF's data supports it while
W8JI's warning against treating it as *sufficient* also stands.

### 3.5 How many radials — the point of diminishing returns

| Source | Recommendation |
|---|---|
| N6LF, QEX May/Jun 2009 Part 4, p. 40 | *"a four-radial ground system has very minimal performance; 8, or better yet 16 radials, should be the minimum, except perhaps in an emergency."* Most of the improvement comes with the **first 16 radials**. Calculated 8→64 radial change on his soil ≈ 0.8 dB; measured ≈ 0.9 dB. |
| N6LF, QST Mar 2010 | *"Laying down a system with at least 16 radials will give you most of the obtainable improvement."* |
| N6LF, QST Mar 2010 | *"clearly the standard 120 radial BC ground system would be overkill"* for amateur use. |
| W8JI, Counterpoise Systems | ~20–25 buried radials reaches the flat part on 40 m at his QTH; 40–50 radials of 0.2 λ mitigates nearly all ground loss; beyond that <1 dB. |

**Total improvement available**, N6LF measured, 7.2 MHz, single ground stake → 64 radials
(QEX May/Jun 2009 Part 4, p. 40 / QST Mar 2010 Fig. 1):

| Antenna | Improvement, 0 → 64 radials |
|---|---|
| λ/4 vertical | ≈ +2.6 dB |
| λ/8 base-loaded vertical | ≈ +3.4 dB |
| 40 m Hamstick mobile whip (~7.5 ft / 2.3 m) | **≈ +6 dB** |

The Hamstick row is the one that matters for coil-loaded portable verticals: the shorter and more
heavily loaded the radiator, the more the ground system is worth.

---

## 4. Elevated radials: the "4 ≈ 60–120" claim and N6LF's revision

### 4.1 What N6LF originally reported

QEX Mar/Apr 2012 Part 1, opening paragraph — his own summary of the prior state:
> "NEC modeling has indicated that an antenna with four elevated λ/4 radials would be as efficient
> as one with **60 or more** λ/4 ground based radials."
<https://www.antennasbyn6lf.com/ARRL_articles/QEX%20Mar-Apr%202012%20Elevated%20Gnd%20systems%20part%201.pdf>
[cache: `n6lf-qex-2012-marapr-elevated-part1.pdf`]

Note: **60 or more**, not "60–120". The "120" number comes from the FCC broadcast text
(§2.2), not from N6LF. QST Mar 2010 phrases the folklore he set out to test as
*"four radials elevated 8 feet or so above ground could be just as effective as 120 buried
radials. Many of us, including me, simply could not believe that."*

His measured result was the 0.1 dB / 0.2 dB equivalence in §2.1 — but against **64 on-ground**
radials, not 120 buried ones.

### 4.2 The revision: 10–12 radials minimum — CONFIRMED, and it is older than usually credited

The revision appears **in the 2009 Part 3 article itself**, in its closing paragraph — not only in
the 2012 series:

> "Even if these tests and NEC modeling are in fact correct and a few elevated radials can, in
> principle, provide equivalent performance to a large number of ground radials, this does not mean
> we should dash out and convert all our ground systems to four elevated radials. Because of their
> much higher Q, elevated radial systems are subject to a number of ills. They are very sensitive
> to details of layout, soil characteristics, nearby conductors, coupling to feed lines, and other
> factors. Like ground radials, elevated radial systems work much better if the screen is not too
> sparse: in other words, **try to use 12 or more radials**. You will be much happier."
> — QEX Mar/Apr 2009 Part 3, p. 32.

The 2012 series then makes it the headline and explains why:

> "My articles on that work failed to emphasize how prone to asymmetric radial currents and
> degraded performance the 4-radial elevated system is. You cannot just throw up any four radials
> and get the [expected performance] … As the sensitivity of the 4-radial system and its
> consequences sank into my consciousness I began to strongly recommend that people use **at least
> 10 to 12 or more radials** in elevated systems."
> — QEX Mar/Apr 2012 Part 1.

Final advice list, QEX May/Jun 2012 Part 2, verbatim:
<https://www.antennasbyn6lf.com/ARRL_articles/QEX%20May-Jun%202012%20Elevated%20Gnd%20Systems%20part%202.pdf>
[cache: `n6lf-qex-2012-mayjun-elevated-part2.pdf`]
1. *"Use at least 10 to 12 radials."*
2. *"Make an effort to have the radial system as symmetric as possible."*
3. *"Keep the radial system as far as possible from other conductive objects."*
4. Start with H = λ/4 and trim the radials for resonance.
5. *"Use a balun or common mode choke on the feed line at the base of the vertical. To be
   effective, the balun should have a shunt impedance of >2 kΩ."*

### 4.3 Why 4 elevated radials are fragile — the numbers

- **Feed-line current when unchoked** (QEX May/Jun 2012 Part 2): *"In a 4-radial elevated system,
  Ga typically falls −0.25 to −0.5 dB or even more for lossy soils if a choke is not used. If 12 to
  16 radials are used, the increased loss is much smaller, usually only a few tenths of a dB."*
- **Earthing the radial junction makes it worse** (same source): adding a wire from the radial
  junction to a ground stake dropped Ga a further **−0.5 dB** and *increased* the radial current
  asymmetry.
- **Current asymmetry** is the mechanism: N6LF cites Dick Weber K5IU, "Optimum Elevated Radial
  Vertical Antennas", *Communications Quarterly*, Spring 1997, pp. 9–27, showing the division
  between four elevated radials is far from equal and changes across the band. A horizontal radial
  above ground behaves as an open-circuited single-wire transmission line, series-resonant near
  L ≈ λ/4, so small length differences produce large current imbalances.
- **Pattern cost of asymmetry** (QEX Mar/Apr 2009 Part 3, Table 3, NEC): worst case, all current in
  a single radial pointing away from the receiver, is **−3.34 dB at peak gain / −3.47 dB at 8°**
  versus the symmetric 4-radial case.
- N6LF was careful in his own experiments: measured current division across four elevated radials
  was 0.235 / 0.271 / 0.247 / 0.247 A per amp of base current (Part 3, Table 2) — i.e. he achieved
  ±8 % symmetry, which is *not* what a typical field deployment gets.

**Independent confirmation that a ground stake hurts** — Burke & Miller (the NEC authors), LLNL
UCRL-100185: *"Inclusion of a ground stake under the monopole showed only detrimental effects,
particularly for screen radii less than 0.2λ0."*
<https://www.osti.gov/servlets/purl/5988901>
[cache: `osti-numerical-modeling-monopoles-ground-screens.pdf`]

### 4.4 Source conflict on "4 elevated ≈ how many on the ground"

| Source | Equivalence claimed | Basis |
|---|---|---|
| NEC modelling as summarised by N6LF (QEX 3/2012) | 4 elevated λ/4 ≈ **60 or more** λ/4 ground radials | modelling |
| N6LF measured (QEX 3/2009 Part 3; QST 3/2010) | 4 elevated at 48 in ≈ **64 on-ground** radials, within 0.1–0.2 dB | field measurement, 7.2 MHz, good soil (0.015–0.02 S/m) |
| W8JI measured (Counterpoise Systems) | 4 elevated at 0.05 λ ≈ **12–15 buried** radials at his QTH; "wire savings very close to 4:1, rather than the falsely implied 30:1" | field measurement |

**Present all three.** The gap is large and unresolved in the literature. Plausible contributors:
N6LF's site had good-to-very-good soil (he explicitly notes *"Repeating the tests over other soils,
particularly poor ones, would be of considerable interest"*), on-ground vs. genuinely buried radials
behave differently, and the two authors used different radial heights (48 in ≈ 0.03 λ vs. 0.05 λ).

---

## 5. Ground screens, counterpoise mats, and surface resistivity

### 5.1 Surface resistivity — the headline table

| Material | Surface resistivity | Areal density | Thickness | Source |
|---|---|---|---|---|
| **Aluminium window screen**, 18×16 mesh, 0.011 in (0.28 mm) Al‑Mg wire | **≈ 1.4–1.7 mΩ/□ (DC)**; **≈ 2.4 mΩ/□ at 7 MHz** | — | — | **DERIVED** — see §5.2 |
| Shieldex **Nanking RS** — Ni/Ag on nylon 6.6 ripstop | **< 0.3 Ω/□** | 47 g/m² | 0.10 mm | [datasheet](https://www.shieldex.de/wp-content/uploads/2026/06/F-Datasheet-Shieldex-Nanking-V07.pdf) [cache: `shieldex-datasheet-nanking.pdf`] |
| Chameleon **CHA FSR** strip fabric — Cu/Ni/polyester, diamond weave | **< 0.05 Ω** (units written as Ω, almost certainly Ω/□) | — | 0.078 mm | [product page](https://chameleonantenna.com/products/cha-fsr) [cache: `chameleon-cha-fsr-faraday-strip-radial.html`] |
| Shieldex **Nora RS** — Ag+Cu+Ni on nylon 6.6 ripstop | **< 0.03 Ω/□** | 83 g/m² | 0.11 mm | [datasheet](https://www.shieldex.de/wp-content/uploads/2025/02/F-Datasheet-Shieldex-Nora-RS-V09.pdf) [cache: `shieldex-datasheet-nora-rs.pdf`] |
| Shieldex **Nora Dell** — Ag+Cu+Ni on nylon 6.6 ripstop | **< 0.009 Ω/□** | 100 g/m² | 0.125 mm | [datasheet](https://www.shieldex.de/wp-content/uploads/2025/02/F-Datasheet-Shieldex-Nora-Dell-V10.pdf) [cache: `shieldex-datasheet-nora-dell.pdf`] |
| Generic "conductive fabric" as characterised by RF.Guru | ~0.05–0.5 Ω/□ | — | — | <https://shop.rf.guru/pages/the-faraday-cloth-radial-myth> [cache: `rfguru-faraday-cloth-radial-myth.html`] |
| **Fibreglass window screen** | **Non-conductive** — see §5.4 | — | — | composition sourced |

**The spread across "Faraday cloth" is a factor of ~30** (0.009 to 0.3 Ω/□ within one
manufacturer's own catalogue). "Faraday cloth" is not a specification. Cheap consumer
EMF-shielding fabric sold on Amazon generally does not publish Ω/□ at all.

**Aluminium window screen is roughly 6× to 200× lower resistance per square than conductive
fabric**, and costs less. KB9VBR notes the price difference directly: a 36×84 in roll of
aluminium screen "was under $10" against "$32" for a 43×108 in piece of Faraday cloth.
<https://www.jpole-antenna.com/2024/01/13/this-is-the-new-magic-carpet-faraday-cloth-ground-network/>
[cache: `kb9vbr-faraday-cloth-ground-network.html`]

Full Shieldex spec detail (from the cached datasheets):

| | Nanking RS | Nora RS | Nora Dell |
|---|---|---|---|
| Base | 100 % PA/Nylon 6.6 ripstop | 100 % PA/Nylon 6.6 ripstop | 100 % PA/Nylon 6.6 ripstop |
| Plating | Nickel + Silver | Silver + Copper + Nickel | Silver + Copper + Nickel |
| Composition | 74 % PA / 17 % Ag / 9 % Ni ±5 % | 42 % PA / 10 % Ag / 44 % Cu / 4 % Ni ±12 % | 8 ±1 % Ag / 53 ±2 % Cu / 4 ±1 % Ni |
| Surface resistivity | < 0.3 Ω/□ | < 0.03 Ω/□ | < 0.009 Ω/□ |
| Shielding effectiveness | up to 52 dB | up to 91 dB | up to 82 dB |
| Measured frequency band | 0.2 – 14 GHz | 0.2 – 14 GHz | 0.2 – 40 GHz |
| Weight / thickness | 47 g/m² / 0.10 mm | 83 g/m² / 0.11 mm | 100 g/m² / 0.125 mm |
| Roll width | 132 ± 4 cm (52 in) | 134 ± 4 cm (53 in) | 134 ± 4 cm (53 in) |
| Temperature range | −30 to 90 °C | −30 to 90 °C | −30 to 90 °C |

**Caveat worth printing:** every shielding-effectiveness figure on these datasheets is measured
**from 0.2 GHz upward**. None of them characterises the material anywhere in the HF spectrum
(3–30 MHz). The dB numbers are irrelevant to our use; only the Ω/□ figure transfers.

### 5.2 Aluminium window screen — how the resistivity figure was obtained (DERIVED)

No vendor publishes Ω/□ for insect screen; I found none. The value above is calculated from
sourced geometry and sourced alloy resistivity. Inputs:

- Mesh 18 × 16, wire diameter **0.011 in** (0.279 mm), 66 % open area, plain weave.
  Edward J. Darby & Son catalogue item 18X16AL.011PL:
  <https://catalog.darbywiremesh.com/item/insect-screen/wire-mesh-specifications-insect-sreen/6213>
  [cache: `darby-18x16-aluminum-insect-screen-spec.html`]; also
  <https://www.wovenwire.com/wire_cloth/18x16-mesh-011-alum.htm>
  [cache: `wovenwire-18x16-aluminum-insect-screen.html`] and Metro Screenworks
  <https://www.metroscreenworks.com/rolls-of-screen-all-types/aluminum-screening/>
  [cache: `metroscreenworks-aluminum-screening.html`]
- Insect screen wire is **Al‑Mg alloy** (5056 family).
  <https://www.aluminumwiremesh.com/aluminum-mesh/window-screen.html>
- Resistivity of 5056: **5.900 × 10⁻⁸ Ω·m** (5056‑O), **6.400 × 10⁻⁸ Ω·m** (5056‑H38),
  28.1–29.8 % IACS. NDT Supply conductivity/resistivity chart for aluminium alloys:
  <https://content.ndtsupply.com/media/Conductivity_Al%20Reference%20Chart.pdf>
  [cache: `ndtsupply-aluminum-conductivity-chart.pdf`]

Method: in a woven mesh only the wires parallel to the current carry it, so for n wires per metre
of width, each of cross-section A, the sheet resistance is `Rs = ρ / (n·A)` Ω per square.

| Direction | ρ = 5.9e‑8 (O temper) | ρ = 6.4e‑8 (H38) |
|---|---|---|
| along the 18/in axis | 1.36 mΩ/□ | 1.47 mΩ/□ |
| along the 16/in axis | 1.53 mΩ/□ | 1.66 mΩ/□ |

Skin effect (wire radius 139.7 µm vs. skin depth in 5056):

| Band | Skin depth | a/δ | Rac/Rdc | Rs at that frequency |
|---|---|---|---|---|
| 80 m (3.6 MHz) | 64 µm | 2.17 | ~1.33 | ~1.8 mΩ/□ |
| 40 m (7.2 MHz) | 46 µm | 3.07 | ~1.78 | **~2.4 mΩ/□** |
| 20 m (14.2 MHz) | 32 µm | 4.31 | ~2.40 | ~3.3 mΩ/□ |
| 10 m (28.4 MHz) | 23 µm | 6.09 | ~3.29 | ~4.5 mΩ/□ |

**Caveat: this is the resistance of the wire only.** It ignores contact resistance at the ~300
crossover points per square inch, which in an un-bonded woven aluminium mesh is *not* negligible
because of the oxide layer (§7). For current flowing straight along one wire axis the crossovers
do not matter; for current flowing diagonally, it must cross them. Treat the computed figure as a
best case. **Measured Ω/□ for aluminium insect screen: UNSOURCED — do not publish.**

### 5.3 Does the RF.Guru "skin effect makes fabric worse than DC suggests" claim hold? — NO (DERIVED refutation)

RF.Guru states: *"'Conductive' fabrics often measure ~0.05–0.5 Ω/sq. At HF (skin effect), their RF
resistance is effectively worse than DC suggests."*
<https://shop.rf.guru/pages/the-faraday-cloth-radial-myth>

Skin effect can only raise resistance if the conductor is **thicker** than a skin depth. Derive the
plating thickness from Shieldex Nora RS's own published areal density and composition
(83 g/m², 44 % Cu / 10 % Ag / 4 % Ni):

| Metal | Areal mass | Equivalent planar thickness |
|---|---|---|
| Cu | 36.5 g/m² | 4.08 µm |
| Ag | 8.3 g/m² | 0.79 µm |
| Ni | 3.3 g/m² | 0.37 µm |

Those are *equivalent planar* thicknesses; the metal is actually distributed over fibre surface
area several times the planar area, so real plating thickness is a fraction of a micron.
Skin depths at 7.2 MHz: Cu 24.3 µm, Ag 23.7 µm, Ni 5.0 µm (taking µr ≈ 100 for nickel).
**Skin depth exceeds the coating thickness by at least 6×, and realistically by 30×+.**
Therefore the DC sheet resistance is essentially the HF sheet resistance for plated fabrics, and
the claim is backwards.

Consistency check on the derivation: 4.08 µm of solid copper would give 4.1 mΩ/□; the datasheet
says < 30 mΩ/□. The factor of ~7 is the fibre-geometry fill factor, which is the expected
direction and magnitude. The derivation hangs together.

**What RF.Guru gets right** is the more important point — fabric resistance is worse than copper
wire, and *extent* matters more than material: *"the extent and resistance of the return structure
determine loss, not 'conductive material' in general."*

### 5.4 Fibreglass window screen is non-conductive — CONFIRMED (by composition)

Fibreglass insect screening is glass yarn coated with PVC — both insulators. Typical composition
given as **32 % fibreglass / 68 % PVC**:
<https://www.wirescreen.org/window-screen/vinyl-fiberglass-insect-screen.html>
[cache: `wirescreen-vinyl-fiberglass-composition.html`]
Phifer, the dominant US manufacturer, describes its fibreglass screening as vinyl-coated glass
yarn: <https://www.phifer.com/screening/materials/fiberglass/> (page returned HTTP 403 to the
cache attempt; cite the composition source above instead).

**The confusion is real and is worth an explicit warning in the document.** The two products sit
side by side in the same aisle at the same hardware store, in the same size rolls, at similar
prices, and both are grey. Fibreglass is the *more common* of the two. Distinguishing tests:

| Test | Aluminium | Fibreglass |
|---|---|---|
| Continuity/ohmmeter across the sheet | reads a fraction of an ohm | open circuit |
| Bend a corner sharply | stays creased | springs back |
| Magnet | not attracted (both) | not attracted (both) — useless test |
| Feel/weight | stiffer, metallic, holds shape | limp, fabric-like |

The crease test is decisive and needs no meter — Metro Screenworks: fibreglass "won't crease or
permanently deform when pushed; it simply returns to its original shape", unlike aluminium.
**Never assume; put a meter on it.** A fibreglass mat is electrically an insulating groundsheet.

### 5.5 Measured performance of screens and mats — thin, and mostly not rigorous

This is the weakest evidence area in the whole brief. What exists:

| Test | Result | Rigour |
|---|---|---|
| **N6LF**, QEX May/Jun 2009 Part 4, p. 40: λ/8 top-loaded vertical, 64 radials, **with vs. without** an added λ/8-diameter (36 ft / 11 m) circular ground screen over the radial fan | *"The addition of the ground screen made no detectable difference, which is in line with previous work."* He adds: *"Obviously, if you have only a few radials, then a ground screen would help."* | Good — instrumented field-strength A/B |
| **KB9VBR**: WSPR comparison of wire radials vs. aluminium screen vs. Faraday cloth | *"the differences between the three to be minimal and all within the margin of error"* | Weak — WSPR, uncontrolled |
| **Chameleon CHA FSR** (manufacturer): two 20 ft (6.1 m) conductive-fabric strips in an X (= four 10 ft / 3.0 m arms) vs. the standard four 12.5 ft (3.8 m) wire radials | *"median increase in relative field strength between 23% and 28%"* in "initial field tests conducted in Northern Alabama" — i.e. **+1.8 to +2.1 dB** (DERIVED: 20·log₁₀(1.23…1.28)) | Weak — vendor claim, no methodology, no n, no error bars |
| **DD5LP**: 44 × 36 in (1.12 × 0.91 m) nickel/copper EMF cloth under a loaded whip | Bonded to a tripod ground clip: **worse** than no mat. Insulated, with a mag-mount sitting on it: worked as a ground plane; SWR "shot up" when moved off | Weak — SWR only, which W8JI warns does not track efficiency (§2.2) |

**Key finding: N6LF's screen-over-radials result is the only well-instrumented one, and it is a
null result** — a 36 ft ground screen added nothing on top of 64 radials. His qualifier is the
operative sentence for portable work: a screen helps when it is *replacing* a sparse radial system,
not when it is *supplementing* a good one.

**No source found that measures conductive cloth against wire radials with calibrated field-strength
instrumentation.** Any dB figure for "Faraday cloth vs. radials" beyond the four rows above:
**UNSOURCED — do not publish.**

### 5.6 The strip insight — the one place the sources agree

RF.Guru (arguing *against* cloth mats) and Chameleon (*selling* cloth) independently arrive at the
same geometry:

- RF.Guru: *"You can use conductive fabric effectively by cutting it into strips and deploying them
  like radials. … Think 'radial strips,' not 'blanket.' Geometry matters as much as conductivity."*
- Chameleon CHA FSR is exactly that product — strips, not a mat.

This is consistent with §3: for a fixed amount of conductive material, *reach* (how far out the
return current is intercepted) beats *fill* near the base, because the near-base region is already
well served by the first few inches of any conductor. A 4 × 6 ft mat has a 2.8 ft equivalent
radius; the same material cut into four 6 ft strips reaches 6 ft.

---

## 6. Validating the two calculations

### 6.1 (a) Is near-field ground loss logarithmic in radius? — **PARTLY. Correct for λ/4, wrong (conservative) for a loaded short vertical.**

**The derivation checks out arithmetically.** Total return current `Iz` crossing a cylinder of
radius r spreads over circumference 2πr, so the surface current density is `Js = Iz/(2πr)`.
Power dissipated in the annulus dr, with soil surface resistance Rs:

    dP = |Js|² · Rs · (2πr·dr) = [Iz/(2πr)]² · Rs · 2πr·dr = (Iz²·Rs / 2π) · dr/r

    P(r₁→r₂) = (Iz²·Rs / 2π) · ln(r₂/r₁)        ← logarithmic

Consequences, both correct as stated in the brief:
- Loss per **octave** of radius is constant: ln 2 = 0.693, independent of where you start.
- Each octave of radius costs **4× the area** ((2r)²/r² = 4). So equal dB increments do cost 4× area.

**This is the same construction N6LF uses**, sourced:
> "If you take the currents given in Figure 3, square them and divide by the circumference of a
> circle at a given distance from the base — taking into account the ground resistance and the
> current's depth of penetration — you know the power loss at a given radius."
> — N6LF, "Vertical Ground Systems", *QST* July 2000
<https://www.antennasbyn6lf.com/ARRL_articles/QST%20July%202000%20Vertical%20Ground%20systems.pdf>
[cache: `n6lf-qst-2000-vertical-ground-systems.pdf`]

**But there are three defects, and they matter:**

**(i) The law assumes Iz is constant with radius. That is true only for a λ/4 vertical.**
N6LF states it explicitly for that case — *"The vertical has a 1 A current in the base and (from
Figure 3) the total current (Iz) is constant as you move farther out"* — and that statement is
attached to the 0.25 λ vertical. For shorter antennas Iz is **not** constant: it is much larger
near the base and decays. N6LF, same article: *"Compared to a 0.25-λ vertical, the 0.1-λ vertical
has three times the ground current; as you further shorten the antenna, the ground current
increases rapidly."*

**The consequence is favourable to the portable operator:** for an electrically short, coil-loaded
vertical the loss is *more* concentrated near the base than 1/r predicts, so the logarithmic law
**understates** how much a small mat buys. Do not "correct" a small-mat estimate downward on
logarithmic grounds — the log law is the pessimistic case.

**(ii) The integral diverges at r → 0, so any "fraction captured" figure depends entirely on an
arbitrary inner cut-off.** ln(r) → −∞ as r → 0. Computing "% of loss inside radius r" from the log
law requires choosing an inner radius, and the answer swings wildly (DERIVED):

| Inner cut-off assumed | % of loss inside 0.0201 λ (outer limit 1 λ) |
|---|---|
| 0.0001 λ | 57.6 % |
| 0.0003 λ | 51.8 % |
| 0.001 λ | **43.4 %** |
| 0.003 λ | 32.7 % |
| 0.01 λ | 15.2 % |

A number quoted from the log law is really a statement about the assumed cut-off. Brown's
formulation avoids this because the physical current distribution is finite at the base.

**(iii) It ignores the transition out of the near field.** For a 0.5 λ vertical the loss does not
even decrease monotonically — N6LF: *"for a 0.5-λ vertical, the maximum loss occurs about 0.3-λ
away from the base!"* Irrelevant for loaded portables, but it shows the 1/r model is a near-field
approximation, not a general law.

**Theory sources for ground-screen loss vs. radius** (the ΔR-vs-screen-radius family of results
this law belongs to):
- J. R. Wait and W. A. Pope, "The characteristics of a vertical antenna with a radial conductor
  ground system", *Applied Scientific Research*, Section B, Vol. 4, 1954, pp. 177–195.
  <https://link.springer.com/article/10.1007/BF02316481>
  [cache: `springer-wait-pope-1954-abstract.html` — page requires JavaScript; abstract not
  retrievable, cited bibliographically only]
- J. R. Wait and W. J. Surtees, "Impedance of a Top-Loaded Antenna of Arbitrary Length over a
  Circular Grounded Screen", *Journal of Applied Physics*, Vol. 25, p. 553, 1954 — cited, with a
  reproduction of Wait's ΔR vs. screen-radius curves, at
  <https://antennasimulator.com/index.php/knowledge-base/monopole-above-real-ground/>
  [cache: `ansof-monopole-above-real-ground.html`]
- Frank Abbott, "Design of Optimum Buried-Conductor RF Ground System", *Proceedings of the IRE*,
  July 1952, pp. 846–852 — the source of the Zg/Zs screen-impedance method N6LF uses.
- G. J. Burke and E. K. Miller, "Numerical Modeling of Monopoles on Radial-Wire Ground Screens",
  LLNL UCRL-100185, 1988. <https://www.osti.gov/servlets/purl/5988901>
  [cache: `osti-numerical-modeling-monopoles-ground-screens.pdf`]

**I did not obtain the full text of Wait & Pope, Wait & Surtees, or Abbott.** A verbatim analytical
statement of the form "ΔR ∝ ln(screen radius)" from a primary theory source:
**UNSOURCED — do not publish.** The derivation above stands on its own arithmetic plus N6LF's
sourced construction; present it as a derivation, not as a citation.

**Weeks, "Antenna Engineering" and ITU-R:** searched, nothing located that states this law.
**UNSOURCED — do not publish** any attribution to those two.

### 6.2 (b) Does a 24 sq ft cloth capture ~40 % of near-field ground loss on 40 m? — **RIGHT ORDER OF MAGNITUDE, and conservative. The best-sourced estimate is 60–70 %.**

**Geometry** (DERIVED). A 4 × 6 ft (1.22 × 1.83 m) mat = 24 sq ft (2.23 m²).
Equal-area circle radius = √(24/π) = **2.76 ft (0.84 m)**.
At 7.15 MHz, λ = 137.6 ft (41.9 m), so r_eq = **0.0201 λ**.

| Band | λ | r_eq of 24 sq ft | in λ |
|---|---|---|---|
| 80 m (3.6 MHz) | 273 ft (83.3 m) | 2.76 ft (0.84 m) | 0.0101 λ |
| 40 m (7.15 MHz) | 138 ft (41.9 m) | 2.76 ft (0.84 m) | **0.0201 λ** |
| 20 m (14.2 MHz) | 69 ft (21.1 m) | 2.76 ft (0.84 m) | 0.0399 λ |

**Shape is not a penalty** (DERIVED, numerical integration of a 1/r² loss density with a 0.25 ft
inner cut-off): the 4 × 6 ft rectangle captures **~1.19×** what an equal-area circle would, because
its corners reach 3.6 ft while the equal-area circle stops at 2.76 ft. Using the equal-area-circle
radius is therefore mildly conservative.

**Estimate 1 — from the brief's own logarithmic law:** 43.4 % at 0.0201 λ, assuming a 0.001 λ inner
cut-off (see the sensitivity table in §6.1). **So the 40 % figure is internally consistent with the
log law** — but only for that choice of cut-off.

**Estimate 2 — from N6LF's Figure 6, which is Brown's equations rather than a 1/r idealisation.**
Figure 6 plots "percent of total ground loss within a given radius, relative to the total loss
inside 1 λ", for several antenna heights. Values read from the figure at 500 dpi (graph read,
±3 percentage points), for **h = 0.1 λ** — the closest curve to a loaded portable vertical:

| Radius | % of near-field loss inside that radius (h = 0.1 λ) |
|---|---|
| 0.0084 λ | ~56 % |
| **0.02 λ** | **~70 %** |
| 0.03 λ | ~79 % |
| 0.05 λ | ~87 % |
| 0.10 λ | ~91 % |

The 0.1 λ anchor is confirmed by N6LF's own text: *"For the 0.1-λ-high antenna, if we have a good
ground screen out to a distance of 0.1-λ, we'll eliminate over 90% of the ground loss!"*
For comparison, the same figure at the leftmost plotted point gives ~34 % for h = 0.25 λ and ~12 %
for h = 0.4 λ — i.e. **the shorter the antenna, the more of the loss a small mat can reach.**

**Verdict:** 40 % is defensible as a **conservative floor**. The better-sourced number for a
coil-loaded 40 m vertical is **60–70 %** for an ideal screen of that area. State it as a range and
say which model produced it. Publishing "40 %" as a bare point estimate is not supported; publishing
"a 4 × 6 ft mat sits over roughly two-thirds of the near-field loss on 40 m, and about 40 % on the
most pessimistic model" is.

**Two caveats that must ship with any such figure:**

1. **Figure 6 assumes a screen dense enough to behave as a solid sheet** — N6LF: *"this graph
   assumes a large number of radials (more than 100)."* A conductive cloth or a bonded metal screen
   satisfies this; **four wire radials do not.** This is the one context where a cloth mat has a
   genuine theoretical advantage over a sparse radial fan of the same radius.
2. **Capturing the loss requires the screen to actually short it out.** Using N6LF's Zg/Zs parallel
   model (§3.1) with |Zs| ≈ 53 Ω (average ground, 1.83 MHz) or 100 Ω, the residual loss under a
   conductive sheet is (DERIVED):

   | Screen Ω/□ | Residual loss vs. no screen, \|Zs\|=53 Ω | at \|Zs\|=100 Ω |
   |---|---|---|
   | 0.009 (Nora Dell) | 0.0000 % | 0.0000 % |
   | 0.03 (Nora RS) | 0.00003 % | 0.00001 % |
   | 0.05 (CHA FSR fabric) | 0.00009 % | 0.00002 % |
   | 0.3 (Nanking RS) | 0.003 % | 0.0009 % |
   | 1.0 (poor fabric) | 0.035 % | 0.010 % |

   **Conclusion: sheet resistance is not the limiting factor.** Even the worst fabric grade is
   three orders of magnitude below soil impedance. **Area is the whole game.** This directly
   contradicts the common assertion that fabric is "too resistive" to work — the resistivity is
   fine; the footprint is what is inadequate. (RF.Guru is right that cloth mats underperform, but
   the reason they give — resistance — is not the operative one; their own "size matters a lot"
   section is the correct explanation.)

### 6.3 The practical consequence of the 4×-area rule

Because each equal increment of benefit costs 4× the area (§6.1), the returns on adding panels are
brutal. Working from the Figure 6 h = 0.1 λ curve on 40 m (DERIVED from the read values):

| Mat | Area | r_eq | in λ (40 m) | % of near-field loss inside |
|---|---|---|---|---|
| 1 panel 4 × 6 ft | 24 sq ft (2.2 m²) | 2.76 ft (0.84 m) | 0.020 λ | ~70 % |
| 2 panels | 48 sq ft (4.5 m²) | 3.91 ft (1.19 m) | 0.028 λ | ~77 % |
| 4 panels | 96 sq ft (8.9 m²) | 5.53 ft (1.69 m) | 0.040 λ | ~84 % |

Doubling from 1 to 2 panels is worth roughly 7 percentage points of captured loss; going to 4
panels adds another 7. In dB terms these are small — and this is exactly why §5.6's "cut it into
strips" advice wins: four 6 ft strips reach 0.044 λ using the *same* material as the single
24 sq ft mat that reaches 0.020 λ.

---

## 7. Bonding multiple screen / cloth panels together

### 7.1 Aluminium oxide — a real DC problem, a much smaller RF problem

**The oxide is a genuine insulator.** Bulk Al₂O₃ properties:
volume resistivity **> 10¹⁴ Ω·cm** at 20 °C, dielectric constant **9.0–10.1**, dielectric strength
10–35 kV/mm. <https://qedfusion.org/LIB/PROPS/PANOS/al2o3.html>
[cache: `qedfusion-al2o3-properties.html`]

The native film that forms on bare aluminium in air is self-limiting at roughly **4 nm**
(≈ 4.9 nm measured on sputtered Al after a few days in ambient), with relative permittivity ≈ 8.5.
Sources located are secondary summaries of thin-film literature; a primary citation for the 4 nm
figure: **UNSOURCED — do not publish the exact nanometre number.** Publish it as "a few nanometres,
self-limiting".

**But at HF a thin oxide is a capacitor in series with the joint, not an open circuit** (DERIVED).
With εr = 9.5 and a 4 nm film, C = ε₀·εr·A/d:

| Overlap area | C | Xc at 7.15 MHz |
|---|---|---|
| 1 cm² | 2.1 µF | **10.6 mΩ** |
| 1 sq in (6.45 cm²) | 13.6 µF | **1.6 mΩ** |
| 10 sq in (64.5 cm²) | 136 µF | **0.16 mΩ** |

For comparison, the same 4 nm film over 1 sq in has a **DC** resistance of ~6 × 10⁶ Ω.

**Consequence — and this is the practical headline:** an oxide-separated *overlap* of a square inch
or more is, at HF, a millio-ohm-class connection. **Overlap area beats contact pressure.** A joint
that ohms out as "open" on a DVM can still be an excellent RF bond. Conversely, a *point* contact
(a single screw through a small washer) has almost no area and is a poor RF bond even if it reads
zero ohms after the washer bites.

Caveats: real joints are not a uniform 4 nm gap — asperities, thicker weathered oxide, dirt and
moisture all vary the film. Treat the table as an order-of-magnitude argument for generous overlap,
not a design equation. **Measured RF resistance of an oxide-separated aluminium lap joint:
UNSOURCED — do not publish.**

### 7.2 Star washers

External-tooth lock washers are the standard mechanical answer where a **galvanic** (DC) bond is
required through a coating: the teeth cut through surface oxides, paint and other finishes to give
a gas-tight metal-to-metal path.
<https://sure-bond.com/363-2/> [cache: `surebond-star-washer-bonding.html`]

The governing military specification for this class of work is **MIL-B-5087**, "Bonding, Electrical,
and Lightning Protection, for Aerospace Systems": <https://everyspec.com/MIL-SPECS/MIL-SPECS-MIL-B/MIL-B-5087B_2295/>
[cache: `everyspec-mil-b-5087b.html`] — **I did not read the specification text itself; do not quote
resistance limits from it.** Its bonding-class resistance limits: **UNSOURCED — do not publish.**

For portable counterpoise work, star washers matter mostly at the **feedpoint** — where all the
return current funnels through one connection and area is unavoidably small — and much less at
panel-to-panel seams, where §7.1 says overlap does the job.

### 7.3 Bond spacing as a fraction of wavelength

The published rules come from **shielded-enclosure practice**, i.e. preventing leakage through
seams, and are quoted here with that caveat:

> "It is necessary to have the screw spacing less than λ/2. Most texts recommend less than **λ/20**.
> Based on laboratory data, **λ/50** would even be better."
> — "Seam Aperture Leakage in Aerospace Enclosures", *Electronic Design*
<https://www.electronicdesign.com/home/article/21201653/seam-aperture-leakage-in-aerospace-enclosures>
[cache: `electronicdesign-seam-aperture-leakage.html`]

Slot shielding effectiveness, same source:

    SE_dB = 20·log[(λ/2)/L] − k·20·log(n)
    L = slot length (m); n = number of apertures within λ/2; k = 1 far field, 0.5 near field

Also given in the Interference Technology enclosure-design article as
`SE_dB = 20 log(λ/2D) − 20 log n`, D = largest opening dimension.
<https://interferencetechnology.com/designing-rf-shielded-enclosure/>
[cache: `interferencetech-designing-rf-shielded-enclosure.html`]

**Applying λ/20 to a counterpoise mat is conservative to the point of being the wrong problem.**
A counterpoise is not a shield: nothing is being contained, and the requirement is only that return
current can cross the seam without significant voltage drop. But λ/20 is the only sourced number,
it is easy to satisfy, and it errs safe. At the top of the HF range:

| Band | λ | λ/20 | λ/50 |
|---|---|---|---|
| 40 m (7.15 MHz) | 138 ft (41.9 m) | 6.9 ft (2.1 m) | 2.8 ft (0.84 m) |
| 20 m (14.2 MHz) | 69 ft (21.1 m) | 3.5 ft (1.05 m) | 1.4 ft (0.42 m) |
| 10 m (28.4 MHz) | 34.6 ft (10.6 m) | 1.7 ft (0.53 m) | 0.69 ft (0.21 m) |

**Practical rule: bond panel seams at least every 1.5 ft (0.46 m).** That satisfies λ/20 on 10 m and
everything below (λ/50 only on 40 m and below — the table above gives λ/50 on 10 m as 0.69 ft;
corrected 2026-10-03, the earlier text said λ/50 on 10 m). Since a 4 × 6 ft panel seam is at most 6 ft long, that means **4–5 bonds per
seam** — which is cheap. A single bond per seam is *not* adequate on 10 m by this rule; note that
Electronic Design makes the same point in the enclosure context: *"Grounding the panel at only one
point will reduce the panel's antenna efficiency … but it will not eliminate leakage through the
rest of the seam."*

### 7.4 Bonding hardware — measured numbers

| Method | Resistance | Source |
|---|---|---|
| Conductive hook-and-loop, silver-plated: hook | max **1.8 Ω per sq in** | <https://www.hookandloop.com/blog/electrically-conductive-hook-loop> [cache: `hookandloop-electrically-conductive.html`] |
| …loop | max **1.4 Ω per sq in** | same |
| …**through-resistance when closed** | **0.8 Ω** | same |
| …cycle life | ~5,000 closures | same |
| Shieldex VELCRO hook and loop | metallised with 99.9 % pure silver | <https://www.shieldex.de/en-us/products/shieldex-velcro-hook-and-loop/> |
| Copper tape (conductive adhesive) | **UNSOURCED — do not publish** any Ω figure | — |

**The hook-and-loop number is the important one and it is bad news.** 0.8 Ω through a closure is
**25× the sheet resistance of the fabric it joins** (Nora RS at 0.03 Ω/□) and ~500× that of
aluminium screen. Conductive hook-and-loop is a *convenience* fastener, not a low-impedance bond.
If it is used, use a lot of it in parallel: n closures in parallel give 0.8/n Ω, so eight closures
along a seam ≈ 0.1 Ω — comparable to the cloth itself. Ten inches of engagement is not a detail.

**Copper tape warning:** most copper foil tape sold for craft/EMI use has a *non*-conductive
acrylic adhesive, which makes it a capacitor rather than a conductor across the joint — which
per §7.1 may be fine at HF over a large area, but is not what most people assume they are buying.
Conductive-adhesive versions exist and are a different product. **No datasheet located giving
through-resistance for either type: UNSOURCED — do not publish a number.**

### 7.5 What the sources actually support, as practice

1. **Overlap generously** — several square inches minimum per bond. §7.1 shows area is what makes
   the oxide irrelevant at HF.
2. **Multiple bonds per seam**, ≤ 1.5 ft (0.46 m) apart (§7.3). Cheap insurance, sourced rule.
3. **Star washers at the feedpoint**, where the whole return current crosses one small joint (§7.2).
4. **Do not rely on a single conductive hook-and-loop closure** as a seam bond (§7.4).
5. **Do not add a ground stake** — Burke & Miller found it "only detrimental" for screen radii under
   0.2 λ <https://www.osti.gov/servlets/purl/5988901>, and N6LF measured a further −0.5 dB and
   worse current asymmetry when the radial junction was earthed
   <https://www.antennasbyn6lf.com/ARRL_articles/QEX%20May-Jun%202012%20Elevated%20Gnd%20Systems%20part%202.pdf>.
   W8JI agrees: *"'Earthing' the counterpoise is generally a bad idea."*
6. **Choke the feed line.** N6LF: without a choke a 4-radial elevated system loses 0.25–0.5 dB or
   more; the balun should have shunt impedance > 2 kΩ.

---

## 8. Does more ground screen area ever hurt? — **Yes for sparse wire radials. No for a solid screen.**

The brief's belief ("no electrically; it asymptotes, never reverses") is **correct for a solid or
dense screen and incorrect for sparse wire radials.** This distinction is the single most important
correction in this document.

### 8.1 For a solid / dense screen: correct, it asymptotes

> "A larger ground system will do no harm; in fact, it reduces the loss even more, but if we have a
> limited amount of wire, we are much better off to use many short radials instead of a few long
> radials. **Note that this graph assumes a large number of radials (more than 100).**"
> — N6LF, *QST* July 2000
<https://www.antennasbyn6lf.com/ARRL_articles/QST%20July%202000%20Vertical%20Ground%20systems.pdf>
[cache: `n6lf-qst-2000-vertical-ground-systems.pdf`]

The bolded qualifier is doing the work. Figure 6 is monotonic, and the log law of §6.1 is monotonic
— neither can reverse. A conductive cloth or a bonded metal screen qualifies as ">100 radials".

**Asymptote demonstrated experimentally:** N6LF added a 36 ft (11 m) diameter circular ground screen
on top of an existing 64-radial system and measured **no detectable difference**
(QEX May/Jun 2009 Part 4, p. 41). That is the asymptote — more area, zero change, no reversal.

### 8.2 For sparse wire radials: incorrect — more length demonstrably hurts

This is the entire subject of **QEX Jan/Feb 2009 Part 2, "Excessive Loss in Sparse Radial Screens"**
<https://www.antennasbyn6lf.com/ARRL_articles/QEX%20Jan-Feb%202009%20Ground%20systems%20part-2.pdf>
[cache: `n6lf-qex-2009-janfeb-part2.pdf`], whose subtitle is
*"These experimental results may surprise you, and might turn 'conventional wisdom' upside down."*

N6LF states the conventional view and then refutes it:
> "This seems counter to more classical analyses which show that making radials too long may be a
> waste of wire but does no harm. **The classic analysis, however, does not take into account the
> possibility of resonances in the radial screen that might amplify the radial current, increasing
> ground loss.**"

Conclusion of that article:
> "in a sparse radial system lying directly on the ground surface, it is possible to incur
> substantial additional ground losses over what we might expect. … I have been able to reproduce it
> experimentally multiple times, on multiple bands, with different antennas."

Original prediction: J. Belrose, VE2CV, "Elevated Radial Wire Systems For Vertically Polarized
Ground-Plane Type Antennas", 1998 (cited by N6LF as his Note 1).

**Magnitude of the penalty, measured** (QST Mar 2010 Table 1, §3.2): with four radials on 40 m,
going from 21 ft to 33 ft radials cost **3.08 dB**. With eight radials, **1.42 dB**. The effect
inverts by 16 radials and is gone by 32.

**Modelled** (N6LF Radial System Design, Fig. 1, average soil 0.005/13, 7.2 MHz):
> "When using only four radials, as we increase the length from 1/8-wave the efficiency goes down,
> not up. The same thing happens for eight radials only not quite as much. **More copper means more
> loss not less!**"
> Over very good soil (Fig. 2) the effect vanishes: *"increasing the radial length does no harm but
> also does little good. A few long radials in good soils are a waste of copper."*

**Independent confirmation from the NEC authors** — Burke & Miller, LLNL UCRL-100185
<https://www.osti.gov/servlets/purl/5988901> [cache: `osti-numerical-modeling-monopoles-ground-screens.pdf`]:
- *"The results demonstrate, as is well known, that **sparse buried screens should be limited to
  small radius**."*
- For a screen above ground: *"even over a good ground, the efficiency is greatly reduced when the
  **sparse screens reach a half-wave resonance**. As the height of the screen is further increased
  this resonance shifts up toward a screen radius of 0.5λ₀."*

**So the mechanism the brief attributes to "badly-bonded panels behaving as parasitics" is real,
but it is not primarily a bonding defect — it is resonance in any sparse conductor set**, bonded or
not. A poorly bonded panel array is a sparse conductor set, which is why the intuition points the
right way; but the same failure occurs in a perfectly bonded 4-radial fan.

**Practical translation for portable ops:** the failure mode applies to the *radials*, not the mat.
A 4 × 6 ft cloth is nowhere near λ/2 on any HF band (6 ft = 0.044 λ on 40 m, 0.17 λ on 10 m), so a
single mat cannot resonate. **Panels bonded into a larger sheet stay safe; individual unbonded
panels of significant size, or long sparse radials, do not.** The specific case to avoid: several
panels laid adjacent but not bonded, each large enough to be a significant fraction of λ on the
higher bands, is exactly a sparse screen.

### 8.3 It absolutely does retune the antenna — CONFIRMED

The brief is right that adding ground system retunes the antenna, and the sources quantify it.

- **Feedpoint resistance vs. radial count** (Part 3 Table 1, §1): 137 Ω at 4 on-ground radials down
  to 39.7 Ω at 64. That is a 3.4:1 swing driven purely by the ground system.
- **Resonant frequency vs. radial count**: N6LF (QEX May/Jun 2009 Part 4, Figure 6) laid 64 radials,
  resonated the vertical at 7.2 MHz, then removed radials and measured the resonant frequency all
  the way down to zero. It moves. In QST Mar 2010 he reports the same in reverse: *"with only the
  ground stake the resonant frequency of the vertical was much lower than expected and, as I added
  more radials, the resonant frequency increased slowly. Most of the change occurred between 4 and
  16 radials and had pretty much leveled out by the time I had 64 radials."*
- **Changing radial length forces a retune of the vertical**: with 32 short radials instead of 16
  long ones, *"I had to lengthen the vertical to re-resonate it"* (Part 4, p. 41).
- **Geometry retunes it too**: Part 3 Table 4 (§1) shows Zi moving from 39 + j6.3 (flat elevated) to
  29 − j11 (gullwing) — a sign change in reactance for a 0.65 dB gain change. N6LF attributes the
  gullwing's depressed resistance to cancellation between the vertical element current and the
  rising radial currents.

**Therefore: any change to the ground system invalidates the previous tune.** For a coil-loaded
portable this means re-tuning the coil after changing the counterpoise — and it is why the
"SWR got better so the mat is working" inference is unsafe (§2.2).

### 8.4 Summary answers to item 8

| Question | Answer |
|---|---|
| Does more *solid screen* area ever reduce performance? | **No.** Monotonic; asymptotes. N6LF measured zero change adding a 36 ft screen over 64 radials. |
| Does more *sparse radial* length ever reduce performance? | **Yes — measured up to 3.08 dB on 40 m with 4 radials.** Radial resonance. Gone by 16–32 radials. |
| Does more area retune the antenna? | **Yes**, substantially — feedpoint R by >3:1, and resonant frequency measurably. |
| Can badly-bonded panels act as parasitics? | **Directionally yes**, but the sourced mechanism is resonance in sparse conductor sets generally (Burke & Miller: sparse screens at half-wave resonance "greatly reduce" efficiency), not bonding quality per se. No source found that specifically measures unbonded adjacent panels: **UNSOURCED — do not publish** a dB figure for that case. |
| Is there a downside to more area at all? | Yes, but practical not electrical: weight, bulk, deployment time, cost, trip hazard, and re-tuning. |

---

## 9. Consolidated list of gaps — everything marked "UNSOURCED — do not publish"

| # | Claim | Why it is unsourced |
|---|---|---|
| 1 | Brown, Lewis & Epstein 1937 internal data — the radial counts (2/15/30/60/113) and lengths (0.1–0.5 λ) they tested, and their measured field strengths | Paper is IEEE paywalled; not obtained. Secondary ham-radio summaries disagree with each other. Cite the paper bibliographically only. |
| 2 | ~~Sevick QST Mar 1973 image-only~~ **RESOLVED 2026-08-23** — OCR-ed; Tables I and II extracted and used in the document. |
| 3 | Measured Ω/□ for aluminium insect screen | No vendor or lab figure found anywhere. §5.2 gives a derivation from sourced geometry + sourced alloy resistivity, labelled DERIVED. |
| 4 | A primary-source analytical statement of the form "ΔR ∝ ln(screen radius)" | Wait & Pope 1954, Wait & Surtees 1954 and Abbott 1952 all located bibliographically but full texts not obtained. |
| 5 | Any attribution of the logarithmic ground-loss law to Weeks "Antenna Engineering" or to ITU-R | Searched; nothing found. Do not attribute. |
| 6 | Exact native-aluminium-oxide thickness in nanometres | Only secondary summaries located. Publish as "a few nanometres, self-limiting". |
| 7 | Measured RF resistance of an oxide-separated aluminium lap joint | Not found. §7.1 is a capacitive derivation only. |
| 8 | MIL-B-5087 bonding-class resistance limits | Specification located on everyspec but text not read. |
| 9 | Through-resistance of copper foil tape (conductive or non-conductive adhesive) | No datasheet located. |
| 10 | dB penalty for adjacent-but-unbonded counterpoise panels specifically | No source measures this case. The general sparse-screen resonance result (Burke & Miller) is the closest and is cited as such. |
| 11 | Calibrated field-strength comparison of conductive cloth vs. wire radials | Does not appear to exist. All four available comparisons (§5.5) are WSPR, SWR, or vendor claims. |

Two further sources were inaccessible and are noted where relevant:
- lessemf.com product pages returned HTTP 403 (Cloudflare) — [cache: `lessemf-ni-cu-ripstop-fabric.html`,
  `lessemf-tape-ni-cu-co-fabric.html` are block pages, not content].
- phifer.com returned HTTP 403 — [cache: `phifer-aluminum-screening.html`,
  `phifer-fiberglass-screening.html` are block pages].
- Springer's Wait & Pope 1954 abstract page requires JavaScript — [cache: `springer-wait-pope-1954-abstract.html`].

---

## 10. Headline findings, ranked for the portable operator

1. **The ground system is worth more to you than to anyone else.** N6LF measured 0 → 64 radials as
   +2.6 dB for a λ/4 vertical but **≈ +6 dB for a 40 m Hamstick-class whip**. The shorter and more
   heavily loaded the radiator, the more the ground system returns. (QEX May/Jun 2009 Part 4, p. 40)
2. **Get the radials off the ground, even a little.** Four radials at 6 in (152 mm) moved the
   feedpoint from 137 Ω to 43 Ω; at 48 in (1.22 m), four elevated radials matched 64 on-ground
   radials within 0.1 dB. (QEX Mar/Apr 2009 Part 3)
3. **More short radials beat fewer long ones at portable wire budgets** — worth ≈ +1.3 to +1.8 dB
   for the same total wire in the 1–2 λ range, and N6LF measured **+3.08 dB** going from four 33 ft
   to four 21 ft radials on 40 m *while using 36 % less wire*. "8 × 12 ft beats 4 × 25 ft" is
   defensible.
4. **Do not use four radials if you can use twelve.** Both N6LF (10–12 minimum for elevated;
   16 minimum on the ground) and W8JI converge here, and the 4-radial case is where all the
   pathologies live — asymmetry, resonance, feed-line sensitivity.
5. **Radial resonance means longer is sometimes worse.** With few radials on average soil, extra
   length costs dB. This is measured, repeated, and modelled.
6. **For a cloth or screen mat, area is the only variable that matters.** Sheet resistance of even
   the worst conductive fabric is 3+ orders of magnitude below soil impedance (§6.2). The reason
   mats underperform is footprint, not material.
7. **Cut the cloth into strips.** Both the leading critic and the leading vendor of conductive
   fabric agree that strips deployed as radials beat a mat of the same material.
8. **Never assume a grey window screen is aluminium.** Fibreglass screen is glass yarn in PVC —
   an insulator. Put a meter on it.
9. **No ground stake.** Three independent sources (Burke & Miller, N6LF, W8JI) find earthing the
   counterpoise makes things worse.
10. **Stop judging ground systems by SWR.** W8JI: *"base impedance a terrible way to judge
    efficiency."* N6LF measured signal improving while Rs stayed flat. Every ground-system change
    retunes the antenna, so the SWR change tells you about the tune, not the efficiency.

---

## 11. Source inventory

All files below are cached in `research/sources/`. PDFs have a matching `.txt` extraction.

### Primary — Rudy Severns N6LF
| File | Article |
|---|---|
| `n6lf-qex-2009-janfeb-part1.pdf` | QEX Jan/Feb 2009 — Part 1, test setup and instrumentation |
| `n6lf-qex-2009-janfeb-part2.pdf` | QEX Jan/Feb 2009 — Part 2, **Excessive Loss in Sparse Radial Screens** |
| `n6lf-qex-2009-marapr-part3.pdf` | QEX Mar/Apr 2009 — Part 3, **contains Table 4, the geometry table** |
| `n6lf-qex-2009-mayjun-part4.pdf` | QEX May/Jun 2009 — Part 4, How Many Radials Does My Vertical Really Need? |
| `n6lf-qex-2009-julaug-part5.pdf` | QEX Jul/Aug 2009 — Part 5, 40 m ground systems |
| `n6lf-qex-2009-novdec-part6.pdf` | QEX Nov/Dec 2009 — Part 6, multiband verticals |
| `n6lf-qex-2010-janfeb-part7.pdf` | QEX Jan/Feb 2010 — Part 7 |
| `n6lf-qex-2012-marapr-elevated-part1.pdf` | QEX Mar/Apr 2012 — A Closer Look at Elevated Ground Systems Pt 1 (**not** the geometry table) |
| `n6lf-qex-2012-mayjun-elevated-part2.pdf` | QEX May/Jun 2012 — Pt 2, the 10–12 radial advice list |
| `n6lf-qst-2000-vertical-ground-systems.pdf` | QST Jul 2000 — Brown's equations, Figure 6 loss-vs-radius |
| `n6lf-qst-2010-ground-system-experiments.pdf` | QST Mar 2010 — **Table 1, 33 ft vs 21 ft radials** |
| `n6lf-radial-system-design-efficiency.pdf` | Sept 2008 note — **Figures 5/6, constant-total-wire curves** |
| `n6lf-ground-system-wire-spacing.pdf` | Ground Screen Grid Dimensions — the Zg/Zs spacing method |
| `n6lf-ground-loss-bibliography.pdf` | Ground loss bibliography (BL&E citation) |
| `n6lf-dayton2004-bibliography.pdf` | Dayton 2004 HF vertical ground bibliography |

### Primary — other
| File | Source |
|---|---|
| `osti-numerical-modeling-monopoles-ground-screens.pdf` | Burke & Miller, LLNL UCRL-100185, 1988 |
| `sevick-qst-mar1973-ground-mounted-short-vertical.pdf` | Sevick W2FMI, QST Mar 1973 (image-only scan) |
| `w8ji-counterpoise-systems.html` | W8JI — counterpoise/radial measurements, FCC text |
| `w8ji-ground-systems.html`, `w8ji-antenna-grounds.html`, `w8ji-radiation-resistance.html`, `w8ji-ground-resistance-measurements.html`, `w8ji-verticals-and-baluns.html`, `w8ji-mobile-ground.html` | W8JI supporting pages |
| `ansof-monopole-above-real-ground.html` | Wait/Dorado ground-screen theory summary |
| `springer-wait-pope-1954-abstract.html` | Wait & Pope 1954 (JS-blocked) |

### Materials
| File | Source |
|---|---|
| `shieldex-datasheet-nora-rs.pdf` / `-nora-dell.pdf` / `-nanking.pdf` | Statex/Shieldex fabric datasheets — the Ω/□ figures |
| `shieldex-nora-rs.html`, `shieldex-nora-dell.html`, `shieldex-nanking.html` | matching product pages |
| `darby-18x16-aluminum-insect-screen-spec.html`, `wovenwire-18x16-aluminum-insect-screen.html`, `metroscreenworks-aluminum-screening.html` | aluminium screen geometry |
| `ndtsupply-aluminum-conductivity-chart.pdf` | Al alloy resistivity incl. 5056 |
| `benekewire-5056-spec.pdf` | 5056 alloy spec sheet |
| `wirescreen-vinyl-fiberglass-composition.html` | fibreglass screen composition (32 % glass / 68 % PVC) |
| `qedfusion-al2o3-properties.html` | Al₂O₃ electrical properties |
| `hookandloop-electrically-conductive.html`, `duragrip-conductive-hook-loop.html` | conductive hook-and-loop resistance |
| `electronicdesign-seam-aperture-leakage.html`, `interferencetech-designing-rf-shielded-enclosure.html`, `rfessentials-aperture-size-leakage.html` | λ/20 and λ/50 bond spacing, slot SE formula |
| `everyspec-mil-b-5087b.html`, `surebond-star-washer-bonding.html` | bonding practice |

### Amateur field reports (low rigour — flagged as such throughout)
| File | Source |
|---|---|
| `chameleon-cha-fsr-faraday-strip-radial.html` | CHA FSR specs + vendor field-test claim |
| `rfguru-faraday-cloth-radial-myth.html`, `rfguru-elevated-vs-on-ground-radials.html` | ON6URE critique |
| `kb9vbr-faraday-cloth-ground-network.html` | WSPR comparison, price data |
| `dd5lp-emf-cloth-as-ground-plane.html` | SWR-based mat test |
| `thehamshack-faraday-cloth-vs-radials.html` | (fetched empty — 404 body) |
