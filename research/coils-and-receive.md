# Coils, Conductors, and Receive Performance in Short Loaded Verticals

Research notes for a portable HF vertical reference (POTA/SOTA, coil-loaded, electrically short).

**Conventions:** feet primary, metric in parentheses. Frequencies in MHz. Impedance in ohms.

**Status legend used throughout:**
- **[SRC]** — claim traced to a named source with URL and local cached copy.
- **[DERIVED]** — my own arithmetic from sourced inputs. The inputs are cited; the arithmetic is shown so it can be checked.
- **UNSOURCED — do not publish** — could not be traced. Do not put in the document.

Cached copies of fetched sources live locally in `research/sources/` (excluded from GitHub).

---

## 0. Source access notes (read before trusting any gap in this file)

| Source | Status | Notes |
|---|---|---|
| **k0bg.com (Alan Applegate K0BG, the mobile antenna reference)** | **UNREACHABLE** | HTTPS port 443 refuses connection outright; HTTP returns **403** to every user-agent tried; **no Wayback Machine snapshots exist** for `k0bg.com/coils.html` (`archive.org/wayback/available` returns empty `archived_snapshots`). K0BG's coil-Q material is therefore **not cited anywhere in this file**. Where the brief asked for K0BG, I substituted the ARRL Antenna Book and W8JI, both of which cover the same ground. **If K0BG-specific numbers are wanted, they must be retrieved by hand from a browser.** |
| **eBay listing 206296384823** | **BLOCKED** | HTTP 403, eBay bot-detection error page. No price, no specs retrieved. |
| **Amazon B0F13K8YV3 (GOOZEEZOO JPC-12-style coil)** | **BLOCKED** | HTTP 200 but body is Amazon's "To discuss automated access to Amazon data please contact api-services-support@amazon.com" bot wall. No price, no specs retrieved. |
| ARRL Antenna Book Ch. 16 | Retrieved | Full text extracted, tables intact. |
| ITU-R P.372-17 | Retrieved | 105 pp. Table 1 (man-made noise constants) extracted. |
| K9YC papers | Retrieved | Both the main tutorial and the 2018 Choke Cookbook. |

**No prices anywhere in this file are invented.** Where a price is missing it says so.

---

## 1. Loading coil Q

### 1.1 The relationship

For a coil used as a series loading element, the equivalent series loss resistance is

> **R_C = X_L / Q**

where X_L = 2πfL. This is the definition of Q for a series-equivalent inductor and is used exactly this way in the ARRL Antenna Book's mobile-antenna equations, where `Q = coil figure of merit` and `RC = coil loss resistance in ohms` appear as paired variables. **[SRC]** — ARRL Antenna Book Ch. 16, Table 3 (variable definitions) and Eq. 1–17.
`https://www.qsl.net/sp9hzx/diy/Mobile%20and%20Maritime%20Antennas.pdf` → `sources/arrl-antenna-book-ch16-mobile-maritime.pdf`

### 1.2 Q by coil construction — the ARRL bracketing statement

This is the single most quotable passage found, and it brackets the whole range the brief asked about:

> "A 4-MHz loading coil wound with small wire on a small-diameter solid form of poor quality, and enclosed in a metal protector, may have a **Q as low as 50, with a resistance of 50 Ω or more**. High-Q coils require a large conductor, air-wound construction, large spacing between turns, and the best insulating material available. A diameter not less than half the length of the coil (not always mechanically feasible) and a minimum of metal in the field of the coil are also necessities for optimum efficiency. Such a coil for 4 MHz may show a **Q of 300 or more, with a resistance of 12 Ω or less**."

**[SRC]** — ARRL Antenna Book Ch. 16, "Loading Coil Design".
`https://www.qsl.net/sp9hzx/diy/Mobile%20and%20Maritime%20Antennas.pdf` → `sources/arrl-antenna-book-ch16-mobile-maritime.pdf`

Note that this passage maps directly onto the three categories in the brief:

| Coil type | Q | ARRL's description |
|---|---|---|
| Coil on small plastic former, thin wire, in a plastic/metal housing | **~50** | "small wire on a small-diameter solid form of poor quality, and enclosed in a metal protector" |
| Large-diameter air-wound, heavy conductor, spaced turns | **300+** | "large conductor, air-wound construction, large spacing between turns" |
| Compact commercial coils | *between the two — see 1.3* | — |

### 1.3 Compact commercial coils — a caution

The brief asked for a Q figure for "compact commercial coils." **I could not find a manufacturer-published Q figure for any of the portable coils in the comparison table (Wolf River, Gabil, Chameleon, JPC-12, MFJ).** None publishes Q, loss resistance, or efficiency. The widely repeated figure "commercial mobile coil Q = 100–200, homebrew Q = 300–500" traces only to `hamradiobase.com`, a site with no named author, no measurements, and text that reads as machine-generated.

> **Q = 100–200 for compact commercial portable coils — UNSOURCED — do not publish** as a sourced number. It is a *plausible interpolation* between ARRL's Q=50 and Q=300 endpoints given these coils' construction (small former, close-wound, moderate wire, plastic housing, metal tuning collar riding on the winding), but no measurement backs it.

What *can* be said with a source is the design rule and the direction of the effect:

- **Optimum coil Q occurs at length/diameter ≈ 0.5**, and conductor diameter should be as large as practicable. **[SRC]** — same ARRL section; note the explicit "A diameter not less than half the length of the coil."
- ARRL's suggested dimensions for the inductances a portable vertical actually needs: **8.6 µH = 16 turns of #14 on a 2 in (51 mm) diameter form, 2 in (51 mm) long**; or **8.6 µH = 15 turns of #12 on 2½ in (64 mm), 3 in (76 mm) long**. For 20 µH: **17 turns #16 on 2½ in (64 mm), 1¼ in (32 mm) long**, or **22 turns #12 on 2½ in (64 mm), 2¾ in (70 mm) long**. **[SRC]** — ARRL Ch. 16 Table 2, "Suggested Loading Coil Dimensions."
- **A metal tuning collar sliding on the winding, and any metal housing, degrade Q** — ARRL explicitly lists "a minimum of metal in the field of the coil" as a necessity and names the "metal protector" as part of what drags Q down to 50. **[SRC]** — same. This is directly relevant to the sliding-collar coils (Wolf River, Gabil, JPC-12) but the *magnitude* of the degradation for those specific products is **UNSOURCED — do not publish**.

### 1.4 W8JI's independent figures

W8JI works a 10-electrical-degree (very short, 160 m mobile scale) example and quotes:

| Coil Q | Equivalent series resistance |
|---|---|
| 200 | **10.845 Ω** |
| 400 | **5.73 Ω** |

and separately gives **2.76 Ω of inductor loss at Q = 200** for his top-loaded case. **[SRC]** — W8JI, "Mobile antennas, short verticals, loading coil loss, and loading coil current."
`https://new.w8ji.com/mobileantennas-shortverticals-loadingcoil-lossandloading-coil-current/`

Consistency check **[DERIVED]**: 10.845 × 200 = 2169 Ω of X_L; 5.73 × 400 = 2292 Ω. Same coil to within 6%, so the two rows are internally consistent with R_C = X_L/Q. Good.

W8JI's dB sensitivities, which are the useful transferable result:

- **Doubling coil Q over a perfect ground → 2.8 dB improvement.**
- **Doubling coil Q over a poor ground → 0.8 dB improvement.**

**[SRC]** — same W8JI page.

> **This is the most important single idea in section 1.** Coil Q only pays off to the extent the coil is the dominant loss. Over a poor ground system — which is what a portable vertical on three radials has — most of the benefit of an expensive high-Q coil is thrown away. Fix the radials first.

---

## 2. Radiation resistance vs. electrical height — 17 ft (5.2 m) whip

### 2.1 The formula and its validity limit

ARRL gives, for antennas **less than 0.1 wavelength long**:

> **R_R = 273 × (l·f)² × 10⁻⁸**, where *l* is whip length in inches and *f* is in MHz.

**[SRC]** — ARRL Antenna Book Ch. 16.
`https://www.qsl.net/sp9hzx/diy/Mobile%20and%20Maritime%20Antennas.pdf`

**[DERIVED]** This is the standard short-monopole triangular-current result in disguise: R_r = 40π²(h/λ)² ≈ 394.8(h/λ)². Converting units gives a coefficient of 283×10⁻⁸ against ARRL's 273×10⁻⁸ — agreement to 4%. The two are the same physics.

ARRL also states the reference point the brief asked about:

> "The shortest length at which this occurs for a vertical antenna over a ground plane is when the antenna is an electrical quarter wavelength at the operating frequency; the impedance value for this length (neglecting losses) is **about 36 Ω**."

**[SRC]** — ARRL Ch. 16. **This confirms the brief's ~36 Ω quarter-wave figure.**

### 2.2 Table — 17 ft (5.2 m) whip, base-loaded, over perfect ground

**[DERIVED]** from the ARRL formula above and standard transmission-line reactance. Whip taken as 17 ft = 204 in (5.18 m); average radius 0.31 in (8 mm) for a telescoping whip, giving mean characteristic impedance Z₀ = 60[ln(2h/a) − 1] = **370 Ω**. Base reactance from X ≈ −Z₀·cot(θ).

| Band | f (MHz) | λ | Height | Electrical deg | **R_rad (Ω), base-loaded** | Base X (Ω) | Loading needed |
|---|---|---|---|---|---|---|---|
| 40 m | 7.10 | 138.5 ft (42.2 m) | 0.123 λ | 44.2° | **5.7** | −381 | +j381 (≈ 8.5 µH) |
| 30 m | 10.125 | 97.1 ft (29.6 m) | 0.175 λ | 63.0° | **11.7** | −189 | +j189 (≈ 3.0 µH) |
| 20 m | 14.20 | 69.3 ft (21.1 m) | 0.245 λ | 88.4° | **22.9** | −11 | ≈ none — self-resonant |
| 17 m | 18.10 | 54.3 ft (16.6 m) | 0.313 λ | 112.6° | *formula invalid* — see note | **+154** | needs *shortening* or a capacitor |
| 15 m | 21.30 | 46.2 ft (14.1 m) | 0.368 λ | 132.5° | *formula invalid* | **+339** | needs shortening |
| 12 m | 24.94 | 39.4 ft (12.0 m) | 0.431 λ | 155.2° | *formula invalid* | **+800** | needs shortening |
| 10 m | 28.50 | 34.5 ft (10.5 m) | 0.493 λ | 177.3° | *formula invalid* | very large +ve | near half-wave; high-Z feed |

**Critical structural finding, and a correction to how the brief framed this:**

> **A 17 ft (5.2 m) whip is a full quarter wave at 14.47 MHz.** (983.6 / 4 / 17 = 14.47.) On 20 m it is *already* a resonant quarter-wave radiator needing essentially no loading and presenting ≈ 23–36 Ω. **On 17, 15, 12 and 10 m it is LONGER than a quarter wave and its base reactance is INDUCTIVE.** A loading coil is the wrong component there — those bands need the whip *collapsed*, not more inductance. The short-monopole R_rad formula is meaningless above 20 m for this whip and the values it returns (51 Ω, 71 Ω, 92 Ω) are nonsense — they exceed the 36 Ω quarter-wave value.

This is corroborated by the vendor instructions: Wolf River tells users **"To operate 10 meters you will need to collapse the whip to about 80 inches"** and **"Six meter operation is possible by collapsing the whip to about 40 inches."** **[SRC]** — Wolf River Coils, *Silver Bullet 1000 TIA* instruction sheet.
`https://wolfrivercoils.com/images_product/Silver_Bullet_1000_TIA.pdf` → `sources/wolfriver-sb1000-tia.pdf`

### 2.3 Verdict on the brief's 8–12 Ω estimate for 40 m

| Case | R_rad on 40 m | Source |
|---|---|---|
| Brief's working estimate | 8–12 Ω | — |
| **17 ft whip, BASE-loaded** | **≈ 5.7 Ω** | **[DERIVED]** from ARRL formula |
| **17 ft whip, CENTER-loaded** | **≈ 10–13 Ω** | **[DERIVED]** — 5.7 Ω × the 1.8–2.3× centre-loading factor from ARRL Table 1 (see §4) |
| Full-size λ/4 | ≈ 36 Ω | **[SRC]** ARRL Ch. 16 |

