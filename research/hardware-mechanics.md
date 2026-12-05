# Portable HF Vertical Antennas — Mechanical Hardware Reference

Research notes. Every factual claim carries a source URL. Claims I could not source are
marked **UNSOURCED — do not publish** rather than guessed at.

- **Prices captured:** 2026-08-22. Retail prices move; re-verify before publishing.
- **Units:** feet/inches primary, metric in parentheses.
- Raw HTML/PDF for each source is cached in `research/sources/`; the local filename is
  given alongside each URL so claims can be re-checked without re-fetching.

## Contents

Sections are numbered against the research brief, not in reading order.

- [Fetch-block disclosure](#fetch-block-disclosure-read-this-before-trusting-any-price-below) — **read first**
- [§4 Aluminium and fiberglass tubing sources](#4-aluminium-and-fiberglass-tubing-sources)
- [§5 Ready-made 3/8"-24 mast extension sections](#5-ready-made-3824-mast-extension-sections)
- [§3 Antenna thread standards](#3-antenna-thread-standards)
- [§1 The five specific parts](#1-the-five-specific-parts) — **2 of 5 ASINs are mismatched**
- [§6 Riser / mast alternatives to furniture-grade PVC](#6-riser--mast-alternatives-to-furniture-grade-pvc)
- [§7 Corrosion and mechanical failure modes](#7-corrosion-and-mechanical-failure-modes-in-outdoor-rf-hardware)
- [§7e PVC RF loss](#7e-pvc-rf-loss--wet-dirty-and-near-high-voltage-points)
- [§8 Guy-line tensioners](#8-guy-line-tensioners)
- [Gaps summary](#gaps-summary--everything-marked-unsourced--do-not-publish)

### Corrections to the brief's premises (all evidenced below)

1. **Amazon B0785MC7VH is not an SO-239 stud mount** — it is a Workman QRCS3 mirror mount. (§1a)
2. **Amazon B082YS61HB is not the CamJam XT** — it is the plastic CamJam 4-pack. (§1c)
3. **DX Engineering tubing is explicitly NOT telescoping mast tubing** — the vendor says so on every product page. (§4a)
4. **Hustler MO masts are aluminium, not chrome-plated steel.** (§5a)
5. **Gabil uses M10×1.0, and Chinese whips M10×1.5 — not M10×1.25.** (§3b)
6. **Clamcleat Line-Loks are not the aluminium tensioner** — Figure 9 and CamJam XT are. (§8a)
7. **Texas Towers appears to no longer list aluminium tubing.** (§4b)

## Fetch-block disclosure (read this before trusting any price below)

| Site | Result | Consequence |
|---|---|---|
| **Home Depot** (homedepot.com) | **HARD BLOCKED — HTTP 403** on every route tried: direct `curl` with browser UA, desktop and mobile UA, `WebFetch`, the `r.jina.ai` reader proxy, `/federation-gateway/graphql`, and `apionline.homedepot.com`. Cached 403 bodies: `homedepot-312192337-formufit-1.5in-5ft-pvc.html`, `homedepot-332734176-everbilt-38-3ft-fine-threaded-rod.html` | **Both Home Depot part numbers in the brief could not be verified directly.** No Home Depot price in this document is first-party. Where a number appears it is flagged as search-snippet-derived. |
| **Lowe's** (lowes.com) | Blocked — HTTP 403 (`lowes-camjam-4pack.html`) | No Lowe's pricing available. |
| **Spiderbeam** (spiderbeam.com, shop.spiderbeam.com) | Blocked — HTTP 403 on 3 URLs | Spiderbeam specs below are search-snippet-derived; price not obtained. |
| **Online Metals**, **Bolt Depot**, **MonsterBolts** | Blocked — HTTP 403 | Substituted other sources. |
| **Texas Towers** (texastowers.com) | Site migrated to WordPress; the historic tubing pages `/altube.htm` and `/aluminum-6.htm` now return **404** (`texastowers-aluminum-tubing.html`). Their current site index shows no aluminum-tubing category. | **Texas Towers appears to no longer list aluminum tubing online.** See §4. |
| **Amazon** | Accessible via `curl` with a browser UA. Prices below are read from the cached `priceAmount` field of each product page. | Amazon prices are first-party but vary by seller/time. |

---

# 4. Aluminium and fiberglass tubing sources

*(Presented first because it is the highest-value section of the brief.)*

## 4a. DX Engineering 6063-T832 aluminium tubing

Source: <https://www.dxengineering.com/search/part-type/aluminum-tubing/product-line/dx-engineering-aluminum-tubing>
(`dxengineering-aluminum-tubing-list.html`). Individual part pages cached as
`dxe-at1NNN-tubing.html`; prices read from each page's JSON-LD `"price"` field.

### The critical caveat — this is NOT telescoping mast tubing

DX Engineering states plainly on every tubing product page
(<https://www.dxengineering.com/parts/dxe-at1189>, `dxe-at1189-tubing.html`):

> "It is made available in sizes that fit into and over the next, with close tolerances
> specifically designed for strength when joined and **overlapping only by a few to several
> inches**, to build Yagi, Moxon or vertical antenna elements. **NOTE: This tubing is NOT
> intended for each size to telescope completely into the full length of the next; it cannot
> be used for telescopic mast building.**"

And on tolerance sensitivity, from the same page:

> "Due to the close tolerance, any burrs, dirt, grit or other foreign material, as well as
> dents, dings and unseen bending or crushing suffered during shipment will cause binding
> that prevents this aluminum tubing from fully nesting."

**Implication for the build:** this is *joining* stock, not *collapsing* stock. You cut
overlaps of a few inches and clamp them. If the reader wants a mast that collapses into
itself for transport, DX Engineering tubing is the wrong product and a telescoping
fiberglass mast (§6) or a purpose-made telescoping whip is right.

### How the 1/8 in. OD steps make sections nest

DXE offers 0.058 in. (1.47 mm) wall in 1/8 in. (3.18 mm) OD increments from 0.375 in. to
2.125 in. OD — stated on the product pages (`dxe-at1189-tubing.html`).

The nesting arithmetic (derived from the cited OD and wall figures, not a vendor claim):

- Tube ID = OD − 2 × wall = OD − 0.116 in. (2.95 mm)
- Next size down OD = OD − 0.125 in. (3.18 mm)
- Diametral clearance = 0.125 − 0.116 = **0.009 in. (0.23 mm)**

Worked example: 0.500 in. OD tube has a 0.384 in. ID; the 0.375 in. OD tube slides into it
with 0.009 in. slop. That is tight enough to be mechanically and electrically solid over a
few inches of overlap, and tight enough that a dent or grit stops it dead — exactly what the
DXE note above warns about.

### DX Engineering 6063-T832, 0.058 in. wall — verified prices

All 6 ft (1.83 m), unslit ends, alloy 6063-T832, wall 0.058 in. (1.47 mm), sold individually.

| Part | OD in. (mm) | Weight lb (kg) | Price | URL |
|---|---|---|---|---|
| DXE-AT1189 | 0.375 (9.5) | 0.402 (0.18) | $8.99 | <https://www.dxengineering.com/parts/dxe-at1189> |
| DXE-AT1480 | 0.500 (12.7) | 0.576 (0.26) | $13.49 | <https://www.dxengineering.com/parts/dxe-at1480> |
| DXE-AT1481 | 0.625 (15.9) | 0.714 (0.32) | $18.49 | <https://www.dxengineering.com/parts/dxe-at1481> |
| DXE-AT1482 | 0.750 (19.1) | 0.864 (0.39) | $19.49 | <https://www.dxengineering.com/parts/dxe-at1482> |
| DXE-AT1483 | 0.875 (22.2) | 1.042 (0.47) | $22.99 | <https://www.dxengineering.com/parts/dxe-at1483> |
| DXE-AT1484 | 1.000 (25.4) | 1.188 (0.54) | $24.99 | <https://www.dxengineering.com/parts/dxe-at1484> |
| DXE-AT1485 | 1.125 (28.6) | 1.304 (0.59) | $27.49 | <https://www.dxengineering.com/parts/dxe-at1485> |
| DXE-AT1486 | 1.250 (31.8) | 1.486 (0.67) | $28.99 | <https://www.dxengineering.com/parts/dxe-at1486> |
| DXE-AT1487 | 1.375 (34.9) | 1.556 (0.71) | $29.99 | <https://www.dxengineering.com/parts/dxe-at1487> |
| DXE-AT1488 | 1.500 (38.1) | 1.868 (0.85) | $31.49 | <https://www.dxengineering.com/parts/dxe-at1488> |
| DXE-AT1490 | 1.750 (44.5) | 2.148 (0.97) | $35.49 | <https://www.dxengineering.com/parts/dxe-at1490> |

Slit-end variant, 3 ft (0.91 m):

| Part | OD in. (mm) | Length | Weight lb (kg) | End | Price | URL |
|---|---|---|---|---|---|---|
| DXE-AT1242 | 0.625 (15.9) | 3 ft (0.91 m) | 0.356 (0.16) | One end slit | $24.99 | <https://www.dxengineering.com/parts/dxe-at1242> |

Notes from the DXE description (`dxe-at1189-tubing.html`):
- Available in **3, 6 and 12 ft** (0.91 / 1.83 / 3.66 m) lengths.
- Most sizes except 12 ft are available slit on one end, for DXE stainless element clamps.
- 3 ft series → faster taper, lower wind resistance. 6 ft series → slower taper, greater
  strength and bandwidth.
- 6063-T832 is chosen for "good resistance to general corrosion, including stress corrosion
  cracking, and an excellent surface appearance."
- DXE also lists 6061-T8 in 0.120 in. wall (1.500 / 1.750 / 2.000 / 2.500 / 3.000 in. OD) and
  3003-H14 in 0.035 in. wall (`dxengineering-aluminum-tubing-list.html`).

**Answer to "where do the nice reinforced aluminium tubes in commercial kits come from":**
6063-T832 drawn tube in 1/8 in. OD steps with 0.058 in. wall is a standard commodity — it is
the same stock sold to the display/exhibit trade. DX Engineering is one reseller; Testrite
Aluminum sells the identical alloy/temper/wall combination and markets it explicitly as
"telescopic compatible":
<https://www.testritealuminum.com/products/1-od-x-058-wall-round-aluminum-tubing-drawn-telescopic-compatible-6063-t832>
(`testrite-1in-058-6063t832.html`). Testrite lists 0.75, 0.875, 1.0, 1.125, 1.5, 1.625, 1.75,
1.875 and 2.0 in. OD in 6063-T832 × 0.058 in. wall (search result set, `_fetchlog.txt`).
So yes — equivalents are buyable, from metal suppliers rather than ham dealers.
Testrite per-item price: **UNSOURCED — do not publish** (price not extracted from the cached page).

## 4b. Texas Towers aluminium tubing

- Historic tubing pages `texastowers.com/altube.htm` and `texastowers.com/aluminum-6.htm`
  now return **HTTP 404** (`texastowers-aluminum-tubing.html`,
  `texastowers-telescoping-aluminum-6ft.html`). The site has been rebuilt on WordPress.
- The current site index lists only aluminium *towers* (Universal Towers self-supporting,
  30–100 ft), with no aluminium tubing category: <https://www.texastowers.com/>
- Contact route given on their site: sales@texastowers.com / 800.272.3467.
- **Current Texas Towers tubing sizes and prices: UNSOURCED — do not publish.** They may
  still sell it by phone, but nothing is listed online to cite.

## 4c. Max-Gain Systems (mgs4u.com) fiberglass tubing

Source: <https://mgs4u.com/product-category/fiberglass-products-and-kits/fiberglass-preformed-shapes/fiberglass-round-hollow-tube/>
(`mgs4u-fiberglass-round-hollow-tube.html`). Prices are **ranges** because each SKU is sold
in several lengths; the page does not break out per-length pricing in the listing view.

| OD in. (mm) | ID in. | Wall in. | Price range |
|---|---|---|---|
| 1/4 (6.4) | 9/64 | 1/8 | $1.76–$7.54 |
| 5/16 (7.9) | 9/64 | 1/8 | $1.86–$8.39 |
| 3/8 (9.5) | 3/16 | 1/8 | $1.74–$8.61 |
| 1/2 (12.7) | 1/4 | 1/8 | $2.16–$13.29 |
| 3/4 (19.1) | 1/2 | 1/8 | $3.48–$26.95 |
| 1 (25.4) | 3/4 | 1/8 | $3.98–$32.95 |
| 1 (25.4) | 1/2 | 1/4 | $14.19–$94.45 |
| 1-1/4 (31.8) | 1 | 1/8 | $4.34–$34.95 |
| 1-1/2 (38.1) | 1-1/4 | 1/8 | $5.96–$52.95 |
| 1-3/4 (44.5) | 1-1/2 | 1/8 | $6.34–$56.95 |
| 2 (50.8) | 1-3/4 | 1/8 | $7.28–$67.95 |
| 2-1/4 (57.2) | 2 | 1/8 | $9.34–$89.95 |
| 2-1/2 (63.5) | 2-1/4 | 1/8 | $10.34–$99.89 |
| 2-1/2 (63.5) | 2 | 1/4 | $28.00–$184.95 |

Note the 1/8 in. wall sizes step 1/4 in. in OD with 1/8 in. wall, so ID of one size equals
OD of the size two steps down — MGS markets this as a "sleeving design [that] allows almost
any custom length" (`mgs4u-fiberglass-round-hollow-tube.html`).

**MGS push-up telescoping masts** — <https://mgs4u.com/fiberglass-push-up-masts/>
(`mgs4u-push-up-masts.html`). All models 1/8 in. wall, thumb-clamp joints, gray or black.

| Model | Extended | Retracted | Sections | Largest→smallest OD | Weight lb (kg) | Price range |
|---|---|---|---|---|---|---|
| MK-2-STD | 10.4 ft (3.2 m) | 3 ft 3 in (0.99 m) | 6 | 2→3/4 in | 4.4 (2.0) | $149.95–$204.95 |
| MK-2-UHD | 8.7 ft (2.7 m) | 3 ft (0.91 m) | 5 | 2.5→1.5 in | 5.2 (2.4) | $159.95–$219.95 |
| MK-2-HD | 12.1 ft (3.7 m) | 3 ft 7 in (1.09 m) | 7 | 2.5→1 in | 6.75 (3.1) | $174.95–$239.95 |
| MK-2-EXT | 14 ft (4.3 m) | 3 ft 10 in (1.17 m) | 8 | 2.5→3/4 in | 7.2 (3.3) | $189.95–$259.95 |
| MK-4-STD | 21.5 ft (6.6 m) | 5 ft 1 in (1.55 m) | 6 | 2→3/4 in | 7.9 (3.6) | $204.95–$279.95 |
| MK-4-UHD | 18 ft (5.5 m) | 4 ft 9 in (1.45 m) | 5 | 2.5→1.5 in | 9.4 (4.3) | $229.95–$309.95 |
| MK-4-HD | 25 ft (7.6 m) | 5 ft 6 in (1.68 m) | 7 | 2.5→1 in | 12 (5.4) | $244.95–$329.95 |
| MK-4-EXT | 28.5 ft (8.7 m) | 5 ft 8 in (1.73 m) | 8 | 2.5→3/4 in | 12.75 (5.8) | $264.95–$359.95 |
| MK-6-STD | 32 ft (9.8 m) | 7 ft 2 in (2.18 m) | 6 | 2.5→3/4 in | 11.8 (5.4) | $259.95–$349.95 |
| MK-6-HD | 38 ft (11.6 m) | 7 ft 7 in (2.31 m) | 7 | 2.5→1 in | 17.8 (8.1) | $329.95–$445.95 |
| MK-6-EXT | 43.3 ft (13.2 m) | 7 ft 10 in (2.39 m) | 8 | 2.5→3/4 in | 18.9 (8.6) | $346.95–$469.95 |
| MK-8-UHD | 36 ft (11.0 m) | 8 ft 6 in (2.59 m) | 5 | 2.5→1.5 in | 18.2 (8.3) | $299.95–$399.95 |
| MK-8-HD | 50 ft (15.2 m) | 9 ft 5 in (2.87 m) | 7 | 2.5→1 in | 22.6 (10.3) | $379.95–$499.95 |

MGS describes them as UV & corrosion resistant and electrically non-conductive
(`mgs4u-push-up-masts.html`). Retracted lengths of 3+ ft make even the smallest of these a
car-boot item, not a backpack item — compare the SOTAbeams/MFJ masts in §6.

## 4d. Home Depot metals rack — 6061 aluminium tube/rod

**Could not verify. Home Depot returns HTTP 403 to every access method tried (see the
fetch-block table above).**

What can be said with a citation is only that the SKUs exist, from search-result titles:

| Product | Home Depot item | URL |
|---|---|---|
| Everbilt 1/2 in. × 3 ft Aluminum Round Tube 6705 | 332733643 | <https://www.homedepot.com/p/Everbilt-1-2-in-x-3-ft-Aluminum-Round-Tube-6705/332733643> |
| Everbilt 3/4 in. × 4 ft Aluminum Round Tube 6711 | 340451326 | <https://www.homedepot.com/p/Everbilt-3-4-in-x-4-ft-Aluminum-Round-Tube-Metal-Stock-6711/340451326> |
| Everbilt 1 in. × 3 ft Aluminum Round Tube 6715 | 340451331 | <https://www.homedepot.com/p/Everbilt-1-in-x-3-ft-Aluminum-Round-Tube-Metal-Stock-6715/340451331> |

- **Prices: UNSOURCED — do not publish.** Home Depot blocked every fetch and no price
  appeared in any search snippet.
- **Alloy: UNSOURCED — do not publish.** The brief assumes 6061; the listings are titled only
  "Aluminum Round Tube" and I could not open a spec sheet to confirm alloy or wall thickness.
- **Practical warning worth publishing anyway:** hardware-store round tube is not sold on the
  1/8 in. OD / 0.058 in. wall nesting system that DX Engineering and Testrite use, so two
  adjacent Everbilt sizes should not be assumed to slip-fit. Verify by measurement.
  *(This is an inference from the absence of published wall specs, not a vendor claim.)*

---

# 5. Ready-made 3/8"-24 mast extension sections

## 5a. Hustler MO-series — **aluminium, not chrome-plated steel**

The brief asks which it is. DX Engineering's spec field reads **"Mobile Antenna Mast
Material: Aluminum"** on all four parts, and the shared Hustler description says:

> "Hustler offers fixed and folding-style high-quality mobile masts made with **heat treated
> double-wall aluminum, brass fitting with 3/8-24 stainless steel studs**"

(cached in all four of `dxe-hustler-mo-1.html` … `dxe-hustler-mo-4.html`).

So: aluminium tube, brass fitting, stainless 3/8"-24 stud. **Not chrome-plated steel.**
Note the tri-metal stack — that matters for §3 galvanic corrosion.

| Model | Length | Dia. × wall | Material / finish | Fold point | Price | URL |
|---|---|---|---|---|---|---|
| MO-1 | 54 in (137 cm) | 0.500 in (12.7 mm) × 0.049 in (1.24 mm) | Aluminum, natural finish | folds 15 in (38 cm) above base | $73.99 | <https://www.dxengineering.com/parts/hsr-mo-1> |
| MO-2 | 54 in (137 cm) | 0.500 in × 0.049 in | Aluminum, natural finish | folds 27 in (69 cm) above base | $73.99 | <https://www.dxengineering.com/parts/hsr-mo-2> |
| MO-3 | 54 in (137 cm) | 0.500 in × 0.049 in | Aluminum, white vinyl coating, stainless base | none (solid mast) | $54.99 | <https://www.dxengineering.com/parts/hsr-mo-3> |
| MO-4 | 22 in (56 cm) | 0.500 in, **solid rod** | Aluminum, white vinyl | none | $44.99 | <https://www.dxengineering.com/parts/hsr-mo-4> |

- All four are **3/8"-24 male on both ends** (`dxe-hustler-mo-*.html`).
- MO-1 and MO-2 have a "shake-proof clutch sleeve" at the fold
  (<https://www.gpscentral.ca/product/hustler-hf-antenna-support-masts/>).
- MO-3 is described as "ideal for marine applications" — i.e. the vinyl coating is the
  corrosion story.
- MO-4 ships with three longer stainless whips so Hustler resonators retune correctly on the
  short mast (`dxe-hustler-mo-4.html`).
- **Weights: UNSOURCED — do not publish.** DX Engineering does not publish a weight field for
  the MO series and I found no manufacturer figure.

## 5b. Generic 3/8"-24 extensions and quick-disconnects

| Item | Spec | Price | Source |
|---|---|---|---|
| Super Antenna ER1B Extension Rod | 12 in (30 cm) solid **aircraft aluminium** rod, 3/8"-24 **male both ends**, ships with CN1 coupling nut, 3 oz (85 g), rated 500 W SSB / 300 W CW-data, stackable | $29.99 | <https://www.amazon.com/Super-Antenna-ER1B-Extension-Coupling/dp/B01HO6CSK2> (`amazon-B01HO6CSK2-superantenna-er1b.html`) |
| Hustler QD2-style quick-disconnect coupler | 3/8"-24 threads, 1/4-turn push-and-twist | Price UNSOURCED — do not publish | <https://www.ebay.com/itm/114681728860> |
| Workman CB-52A 3/8"×24 stud mount adapter | — | Price UNSOURCED — do not publish | <https://www.amazon.com/WORKMAN-CB-52A-ANTENNA-MOUNT-ADAPTER/dp/B00SG8OP4A> |

Note the ER1B pattern: **male/male rod plus a separate coupling nut.** That is the standard
way 3/8"-24 sections stack, and it is why an extension always adds *two* thread joints, not
one — relevant to §3.

Generic eBay/Amazon "3/8-24 antenna extension mast" listings exist in quantity
(<https://www.ebay.com/shop/antenna-pole-extension?_nkw=antenna+pole+extension>) but
individual prices and materials vary per seller and are **UNSOURCED — do not publish**
without checking the specific listing at time of writing.

---

# 3. Antenna thread standards

## 3a. Dimensional table

Imperial figures from the Unified Thread Standard table at
<https://en.wikipedia.org/wiki/Unified_Thread_Standard> (`wikipedia-unified-thread-standard.html`).
Metric pitches are the designation itself.

| Designation | Major dia. in. (mm) | TPI | Pitch in. (mm) | Where you meet it |
|---|---|---|---|---|
| **3/8"-24 UNF** | 0.3750 (9.525) | 24 | 0.04167 (1.058) | US/CB/ham mobile whip standard |
| **3/8"-16 UNC** | 0.3750 (9.525) | 16 | 0.06250 (1.588) | **Hardware-store coarse — the hazard, see §3c** |
| **M10×1.0** | 0.3937 (10.00) | ~25.4 | 0.0394 (1.00) | Gabil (Taiwan), Japanese whips |
| **M10×1.25** | 0.3937 (10.00) | ~20.3 | 0.0492 (1.25) | See §3b — could not confirm in ham gear |
| **M10×1.5** | 0.3937 (10.00) | ~16.9 | 0.0591 (1.50) | China-made telescopic whips |
| **1/4"-20 UNC** | 0.2500 (6.350) | 20 | 0.05000 (1.270) | Camera tripods (ISO 1222) |
| **5/8"-11 UNC** | 0.6250 (15.875) | 11 | 0.09091 (2.309) | Speaker stands, surveying tripods |

## 3b. Correction to the brief — the metric thread most imports use is **not** M10×1.25

The brief lists M10×1.25 as "most imports — Gabil, Komunica, Chinese whips." The primary
sources say otherwise:

- **Gabil is M10×1.0, not M10×1.25.** Gabil's own adapter page is titled "M10-1.0 to 3/8"-24
  Antenna Adapter" and states: *"Thread Size: M10 x 1.0mm (Fine Pitch). Compatible with:
  GRA-7350T / GRA-7350TC / GRA-AT330T / GRA-RPG / GRA-M105."*
  <https://www.gabilradio.com/product/0/detail-7832e930-d1b4-11f0-b53c-ff5a6278a836>
  (`gabil-m10-38-24-adapter.html`)
- **Gabil says the Chinese whips are M10×1.5.** Same page, verbatim: *"Adapter is for M10-1.0P
  only — not compatible with **M10-1.5 threads common in China-made antennas**."* It also
  carries a standing warning: *"⚠️ M10-1.0 ≠ M10-1.5 – Avoid Mistakes, Check Before You Buy"*
  and *"Not all M10 adapters are the same. Adapters A and C may look identical—but use
  different thread pitches and are not interchangeable."*
- Gabil sells adapters in both pitches, in all four gender combinations, confirming both
  pitches are in circulation: M10×1.5 M→3/8"-24 M
  (<https://www.amazon.com/GABIL-Adapter-M10-1-5-Male/dp/B0GJZPN7MV>), M10×1.5 F→3/8"-24 F
  (<https://www.amazon.com/Gabil-M10%C3%971-5-Female-24-Adapter/dp/B0DPKTJJR1>), M10×1.0 M→3/8"-24 F
  (<https://www.amazon.com/Gabil-Threaded-Female-Adapter-Antenna/dp/B0CS2VK88Y>), M10×1.0 M→3/8"-24 M
  (<https://www.amazon.com/GRA-7350T-GRA-RPG-GRA-M105-Antennas-Adapter/dp/B0CS5N9GXJ>).
- **M10×1.25 in ham antenna gear: UNSOURCED — do not publish.** M10×1.25 is a real ISO pitch
  (it is the standard fine pitch for M10 in automotive work) but I found no antenna vendor
  documenting it. Recommend the reference say "M10×1.0 or M10×1.5 — check which" and drop
  M10×1.25, or list it as "occasionally claimed, unverified."
- **Komunica thread: UNSOURCED — do not publish.** No Komunica spec page was retrieved.

## 3c. The 3/8"-16 look-alike hazard — why it destroys a mount

This is the most publishable mechanical insight in the section, and the numbers above make it
self-evident:

- 3/8"-16 UNC and 3/8"-24 UNF have **identical 0.3750 in. (9.525 mm) major diameter**
  (`wikipedia-unified-thread-standard.html`). A coarse bolt therefore *enters* a fine
  receptacle and feels correct for the first fraction of a turn.
- The pitches differ by 50% — 0.0625 in. vs 0.04167 in. (1.588 mm vs 1.058 mm). After roughly
  one turn the crests of the coarse thread are riding on the crests of the fine thread, and
  further turning ploughs the softer part's threads flat.
- The receptacle is normally the softer, more expensive half (a brass or aluminium mount
  body against a steel or stainless stud), so **the mount is what gets destroyed, not the
  bolt.** *(This last point is an inference from the material stack documented in §5a and §3d,
  not a direct vendor claim — flag as reasoning, not citation.)*
- Practical rule to publish: **3/8"-24 must spin on with finger pressure for several full
  turns. If it takes force in the first turn, stop.**
- Note also that 3/8"-16 UNC is the *large* camera-tripod thread under ISO 1222
  (<https://threadingtoolsguide.com/en/blog/tripod-thread-din-4503-1-iso-1222/>,
  `threadingtools-iso1222-tripod-thread.html`), so a photo-gear 3/8" screw in the same
  toolbox is a live hazard to a 3/8"-24 antenna mount.

## 3d. Thread standards by gear type

| Standard | Gear that uses it | Source |
|---|---|---|
| 3/8"-24 UNF | US mobile/CB/ham whips; Hustler MO masts and resonators; Firestik; Workman; Super Antenna | <https://www.dxengineering.com/parts/hsr-mo-1>, <https://www.amazon.com/Super-Antenna-ER1B-Extension-Coupling/dp/B01HO6CSK2> |
| M10×1.0 | Gabil GRA-7350T/TC, GRA-AT330T, GRA-RPG, GRA-M105; Japanese whips | <https://www.gabilradio.com/product/0/detail-7832e930-d1b4-11f0-b53c-ff5a6278a836> |
| M10×1.5 | "China-made antennas" per Gabil; imported telescopic whips | same page |
| 1/4"-20 UNC | Camera tripods — ISO 1222:2010 specifies 1/4-20 UNC and 3/8-16 UNC | <https://threadingtoolsguide.com/en/blog/tripod-thread-din-4503-1-iso-1222/> |
| 5/8"-11 UNC | Surveying tripods, prism/GNSS poles, speaker stands | <https://tigersupplies.com/collections/surveying-equipment-tripods> |

**Adapter availability summary:** M10↔3/8"-24 adapters are commodity items in all four
genders (Gabil A/B/C/D/E/F series, ~$10–20/2-pack on Amazon, see URLs in §3b — exact prices
**UNSOURCED — do not publish**, as the Amazon listing pages for these were not individually
cached). 1/4"-20 and 5/8"-11 adapters to 3/8"-24 exist in the photo and survey trades but
were not price-verified: **UNSOURCED — do not publish.**

---

# 1. The five specific parts

**Two of the five ASINs in the brief do not match the described product.** Verify before
publishing anything about them.

## 1a. Amazon B0785MC7VH — brief says "SO-239 stud mount, 3/8"-24, 1/2" hole"

**MISMATCH. This ASIN is a different product entirely.**

| Field | Value |
|---|---|
| Actual product | **Workman QRCS3 — CB Radio Antenna Quick Release Mirror Mount with 180 Degree Swivel** |
| Price | **$27.99** (`priceAmount` field, cached page) |
| Features listed | 180 degree swivel; stainless steel; "Can Be Mounted Anywhere Jaws Can Fit"; mounts to vertical or horizontal bar; twist to latch on or release |
| Source | <https://www.amazon.com/Antenna-Release-Mirror-Degree-Swivel/dp/B0785MC7VH> (`amazon-B0785MC7VH-workman-qrcs3.html`) |
| Cross-check | Same title on Amazon SG, Amazon CA and CamelCamelCamel — the ASIN is not regionally ambiguous |

**If an SO-239 stud mount is what's wanted, the correct candidates are different ASINs:**

| Product | ASIN / part | URL | Price |
|---|---|---|---|
| Workman SM1 SO-239 stud mount, 3/8"-24, fits 1/2 in. hole | B004XRIUNU | <https://www.amazon.com/Workman-SO-239-STUD-mount-Antenna/dp/B004XRIUNU> | UNSOURCED — do not publish |
| Heavy Duty SO-239 stud mount, 3/8"×24, any 1/2" hole | B0CLL3MBYX | <https://www.amazon.com/SO-239-Antenna-Standard-Threaded-Adapter/dp/B0CLL3MBYX> | UNSOURCED — do not publish |
| SO-239 to 3/8"×24 threaded stud adapter | B00LND0M92 | <https://www.amazon.com/SO-239-THREADED-ANTENNA-MOUNT-ADAPTER/dp/B00LND0M92> | UNSOURCED — do not publish |
| Firestik K-4A heavy duty SO-239 stud mount | K-4A | <https://cbradiosupply.com/products/firestik-k-4a-heavy-duty-cb-radio-antenna-so-239-stud-mount> | UNSOURCED — do not publish |

*(These four were identified from search-result titles only; their product pages were not
individually cached, so no price or dimension claim should be made about them.)*

## 1b. Amazon B0FHB3QR5Y — tent pegs — **CONFIRMED**

| Field | Value |
|---|---|
| Product | AVOFOREST 8-inch Heavy Duty Tent Stakes, 8 pcs, metal + fluorescent silicone rings + storage bag |
| **Price** | **$9.99** for 8 ($1.25 each) |
| Length | 8 in (20.3 cm) |
| Listed dimensions | 8"L × 1"W (20.3 × 2.5 cm) |
| Material (Amazon detail table) | **Alloy Steel** |
| Material (vendor bullet) | "high-quality **forged S45C steel**" — S45C is a medium-carbon steel, i.e. **not stainless**; the bullet's "corrosion resistance" claim is a vendor claim, not a material property of bare S45C. Treat with suspicion for wet POTA sites. |
| Colour/style | Black, straight, hooked head with pull ring |
| Source | <https://www.amazon.com/AVOFOREST-Fluorescent-Silicone-Storage-Camping/dp/B0FHB3QR5Y> (`amazon-B0FHB3QR5Y-avoforest-tent-stakes.html`) |

## 1c. Amazon B082YS61HB — brief says "CamJam XT rope tighteners"

**MISMATCH — this is the plastic CamJam, not the aluminium CamJam XT.**

| Field | Value |
|---|---|
| Actual product | **Nite Ize CamJam Cord Tightener, 4-Pack** (model family NCJ-01-4R3), plastic body |
| **Price** | **$10.96** for 4 (**$2.74 each**) |
| Cord range | 1/16"–3/16" (2–5 mm) |
| Body | "sturdy, durable **plastic**… carabiner clip with a **stainless steel gate**… rotating, ridged cam" |
| Rating | Nite Ize describes the plastic CamJam as for "**light loads**" — no numeric working load limit is published for NCJ-01. **Numeric WLL for the plastic CamJam: UNSOURCED — do not publish.** |
| Source | <https://www.amazon.com/Nite-Ize-NCJ-01-4R3-Tightener-Mechanism/dp/B082YS61HB> (`amazon-B082YS61HB-niteize-camjam-cord-tightener.html`); <https://niteize.com/camjamr-cord-tightener> (`niteize-camjam-cord-tightener.html`) |

**The actual aluminium CamJam XT** is a different ASIN and is the one with published loads —
see §8.

## 1d. Home Depot 312192337 — Formufit 1-1/2 in × 5 ft furniture-grade Sch 40 PVC, 2-pack

**COULD NOT VERIFY — Home Depot returned HTTP 403 to every access method** (see fetch-block
table). What is citable:

| Field | Value | Source |
|---|---|---|
| Product identity | Formufit 1-1/2 in. × 5 ft. **White** Furniture Grade Schedule 40 PVC Pipe (2-Pack), model **P112FGP-WH-5x2**, HD item 312192337 | Search-result title, <https://www.homedepot.com/p/Formufit-1-1-2-in-x-5-ft-White-Furniture-Grade-Schedule-40-PVC-Pipe-2-Pack-P112FGP-WH-5x2/312192337> |
| **Price** | **UNSOURCED — do not publish.** No price was obtainable. | — |
| Colour variants at same size | Black P112FGP-BK-5x2 (HD 312192323) | search-result titles |

Formufit's own site sells the same line direct — see §6d for the furniture-grade vs Sch 40
question and what pricing was obtainable there.

## 1e. Home Depot 332734176 — Everbilt 3/8 in × 3 ft zinc-plated **fine** threaded rod

**COULD NOT VERIFY DIRECTLY — HTTP 403.** However, the brief's key question can be answered
from the naming convention with high confidence:

| Field | Value | Confidence |
|---|---|---|
| Product | Everbilt 3/8 in. × 3 ft. Zinc Plated Steel (**Fine**) Threaded Rod, model **2353**, HD item 332734176 | Search-result title, <https://www.homedepot.com/p/Everbilt-3-8-in-x-3-ft-Zinc-Plated-Steel-Fine-Threaded-Rod-2353/332734176> |
| **Is it 24 TPI?** | **Yes — with a caveat on the source.** "Fine" in the Unified Thread Standard for 3/8 in. diameter is UNF, and UNF at 3/8 in. is **24 TPI** (`wikipedia-unified-thread-standard.html`, <https://en.wikipedia.org/wiki/Unified_Thread_Standard>). A Home Depot search snippet also read back "UNF fine thread with 24 threads per inch (tpi)". | The 24 TPI figure follows necessarily from the standard; the *snippet* corroborating it is search-derived, not first-party |
| **Price** | A search snippet returned **$5.40 (15¢/in.)**. **This is search-snippet-derived, NOT first-party — do not publish as a verified price.** | Low |
| Coarse counterpart to avoid | Everbilt 3/8 in. × 1 ft. Zinc Plated Steel (**Coarse**) Threaded Rod 23032, HD 332733854 — this is the 3/8"-16 trap from §3c, sitting in the same bin | <https://www.homedepot.com/p/Everbilt-3-8-in-x-1-ft-Zinc-Plated-Steel-Coarse-Threaded-Rod-23032/332733854> |

**Publishable caution:** zinc-plated steel is not stainless. In a 3/8"-24 brass or aluminium
mount it is the *more noble* partner in a wet joint only until the zinc is gone — see §7.

---

# 6. Riser / mast alternatives to furniture-grade PVC

## 6a. Purpose-built telescoping fiberglass masts (verified prices)

| Mast | Extended | Collapsed | Weight | Sections | Bottom→top OD | Price | Source |
|---|---|---|---|---|---|---|---|
| **SOTAbeams Travel Mast** | 33 ft (10 m) | 1.92 ft / 26.5 in (0.67 m) | 2.9 lb (1.3 kg) | 17 | 1.929→0.150 in (49→3.8 mm) | **$97.99** | <https://www.dxengineering.com/parts/sbm-travelmast> (`dxe-sotabeams-travelmast.html`) |
| **MFJ-1910** | 33 ft (10 m) | 3.75 ft (1.14 m) | 3.3 lb (1.5 kg) | — | 1.750→0.100 in (44.5→2.5 mm) | **$119.95** | <https://www.dxengineering.com/parts/mfj-1910> (`dxe-mfj-1910.html`), <https://mfjenterprises.com/products/mfj-1910> (`mfj-1910-manufacturer.html`), dims from <https://www.amazon.com/MFJ-1910-Fiberglass-mast-telescoping-33ft/dp/B00AR095ZE> (`amazon-B00AR095ZE-mfj-1910.html`) |
| **SOTAbeams Tactical Mini** | 19.6 ft (6 m) | 1.84 ft / 22.1 in (56 cm) | 1.68 lb (0.76 kg) | 11 (DXE) / 13 (SOTAbeams) — vendors disagree | 1.530→0.160 in (39→4 mm) | **$190.99** at DXE; **$66.93 inc. tax** direct from SOTAbeams | <https://www.dxengineering.com/parts/sbm-tacmini> (`dxe-sotabeams-tactical-mini.html`); <https://www.sotabeams.co.uk/tactical-mini-compact-ultra-portable-6-m-19-6-ft-mast/> (`sotabeams-tactical-mini.html`) |
| **SOTAbeams Tactical 7000hds** | 23 ft (7 m) | 1.92 ft (0.59 m) | UNSOURCED — do not publish | 14 | 2.050→0.160 in (52→4 mm) | **$295.99** at DXE | <https://www.dxengineering.com/parts/sbm-tac7000hds> (`dxe-sotabeams-tac7000hds.html`) |

⚠️ **Flag the SOTAbeams Tactical Mini price gap before publishing** — $190.99 (DX Engineering)
vs $66.93 (SOTAbeams direct, tax inclusive) for what is described as the same product.
Both figures are first-party from their respective sites and cached. Possible explanations
(shipping/tariff, a bundle, a stale listing) were not established. **Do not print a single
price for this item without re-checking both.**

- MFJ-1910 construction, per MFJ: fiberglass that "flexes to resist breaking", black UV-resistant
  coating, pull-and-twist section locks, 1-3/4 in. bottom section
  (<https://mfjenterprises.com/products/mfj-1910>).
- SOTAbeams Tactical Mini material: "heavy-duty glass-fiber composite (**non-conducting for
  best RF performance**)" (`sotabeams-tactical-mini.html`).
- SOTAbeams Travel Mast: "high quality glass-reinforced plastic (fiberglass)… protective gray
  coating"; ships with a soft travel bag (`dxe-sotabeams-travelmast.html`).

**Spiderbeam 12 m HD pole** — spiderbeam.com returned HTTP 403 on all three URLs tried.
Search-snippet-derived specs (NOT first-party — verify before publishing): 40 ft (12 m)
extended, 3 ft 10 in (1.18 m) collapsed, 7 lb (3.3 kg), 12 segments, 2-1/6 in (55 mm) bottom
→ 1/3 in (8 mm) top, wall 1.4–2.0 mm, black UV-protected multilayer-wound fiberglass.
Product page: <https://shop.spiderbeam.com/en/shop/spiderbeam-hd-e-12m-fiberglass-pole-eyelet-version-1765>.
**Spiderbeam price: UNSOURCED — do not publish.**

Max-Gain Systems push-up masts are tabulated in §4c — heavier and bulkier (3+ ft retracted,
4.4–22.6 lb) but 1/8 in. wall throughout.

## 6b. Improvised risers

| Item | Spec | Price | Source |
|---|---|---|---|
| **Fiberglass driveway markers** | 48 in (122 cm) × 5/16 in (7.9 mm), solid fiberglass, tapered end, capped top for hammer installation, 9 in reflective tape | **$24.99 / 10** ($2.50 each) | <https://www.amazon.com/ROP-Shop-Driveway-Markers-Reflectors/dp/B07JQGHJ1Q> (`amazon-B07JQGHJ1Q-driveway-markers.html`) |
| **Fiberglass electric-fence step-in posts** | Common Sense 48 in (122 cm) "Sunguard II", set of 10; four-way fin for soil stability, pointed, "flexes without weakening and springs back", continuous glass fibers | Price NOT FOUND on the cached page — **UNSOURCED — do not publish** | <https://www.amazon.com/Fiberglass-Step-Electric-Fence-Post/dp/B072JS4HKD> (`amazon-B072JS4HKD-fiberglass-stepin-posts.html`) |
| **Gallagher fiberglass fence post** | 1 in (25 mm) × 48 in (122 cm), pre-drilled, 10-pack, part AFRP48 | Tractor Supply page returned a 2 KB stub — **UNSOURCED — do not publish** | <https://www.tractorsupply.com/tsc/product/gallagher-1-in-x-48-in-fiberglass-fence-posts-with-pre-drilled-holes-10-pack-afrp48> |
| **Jackite 31 ft telescoping fiberglass pole** | 31 ft (9.4 m), **10 sections**, collapses to **45.5 in (116 cm)**, twist-lock, two metal line-winder clips | Amazon price field absent on cached page. A Walmart search snippet gave **$112.99** — search-snippet-derived, **do not publish as verified** | <https://www.amazon.com/Jackite-Green-Fiberglass-Pole-Foot/dp/B00B6XWYQS> (`amazon-B00B6XWYQS-jackite-31ft.html`); <https://www.jackite.com/online-store/31-ft-Thick-Tip-Orange-Fiberglass-Windsock-Pole-p78587347> (`jackite-31ft-pole.html`) — Jackite also runs a dedicated antenna page: <https://www.jackite.com/antenna> (`jackite-antenna-page.html`) |
| **B&M / B'n'M Black Widow telescoping crappie poles** | 100% fiberglass, fiberglass-reinforced joints, metal eye tip and line-keeper clips; models 10–20 ft (3.0–6.1 m); BW6 and 16.5 ft 5-section variants exist | Amazon price field absent. Snippet range across retailers **$13.99–$47.95** — search-snippet-derived, **do not publish as verified** | <https://www.bnmpoles.com/products/bw> (`bnm-black-widow-poles.html`); <https://www.amazon.com/BW6-Black-Widow-Telescoping-Fishing/dp/B000B5A6WQ> (`amazon-B000B5A6WQ-bnm-black-widow.html`) |
| **Surplus military fiberglass mast (MK-1948 style)** | 4 ft (1.22 m) white heavy-duty fiberglass sections, sold in lots | eBay returned HTTP 403 to fetches — **prices UNSOURCED — do not publish** | <https://www.ebay.com/itm/156170510479>, <https://www.ebay.com/itm/156449742603>; background: <https://www.w9xt.com/page_radio_gadgets_military_mast.html> (`w9xt-military-mast.html`), <https://www.antennasi.com/military-surplus-antenna-mast.html> (`antennasi-military-surplus-mast.html`) |
| **Fiberglass painter's extension poles** | — | **UNSOURCED — do not publish.** No specs or prices were retrieved for painter's poles; the retailers carrying them (Home Depot, Lowe's) are the ones blocking fetches. |

## 6c. Gray UV-rated PVC electrical conduit — is it genuinely UV-stabilized?

**Yes — and this is the single best PVC substitution to publish.**

- "Electrical is grey and has a UV protective additive. White plumbing pipe is 'virgin'
  without the additive." — <https://www.commercial-industrial-supply.com/blogs/resource-center/difference-between-plumbing-pvc-and-electrical-pvc>
  (`cis-plumbing-vs-electrical-pvc.html`)
- "Most high-quality, UL-listed gray PVC electrical conduits (both Sch 40 and 80) are
  manufactured with UV inhibitors, making them sunlight resistant." —
  <https://www.pvcconduitmanufacturer.com/what-is-the-difference-between-white-pvc-and-grey-pvc/>
- "Grey PVC conduit ensures UV resistance and self-extinguishing fire ratings
  (UL 651 / AS/NZS 61386), while white PVC pipe is hydrostatically pressure-tested for
  plumbing and potable water." — same source.
- The relevant standard is **UL 651 / NEMA TC 2**
  (<https://www.cantexinc.com/Portals/0/CANTEX-Schedule-40-and-80-Conduit-Sell-Sheet.pdf>).
- Note that Schedule 40 *conduit* is often white and Schedule 80 gray in some product lines
  (<https://nassaunationalcable.com/blogs/blog/when-should-you-use-pvc-schedule-40-vs-pvc-schedule-80-conduit>),
  so **buy on the UL 651 marking and the "sunlight resistant" print, not on colour alone.**

**Price comparison vs furniture-grade:** gray Sch 40 conduit, 1 in. × 10 ft, snippet prices
**$15.19** (The Tools Man) and **$8.00** (Pireys) — both **search-snippet-derived, do not
publish as verified**; the retailer pages were not cached. Home Depot and Lowe's listings for
Cantex conduit exist (<https://www.homedepot.com/p/Cantex-1-2-in-x-10-ft-Gray-Non-Metallic-PVC-Schedule-40-Conduit-A52AE12H/202352535>,
<https://www.lowes.com/pd/CANTEX-Common-1-in-Actual-1-In-Non-Metallic-Pvc-10-ft-Conduit/50434246>)
but both sites block fetching.

Directionally: conduit is sold in 10 ft lengths at roughly the price Formufit charges for a
single 5 ft furniture-grade stick (§6d), so conduit is the cheaper UV-stable option by a
wide margin — but **the exact multiple is UNSOURCED — do not publish a ratio.**

## 6d. Furniture-grade PVC (Formufit) vs plain Schedule 40 — verifying the brief's belief

The brief's belief — "UV stabilization and no printed lettering" — **is confirmed, and there
is a third factor (impact modification) plus one important non-difference.**

| Attribute | Furniture-grade (Formufit) | Standard Sch 40 plumbing PVC |
|---|---|---|
| UV inhibitors | **Yes.** "Each pipe contains long-lasting **UV stabilizers** and impact-resistant compounds to handle outdoor sunlight and weather without fading or brittleness." | No — "virgin" without the additive |
| Printed markings | **None.** "There are **no manufacturer barcodes, marks or printing** on the pipe surface so your PVC project or application looks professional." | Printed with size/spec/standards text |
| Surface finish | "**High-Gloss Finish**" | Matte/utility |
| Impact modification | "Impact-Resistant" / "impact-resistant compounds" | Not claimed |
| **Dimensions** | **Identical.** "All FORMUFIT pipe is **dimensionally compatible with standard Schedule 40 PVC fittings**, including both plumbing and furniture grade versions." | Same OD/wall |
| Pressure rating | Structural/decorative — Formufit markets it as "DIY, Structural Tube", not pressure pipe | Hydrostatically pressure-tested, NSF potable-water rated |

Sources: <https://formufit.com/collections/pvc-pipe> (`formufit-pvc-pipe-collection.html`,
`formufit-pvcpipe-collection2.html`); Amazon listing text for the UV-resistant clear line,
<https://www.amazon.com/FORMUFIT-P114FGP-UV-5-Schedule-Furniture-Grade/dp/B016R7NI9E>.

**So: same tube dimensionally, different compound and cosmetics.** For an antenna riser the
only difference that matters mechanically is the UV package — a plain white Sch 40 stick left
in the sun will chalk and embrittle where furniture-grade will not. The gloss and the absence
of lettering are cosmetic.

Formufit direct pricing from their own collection page (`formufit-pvc-pipe-collection.html`):
1/2" $19.89–$27.99, 3/4" $20.99–$28.99, 1" $23.99–$31.99, 1-1/4" $25.99–$36.99. These are
ranges across colours/lengths. **1-1/2 in. (the brief's size) pricing was not listed on the
retrieved page — UNSOURCED — do not publish.**

---

# 7. Corrosion and mechanical failure modes in outdoor RF hardware

## 7a. Stainless-on-stainless thread galling — the mechanism

DX Engineering's own tech note is the best citable ham-specific source
(<https://www.dxengineering.com/techarticles/verticalantennainfo/stainless-steel-hardware-thread-galling>,
`dxe-stainless-thread-galling.html`):

> "Thread galling is common with fasteners made of **stainless steel, aluminum, titanium, and
> other alloys which self-generate an oxide surface film** for corrosion protection. During
> tightening, as pressure builds between the contacting and sliding thread surfaces,
> **protective oxides are broken, possibly wiped off, and interface metal high points shear or
> lock together.** This cumulative clogging-shearing-locking action causes increasing adhesion.
> In the extreme, galling leads to seizing — the actual freezing together of the threads. If
> tightening is continued, **the fastener can be twisted off or its threads ripped out.**
> Sometimes this is referred to as 'cold welding'."

Key operational points from the same page:

- **It is not a quality problem.** "It's not cheap hardware; it's the lack of common
  preventative measures."
- **It can happen at hand torque.** "We have seen a stainless steel V-bolt seize up even when
  putting the hardware on by hand! Just spinning on the nut produced enough heat between the
  threads to cause them to freeze up!"
- **Once seized, the joint is destroyed.** "the only thing that can usually be done is to cut
  the clamp or bolt apart to get it loose."
- Austenitic (300-series) grades are the worst offenders because of high nickel content, low
  hardness, and a strong tendency to work-harden under friction
  (search-derived from MacLean-Fogg / Atlantic Fasteners; the MonsterBolts page returned 403).

## 7b. Anti-seize practice

- **DX Engineering's instruction is unqualified: "Using a thread lubricant on new stainless
  steel hardware is a must."** and "Using a good Anti-Seize or Never-Seez® on all stainless
  steel hardware is a must. A small amount of this lubricant on the threads will do the job."
  (`dxe-stainless-thread-galling.html`)
- Products DXE names on that page: Jet-Lube SS-30 Pure Copper Anti-Seize (JTL-12555),
  DX Engineering Regular Grade Never-Seez (DXE-NSBT8), DX Engineering **Mariner's Choice**
  Never-Seez (DXE-NMCBT8), Permatex Anti-Seize (PTX-81343, PTX-80078).
- Nickel-based anti-seize is the standard high-temperature stainless choice (~2,400 °F /
  ~1,320 °C rating) — search-derived, general fastener guidance rather than an antenna source.
- **RF caveat worth publishing: UNSOURCED — do not publish** any claim about anti-seize
  affecting RF contact resistance in a threaded antenna joint. I found no measurement either
  way. The mechanical case for using it is strong; the RF case is unquantified.

## 7c. Brass-to-aluminium galvanic corrosion in rain

Anodic index values from <https://us.misumi-ec.com/blog/galvanic-compatiblity-and-corrosion-table/>
(`misumi-galvanic-table.html`):

| Metal | Anodic index (V) |
|---|---|
| Zinc | −1.10 |
| Aluminum 1100 | −0.96 |
| Aluminum 2024 | −0.75 |
| Mild steel | −0.70 |
| SS 304 (active) | −0.58 |
| **Brass** | **−0.40** |
| Copper | −0.35 |
| SS 304 (passive) | −0.08 |
| SS 316L (passive) | −0.05 |

The threshold rule from the same page: **"A difference of 0.25 V or greater between two metals
significantly increases galvanic corrosion risk when connected."** Also: **"a small anode
connected to a large cathode creates the most severe corrosion conditions"**, and **"Galvanic
corrosion requires an electrolyte (moisture) to occur — dry environments greatly reduce the
risk."**

Applying that to the hardware in this document (arithmetic on the cited indices):

| Couple | ΔV | Verdict |
|---|---|---|
| **Brass ↔ Aluminum 1100** | **0.56 V** | Well over threshold. **This is exactly the Hustler MO stack** — brass fitting on aluminium tube (§5a). The aluminium is the anode and corrodes. |
| **Passive 316 stainless ↔ Aluminum 1100** | **0.91 V** | Worse than brass. A stainless 3/8"-24 stud into an aluminium mast is the most aggressive common couple in portable antenna gear. |
| Brass ↔ Aluminum 2024 | 0.35 V | Still over threshold. |
| **Zinc-plated steel ↔ Aluminum 1100** | 0.14 V, **zinc more anodic** | Under threshold, and the zinc sacrifices itself first — i.e. zinc plating protects the aluminium while it lasts. Relevant to the Everbilt rod in §1e: it is a *better* neighbour to aluminium than stainless is, until the plating wears through at the threads. |
| Copper/bronze ↔ Aluminum | 0.61–0.63 V | Avoid. |

Rain is the electrolyte, so a POTA/SOTA antenna that lives wet and is stored damp is the
worst case. Mitigations that follow from the cited rules (reasoning, not a vendor claim):
keep the joint dry, break the metal-to-metal path with anti-seize or grease, avoid a small
aluminium anode against a large brass/stainless cathode, and disassemble and dry after wet
activations.

## 7d. Do stacked thread adapters become a mechanical weak point in wind?

**Yes, and the best citable evidence is Firestik's failure analysis**
(<http://www.firestik.com/Tech_Docs/thread-saver.htm>, `firestik-broken-threads.html`).
Firestik states that four installer/user errors cause **"over 95% of all incidents where the
threaded portion of the antenna base ends up being sheared from the hexagon portion"**:

1. **Failing to wrench-tighten.** "When the antenna is properly secured in the coupling nut of
   the antenna stud mount, **the stress is transferred to the heavier hex portion** of the
   antenna base. Antennas that are only hand tightened wiggle loose and… have a tendency to
   turn counter clockwise when moving. As soon as the contact between the coupling nut and the
   hex portion of the antenna base loose contact, **all of the stress is absorbed by the
   weakest part of the antenna base … namely the threads.** And even if the threads do not
   break off, **the movement of the antenna base inside the coupling nut will damage the
   threads on both components.** DO NOT rely on hand-tightened antennas."
2. **Insufficient stud-mount depth.** "the user/installer MUST make sure that there is enough
   room (depth) inside the antenna stud to be able to accept the entire length of antenna base
   threads… if the mounting bolt is allowed to come [too] far up into the coupling nut, the
   depth allowed for the antenna threads is reduced… **if stress isn't allowed to transfer to
   the stronger portions of the components, the threads will bear the stress and could,
   especially under high wind loads (speed) or on rough terrain, break.**"
3. Impact (overpasses).
4. **Over-torquing.** "tighten the antenna with firmness … not brutality."

**The publishable synthesis (reasoning built on the above, flag as such):** a threaded joint
carries wind bending load through the *shoulder* — the flat face the hex seats against — not
through the thread. Every adapter you stack adds another shoulder that must be fully seated
and wrench-tight, and adds a length of unsupported thread acting as a stress riser at the
worst possible place: the bending moment is highest at the base. So stacked adapters are a
weak point specifically when they are hand-tight, bottoming out on the bolt rather than the
shoulder, or partially engaged. Note also from §5b that a male/male extension rod plus
coupling nut adds **two** joints per section, not one.

**Quantified wind-load or fatigue data for stacked 3/8"-24 adapters: UNSOURCED — do not
publish.** No test data was found.

---

# 7e. PVC RF loss — wet, dirty, and near high-voltage points

This is the weakest-sourced section in the brief. Be careful here.

**What is citable:**

- PVC's loss tangent is roughly **0.01–0.05**, versus **0.0002** for PTFE and polyethylene —
  i.e. 50–250× lossier. <https://www.data-alliance.net/blog/dielectric-materials-in-antenna-cables>
- "Surface roughness, cracks, or **moisture absorbed from the environment typically increases
  the dissipation factor** of plastic materials."
  <https://www.curbellplastics.com/wp-content/uploads/2022/11/Plastics-for-High-Performance-Radomes-White-Paper.pdf>
- "Values of tan δ usually increase with rise of temperature, **particularly when moisture is
  present**, in which case the permittivity also rises… so that total dielectric losses are
  often cumulative." <https://www.sciencedirect.com/topics/engineering/loss-tangent>
- Ham-specific coil guidance: **"PVC plastic is lossy and should not be used for low-loss coil
  forms; PTFE (Teflon), acrylic, polypropylene, or air-wound coils are better choices."**
  <https://hamwaves.com/coils/en/index.html>
- "**A small quantity of dielectric material within the coil can greatly reduce the Q**,
  depending upon the particular material, so avoidance of dielectric material within the coil
  is highly desirable in achieving a high Q." (same source)
- For scale on what is at stake: a commercial loaded mobile antenna coil runs Q ≈ 100–200,
  a well-built homebrew coil Q ≈ 300–500.
  <https://www.hamradiobase.com/electronics/antenna-loading/>

**What is NOT citable — flag clearly:**

- **A measured dB figure for loss caused by a PVC riser near the high-RF-voltage end of a
  portable vertical: UNSOURCED — do not publish.** I found no published measurement.
- **A measured before/after comparison of dry vs wet vs dirty PVC on an actual antenna:
  UNSOURCED — do not publish.** The moisture claim above is a general plastics-engineering
  statement, not an antenna measurement.
- **Any claim that PVC used as a *structural riser below the feedpoint* causes measurable
  loss: UNSOURCED — do not publish.** The citable ham sources are about PVC *inside a coil* —
  a fundamentally different exposure, since the coil is where both E-field intensity and
  circulating current are highest.

**Honest framing to publish:** the physics says PVC is a lossy dielectric and gets lossier
wet; the ham-specific evidence establishes that this matters *inside loading coils*; whether
it matters for a PVC pipe supporting a whip has not been measured in anything I could find.
Prudent practice — keep PVC away from the coil and from the top (high-voltage) end, and treat
PVC at the base, where RF voltage is low and current is high, as low risk.

---

# 8. Guy-line tensioners

## 8a. Published load ratings

| Device | Material | Cord/rope range | Working load limit | Break strength | Price | Source |
|---|---|---|---|---|---|---|
| **CamJam XT** (small) | Cast aluminium | 1/16"–3/16" (2–5 mm) | **280 lb (127 kg)**; **100 lb (45 kg)** with the included coyote paracord | **837 lb (380 kg)** | **$11.69** (single, Amazon B00KSKY0KS) | <https://niteize.com/camjam-xt-aluminum-rope-tightener> (`niteize-camjam-xt-aluminum.html`); <https://www.amazon.com/Nite-Ize-Tightener-Versatile-Mechanism/dp/B00KSKY0KS> (`amazon-B00KSKY0KS-camjam-xt-aluminum.html`) |
| **CamJam XT Large** | Cast aluminium | 1/8"–3/8" (3–9 mm) | **500 lb (227 kg)**; **250 lb (113 kg)** with included 10 ft rope | **1,500 lb (680 kg)** | Nite Ize lists the XT line at **$12.99–$22.49** | <https://niteize.com/camjam-xt-aluminum-rope-tightener> |
| **CamJam (plastic)** | Plastic body, stainless carabiner gate | 1/16"–3/16" (2–5 mm) | Not published — "light loads" only | Not published | **$10.96 / 4 = $2.74 each** | <https://www.amazon.com/Nite-Ize-NCJ-01-4R3-Tightener-Mechanism/dp/B082YS61HB> (`amazon-B082YS61HB-niteize-camjam-cord-tightener.html`); <https://niteize.com/camjamr-cord-tightener> |
| **Figure 9, Small** | Aluminium | 1/16"–3/16" (2–5 mm) | **50 lb (22.5 kg)** | Not published | UNSOURCED — do not publish | <https://niteize.com/figure-9-carabiner-rope-tightener> (`niteize-figure-9.html`); <https://www.amazon.com/Carabiner-Tightener-Aluminum-Tightening-Mechanism/dp/B07WNSBKYB> |
| **Figure 9, Large** | Aluminium | 1/8"–3/8" (3–9 mm) | **150 lb (67.5 kg)** | Not published | UNSOURCED — do not publish | same |
| **Clamcleat Line-Lok CL260** | See warning below | 2–5 mm (5/64"–3/16") | Not found | Not found | ~€5.80 ex. tax at one retailer — snippet-derived, do not publish | <https://www.clamcleat.com/line-lok.html> |
| **Clamcleat Mini Line-Lok CL266** | See warning below | 1–3 mm (3/64"–1/8") | Not found | Not found | snippet-derived only | <https://www.clamcleat.com/mini-line-lok.html> |

⚠️ **Correction to the brief: "aluminum Line-Loks" appears to be a conflation.** Clamcleat's
Line-Lok is described in retailer copy as a material whose "performance [improves] the colder
it gets" and rated −40 °C to +40 °C — language that reads as a polymer, not aluminium. The
aluminium tensioners in this class are the Nite Ize **Figure 9** and **CamJam XT**.
**Clamcleat Line-Lok material: UNSOURCED — do not publish** (clamcleat.com returned HTTP 403).

## 8b. Ranking that the data supports

Sorted by published WLL, aluminium devices only:

1. CamJam XT Large — 500 lb (227 kg)
2. CamJam XT — 280 lb (127 kg)
3. Figure 9 Large — 150 lb (67.5 kg)
4. Figure 9 Small — 50 lb (22.5 kg)

**Note the cord is usually the limit, not the hardware:** Nite Ize's own figures drop the XT
from 280 lb to **100 lb** when used with its supplied paracord, and the Large from 500 lb to
250 lb with its supplied rope (`niteize-camjam-xt-aluminum.html`). For a light portable
vertical, even a Figure 9 Small at 50 lb exceeds any sane guy tension — so **choose on ease of
adjustment with cold/gloved hands, not on strength.**

## 8c. Knots — trucker's hitch and taut-line hitch

**No published holding-force data for either knot was found: UNSOURCED — do not publish** any
numeric comparison of knots vs hardware.

What can be said safely without a number:
- A trucker's hitch is a purchase system, not merely a tie-off, and is the traditional way to
  get mechanical advantage on a guy without hardware. **Its typical ~3:1 mechanical advantage
  figure is UNSOURCED — do not publish.**
- A taut-line hitch is adjustable under load without retying and is the direct knot analogue
  of a Figure 9 / Line-Lok.
- Both cost nothing and weigh nothing; both are slower with cold hands and both put a knot's
  strength reduction into the line. **Numeric strength-reduction percentages for these knots:
  UNSOURCED — do not publish.**

---

# Gaps summary — everything marked "UNSOURCED — do not publish"

| # | Gap | Cause |
|---|---|---|
| 1 | Home Depot 312192337 Formufit price | Home Depot 403 |
| 2 | Home Depot 332734176 Everbilt rod price (first-party) | Home Depot 403 |
| 3 | Home Depot metals-rack 6061 aluminium prices, alloys, wall thicknesses | Home Depot 403 |
| 4 | Texas Towers current tubing sizes/prices | Product line no longer listed online |
| 5 | Hustler MO-1/2/3/4 weights | Not published by DXE or Hustler |
| 6 | Testrite per-item tubing prices | Not extracted from cached page |
| 7 | M10×1.25 usage in any ham antenna | No vendor documents it |
| 8 | Komunica thread spec | No spec page retrieved |
| 9 | Gabil adapter prices | Listing pages not individually cached |
| 10 | 1/4"-20 and 5/8"-11 → 3/8"-24 adapter prices | Not verified |
| 11 | SO-239 stud mount prices (all four candidate ASINs) | Pages not individually cached |
| 12 | Plastic CamJam numeric WLL | Nite Ize does not publish one |
| 13 | Spiderbeam price; Spiderbeam specs first-party | spiderbeam.com 403 |
| 14 | SOTAbeams Tactical 7000hds weight | Not published by DXE |
| 15 | Electric-fence step-in post prices | Amazon price field absent; TSC returned a stub |
| 16 | Jackite and B&M crappie pole prices (first-party) | Amazon price field absent |
| 17 | Military surplus mast prices | eBay 403 |
| 18 | Fiberglass painter's extension poles — all data | Only sold by blocked retailers |
| 19 | Gray conduit prices (first-party) | HD/Lowe's 403 |
| 20 | Formufit 1-1/2 in. direct price | Not listed on retrieved page |
| 21 | Anti-seize effect on RF contact resistance | No measurement found |
| 22 | Wind-load/fatigue data for stacked 3/8"-24 adapters | No test data found |
| 23 | Measured dB loss from PVC riser, wet or dry | No published measurement found |
| 24 | Clamcleat Line-Lok material and load ratings | clamcleat.com 403 |
| 25 | Knot holding force / mechanical advantage / strength reduction figures | No published data found |

## Source cache index

All raw sources are in `research/sources/`; `_fetchlog.txt` records HTTP status and byte
count for every fetch, including the 403s, so the blocks above are independently verifiable.
