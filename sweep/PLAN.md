# Modelling sweep — plan

> **Revision 4, 2026-10-19 (plan item 1.6, `docs/audit/2026-10-19-sweep-promotion.md`).** Where this
> note and the text below disagree, this note wins. The engine's builder (`models.build`) takes its
> segmentation from `models.RULES['v2']`: the K9YC choke on the coax stub's outer segment, every wire
> floored at 8 × its radius, the shield's grounded drop at the radio end at that floor (7 segments)
> at every grid, and the JPC-350 drawn as a 4.5 in wire at the MO-3's 0.25 in radius (one segment at
> the grid's 0.5 ft; at finer grids segmented like every wire, its impedance spread over the
> segments). The old builder is `models.build_legacy` (rule `legacy`), kept for regression. The
> 0.8 in coil wire failed NEC-2's power budget and read the coil 37 % low; R, gain and efficiency
> were unaffected. The grid and choke-check subset were re-run and re-scored (scoring pass 7).
>
> **Revision 3, 2026-10-04.** Applies the owner's decisions and every finding of
> `docs/audit/2026-10-04-sweep-code-review.md`. Where this section and the text below disagree,
> this section wins. Results: `docs/audit/2026-10-04-sweep-results.md`.
>
> - **Coax and choke are in every model** (F3): the RG-400 shield, 25 ft, down the support then
>   along the ground, radio end ungrounded, with the choke as a series impedance at the feed: K9YC's
>   parallel-resonant choke, R_C 5 kΩ central, resonant at 7 MHz, Q 0.4. A choke-check subset brackets
>   R_C at 1 and 2 kΩ, no choke and the ideal choke (`sweep/choke_check.py`).
> - **60 m band rows are ranked by the window EIRP delivered at the 9.15 W ERP cap** (F1), and
>   export the TX power that reaches it.
> - **New options** (F10): base loading without the MO-3; feed heights 10 and 12 ft with tips to 8
>   and 10 ft; two radials at 90°; 0.85/1.15 × sym at every feed height (flat or 2 ft tips); on 30 m,
>   a λ/4 whip still capacitive at 25 ft gets the JPC-350 at the feed.
> - **Solved, not fixed**: 40/60 m coil at its 0.6 µH minimum with the whip shortened (owner); 6 m
>   5/8 λ whip shortened when the feed coil would need less than 0.6 µH (F5).
> - **Feedpoint match** is an L-network computed from Z (Qu as the ATU's) and is hardware the kit does
>   not hold (F7). **AGT failures** are re-run with a uniform 6 mm whip and scored, flagged (F6).
> - **εr 3.0/4.5** only on the 0.85/1.15 subset (owner). The UL 1015 conductor radius is 0.048 in in
>   both the wire radius and b/a (F15).
> - **Calibration**: C4 is cfg 2 = straight slope and cfg 3 = gullwing (F2; the pilot had them
>   swapped); C6 (8 vs 4 radials) and C7 (N6LF Fig 2 height) added (F13). **C2 is optional**: frequency
>   checks only the sum of the length errors; R, bandwidth and a coax-moved test are the gross-error
>   check of the owner's hardware. Nothing waits on it.
> - **Reporting**: regional and NVIS windows alongside DX (F11); uncertainty stated per geometry
>   class (F12); every row flagged SLOPE / NEAR-GND / COIL-Q / 5/8-COND / CHOKE / FEED-NET / AGT-XCHK.
> - **Gate**: the sweep unit tests and the mutation harness run in `tools/check_all.sh` (F9); every
>   enabled workbook row is read or checked at load time (F8).

**Status: revision 2, 2026-10-03.** This revision applies the review in
`docs/audit/2026-10-03-sweep-plan-review.md` (verdict: go with changes, all applied) and the owner's
measurements: the JPC-350 coil (`research/measurements/2026-10-03-jpc350-coil-nanovna.md`) and the
UL 1015 radial wire. The input workbook is `sweep/options.xlsx` (revision 2). The runner is not
written yet.

## Goal

For each band and mode (CW and SSB segment midpoints, 80 m–6 m), find the configurations that put
the most signal at the other station, **per soil type**, together with the configuration that is
never bad when the soil is unknown. Report tradeoffs as bands of equivalence, not a single "best"
(see *Reporting*).

> **score = P_radio × η_coax(SWR) × η_ATU × G_corr(window)**

- **G_corr(window)** is the NEC gain over real soil, **AGT-corrected** (below), averaged in linear
  power over the elevation window. It is reported at the worst azimuth, the mean azimuth and the
  aimed azimuth (toward the radial when there is one radial). Windows: DX 5–20°, regional 20–45°,
  and on 80/60/40 m also NVIS 60–90°, stated plainly because a vertical has a zenith null. G already
  contains near-field ground loss, ground detuning and far-field reflection. Nothing is added to it
  (recurring-mistakes #6).
- **η_coax(SWR)**: matched RG-400 loss, 0.37·√f dB/100 ft (**extrapolated** from 50–200 MHz data,
  to be replaced by an HF datasheet), multiplied by Maxwell's extra loss under SWR (*Reflections III*
  Eq 6-1, `tools/coax_loss.py`).
- **Match class, not a filter.** Every row is scored. Each row records what it takes to load it:
  - **direct**: SWR ≤ 1.5 at the radio;
  - **internal ATU**: SWR at the radio ≤ `radio_atu_range`. Loss comes from an L-network computed
    from Z at the radio, with inductor Qu 50;
  - **feedpoint match**: anything else, with `feed_match_loss_dB` stated.

  The old "drop above 3:1" rule would have kept the lossier coil on 80 m (review F2).
- **P_radio**: constant unless a foldback is set.
- **60 m band rows** (9.15 W ERP cap, §97.313(i)) report *the TX power needed to reach the cap*, not
  a score. The channel rows are capped at 100 W ERP.

## What varies (`options.xlsx`)

| Kind | Variables |
|---|---|
| Geometry (NEC) | Radials 1–4, evenly spaced. Feedpoint height 3/5/8 ft. Tip height 2/3/4/5 ft or flat. Radial length: unloaded bands 0.85/1.00/1.15 × the symmetric resonant length, where 0.85 and 1.15 run only on a subset; loaded bands 24.25 ft stack, 35 ft and 50 ft, plus λ/4 with 4 radials. Whip mode: λ/4 everywhere, 5/8 λ with a base coil on 12/10/6 m, 3/4 λ on 6 m. Coil Q 25/47/100 on loaded bands. |
| Wire | UL 1015 18 AWG PVC (b/a 2.29, εr 3.5), the owner's wire. εr 3.0 and 4.5 are sensitivity rows on 20 m and 40 m. |
| Station (post-NEC, re-scorable) | Coax type and length; ATU range and inductor Q; feedpoint-match loss; foldback |
| Site (swept, never chosen) | Soil: good / average / poor |
| Solved, not swept | Whip length (unloaded) or coil inductance (loaded), for X = 0 and for minimum SWR |
| Sensitivity only | Whip ±0.5/1/2 %; SWR across the segment at the tuned whip |

**Constraints**, applied by the runner, with every skipped combination logged:
- tip height ≤ feedpoint height;
- drop < radial length × sin 45°;
- λ/4 radials on loaded bands only with 4 radials;
- 0.85 and 1.15 × sym only at feedpoint 5 ft with flat or 2 ft tips;
- coil inductance within the measured 0.6–49.2 µH.

## Model

- **Engine**: PyNEC from `external/necpp`, fixed Sommerfeld ground. `tools/pynec_pin.py` must report
  FIXED before a run starts, and the result is stored with every row. PyNEC's extended thin-wire
  kernel setting is inert (review), so it is not relied on.
- **Average Gain Test (review F1).** Every geometry is also run over perfect ground, lossless, with
  identical segmentation.
  - AGT = ∫G dΩ/4π, computed in Python from the pattern, not from PyNEC's average-gain call, which
    returns garbage unless its averaging flag is set.
  - The score uses G − 10·log AGT, and SWR uses R × AGT.
  - Rows with |AGT − 1| > 0.25 are excluded.
  - The raw stepped-whip model is +0.18 to +0.52 dB optimistic, by an amount that depends on the
    option. After correction it converges to < 0.05 dB from 1.0 to 0.125 ft segments.
- **Segmentation rule.** Use the AGT-corrected result's convergence, not a λ/n rule. The pilot
  confirms that corrected G and R × AGT change by < 0.05 dB and < 2% when the segment length is
  halved, on each band, including 6 m.
- **Ground**: Sommerfeld/Norton, three soils. Every wire ≥ 0.5 ft above the soil, which N6LF's
  Fig 5 validation covers.
- **Radials**: UL 1015, straight from the feedpoint to the tip, even azimuth spacing. Insulation is
  modelled as a W4RNL distributed inductance (NEC LD type 2, L' = (μ0/2π)(1 − 1/εr)·ln(b/a)). The
  ARRL notes its absolute accuracy "has not been established". Calibration point C2 tests it.
- **Whip**: 14 stepped sections, 20 → 6 mm (owner-measured), linear steps, 300/14 in exposed each,
  collapsed from the top (owner to confirm the habit). 5/8 λ and 3/4 λ modes use the same section
  table.
- **Loaded bands** (80/60/40 m):
  - The MO-3 is a 0.500 in × 54 in aluminium section, with the coil (4.5 in, one segment) at its top
    as an LD card: series R = X_L/Q at the solved L. The 25 ft whip sits above it.
  - **Coil solver**: scan L across the measured range, then bisect only a −X → +X crossing where
    |R| < 500 Ω. Plain bisection finds the coil–whip parallel resonance (review E4).
  - The printed coil value is model-dependent: this geometry needs 2.9 µH on 40 m where the cut
    chart prints 5.7. Gain is not affected.
- **Choke**: ideal; the coax is not in the main model. A sensitivity subset puts the coax shield in
  the model (1 and 2 radials, 20 m and 40 m, average soil).
- **Stored per configuration**:
  - Z at the operating point, across the segment (11 points), and at each whip offset;
  - the AGT run;
  - the full far-field pattern (1° elevation × 5° azimuth) as a BLOB, plus per-elevation azimuth
    summaries;
  - coil current and solver status on loaded bands.

## Storage

`sweep/results.sqlite`:

- **`config`**: every input value, the AGT, the solver status and the canary result. Cache key: a hash
  of
  - the canonical inputs;
  - the segmentation;
  - the whip section table;
  - the solver tolerances;
  - the canary result;
  - a **content hash of the runner and of `radial_flat.py`**.

  A changed code version never reuses stale rows.
- **`impedance(config_id, kind, freq_mhz, whip_ft, coil_uH, R, X, R_corr)`**, where kind is
  operating / min_SWR / sweep / offset.
- **`pattern(config_id, blob)`** and **`pattern_summary(config_id, elev_deg, g_worst, g_mean, g_aimed)`**.
- **Scoring is done in Python**, not in SQL views, with `station` and `scoring` snapshots stored per
  scoring pass. Changing the coax, ATU, windows or thresholds re-scores without NEC.
- **Export**: `sweep/results.xlsx`. It gives the tied-best set per band × mode × soil, the robust
  (max–min) choice, and the full table for pivots.

## Reporting (review, item 6)

1. Every score carries its AGT. Rows failing the 0.25 tolerance are excluded.
2. Within a band × mode × soil, anything within **0.5 dB** of the best is **tied**, 0.5–1 dB is
   *marginal*, and above 1 dB is *real*. A difference is called real only if its sign holds on all
   three soils and across the coil-Q bracket.
3. Tied configurations are ranked by practicality: wire carried, setup steps, tip-height hazard,
   match class. That ranking is the tradeoff the owner actually faces.
4. Owner-facing output has at most one decimal in dB. The database keeps full precision.
5. 60 m band rows report the TX power needed for 9.15 W ERP. 80/60/40 m rows show the NVIS window.
6. Model uncertainty, stated with the results:
   - numerical, < 0.05 dB after AGT correction;
   - relative to measurement, ±0.1–0.15 dB, with R −3 to −10% (N6LF);
   - coil Q, up to ~1.6 dB on 80 m;
   - things not modelled, about ±0.5 dB (reviewer's judgement).

## Execution

1. **Calibration** (workbook sheet *Calibration*):
   - **C1**: the Fig 5 dipole, already in the gate.
   - **C3**: N6LF T1 (6/12/48 in) and T4 cfg 1 feed Z, tolerance R ±10%.
   - **C4**: T4 cfg 2 − cfg 1 (−0.47 dB) and cfg 4 − cfg 1 (−0.36 dB), tolerance ±0.15 dB. Cfg 1
     and cfg 4 go into the gate, with a self-test that proves they bite.
   - **C5**: the coil, measured in part; Q is bracketed.
   - **C2**: the owner's analyser reading on 20 m. It tests the stepped whip and the insulated-wire
     model together.

   The reviewer's NEC already meets C3/C4 (review E3).
2. **Pilot**: 80 / 40 / 20 / 10 / 6 m CW × average and poor soil. Includes the segmentation
   convergence check per band, and a regression against the earlier slope tables
   (`docs/audit/scripts/slope_match.py`, `slope_soil.py`). **No full grid until the pilot is
   reviewed.**
3. **Full grid**: about 11,500 configurations before the slope constraint, de-duplicated. The reviewer
   timed solves at 0.02–0.33 s, which gives an estimated 10–15 CPU-hours, about 30–45 min on 22
   cores. Interruptible and resumable.
4. **Gate tie-in**: `tools/verify_nec.py` gets N6LF T4 cfg 1 and cfg 4, and three fixed sweep
   configurations (20 m station, 20 m sloped to 2 ft, 40 m loaded). Drift between the sweep engine
   and the validated models fails the gate.

## Known limits (reported with every result)

- Modelled, not measured, except the calibration points.
- Stepped whip: NEC-2 has no Leeson correction; the AGT correction handles the power error, and C2
  tests the length.
- Insulated-wire model: accuracy not established (ARRL); C2 tests it.
- Coil Q: bracketed 25/47/100. 80 m conclusions are reported at all three.
- Coil inductance values are model-dependent.
- Internal-ATU loss is a model, with inductor Qu 50 assumed.
- RG-400 attenuation is extrapolated.
- Not modelled: the operator, the tripod, nearby objects; the coax except in the choke check.
- 60 m band power is capped by rule at 9.15 W ERP.
- PyNEC's extended kernel setting is inert.

## Open questions for the owner

- **Whip collapse habit**: thick sections out (assumed) or thin sections out? Be consistent either way.
- **5/8 λ on 12/10/6 m**: can the JPC-350 sit at the feedpoint as a base coil?
- **Radio**: which model, and is its ATU range 3:1 or wider?
- **C2**: the 20 m analyser reading. Cut 20 m radials from the UL 1015 column for it.