> **Refinement: the brief's 8–12 Ω is right for a CENTER-loaded 17 ft whip and roughly 2× too high for a BASE-loaded one.** Most commercial portable kits (Wolf River, Gabil, JPC-12) put the coil at or very near the base, so **5–6 Ω is the honest number for the typical POTA setup** on 40 m. Use 8–12 Ω only when describing a genuinely centre-loaded antenna.

### 2.4 Cross-check against ARRL's own published 8 ft whip table

ARRL Ch. 16 Table 1, "Approximate Values for 8-ft Mobile Whip." Reproduced verbatim; R_C columns are for coil Q = 50 and Q = 300; Feed R assumes Q = 300 **and includes estimated ground-loss resistance**. **[SRC]**

**Base loading:**

| f (MHz) | Loading L (µH) | R_C (Q=50) Ω | R_C (Q=300) Ω | R_R (Ω) | Feed R* (Ω) |
|---|---|---|---|---|---|
| 1.8 | 345 | 77 | 13 | 0.1 | 23 |
| 3.8 | 77 | 37 | 6.1 | 0.35 | 16 |
| 7.2 | 20 | 18 | 3 | 1.35 | 15 |
| 10.1 | 9.5 | 12 | 2 | 2.8 | 12 |
| 14.2 | 4.5 | 7.7 | 1.3 | 5.7 | 12 |
| 18.1 | 3.0 | 5.0 | 1.0 | 10.0 | 14 |
| 21.25 | 1.25 | 3.4 | 0.5 | 14.8 | 16 |
| 24.9 | 0.9 | 2.6 | — | 20.0 | 22 |
| 29.0 | — | — | — | — | 36 |

**Center loading:**

| f (MHz) | Loading L (µH) | R_C (Q=50) Ω | R_C (Q=300) Ω | R_R (Ω) | Feed R* (Ω) |
|---|---|---|---|---|---|
| 1.8 | 700 | 158 | 23 | 0.2 | 34 |
| 3.8 | 150 | 72 | 12 | 0.8 | 22 |
| 7.2 | 40 | 36 | 6 | 3.0 | 19 |
| 10.1 | 20 | 22 | 4.2 | 5.8 | 18 |
| 14.2 | 8.6 | 15 | 2.5 | 11.0 | 19 |
| 18.1 | 4.4 | 9.2 | 1.5 | 19.0 | 22 |
| 21.25 | 2.5 | 6.6 | 1.1 | 27.0 | 29 |

**[DERIVED]** Implied ground-loss resistance in ARRL's model, from Feed R − R_R − R_C(Q=300): at 7.2 MHz base, 15 − 1.35 − 3.0 = **10.65 Ω**; centre, 19 − 3.0 − 6.0 = **10.0 Ω**. So ARRL is modelling roughly **10 Ω of ground loss** — a realistic vehicle body, and arguably optimistic for three wire radials on dirt.

---

## 3. Worked example verification — 40 m, 17 ft whip, R_rad = 8 Ω, +j400 Ω

### 3.1 Is +j400 the right loading reactance?

**[DERIVED]** Yes, essentially. Transmission-line estimate for a 17 ft (5.2 m) whip at 7.1 MHz gives base reactance **−j381 Ω**, so **+j381 Ω** of loading is needed. The brief's **+j400 Ω is within 5%** — good enough for a reference document. Required inductance:

- +j381 Ω → **8.5 µH** at 7.1 MHz
- +j400 Ω → **8.97 µH** at 7.1 MHz

Sanity check against ARRL Table 1 **[SRC]**: an 8 ft whip at 7.2 MHz needs 20 µH base-loaded. A 17 ft whip is much longer, so needing less than half that (8.5 µH) is the right direction and magnitude.

**Caveat for centre loading:** ARRL Table 1 shows the 8 ft whip needs **20 µH base vs. 40 µH centre at 7.2 MHz — exactly 2×.** **[SRC]** Applying that to the 17 ft whip **[DERIVED]**: a centre-loaded 17 ft whip on 40 m needs **≈ 17 µH, X_L ≈ +j760 Ω**. That doubling is the price of centre loading and it feeds straight into §4.

### 3.2 The arithmetic — CONFIRMED

**[DERIVED]** R_C = X_L / Q with X_L = 400 Ω:

| Q | R_C = 400/Q | Brief said | Verdict |
|---|---|---|---|
| 100 | **4.00 Ω** | 4 Ω | ✅ **correct** |
| 300 | **1.333 Ω** | 1.3 Ω | ✅ **correct** |

### 3.3 Resulting efficiency — coil loss only (R_rad = 8 Ω)

**[DERIVED]** η = R_rad / (R_rad + R_C):

| Q | R_C (Ω) | R_feed (Ω) | Efficiency | Loss vs. lossless |
|---|---|---|---|---|
| 50 | 8.00 | 16.00 | **50.0 %** | −3.01 dB |
| 100 | 4.00 | 12.00 | **66.7 %** | −1.76 dB |
| 200 | 2.00 | 10.00 | **80.0 %** | −0.97 dB |
| 300 | 1.33 | 9.33 | **85.7 %** | −0.67 dB |
| 400 | 1.00 | 9.00 | **88.9 %** | −0.51 dB |

**Q=100 → Q=300 buys 1.09 dB** in the coil-only case.

### 3.4 The same example with realistic ground loss — the part that matters

**[DERIVED]** Adding R_G in series. R_G = 10 Ω is what ARRL's own 8 ft whip model implies (§2.4); R_G = 25 Ω is a defensible figure for a few short radials on poor soil.

| Q | R_C | **R_G = 0** | **R_G = 5 Ω** | **R_G = 10 Ω** | **R_G = 25 Ω** |
|---|---|---|---|---|---|
| 50 | 8.00 | 50.0 % (−3.0 dB) | 38.1 % (−4.2 dB) | 30.8 % (−5.1 dB) | 19.5 % (−7.1 dB) |
| 100 | 4.00 | 66.7 % (−1.8 dB) | 47.1 % (−3.3 dB) | 36.4 % (−4.4 dB) | 21.6 % (−6.6 dB) |
| 200 | 2.00 | 80.0 % (−1.0 dB) | 53.3 % (−2.7 dB) | 40.0 % (−4.0 dB) | 22.9 % (−6.4 dB) |
| 300 | 1.33 | 85.7 % (−0.7 dB) | 55.8 % (−2.5 dB) | 41.4 % (−3.8 dB) | 23.3 % (−6.3 dB) |
| 400 | 1.00 | 88.9 % (−0.5 dB) | 57.1 % (−2.4 dB) | 42.1 % (−3.8 dB) | 23.5 % (−6.3 dB)|

**Read down the last column.** With 25 Ω of ground loss, going from a Q=100 coil to a Q=400 coil buys **0.35 dB** — inaudible. With a perfect ground it buys 1.25 dB. This is the numerical form of W8JI's "doubling Q over poor ground gives 0.8 dB" result **[SRC]** and it is the central practical lesson for POTA operators: **radials before coil quality.**

For scale, ARRL supplies the S-unit translation: **"an antenna having 25% efficiency has a signal loss of 6 dB (approximately one S unit) below a quarter-wave vertical antenna over perfect ground. An antenna efficiency in the neighborhood of 6% will produce a signal strength on the order of two S units or about 12 dB below the same quarter-wave reference vertical."** **[SRC]** — ARRL Ch. 16.

---

## 4. Base vs. center loading

### 4.1 The mechanism — verified, with a correction to the ratio

The brief's stated mechanism is correct and ARRL states it in almost the same words:

> "Base loading requires the lowest value of inductance for a fixed-length antenna, and as the coil is placed farther up the whip, the necessary value increases. This is because the capacitance of the shorter antenna section (above the coil) to the car body is now lower (higher capacitive reactance), requiring more inductance to tune the antenna to resonance. **The advantage is that the current distribution on the whip is improved, which increases the radiation resistance. The disadvantage is that requirement of a larger coil also means the coil size and losses increase.** Center loading has been generally accepted as a good compromise with minimal construction problems. **Placing the coil 2/3 the distance up the whip seems to be about the optimum position.**"

**[SRC]** — ARRL Antenna Book Ch. 16, "Base Loading and Center Loading."

Note the last sentence: ARRL's optimum is **2/3 of the way up, not the midpoint.**

### 4.2 The radiation-resistance multiplier — measured against ARRL Table 1

**[DERIVED]** from ARRL Ch. 16 Table 1 **[SRC]**, centre R_R ÷ base R_R:

| f (MHz) | Base R_R (Ω) | Center R_R (Ω) | **Ratio** |
|---|---|---|---|
| 1.8 | 0.1 | 0.2 | **2.00×** |
| 3.8 | 0.35 | 0.8 | **2.29×** |
| 7.2 | 1.35 | 3.0 | **2.22×** |
| 10.1 | 2.8 | 5.8 | **2.07×** |
| 14.2 | 5.7 | 11.0 | **1.93×** |
| 18.1 | 10.0 | 19.0 | **1.90×** |
| 21.25 | 14.8 | 27.0 | **1.82×** |

> **Correction to the brief: the multiplier is 1.8–2.3×, not 1.5–2×.** It is largest on the low bands (where the antenna is most severely short) and falls toward 1.8× by 15 m. On 40 m — the band of interest — it is **2.2×**.

Also **[DERIVED]** from the same table: **the required inductance exactly doubles** going base → centre at 7.2 MHz (20 → 40 µH), and roughly doubles across all bands (1.8 MHz: 345 → 700 µH; 3.8: 77 → 150; 10.1: 9.5 → 20; 14.2: 4.5 → 8.6). So R_C doubles too, at constant Q.

### 4.3 The net dB advantage — 1–3 dB confirmed, but only on the low bands

**[DERIVED]** Efficiency = R_R / Feed R, using ARRL Table 1's Feed R column (Q = 300, ground loss included) **[SRC]**:

| f (MHz) | Base efficiency | Center efficiency | **Net advantage** |
|---|---|---|---|
| 1.8 | 0.43 % (−23.6 dB) | 0.59 % (−22.3 dB) | **+1.31 dB** |
| 3.8 | 2.19 % (−16.6 dB) | 3.64 % (−14.4 dB) | **+2.21 dB** |
| **7.2** | **9.00 % (−10.5 dB)** | **15.79 % (−8.0 dB)** | **+2.44 dB** |
| 10.1 | 23.3 % (−6.3 dB) | 32.2 % (−4.9 dB) | **+1.40 dB** |
| 14.2 | 47.5 % (−3.2 dB) | 57.9 % (−2.4 dB) | **+0.86 dB** |
| 18.1 | 71.4 % (−1.5 dB) | 86.4 % (−0.6 dB) | **+0.82 dB** |
| 21.25 | 92.5 % (−0.3 dB) | 93.1 % (−0.3 dB) | **+0.03 dB** |

> **Verdict on the brief's "1–3 dB net advantage": CONFIRMED for 160–30 m, with a peak of ~2.4 dB on 40 m.** But it collapses above 30 m — **under 1 dB on 20/17 m and essentially zero on 15 m.** For a 17 ft whip, which is already a quarter wave on 20 m, centre loading is pointless on the high bands.

### 4.4 The mechanism that actually produces the gain — important and non-obvious

**[DERIVED]** Run the 7.2 MHz case **without** ground loss, using only R_R and R_C from ARRL Table 1 at Q = 300:

- Base: 1.35 / (1.35 + 3.0) = **31.0 %**
- Centre: 3.0 / (3.0 + 6.0) = **33.3 %**
- Net advantage: **0.31 dB**

Now put ARRL's own ~10.65 Ω of ground loss back in:

- Base: 1.35 / 15 = **9.0 %**
- Centre: 3.0 / 19 = **15.8 %**
- Net advantage: **2.44 dB**

> **This is the real story and it should be in the published document.** Centre loading buys almost nothing when the coil is the only loss, because doubling R_rad *and* doubling R_C very nearly cancel. Its benefit comes almost entirely from raising R_rad against the **fixed** losses — ground/radial system resistance, connector and conductor loss — that do not scale with coil size. **The worse your radial system, the more centre loading is worth.** Conversely, if you have an excellent ground system, base loading with a big high-Q coil is nearly as good and much easier to build and support mechanically.

### 4.5 Related quantified data point — top loading

W8JI, for a 10-electrical-degree antenna: **top loading vs. base loading = 9.8 dB over perfect ground, 8 dB over poor ground**; efficiency 5.2 % base vs. 26 % top (perfect ground, Q = 200/400 cases), and 0.96 % base vs. 4.1 % top with 20 Ω of ground loss. **[SRC]** — `https://new.w8ji.com/mobileantennas-shortverticals-loadingcoil-lossandloading-coil-current/`

Capacitance hat / top loading is dramatically more effective than moving the coil up. ARRL notes the practical objection: **"the wind resistance of the hat makes it somewhat unwieldy for mobile use."** **[SRC]** — ARRL Ch. 16. For a *stationary* POTA vertical that objection is much weaker, which is worth saying in the published document.

---

## 5. Steel vs. aluminium as the conductor — HIGH PRIORITY

### 5.1 The physics, and the sourced constants

Skin depth: **δ = √(ρ / (π f μ₀ μ_r))**. Surface resistivity **R_s = ρ/δ = √(π f μ₀ μ_r ρ)**. So for two materials at the same frequency:

> **R_s(steel) / R_s(alu) = √( (ρ_steel · μ_r,steel) / (ρ_alu · μ_r,alu) )**

The ferromagnetic term is inside the square root alongside resistivity — which is why steel is bad out of proportion to its DC resistance.

Sourced material constants:

| Material | ρ (Ω·m) | μ_r | Source |
|---|---|---|---|
| **Aluminium 6061-T6** | **4.000 × 10⁻⁸** (43.00 % IACS) | 1 | **[SRC]** — see below |
| **Aluminium 6063-T6/T83** | **3.300 × 10⁻⁸** (53.00 % IACS) | 1 | **[SRC]** — see below |
| Zinc | 5.9 × 10⁻⁸ | 1 | UNSOURCED — do not publish |
| Low-carbon steel | 1.6 × 10⁻⁷ | see below | UNSOURCED — do not publish |
| Stainless 304 | 7.2 × 10⁻⁷ | ~1 (non-magnetic austenitic) | Partially sourced — see 5.4 |

**[SRC]** for the aluminium figures — "Conductivity and Resistivity Values for Aluminum & Alloys," NDT Supply reference chart, citing ALASM (Aluminum Association / ASM handbook data):
`https://content.ndtsupply.com/media/Conductivity_Al%20Reference%20Chart.pdf` → `sources/ndtsupply-conductivity-iacs-reference-chart.pdf`

Verbatim rows from that chart:

| Alloy | % IACS | Resistivity (Ω·m) | Reference |
|---|---|---|---|
| 6061-T6 | 43.00 | 4.000 × 10⁻⁸ | ALASM |
| 6061-T6 and -T9 | 40.00 – 44.80 | 4.066 × 10⁻⁸ | NDT Mag |
| 6063-T6 and T83 | 53.00 | 3.300 × 10⁻⁸ | ALASM |
| 6063-T5 | 55.00 | 3.200 × 10⁻⁸ | ALASM |

The values I computed with (4.01 × 10⁻⁸ and 3.32 × 10⁻⁸) agree with the sourced figures to better than 0.5 %, so **the computed table in §5.2 stands as published.**

> **Note for the reference document: 6063 is ~17 % more conductive than 6061.** Both are common in antenna tubing (DX Engineering stocks both). The RF resistance difference is √(4.000/3.300) = **1.10×** — about 0.4 dB in a *pure-conductor-loss* comparison, and far less than that once R_rad and ground loss are included. **Not worth paying for; pick on mechanical grounds.**

> **REMAINING GAP: resistivity for zinc and low-carbon steel, and μ_r for low-carbon steel at HF, are still uncited.** These are standard textbook values and the arithmetic is correct given them, but **they need a handbook citation before publication.** The steel μ_r in particular is the single least certain input in this entire document (see the sensitivity band below).

### 5.1a μ_r for steel at HF — the honest answer is that nobody publishes it

This is the least certain input in this entire document, and the most reputable source found says so explicitly. Keith Armstrong, writing in *In Compliance Magazine* (an EMC engineering trade publication):

> "Ferromagnetic conductors such as nickel, iron, steel, etc. have much smaller skin depths below some frequency, due to having a relative permeability (μ_R) greater than 1. So we see that at, say, 60 Hz, one skin depth in copper is about 8.5 mm, and in aluminum it is about 10.6 mm, but **in a particular grade of mild steel (resistivity 10 Ω-meters, relative permeability 200) it reduces to about 1.5 mm.** **All ferromagnetic materials lose all their relative permeability above some frequency, but in my experience this information is never provided for commodity metals such as mild or stainless steels.**"

**[SRC]** — Keith Armstrong, "Skin Effect and Surface Currents," *In Compliance Magazine*.
`https://incompliancemag.com/article/skin-effect-and-surface-currents/` → `sources/incompliance-skin-effect-surface-currents.html`

The published claims genuinely contradict each other:

| Claim | μ_r | Source quality |
|---|---|---|
| "a particular grade of mild steel... relative permeability 200" (at 60 Hz) | 200 | **[SRC]** In Compliance — reputable, but stated at 60 Hz |
| "relative permeability can range from 100 to over 10,000" (ferromagnetic conductors generally) | 100–10,000 | **[SRC]** In Compliance — general statement |
| "typical mild steel has a relative permeability of around 300 at low frequencies, **falling to 1 as frequencies increase above 100 kHz**" | → 1 above 100 kHz | *surfaced in search, primary source not traced* — **if true, steel would be no worse than its resistivity implies and the whole §5 penalty collapses to √(1.6e-7/4.0e-8) = 2× rather than 20×** |
| "a typical carbon steel may have a relative magnetic permeability μ_r = 400" | 400 | *surfaced in search, primary source not traced* |
| "the relative magnetic permeability of carbon steel may increase the electrical resistance of a carbon steel pipe by a factor of 20 at radio frequencies" | implies ~100 | *surfaced in search, primary source not traced* |
| "**Stainless steel has a relative permeability of 1**"; 1 m of AWG14 at 100 MHz gives **mild steel 49 Ω vs. copper 0.5 Ω** (98×) | implies high | *[SRC, weak — forum]* `https://www.physicsforums.com/threads/will-steel-wire-work-as-well-as-copper-for-antennas.692056/` |

> **This disagreement is not resolvable from the sources available, and the published document must not hide it.** The claim "μ_r falls to 1 above 100 kHz" and the claim "μ_r = 400 at RF" cannot both be true, and they differ by a factor of 20 in the final answer.
>
> **Recommended treatment for publication: give the sensitivity band, not a single number.** The §5.2 table already does this (μ_r = 50 / 100 / 200 / 500 → 14× / 20× / 28× / 45×). State that the true value for commodity zinc-plated threaded rod is **not published by anyone**, per Armstrong, and that the penalty is therefore **somewhere between roughly 2× (if μ_r → 1 at HF) and 45× (if μ_r = 500)**, with the weight of evidence favouring the 14–28× region.
>
> **Fortunately the practical conclusion in §5.4 is robust across the whole band**: even at the pessimistic 45×, three feet of 3/8 rod costs well under 1 dB in a realistic portable system. **The uncertainty in μ_r does not change the advice.** That is worth stating explicitly — it is why this gap is tolerable.

I use **μ_r = 100** as the central case below and show 50/200/500 as the sensitivity band.

### 5.2 Computed surface resistivity at 7.1 MHz

**[DERIVED]** — arithmetic sound, input constants pending citation (see 5.1):

| Material | δ at 7.1 MHz | R_s (mΩ/square) | **× Al 6061** |
|---|---|---|---|
| Copper (annealed) | 24.8 µm | 0.695 | 0.7× |
| **Aluminium 6061-T6** | **37.8 µm** | **1.060** | **1.0× (reference)** |
| Aluminium 6063-T832 | 34.4 µm | 0.965 | 0.9× |
| Zinc | 45.9 µm | 1.286 | 1.2× |
| Stainless 304 (non-magnetic) | 160.3 µm | 4.49 | **4.2×** |
| Steel, μ_r = 50 | 10.7 µm | 14.97 | **14×** |
| **Steel, μ_r = 100** | **7.6 µm** | **21.18** | **20×** |
| Steel, μ_r = 200 | 5.3 µm | 29.95 | **28×** |
| Steel, μ_r = 500 | 3.4 µm | 47.35 | **45×** |

Note the μ_r = 100 case lands on **exactly 20×**, matching the independently-surfaced "factor of 20 at radio frequencies" figure above. That agreement is reassuring but both need proper sourcing.

### 5.3 Ohms per foot for real sections at 7.1 MHz — the number the brief asked for

**[DERIVED]** R per unit length = R_s / (2πa), δ ≪ a:

| Section | **Ω/ft** | Ω/m |
|---|---|---|
| **1/4-20 zinc-plated steel threaded rod** (μ_r=100) | **0.324** | 1.062 |
| **3/8-16 zinc-plated steel threaded rod** (μ_r=100) | **0.216** | 0.708 |
| 3/8-16 steel threaded rod (μ_r=200) | 0.305 | 1.001 |
| 1/2-13 steel threaded rod (μ_r=100) | 0.162 | 0.531 |
| 3/8 in stainless 304 rod (μ_r=1) | 0.0458 | 0.150 |
| 3/8 in aluminium rod | 0.0108 | 0.0354 |
| 3/4 in (19 mm) aluminium tube | 0.0054 | 0.0177 |
| **1 in (25 mm) aluminium tube** | **0.00405** | 0.0133 |
| 1-1/4 in (32 mm) aluminium tube | 0.00324 | 0.0106 |

> **Headline: 3/8 in zinc-plated steel threaded rod is ≈ 53× the RF resistance per foot of 1 in aluminium tube at 7 MHz** — 0.216 Ω/ft vs. 0.0041 Ω/ft. That 53× is **20× from the material** (ferromagnetic skin effect) **× 2.7× from the smaller circumference.**

### 5.4 But how many dB? — the honest answer, which is smaller than the ohms suggest

**[DERIVED]** Substituting steel rod for aluminium tube in the maximum-current lower section, added into a realistic 40 m feedpoint budget:

| Rod length | Added R | In R_feed = 17 Ω (R_rad 8, coil Q100 = 4, R_G 5) | In R_feed = 22 Ω (R_G 10) | In R_feed = 11.3 Ω (coil Q300, R_G 2) |
|---|---|---|---|---|
| 1 ft (0.3 m) | +0.21 Ω | **0.05 dB** | 0.04 dB | 0.08 dB |
| 2 ft (0.6 m) | +0.42 Ω | **0.11 dB** | 0.08 dB | 0.16 dB |
| 3 ft (0.9 m) | +0.64 Ω | **0.16 dB** | 0.12 dB | 0.24 dB |
| 4 ft (1.2 m) | +0.85 Ω | **0.21 dB** | 0.16 dB | 0.31 dB |
| 6 ft (1.8 m) | +1.27 Ω | **0.31 dB** | 0.24 dB | 0.46 dB |

> **Verdict: real, directionally correct, but small — 0.05 to 0.5 dB for realistic portable geometry.** The 53×-per-foot figure is genuinely alarming and genuinely true, but it is 53× of a very small number, and it is diluted by the 8 Ω of radiation resistance and 5–25 Ω of ground loss it sits in series with.
>
> **Do not let the document imply that steel hardware is a major loss mechanism in a portable vertical. It is not — the radial system is, by an order of magnitude.** The honest framing is: *steel threaded rod costs you a tenth to half a dB; your three radials cost you three to six. Fix the radials.*
>
> The case where steel *does* become serious: a long steel section (6+ ft), a thin one (1/4 in), a high-μ_r alloy, and an otherwise excellent system (high-Q coil, many radials) where the total R_feed is small. The Q300/R_G=2 column shows 0.46 dB for 6 ft of rod — and in a system that good, half a dB is worth having.

**Stainless steel is the useful middle case:** at 4.2× aluminium's R_s it is 5× *better* than mild steel, because austenitic 304 is non-magnetic (μ_r ≈ 1) and only its high resistivity hurts. This matters because most commercial whips are stainless — Wolf River's is described as **"a stainless 102″ (8.5 foot) whip"** and the coil hardware as **"heavy duty corrosive resistant stainless steel."** **[SRC]** — `https://www.wolfrivercoils.com/SB1000.html` → `sources/wolfriver-sb1000.html`. **A stainless whip is a defensible engineering choice; a mild-steel one would not be.**

### 5.5 Zinc plating does NOT rescue you — a clean, checkable finding

If the zinc layer were thicker than a skin depth, current would run in the zinc (μ_r = 1) and the steel underneath would be irrelevant. It is not.

**[DERIVED]** Zinc skin depth vs. ASTM B633 plating classes:

| Band | Zinc δ | Fe/Zn 5 (5 µm) | Fe/Zn 8 (8 µm) | Fe/Zn 25 (25 µm) |
|---|---|---|---|---|
| 160 m (1.8 MHz) | 91.1 µm | 0.05 δ | 0.09 δ | 0.27 δ |
| 80 m (3.6 MHz) | 64.4 µm | 0.08 δ | 0.12 δ | 0.39 δ |
| **40 m (7.1 MHz)** | **45.9 µm** | **0.11 δ** | **0.17 δ** | 0.54 δ |
| 20 m (14.2 MHz) | 32.4 µm | 0.15 δ | 0.25 δ | 0.77 δ |
| 10 m (28.5 MHz) | 22.9 µm | 0.22 δ | 0.35 δ | 1.09 δ |

Commercial zinc-plated hardware is typically Fe/Zn 5 or Fe/Zn 8 — **0.1 to 0.2 skin depths at 7 MHz.** The current passes straight through the plating into the steel.

> **The zinc on zinc-plated hardware is corrosion protection, not an RF conductor.** It is roughly one-tenth of a skin depth at 40 m. Even the heaviest common class (Fe/Zn 25, 25 µm) only reaches one skin depth up at 10 m.
>
**[SRC]** for the ASTM B633 thickness classes — **"ASTM B633 specifies four standard thickness classes: 25 μm, 12 μm, 8 μm, and 5 μm,"** designated **Fe/Zn 5, Fe/Zn 8, Fe/Zn 12, Fe/Zn 25**, the number being the minimum thickness in micrometres. Fe/Zn 5 is specified for indoor/mild service, Fe/Zn 8 for indoor with moderate corrosion exposure, Fe/Zn 12 for outdoor/average exposure, and Fe/Zn 25 for severe corrosive environments.
`https://plateco.net/blog/what-is-astm-b633-guide/` → `sources/plateco-astm-b633-zinc-thickness-classes.html`
Standard itself (paywalled, not fetched): ASTM B633-19/23, *Standard Specification for Electrodeposited Coatings of Zinc on Iron and Steel*, `https://www.astm.org/Standards/B633.htm`

*(Source-quality note: plateco.net is a commercial plating vendor, not the standard. The class designations and thicknesses are uncontroversial and consistent across several independent vendor and standards-summary pages, but **for publication, cite ASTM B633 directly** — it is a paywalled purchase.)*

> **The argument itself is now sound end-to-end:** zinc skin depth at 7.1 MHz is 45.9 µm **[DERIVED]** from a still-uncited zinc resistivity (see §5.1 gap), and the standard plating classes an operator will actually encounter on hardware-store threaded rod are 5–8 µm **[SRC]**. That is 0.11–0.17 skin depths. **The plating cannot carry the RF current.**

This corroborates the one relevant quote found: **"Galvanized steel wire will have a layer of zinc which may be thick enough to carry your RF current, or maybe not, you would have to know the plating thickness and do the math. With an effective zinc coating the resistive loss is very small but if the permeability is 100 there is a factor of 10 increase in the loss."** *[SRC, weak — forum]* — `https://www.physicsforums.com/threads/will-steel-wire-work-as-well-as-copper-for-antennas.692056/`. **I did the math: the plating is not thick enough.**

*(Note: hot-dip galvanising is much thicker than electroplating — often 50–100 µm — and would behave differently. Zinc-plated hardware-store threaded rod is electroplated, not hot-dipped.)*

### 5.6 Does the helical thread groove lengthen the current path?

> **UNSOURCED — do not publish.** I could not find any source, experimental or theoretical, addressing RF current path length on threaded rod.

What can be said on physical grounds, clearly labelled as reasoning rather than a sourced claim:

**[REASONING, unsourced]** RF current distributes to minimise total impedance, which at 7 MHz is dominated by inductance, not resistance. A helical detour into and out of each thread root is a longer path *and* a higher-inductance path than bridging straight across the crests. The current should therefore run predominantly along the crests, and the effective path lengthening should be far less than the geometric surface-length ratio. For 3/8-16 rod the thread pitch is 1/16 in with a thread depth of roughly 0.036 in; if current followed the groove contour exactly the path would lengthen by roughly 2×, but it almost certainly does not.

There is a competing second-order effect — the reduced conducting cross-section at the thread roots and the crest geometry concentrating current — that pushes the other way. **Net: unknown, probably small compared with the 20× ferromagnetic penalty, and not worth claiming a number for.**

> **Recommendation for the published document: state the ferromagnetic penalty (well-founded) and say explicitly that the thread-groove path-length question is unresolved.** Do not assert a multiplier.

---

## 6. Common-mode chokes — Jim Brown K9YC

Primary source: **"A Ham's Guide to RFI, Ferrites, Baluns, and Audio Interfacing," Revision 7, January 2019.**
`http://www.audiosystemsgroup.com/RFI-Ham.pdf` → `sources/k9yc-rfi-ferrites-common-mode-chokes.pdf`
Companion: **"2018 Choke Cookbook."** `http://k9yc.com/2018Cookbook.pdf` → `sources/k9yc-2018-choke-cookbook.pdf`

*(Note: the paper's actual title is "A Ham's Guide to RFI, Ferrites, Baluns, and Audio Interfacing" — the brief's "RFI, Ferrites, and Common Mode Chokes for Hams" is a near-miss. Cite the real title.)*

*(Note: `audiosystemsgroup.com` and `k9yc.com` serve these over plain HTTP; HTTPS fetches failed with a TLS version error. Use `http://` URLs.)*

### 6.1 Common-mode impedance targets — the four criteria

K9YC gives four separate reasons a choke needs impedance, which is a better framing than a single number:

> "**Dissipation** — the choking impedance must be high enough to reduce common mode current to the level such that the choke cannot overheat and damage the core or the coax. **Pattern Distortion** — we would like the choking impedance to be high enough so that feedline current does not distort the pattern of the antenna. **Noise Coupling** — the choking impedance should be high enough that any noise current that may be received on the feedline behaving as an antenna cannot flow onto the intentional antenna. **RFI Prevention** — the choking impedance should be high enough that the feedline does not radiate transmitter current near susceptible equipment in your home (or a neighbor's)."

**[SRC]**

The numeric targets, in his own words:

> "Traditionally, 'choke baluns' have been built around the assumption that a choking impedance on the order of **500 Ω** was enough. Maxwell considered **1,000 Ω** sufficient to eliminate pattern distortion... Chuck Counselman, W1HIS, suggested that a choking impedance of **5,000 Ω** as a more suitable target value to optimize noise suppression. **My work and experience prove him correct.**"

> "For good noise suppression, the series choking impedance should be as high as possible. Again, **5,000 ohms is a good target value, and more could be better**."

**[SRC]** — both quotes, K9YC RFI guide, "Using Common Mode Chokes As Baluns" / "Choking Impedance and Noise Suppression."

| Purpose | Target common-mode impedance |
|---|---|
| Legacy assumption (inadequate) | 500 Ω |
| Maxwell — eliminate pattern distortion | 1,000 Ω |
| **W1HIS / K9YC — optimise noise suppression** | **5,000 Ω** |

### 6.2 Measured receive noise-floor improvement — the quantitative rule

This is the figure the brief asked for, and K9YC gives it as a formula rather than a single measurement:

> "Noise coupled from the feedline to the antenna will be reduced by **20 log (I2/I1) dB**, where I2 and I1 are the common mode noise current with and without the choke. Once you've added enough choking impedance that the common mode current is dominated by that impedance, the noise reduction is **20 log (Z1/Z2) dB**... In other words, **you get 6 dB of noise reduction for each halving of the current or doubling of the series impedance.** This simple math explains why a 5K ohm choke is better than a 1K ohm choke!"

**[SRC]** — K9YC RFI guide, "How Much Noise Reduction?"

**[DERIVED]** Going from the traditional 500 Ω choke to K9YC's 5,000 Ω target = 20·log(10) = **20 dB of common-mode noise reduction** — over three S-units on the noise that arrives via the feedline.

> **He does not publish a single headline "I measured X dB of noise floor improvement" figure.** The 6 dB-per-doubling rule is what he gives, and it is more useful. **Any specific "K9YC measured N dB improvement" claim would be UNSOURCED — do not publish.**

### 6.3 Chokes at both ends? — YES, qualified

K9YC's answer is conditional, and he gives the condition:

> "Do we need chokes on both ends of that cable? The answer is, **it depends.** ... [equipment that] is radiating VHF trash is far more likely to need chokes at both ends."

**[SRC]**

But for **receiving antennas** he is unambiguous, and states his own practice:

> "**Receiving Antennas benefit significantly from the addition of a common mode choke to isolate the antenna from its feedline. Both ends of the RG6 feedline to each of my Beverages takes 8 turns through one of the Big Clamp-Ons.**"

**[SRC]** — K9YC RFI guide, "A Common-Mode Choke as an 'Egg Insulator'" section.

And he gives the general rule for long feedlines — directly applicable to a POTA setup where the coax runs back to a vehicle:

> "Use chokes as 'egg insulators' on a feedline that is longer than about **λ/4** at the frequency of an antenna that it could interfere with... **Use enough chokes that the longest piece of un-choked line is less than about λ/4.** Chokes are most important on lines that are approximately in parallel with the antenna in question."

**[SRC]**

**[DERIVED]** λ/4 on 40 m is **34.6 ft (10.5 m)**. A typical POTA deployment with 50–100 ft (15–30 m) of coax **exceeds this** and by K9YC's own rule wants more than one choke.

He also records a first-hand case of feedline interaction killing a vertical:

> "I noticed that the vertical wasn't working at all on 80, and wasn't working nearly as well as it originally did on 160. On a hunch, I added a common mode choke at the transmitter end of the feedline for the fan dipole and **the 80/160 vertical started working again!**"

**[SRC]**

> **Recommendation for the document: choke at the feedpoint (mandatory — this is the current balun that decouples the feedline from the radial system) AND at the radio (strongly recommended, and required by K9YC's λ/4 rule for typical POTA coax runs).** For a vertical whose "other half" is a sparse radial field, the feedpoint choke is doing structural work, not just RFI cleanup: without it the coax shield becomes an unplanned radial.

### 6.4 Which mix, and how many turns — K9YC's own numbers

**Mix: #31 for HF.** In his words:

> "Fair-Rite's relatively new **#31** material (introduced around 2004)... The new #31 material is useful because it exhibits **both of the resonances** in our equivalent circuit... The result is that a single choke on #31 [covers more bands] than for #43. As we will learn later, **#31 also has somewhat better temperature characteristics at HF**."

> "The #31 material has somewhat better temperature characteristics, **especially on the lower HF** [bands]."

> "#31 or #43 material will give us at least **2k ohms** choking impedance between **10 MHz and 30 MHz**." *(this is for small, few-turn chokes)*

**[SRC]** — K9YC RFI guide.

**Toroid vs. beads, for HF:**

> "A multi-turn choke on the right toroid is a far more efficient use of ferrite material, because **impedance is multiplied by the square of the turns ratio**, so **a multi-turn toroidal choke is the clear winner below 30 MHz.**"

**[SRC]**

**Turns — from the 2018 Choke Cookbook, single Fair-Rite #31 2.4 in (61 mm) o.d. toroid (part 2631803802).** Values in parentheses are the achieved common-mode resistance R_S. **[SRC]** — `http://k9yc.com/2018Cookbook.pdf` Table 2.

| Band | RG400 | Teflon #12 | NM/THHN #12 |
|---|---|---|---|
| 160 m | 18 t (10 kΩ) | 18 t (9.5 kΩ) | 18 t (9.5 kΩ) |
| 80 m | 16 t (8 kΩ) | 15–16 t (6.5 kΩ) | 15 t (7 kΩ) |
| **40 m** | **14 t (6.2 kΩ)** | **15 t (6.5 kΩ)** | **14 t (6 kΩ)** |
| 30 m | 14 t (6.5 kΩ) | 14 t (6 kΩ) | 13–14 t (5.5 kΩ) |
| 20 m | 13 t (5.4 kΩ) | 13 t (5.5 kΩ) | 12–13 t (5 kΩ) |
| 15 m | 11–12 t (4.8 kΩ) | 11–12 t (4.7 kΩ) | 11 t (5 kΩ) |
| 10 m | 10 t (4.4 kΩ) | 10 t (4.3 kΩ) | 10–11 t (4.2 kΩ) |

**Multi-band, single 2.4 in (61 mm) #31 toroid — the practical POTA choice:**

| Coverage | Winding |
|---|---|
| **80–20 m** | **13 turns RG400 → ≥5 kΩ on all four bands** |
| 80–20 m | 13 turns Teflon #12 → 5 kΩ all four bands |
| 80–20 m | 13 turns NM/THHN #12 → 5 kΩ all bands |
| 40–15 m | 13 t RG400 (4.8 kΩ 40–30 m, 5 kΩ 20 m, 4.8 kΩ 15 m) |
| 80–30 m | 15 t Teflon #12 (6.5 kΩ 80–40, 5.5 kΩ 30 m) |

**[SRC]** — 2018 Choke Cookbook Tables 2 and 3.

> **One 2.4 in (61 mm) Fair-Rite #31 toroid with 13 turns of RG400 gives ≥5 kΩ from 80 through 20 m — K9YC's full noise-suppression target across the core POTA bands, in a single small part.** This is the recommendation to put in the document.

**Chokes in series:**

> "In general, any combination of chokes can be used in series to provide the desired choking impedance over the desired bandwidth. **Their combined choking impedance, R_S, will be the sum of their R_S values on each band.**"

**[SRC]** — Cookbook. So a feedpoint choke and a radio-end choke *add*, and two 13-turn RG400 chokes give ~10 kΩ.

**Insertion loss is negligible:**

> "**The greatest attenuation for a recommended choke** on a recommended band **is 0.06 dB for Teflon, 0.07 dB for RG400, and 0.1 dB for NM.**"

**[SRC]** — Cookbook, "The Spreadsheets." **A properly wound choke costs under 0.1 dB.** Worth stating explicitly — operators worry about this and shouldn't.

**Solenoid ("coiled-up coax," no ferrite) chokes — why they are not good enough:**

> "Solenoid baluns (coiled up coax) must be relatively large if they are to provide even relatively moderately high choking impedance (**typically 500 – 1,500 ohms**), and because they provide only inductance, they are **only useful when the feedline is not capacitive** (shorter than a quarter wave, VF near 0.98). And like any coil, capacitance between windings causes it to resonate at some high frequency, also rendering it useless."

**[SRC]** — K9YC RFI guide.

> **The "wrap 8 turns of coax around a water bottle" folk remedy tops out at 500–1,500 Ω — the level K9YC says is inadequate for noise suppression, and it is frequency-dependent in a way a ferrite choke is not.** Say so in the document.

---

## 7. External noise vs. receiver noise — the crossover

### 7.1 The ITU model

ITU-R P.372-17 gives median man-made noise as a straight line in log frequency:

> **F_am = c − d·log f** (f in MHz), valid **0.3 to 250 MHz**

with constants **[SRC]** — Recommendation ITU-R P.372-17, Part 6, Table 1:
`https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.372-17-202408-I!!PDF-E.pdf` → `sources/itu-r-p372-17-radio-noise.pdf`

| Environmental category | c | d |
|---|---|---|
| City (curve A) | 76.8 | 27.7 |
| Residential (curve B) | 72.5 | 27.7 |
| Rural (curve C) | 67.2 | 27.7 |
| Quiet rural (curve D) | 53.6 | 28.6 |
| Galactic noise (curve E) | 52.0 | 23.0 |

**Crucially for §8 below, ITU's Figure 39 is captioned: "Median values of man-made noise power *for a short vertical lossless grounded monopole antenna*."** **[SRC]** — P.372-17 Fig. 39.

### 7.2 External noise figure F_a by band — computed

**[DERIVED]** from the constants above. F_am in dB above kT₀b:

| Band | f (MHz) | City | Residential | Rural | Quiet rural | Galactic |
|---|---|---|---|---|---|---|
| 80 m | 3.60 | 61.4 | 57.1 | 51.8 | 37.7 | 39.2 |
| **40 m** | **7.10** | **53.2** | **48.9** | **43.6** | **29.3** | **32.4** |
| 30 m | 10.125 | 49.0 | 44.7 | 39.4 | 24.8 | 28.9 |
| 20 m | 14.20 | 44.9 | 40.6 | 35.3 | 20.6 | 25.5 |
| 17 m | 18.10 | 42.0 | 37.7 | 32.4 | 17.6 | 23.1 |
| 15 m | 21.30 | 40.0 | 35.7 | 30.4 | 15.6 | 21.4 |
| 12 m | 24.94 | 38.1 | 33.8 | 28.5 | 13.6 | 19.9 |
| **10 m** | **28.50** | **36.5** | **32.2** | **26.9** | **12.0** | **18.5** |

Note this is **man-made noise only**. On 40/80 m, **atmospheric (lightning) noise adds on top** and is often dominant at night — ITU-R P.372 devotes Figs. 13a–36c to it, keyed by season, 4-hour time block and geography. **[SRC]** — P.372-17, Part 5. The values above are therefore a **lower bound** for the low bands, which strengthens the conclusion below.

### 7.3 The crossover — S/N cost of antenna loss

**[DERIVED]** If the antenna has L dB of loss, both the wanted signal and the external noise arrive L dB weaker, but the receiver's own noise does not change. S/N degradation is:

> ΔS/N = L − 10·log[(10^(F_a/10) + 10^(NF/10)) / (10^((F_a−L)/10) + 10^(NF/10))]

Receiver noise figure NF = 13 dB used as the central case (typical modern HF transceiver, preamp off).

> **GAP: I did not obtain a citable measured noise figure for a specific portable HF transceiver (IC-705, KX2, FT-891, etc.).** The 10/13/17 dB bracket is a reasonable engineering range but **the specific NF figures are UNSOURCED — do not publish** without an ARRL Lab product-review MDS measurement to back them.

**S/N loss (dB) caused by antenna loss, NF = 13 dB:**

| Band | Residential 3 / 6 / 10 dB loss | Rural 3 / 6 / 10 dB | **Quiet rural 3 / 6 / 10 dB** |
|---|---|---|---|
| 80 m | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.01 | 0.01 / 0.04 / 0.13 |
| **40 m** | **0.00 / 0.00 / 0.01** | **0.00 / 0.01 / 0.03** | **0.10 / 0.29 / 0.82** |
| 30 m | 0.00 / 0.01 / 0.03 | 0.01 / 0.03 / 0.09 | 0.26 / 0.73 / 1.91 |
| 20 m | 0.01 / 0.02 / 0.07 | 0.03 / 0.08 / 0.22 | 0.59 / 1.58 / 3.66 |
| 17 m | 0.01 / 0.04 / 0.13 | 0.05 / 0.15 / 0.43 | 0.99 / 2.46 / 5.19 |
| **15 m** | 0.02 / 0.07 / 0.20 | 0.08 / 0.23 / 0.65 | **1.31 / 3.13 / 6.22** |
| **12 m** | 0.04 / 0.11 / 0.31 | 0.12 / 0.34 / 0.96 | **1.65 / 3.76 / 7.13** |
| **10 m** | 0.05 / 0.15 / 0.44 | 0.17 / 0.48 / 1.31 | **1.92 / 4.25 / 7.80** |

### 7.3a Independent corroboration — RSGB

The RSGB's noise leaflet states the general rule directly, and it is a clean citation for the whole premise:

> "On HF (3 - 30 MHz) there will always be noise picked up by the antenna, however well it is sited - this is called the ambient radio noise. This noise may be either man-made or natural, and **unless the receiving antenna is extremely inefficient, will be much greater than the thermal noise generated in the front-end of the receiver.** As frequencies rise into the VHF region, the natural noise decreases, **until above about 100 MHz the thermal noise in the receiver front-end becomes significant.**"

**[SRC]** — RSGB, "The Background Noise on the HF Amateur Bands," Dec 2017.
`https://rsgb.org/main/files/2017/12/221216-Noise-leaflet-issue-2.pdf` → `sources/rsgb-background-noise-hf-amateur-bands.pdf`

Two things to notice, both of which sharpen §7.4:

1. **RSGB puts the general HF/VHF crossover at ~100 MHz**, not inside HF. That is the answer for a *normal, well-sited* antenna and it is why the "HF is externally noise limited" rule of thumb exists.
2. **The escape clause is the whole point of this document: "unless the receiving antenna is extremely inefficient."** A coil-loaded 17 ft whip on 10 m at a quiet site is precisely the case RSGB's caveat is written for. The crossover moves down from ~100 MHz into the upper HF bands when you insert 6–10 dB of antenna loss at a quiet rural site — which is what the table in §7.3 shows numerically.

RSGB also gives the measurement threshold, useful as a sanity check in the field:

> "The essential requirement for any noise investigation is an antenna sensitive enough to enable the background noise to be observed **at least 6 dB above the preamplifier / receiver noise.**"

**[SRC]** — same.

**[DERIVED]** This gives the operator a direct field test: **switch the antenna out (or short the input). If the S-meter / noise level drops by less than ~6 dB, your receiver — not the band — is setting your noise floor, and antenna efficiency is now costing you receive performance.** On 40 m from a park the drop should be 20 dB or more. On 10 m from the same park with a lossy loaded whip it may be only a few dB. **This is the single most useful diagnostic in this section and it needs no equipment.**

For S-meter interpretation, RSGB gives the IARU Region 1 calibration: **S9 = 50 µV in 50 Ω = −73 dBm; each S-point is 6 dB; S1 = −121 dBm (0.21 µV).** **[SRC]** — same leaflet. Note their caution: "S meters are calibrated using a signal generator whereas the noise is broadband. This means that the indicated level will depend on the receiver bandwidth."

### 7.4 Verdict on the brief's claim — CONFIRMED, with the crossover identified

> **The brief's claim is correct.** On 40/80 m, **6 dB of antenna loss costs a full 6 dB on transmit and between 0.00 and 0.29 dB of receive S/N** — i.e. nothing you can hear. The signal and the noise go down together and the receiver never becomes the limiting factor.
>
> **The crossover is 12 m / 10 m, and it only happens at a quiet rural site.** That is exactly the POTA/SOTA case — a park or summit far from power lines.
>
> - **Quiet rural, 10 m, NF 13 dB: external noise F_a = 12.0 dB is BELOW the receiver's 13 dB noise figure.** The receiver is now the dominant noise source. 6 dB of antenna loss costs **4.25 dB** of receive S/N — most of it is real.
> - The same 6 dB of loss on 40 m at the same site costs **0.29 dB**.
>
> **Band-by-band summary of where the flip happens (quiet rural, NF 13 dB):** 80/40 m — receive-immune (<0.3 dB for 6 dB of loss). 30/20 m — transitional (0.7–1.6 dB). 17 m — 2.5 dB. **15/12/10 m — receive-limited (3.1–4.3 dB), loss now costs you on both ends.**
>
> **In a city or residential setting the crossover never happens on HF at all** — man-made noise stays 15–20 dB above the receiver even on 10 m, and 6 dB of antenna loss costs 0.15 dB on receive at 28 MHz. **The efficiency-doesn't-matter-on-receive rule is a rule about quiet sites and low bands, and it breaks in exactly the situation POTA operators are in on the high bands.**

**Practical consequence to state in the document:** on 40/80 m from a park, a lossy antenna is a *transmit* problem only — you will hear everyone who can hear you, and the asymmetry is real. On 10/12/15 m from the same park, loss hurts both directions, and a preamp genuinely helps (it lowers NF, restoring the external-noise-limited condition).

---

## 8. Man-made noise polarisation

### 8.1 The strongest available evidence — ITU's own reference antenna

**[SRC]** ITU-R P.372-17 Figure 39 is captioned **"Median values of man-made noise power for a short vertical lossless grounded monopole antenna."** The entire man-made-noise model in §7 — the c and d constants, the city/residential/rural curves — is **defined against a short vertical monopole.** ITU chose a vertical as the reference because that is what couples to this noise.
`https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.372-17-202408-I!!PDF-E.pdf` → `sources/itu-r-p372-17-radio-noise.pdf`

This is stronger evidence than any ham-press assertion: the international standard for radio noise measures man-made noise with a vertical, and its numbers are only valid for one.

**Independently corroborated by RSGB**, who describe the same reference condition:

> "In P.372, HF man-made noise levels are rms, median values, **quoted as if measured on lossless monopole antennas – monopoles over a perfect ground plane.** Man-made noise levels are divided into four categories: business, residential, rural and quiet rural."

**[SRC]** — RSGB, "The Background Noise on the HF Amateur Bands," Dec 2017.
`https://rsgb.org/main/files/2017/12/221216-Noise-leaflet-issue-2.pdf` → `sources/rsgb-background-noise-hf-amateur-bands.pdf`

RSGB adds a caveat worth carrying into the document — the categories are coarse and the rural/quiet-rural gap is suspiciously wide:

> "It is interesting to note that there is a **surprisingly large difference between rural and quiet rural**, which has led to speculation as to how the criteria were selected. **These noise levels are only useful in giving a general idea of what might be expected.**"

**[SRC]** — same. **[DERIVED]** That gap is 13.6 dB at 7.1 MHz and 14.9 dB at 28.5 MHz from the Table 1 constants. Since §7.4's crossover conclusion depends on which curve a park sits on, **present §7's quiet-rural numbers as a bound, not a prediction.**

Notably, RSGB's own EMCC measurement campaign (2014–2017) used **"tuned loops or horizontal dipole antennas"** for its rural and quiet-rural measurements **[SRC]** — i.e. they did *not* use the vertical monopole that P.372 specifies, which is itself an implicit acknowledgement that the antenna's polarisation changes the answer.

### 8.2 The mechanism

**[SRC]** — hamwaves.com, "HF Antennas: Vertical or Horizontal?" `https://hamwaves.com/vertical-horizontal/en/index.html`

> "**Vertically polarised man-made noise (QRM) propagates longer distances over ground than horizontally polarised man-made noise.**"

> "The capture area for vertically polarised man-made noise is much larger than that of horizontally polarised man-made noise — actually, **by a factor of the difference in ground wave propagation distance squared!**"

> "**Earth-to-cloud lightning (QRN) is vertically polarised.**"

The mechanism is sound and worth stating: ground-wave propagation strongly attenuates the horizontal component (the horizontal E-field is shorted by finitely-conducting earth), so vertical noise from distant sources survives and horizontal noise does not. A vertical antenna therefore integrates noise over a far larger catchment area than a horizontal one.

> **Note the source quality: hamwaves.com is a well-regarded ham technical site but this specific claim carries no citation there.** The ITU Figure 39 caption (§8.1) is the citable backing.

### 8.3 The dB figure — NOT adequately sourced

Search surfaced the assertions "**Most human-made noise is vertically polarized and of ground wave propagation**", "**Ground-mounted verticals are most susceptible to this category of noise, while a horizontal antenna generally shows an immediate 3 dB reduction**", and "**In the HF band, horizontal polarized antennas receive a lower level of external noise compared with that of the vertical polarized**" — but I could not pin the "3 dB" figure to a primary source with a URL.

> **"A horizontal antenna shows a 3 dB noise reduction vs. a vertical at equal efficiency" — UNSOURCED — do not publish.**

Two better-sourced leads exist and are **cached but not yet read** — these should be mined before publication:
- **Zhu et al., "Analysis of HF Receiving Antenna SNR and Application," *Radio Science*, 2022** — peer-reviewed, directly on topic. `https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021RS007343` — **FETCH BLOCKED: HTTP 403 from Wiley.** Search snippets attribute to it the statement that *"In the HF band, horizontal polarized antennas receive a lower level of external noise compared with that of the vertical polarized,"* but **I could not verify this against the paper itself and it must not be quoted as sourced.** This is the best remaining lead and needs manual retrieval or institutional access.
- **RSGB, "The Background Noise on the HF Amateur Bands," Dec 2017** — `https://rsgb.org/main/files/2017/12/221216-Noise-leaflet-issue-2.pdf` → `sources/rsgb-background-noise-hf-amateur-bands.pdf` **(cached, not yet read)**
- **ITU-R SM.1753-2**, methods for noise measurement, specifies antenna and polarisation — `sources/itu-r-sm1753-2-noise-measurement-methods.pdf` **(cached, not yet read)**
- **NTIA TR-02-390**, man-made noise measurements — `sources/ntia-tr-02-390-manmade-noise-vhf-uhf.pdf` **(cached, not yet read)**

### 8.4 The consequence, stated carefully

> **What can be said with support:** the international standard model for man-made radio noise is defined for a short vertical monopole, and the physics of ground-wave propagation gives a vertical a much larger effective catchment for man-made noise than a horizontal wire. It is therefore entirely expected that **a vertical will show a higher receive noise floor than a horizontal wire of identical efficiency at the same site**, and an operator who observes this is not imagining it and has not built a faulty antenna.
>
> **What cannot yet be said with support:** a specific dB figure for that difference.
>
> Combine this with §7: on 40/80 m the vertical's *efficiency* disadvantage costs nothing on receive, but its *polarisation* disadvantage does cost something real. **These are two different effects and the document should not conflate them.** The vertical's receive penalty relative to a dipole is about noise pickup, not about coil loss.

---

## 9. Commercial kit comparison

> **Prices: I have NO price data.** eBay and Amazon both blocked automated access (see §0), and the vendor pages retrieved do not list prices on the spec pages fetched. **Every price cell below is marked as missing rather than estimated.** Do not publish invented figures.

### 9.1 Wolf River Coils — Silver Bullet 1000 / TIA — SOURCED

**[SRC]** — `https://www.wolfrivercoils.com/SB1000.html` → `sources/wolfriver-sb1000.html`; and `https://wolfrivercoils.com/images_product/Silver_Bullet_1000_TIA.pdf` → `sources/wolfriver-sb1000-tia.pdf`

| Spec | Value | Quote |
|---|---|---|
| Band coverage (coil) | 80–10 m | "an 80 through 10 meter antenna coil" |
| Band coverage (TIA kit) | 10–80 m | "designed to work on the 10 to 80 meter amateur radio bands" |
| **Coil weight** | **1 lb 8 oz (0.68 kg)** | "it weighs one pound 8 ounces" |
| **Coil dimensions** | **15.5 × 3.25 in (394 × 83 mm)** | "The overall dimension is 15.5" x 3.25"" |
| Material | Stainless steel | "coil and hardware are made of heavy duty corrosive resistant stainless steel" |
| **Power rating** | **100 W SSB / 50 W CW / 20 W digital** | stated in both sources |
| Whip | User-supplied; tested 36 in to 102 in (0.91–2.59 m) | "tested and used with antenna whips from 102 inches to as little as 36 inches" |
| TIA kit contents | 1 coil, tripod, telescoping whip, **3 × 33 ft (10 m) radials** | "The system contains 1 Silver Bullet 1000 antenna coil, 3 33 foot ground radial, 1 telescoping whip and 1 tripod mount" |
| Tuner needed | No | "No antenna tuner is required" |
| **Price** | **NOT RETRIEVED** | — |
| **Setup time** | **NOT PUBLISHED** | — |
| **Efficiency / gain data** | **NONE PUBLISHED** | vendor publishes SWR plots only (Mini-VNA Pro, MFJ-269), no efficiency or gain |

**Vendor's own SWR data, 102 in (2.59 m) whip, mobile install on a car body:** 80 m tunes in ~80 kHz segments (3.995 / 3.975 / 3.935 MHz at 1.8 / 1.2 / 1.8 :1, and similar triplets stepping down the band). **[SRC]** — SB1000.html. Note this is a *vehicle* installation; a tripod-and-3-radials deployment will differ.

**Directly useful vendor admissions** (these are excellent troubleshooting corroboration — see §10):

> "**Radials are important and helps SWR as well as impedance, this helps tuning, and makes the antenna more broad banded.**"
> "**Keep the antenna at least 8 feet away from you when tuning. Being too close to the antenna can affect the SWR.**"
> "**Coax length can also make tuning on one band difficult, lengthening the coax as little as 5 feet or more sometimes helps.**"

**[SRC]** — TIA instruction sheet.

### 9.2 Gabil GRA-1899T — SOURCED

**[SRC]** — `https://ham-radio-antenna.net/gra_1899t_multiband_hf_80m_6m_3_5_50mhz_handheld_portable_telescopic_antenna.htm` → `sources/gabil-gra-1899t-specs.html`

| Spec | Value |
|---|---|
| Band coverage | **3.5 / 7 / 10 / 14 / 18 / 21 / 24 / 28 / 50 MHz (80 m – 6 m)**, incl. WARC |
| **Whip extended** | **65 in = 5.4 ft (165.1 cm)** |
| Whip collapsed | 18.8 in (47.8 cm) |
| **Weight** | **188 g (6.6 oz)** |
| **Power rating** | **25 W** |
| Impedance / VSWR | 50 Ω / "Less 1.5:1" |
| Whip material | Stainless steel, 10-section telescopic |
| Connector | BNC |
| Band change | "Band changing is achieved by plugging the **'wander lead'** into the appropriate socket on the base coil, and then making fine tuning adjustments with the 10-section telescopic whip." |
| **Price** | **NOT RETRIEVED** (Amazon blocked) |
| **Setup time** | **NOT PUBLISHED** |
| **Efficiency / gain data** | **NONE PUBLISHED** |

> **Critical caveat for the comparison table: the GRA-1899T whip is 5.4 ft (1.65 m), not 17 ft.** Every calculation in §2–§5 of this document assumes a 17 ft (5.2 m) radiator. **Do not apply those numbers to this antenna.**
>
> **[DERIVED]** For a 5.4 ft (1.65 m) whip on 40 m, the ARRL short-monopole formula gives R_R = 273 × (65 × 7.1)² × 10⁻⁸ = **0.58 Ω** — a tenth of the 17 ft whip's 5.7 Ω, because R_rad goes as the *square* of height. On 80 m it is **0.15 Ω**. With any realistic ground loss this is an extremely lossy antenna on the low bands, and its own "VSWR less than 1.5:1" claim across 80–6 m is, by the §10.3 argument, evidence of exactly that. **This is a 20/17/15/12/10 m antenna that can be made to *tune* on 80/40 m.**

### 9.3 Chameleon CHA MPAS Lite — SOURCED (best-documented of the five)

**[SRC]** — Chameleon Antenna, *Modular Portable Antenna System (MPAS) Lite Operator's Manual*, Rev. 6/3/2023.
`https://static.dxengineering.com/global/images/instructions/cha-mpas-lite.pdf` → `sources/chameleon-cha-mpas-lite-manual.pdf`

| Spec | Value | Quote |
|---|---|---|
| Band coverage | **1.8 – 54.0 MHz (160 – 6 m)** | "Performance is **limited below 3.5 MHz** when using the telescoping whip" |
| **Power** | **50 W continuous (CW/AM/FM/RTTY), 100 W intermittent (SSB & SSB-based digital)** | verbatim |
| **SWR** | **"Typically, less than 3.0:1"** | "**An antenna tuner or coupler will be required for operation on some Amateur Radio Service Bands.**" |
| **Length** | **17 ft (5.2 m) telescoping whip (CHA SS17); 60 ft (18.3 m) wire** | verbatim |
| **Weight** | **≈ 4 lb (1.8 kg)** | verbatim |
| **Setup time** | **"one operator, approximately 5 minutes"** | verbatim — **the only kit of the five that publishes this** |
| Matching | **CHA HYBRID-MICRO matching unit** — a broadband transformer, *not* a loading coil | "a CHA HYBRID-MICRO matching unit and antenna base" |
| **Feedline choke** | **Included as standard** — "a coaxial cable with an **integrated Radio Frequency Interference (RFI) choke**" | verbatim |
| Counterpoise supplied | 60 ft (18.3 m) wire, used as counterpoise in vertical configuration | — |
| Optional radial kit | **CHA COUNTERPOISE KIT — four 25 ft (7.6 m) radials + four steel stakes** | "will create an efficient ground-plane or counterpoise" |
| **Gain / pattern data** | **YES — "Far Field plots ... are shown in figures (4) through (7)"** and a measured SWR plot at figure (3) | **the only kit of the five publishing far-field plots** |
| **Efficiency data** | **NONE PUBLISHED** — far-field plots are not efficiency | — |
| **Price** | **NOT RETRIEVED** — manual says "please contact us at support@chameleonantenna.com for current prices and availability" | — |

> **Architectural note that belongs in the published comparison: the MPAS Lite is NOT a loading-coil antenna.** It uses a broadband transformer match (CHA HYBRID-MICRO). That is a fundamentally different trade from the Wolf River / Gabil / JPC-12 approach: instead of a high-Q resonant coil that must be retuned per band, it presents "less than 3.0:1" from 1.8 to 54 MHz with no adjustment.
>
> **By the §10.3 argument, a 17 ft whip presenting under 3:1 across 160–6 m with no retuning is dissipating the difference.** On 160 m a 17 ft whip has R_rad ≈ 0.36 Ω **[DERIVED]**; the manual's own admission that "performance is **limited** below 3.5 MHz" is the honest disclosure of this. The trade is real and legitimate — **convenience and bandwidth bought with efficiency** — and the document should present it that way rather than as better or worse.

### 9.4 JPC-12 — NOT RETRIEVED

> **GAP.** The Amazon listing for the GOOZEEZOO JPC-12-style coil (B0F13K8YV3) is **blocked** (§9.6). No independent JPC-12 spec source was retrieved. **All JPC-12 specs — UNSOURCED — do not publish.**

### 9.5 MFJ-1979 — NOT RETRIEVED

> **GAP.** Not fetched. **UNSOURCED — do not publish.**
> *(The MFJ-1979 is generally understood to be a 17 ft telescoping whip rather than a coil-loaded kit, which would make it the closest match to this document's modelled antenna. **That characterisation is itself UNSOURCED — do not publish** without a fetched spec page. Note also that MFJ wound down manufacturing in 2024, so current availability is uncertain — **also UNSOURCED.**)*

### 9.5a Comparison table — what is actually sourced

| | **Wolf River SB1000 / TIA** | **Gabil GRA-1899T** | **Chameleon MPAS Lite** | JPC-12 | MFJ-1979 |
|---|---|---|---|---|---|
| **Bands** | 80–10 m **[SRC]** | 80–6 m **[SRC]** | 160–6 m **[SRC]** | ❌ | ❌ |
| **Radiator length** | user-supplied, 36–102 in (0.9–2.6 m) tested **[SRC]** | **65 in / 5.4 ft (1.65 m)** **[SRC]** | **17 ft (5.2 m)** **[SRC]** | ❌ | ❌ |
| **Weight** | coil 1 lb 8 oz (0.68 kg) **[SRC]** *(kit weight not published)* | **188 g (6.6 oz)** **[SRC]** | **≈ 4 lb (1.8 kg)** **[SRC]** | ❌ | ❌ |
| **Power** | 100 W SSB / 50 CW / 20 digital **[SRC]** | **25 W** **[SRC]** | 50 W cont. / 100 W SSB **[SRC]** | ❌ | ❌ |
| **Matching** | sliding-collar loading coil **[SRC]** | tapped base coil + wander lead **[SRC]** | broadband transformer **[SRC]** | ❌ | ❌ |
| **Radials supplied** | 3 × 33 ft (10 m) **[SRC]** | **none mentioned** **[SRC]** | 60 ft (18.3 m) wire; 4 × 25 ft (7.6 m) kit optional **[SRC]** | ❌ | ❌ |
| **Feedline choke supplied** | not mentioned **[SRC]** | not mentioned **[SRC]** | **YES, integrated** **[SRC]** | ❌ | ❌ |
| **Setup time** | not published | not published | **≈ 5 min, one operator** **[SRC]** | ❌ | ❌ |
| **Gain / far-field data** | none | none | **far-field plots figs 4–7** **[SRC]** | ❌ | ❌ |
| **Efficiency data** | **none** | **none** | **none** | ❌ | ❌ |
| **Price** | **NOT RETRIEVED** | **NOT RETRIEVED** | **NOT RETRIEVED** | ❌ | ❌ |

❌ = not retrieved; do not publish a value.

> **Three of five kits are sourced; two are not; no prices for any of them.** The parent should treat the price column as an open task requiring manual retrieval.
>
> **The one genuinely discriminating sourced fact in this table:** the radiator lengths differ by more than 3:1 (5.4 ft vs. 17 ft). Since R_rad ∝ height², **the Gabil has roughly 1/10 the radiation resistance of the Chameleon on any given low band** **[DERIVED]**. That difference dwarfs every coil-Q and conductor-material effect discussed in §1–§5. **Radiator length is the dominant variable in this comparison and the document should lead with it.**

### 9.6 eBay 206296384823 and Amazon B0F13K8YV3

| Listing | Result |
|---|---|
| eBay 206296384823 | **HTTP 403 — eBay bot-detection error page returned. No data.** |
| Amazon B0F13K8YV3 | **HTTP 200 but body is Amazon's automated-access wall ("To discuss automated access to Amazon data please contact api-services-support@amazon.com"). No data.** |

**Neither listing yielded price, weight, inductance, band coverage, or any other spec. Nothing about them should appear in the published document.**

### 9.7 What no vendor publishes — a finding in itself

> **Not one of the five products has published efficiency or gain data.** Wolf River publishes SWR sweeps; the others were not retrieved but the pattern in the amateur portable-antenna market is that SWR plots substitute for efficiency data. This is worth saying explicitly in the reference, because **SWR is not efficiency** — §10 covers the case where good SWR is actively evidence of *loss*.

---

## 10. Field troubleshooting patterns

> **Sourcing status: this section is the weakest in the file.** I had planned to survey POTA community forums, club sites and reflectors, and did not get to it. What follows is anchored where possible to the technical sources already gathered, with gaps marked. **Community-consensus claims are not yet sourced.**

### 10.1 SWR changes when you move the coax — SOURCED (mechanism) 

**Vendor confirmation that the effect is real:**

> "**Coax length can also make tuning on one band difficult, lengthening the coax as little as 5 feet or more sometimes helps.**"

**[SRC]** — Wolf River Coils TIA instruction sheet, `https://wolfrivercoils.com/images_product/Silver_Bullet_1000_TIA.pdf`

**Mechanism, sourced:** this is common-mode current on the coax shield. K9YC:

> "Any RF noise around your antenna will induce RF current on your feedline (and onto your antenna)."
> "Maxwell taught us to use a common mode choke at the feedpoint of an antenna **to minimize interaction of the feedline with the antenna** — that is, to **decouple the feedline from the antenna**."

**[SRC]** — K9YC RFI guide.

> **Diagnosis: if SWR changes when you move, coil, or lengthen the coax, the coax shield is acting as part of the antenna — it is functioning as an unplanned radial.** The fix is a common-mode choke at the feedpoint (§6.4), not a different coax length. **A vertical with an inadequate radial field will always do this, because the current has to return somewhere and the shield is the best conductor available.**

### 10.2 SWR changes when you touch a radial — mechanism sourced, community pattern not

**Mechanism, sourced:** the radial system *is* half the antenna. ARRL quantifies how strongly the ground/counterpoise arrangement sets the feedpoint impedance — the same antenna on the same vehicle measured **2.5 Ω, 4 Ω, and 6 Ω of ground loss resistance** purely from changing where it was mounted:

> "In the first test, the antenna was mounted 6 inches below the top of a large station wagon... resulted in a measured ground loss resistance of **2.5 Ω**. The second test used the same antenna mounted on the left rear fender of a mid-sized sedan... the measured ground loss resistance was **4 Ω**. The third test used the same mid-sized car, but the antenna was mounted on the rear bumper... the measured ground loss resistance was **6 Ω**." ... "**the measured ground loss increases as the antenna base nears the ground.**"

**[SRC]** — ARRL Antenna Book Ch. 16.

**[DERIVED]** Applying those three values to the §3 worked example (R_rad 8 Ω, Q=100 coil, R_C 4 Ω): R_G = 2.5 Ω → 55 % efficiency; 4 Ω → 50 %; 6 Ω → 44 %. **A 3.5 Ω change in ground loss — from mounting position alone — is 1 dB.** A human body near a radial changes the picture at least that much.

> **Diagnosis: if touching or moving a radial moves the SWR, the radial field is too sparse.** Add radials. This is the highest-leverage fix available (§1.4, §3.4, §4.4 all converge on it).

Vendor corroboration: **"As with any vertical antenna the more radials the better, but the antenna will function with a single radial"** and **"Try longer and add more radials to use what works for you."** **[SRC]** — Wolf River TIA sheet. *(Note the vendor's "will function with a single radial" is true and misleading — it will function, at large loss.)*

### 10.3 Suspiciously broad / flat SWR indicates loss — SOURCED, and this is the important one

**The physics is directly sourced.** ARRL:

> "As the losses go up, so does the input resistance, and **in less efficient systems the matching network may be eliminated.**"

> "Once the antenna is tuned to resonance, the input impedance at the antenna terminals will look like a pure resistance. Neglecting losses, this value drops from nearly **15 Ω at 21 MHz to 0.1 Ω at 1.8 MHz** for an 8-foot whip. **When coil and other losses are included, the input resistance increases to approximately 20 Ω at 1.8 MHz and 16 Ω at 21 MHz.** These values are for relatively high-efficiency systems."

> "Also, **the bandwidth of shortened vertical antennas is very narrow.** This severely limits the capability to maintain transmitter loading over even a small frequency range."

**[SRC]** — ARRL Antenna Book Ch. 16.

**[DERIVED]** Read those two passages together and the diagnostic falls out. An 8 ft whip on 160 m has R_rad = 0.1 Ω. A *high-efficiency* version presents 20 Ω at the feedpoint — meaning 19.9 Ω of it is loss, and even that is called "relatively high-efficiency." An antenna that presents a natural 50 Ω with no matching network at all, on a band where R_rad is single-digit ohms, is telling you where the other 40-odd ohms went.

From §3.4: a 17 ft whip on 40 m with R_rad = 8 Ω, a Q=100 coil and 25 Ω of ground loss presents **R_feed = 37 Ω** — a 1.35:1 SWR straight into 50 Ω coax, no tuner, across a comfortable bandwidth. **Efficiency 21.6 %, a 6.6 dB loss.** The same antenna with a good radial field presents 12 Ω (4.2:1 SWR, needs matching, narrow) at **66.7 % efficiency, 1.8 dB loss.**

*(2026-10-03 audit: this pair used the superseded R_rad of 8 Ω and 0 Ω of ground loss for the
"good" case. With the master document's 5.8 Ω and a Q 100 coil: 25 Ω of ground loss reads 1.44:1 at
7.8 dB of loss, 10 Ω reads 2.5:1 at 5.3 dB, 0 Ω reads 5.1:1 at 2.3 dB. The master document's §3.4
now carries those numbers. The argument is unchanged.)*

> **The headline for the document: on a short loaded vertical, a flat 1.1:1 across a whole band with no tuner is a symptom, not an achievement.** Bandwidth and efficiency trade directly against each other, because both are set by the same ratio of radiation resistance to total resistance. **A good short vertical is sharp.** If yours is broad, find the missing ohms.
>
> Note this cuts against the vendors' own marketing: Wolf River advertises **"The Silver Bullet 1000 out-performs many other mobile antennas in both SWR and bandwidth"** **[SRC]**, and their instruction sheet says adding radials "makes the antenna **more broad banded**" **[SRC]** — which, taken at face value, is backwards. *(In fairness, adding radials reduces R_G, which narrows bandwidth; what actually broadens it in practice is the improved match letting the operator find a usable SWR over more of the band. But the marketing framing invites exactly the wrong inference.)*

### 10.4 Needing more inductance than expected indicates an inadequate ground system

> **UNSOURCED — do not publish** as stated. I did not find a source making this specific diagnostic claim.

**[REASONING, unsourced]** The physical argument is plausible but not clean: a poor ground/counterpoise raises the *resistive* part of the feedpoint impedance, which does not by itself change the reactance that needs cancelling. What *does* shift the required inductance is the capacitance of the whip to its counterpoise — a small, high, or sparse radial field gives less capacitance to ground, hence more capacitive reactance to tune out, hence more inductance. ARRL states exactly this mechanism for the base-vs-centre case:

> "This is because **the capacitance of the shorter antenna section (above the coil) to the car body is now lower (higher capacitive reactance), requiring more inductance to tune the antenna to resonance.**"

**[SRC]** — ARRL Ch. 16. The same logic applies to a whip over a sparse radial field vs. a dense one, but **ARRL does not make that extension and neither should the document without a source.**

> **Recommendation: state the mechanism (capacitance to counterpoise sets required inductance) as sourced, and present "more turns than expected → check your radials" as a rule of thumb explicitly labelled as such, not as a sourced finding.**

### 10.5 Other patterns worth chasing — NOT YET RESEARCHED

- Body-proximity detuning — **partially sourced**: Wolf River says **"Keep the antenna at least 8 feet away from you when tuning. Being too close to the antenna can affect the SWR."** **[SRC]** TIA sheet.
- SWR shifting between morning and afternoon (soil moisture / dew) — **UNSOURCED — do not publish**
- Tuning changing when the vehicle door is opened / when standing on the radials — **UNSOURCED — do not publish**
- Coil tap position repeatability, collar contact resistance — **UNSOURCED — do not publish**
- POTA-community-specific consensus practices — **NOT RESEARCHED.** No forum, reflector, or club-site survey was performed.

---

## 11. Open gaps — what must be done before publication

Ordered by how load-bearing they are.

| # | Gap | Why it matters |
|---|---|---|
| 1 | **k0bg.com unreachable** (§0) | The brief's primary requested source. Site refuses HTTPS, 403s HTTP, not in Wayback. **Needs manual retrieval from a browser.** ARRL + W8JI substitute adequately for coil Q but K0BG's specific measured data is absent. |
| 2 | **Steel and zinc constants still uncited** (§5.1) | Aluminium 6061/6063 resistivity is now sourced (NDT Supply / ALASM). **ρ for zinc and low-carbon steel, and especially μ_r for steel at HF, remain uncited.** μ_r is the least certain input in the document — the 20× penalty becomes 14× at μ_r=50 and 45× at μ_r=500. |
| 3 | ~~ASTM B633 zinc thickness classes~~ — **CLOSED** (§5.5) | Sourced to a plating-vendor summary of ASTM B633. For publication, cite ASTM B633-19/23 directly (paywalled). |
| 4 | **Receiver noise figure uncited** (§7.3) | The crossover conclusion is robust across NF = 10–17 dB, but a cited ARRL Lab MDS measurement for a common portable rig would make it publishable. |
| 5 | **Vertical-noise dB figure** (§8.3) | Mechanism is now **doubly sourced** (ITU P.372-17 Fig. 39 caption + RSGB confirming P.372 uses lossless monopoles). The **magnitude in dB is still unsourced.** Zhu et al. 2022 *Radio Science* is **HTTP 403 blocked** and needs manual/institutional access. Three documents remain **cached but unread**: ITU-R SM.1753-2, ITU-R SM.2155, NTIA TR-02-390 — SM.1753 specifies measurement antenna and polarisation and is the most likely to contain a usable figure. |
| 6 | **Two of five commercial kits unretrieved; NO prices for any** (§9) | Wolf River, Gabil GRA-1899T and Chameleon MPAS Lite are now sourced. **JPC-12 and MFJ-1979 still missing. Every price cell is empty — eBay and Amazon block automated access, and Chameleon publishes no price.** Prices need manual retrieval. |
| 7 | **POTA field-troubleshooting survey not performed** (§10) | Mechanisms are sourced from ARRL/K9YC/vendor docs; the community-pattern framing is not. |
| 8 | **Thread-groove current path** (§5.6) | No source found. Recommend stating it as unresolved rather than guessing. |
| 9 | **Compact commercial coil Q** (§1.3) | No manufacturer publishes Q. The "100–200" figure traces only to a low-quality content farm. |

---

## 12. Source inventory

All cached locally under `research/sources/` (excluded from GitHub).

| Source | URL | Local file | Used in |
|---|---|---|---|
| ARRL Antenna Book Ch. 16, "Mobile and Maritime Antennas" | `https://www.qsl.net/sp9hzx/diy/Mobile%20and%20Maritime%20Antennas.pdf` | `arrl-antenna-book-ch16-mobile-maritime.pdf` / `.txt` | §1–§5, §10 |
| W8JI, "Mobile antennas, short verticals, loading coil loss, and loading coil current" | `https://new.w8ji.com/mobileantennas-shortverticals-loadingcoil-lossandloading-coil-current/` | *(not cached — fetched via tool)* | §1.4, §4.5 |
| Jim Brown K9YC, "A Ham's Guide to RFI, Ferrites, Baluns, and Audio Interfacing," Rev. 7, Jan 2019 | `http://www.audiosystemsgroup.com/RFI-Ham.pdf` | `k9yc-rfi-ferrites-common-mode-chokes.pdf` | §6, §10.1 |
| Jim Brown K9YC, "2018 Choke Cookbook" | `http://k9yc.com/2018Cookbook.pdf` | `k9yc-2018-choke-cookbook.pdf` | §6.4 |
| Recommendation ITU-R P.372-17 (08/2024), "Radio noise" | `https://www.itu.int/dms_pubrec/itu-r/rec/p/R-REC-P.372-17-202408-I!!PDF-E.pdf` | `itu-r-p372-17-radio-noise.pdf` | §7, §8.1 |
| Report ITU-R SM.2155 (09/2009), man-made noise in the HF range | `https://www.itu.int/dms_pub/itu-r/opb/rep/R-REP-SM.2155-2009-PDF-E.pdf` | `itu-r-rep-sm2155-manmade-noise-hf.pdf` | **cached, unread** |
| Recommendation ITU-R SM.1753-2 (09/2012), noise measurement methods | `https://www.itu.int/dms_pubrec/itu-r/rec/sm/R-REC-SM.1753-2-201209-I!!PDF-E.pdf` | `itu-r-sm1753-2-noise-measurement-methods.pdf` | **cached, unread** |
| NTIA Report 02-390, man-made noise power measurements | `https://its.ntia.gov/publications/download/tr-02-390.pdf` | `ntia-tr-02-390-manmade-noise-vhf-uhf.pdf` | **cached, unread** |
| RSGB, "The Background Noise on the HF Amateur Bands," Dec 2017 | `https://rsgb.org/main/files/2017/12/221216-Noise-leaflet-issue-2.pdf` | `rsgb-background-noise-hf-amateur-bands.pdf` | §7.3a, §8.1 |
| hamwaves.com, "HF Antennas: Vertical or Horizontal?" | `https://hamwaves.com/vertical-horizontal/en/index.html` | *(not cached — fetched via tool)* | §8.2 |
| Wolf River Coils, Silver Bullet 1000 product page | `https://www.wolfrivercoils.com/SB1000.html` | `wolfriver-sb1000.html` | §5.4, §9.1, §10.3 |
| Wolf River Coils, Silver Bullet 1000 TIA instruction sheet | `https://wolfrivercoils.com/images_product/Silver_Bullet_1000_TIA.pdf` | `wolfriver-sb1000-tia.pdf` | §2.2, §9.1, §10 |
| NDT Supply, "Conductivity and Resistivity Values for Aluminum & Alloys" (ALASM/ASM data) | `https://content.ndtsupply.com/media/Conductivity_Al%20Reference%20Chart.pdf` | `ndtsupply-conductivity-iacs-reference-chart.pdf` | §5.1 |
| Keith Armstrong, "Skin Effect and Surface Currents," *In Compliance Magazine* | `https://incompliancemag.com/article/skin-effect-and-surface-currents/` | `incompliance-skin-effect-surface-currents.html` | §5.1a |
| Plateco, "ASTM B633 Explained" (zinc thickness classes) | `https://plateco.net/blog/what-is-astm-b633-guide/` | `plateco-astm-b633-zinc-thickness-classes.html` | §5.5 |
| ANSI Blog, "ASTM B633-23: Zinc Electrodeposited Coatings" | `https://blog.ansi.org/ansi/astm-b633-23-zinc-electrodeposited-coatings/` | `ansi-blog-astm-b633-23.html` | §5.5 |
| Gabil GRA-1899T specifications | `https://ham-radio-antenna.net/gra_1899t_multiband_hf_80m_6m_3_5_50mhz_handheld_portable_telescopic_antenna.htm` | `gabil-gra-1899t-specs.html` | §9.2 |
| Chameleon Antenna, *CHA MPAS Lite Operator's Manual*, Rev. 6/3/2023 | `https://static.dxengineering.com/global/images/instructions/cha-mpas-lite.pdf` | `chameleon-cha-mpas-lite-manual.pdf` | §9.3 |
| Zhu et al., *Radio Science* 2022 (HF receiving antenna SNR) | `https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021RS007343` | **HTTP 403 — BLOCKED** | §8.3 lead |
| Physics Forums, steel vs. copper antenna wire | `https://www.physicsforums.com/threads/will-steel-wire-work-as-well-as-copper-for-antennas.692056/` | *(not cached)* | §5.1, §5.5 — **weak source, forum** |
| In Compliance Magazine, "Skin Effect and Surface Currents" | `https://incompliancemag.com/skin-effect-and-surface-currents/` | *(not cached)* | §5.1 — **weak source** |
| hamradiobase.com, "Antenna Loading Coils" | `https://www.hamradiobase.com/electronics/antenna-loading/` | *(not cached)* | **REJECTED — no named author, no measurements, likely machine-generated. Do not cite.** |
| k0bg.com | `http://www.k0bg.com/coils.html` | **UNREACHABLE** | — |
| eBay 206296384823 | `https://www.ebay.com/itm/206296384823` | `ebay-206296384823-hf-loading-coil.html` (**403 error page**) | §9.6 |
| Amazon B0F13K8YV3 | `https://www.amazon.com/dp/B0F13K8YV3` | `amazon-B0F13K8YV3-goozeezoo-jpc12-coil.html` (**bot wall**) | §9.6 |

### Computation scripts

Reproducible; in the session scratchpad:
- `calc.py` — §2 radiation resistance / reactance, §3 efficiency, §4 base-vs-centre
- `noise.py` — §7 ITU F_am table and S/N degradation
- `steel.py` — §5 skin depth, R_s, ohms/ft, dB cost, zinc plating
