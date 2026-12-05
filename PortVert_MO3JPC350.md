# Portable vertical — cut and setup chart

**Station:** feedpoint 5 ft AGL · two radials flat at 5 ft [^7] · UL 1015 18 AWG PVC-insulated radial
wire (105 °C, VW-1), modelled insulated [^9] · 25 ft telescopic whip, 20 mm base to 6 mm tip ·
Hustler MO-3 (0.5 in OD, 54 in, aluminium, conductive) + JPC-350 slider coil on 60/40 m only.
Every number below is modelled on this hardware [^6].


## Cut and setup

| Band | One radial | **Two radials** | Whip start | MO-3 | Coil | R [^6] | SWR | Extra line loss [^8] | Soil → whip [^5] |
|---|---|---|---|---|---|---|---|---|---|
| 60 m | 45 ft 11 in | **45 ft 11 in** | full 25 ft | yes | ≈12.7 µH [^3] | 32.6 Ω | 1.53 | 0.02 dB [^1] | — |
| 40 m | 34 ft 5 in | **34 ft 5 in** | full 25 ft | yes | ≈4.0 µH [^3] | 36.6 Ω | 1.37 | 0.01 dB [^1] | — |
| 30 m | 23 ft 8 in | **24 ft 1 in** | 24 ft 1 in | no | none | 33.2 Ω | 1.51 | 0.03 dB | 0.4 in |
| 20 m | 16 ft 11 in | **17 ft 2 in** | 17 ft 3 in | no | none | 30.5 Ω | 1.64 | 0.05 dB | 0.2 in |
| 17 m | 13 ft 2 in | **13 ft 5 in** | 13 ft 5 in | no | none | 28.5 Ω | 1.76 | 0.07 dB | 0.4 in |
| 15 m | 11 ft 3 in | **11 ft 5 in** | 11 ft 6 in | no | none | 27.2 Ω | 1.84 | 0.08 dB | 0.4 in |
| 12 m | 9 ft 6 in | **9 ft 8 in** | 9 ft 9 in | no | none | 26.0 Ω | 1.93 | 0.11 dB | 0.3 in |
| 10 m | 8 ft 4 in | **8 ft 6 in** | 8 ft 7 in | no | none | 25.0 Ω | 2.00 | 0.13 dB [^2] | 0.4 in |

Cut the **bold** column. On 30–10 m the one-radial cut is shorter: the two differ by 1.7–4.5 in.
On 60 and 40 m both columns are the free-space quarter wave, the full-length reference the stack is
compared against; there the coil tunes and you use the stack anyway [^3].

---

## Segment ladder

Cut these, clip end to end. Each band is a running total — you only ever add, never disconnect.

| Add | Length | Running total | Band | Joints |
|---|---|---|---|---|
| **A** | 8 ft 6 in | 8 ft 6 in | 10 m | 0 |
| **+B** | 1 ft 2 in | 9 ft 8 in | 12 m | 1 |
| **+C** | 1 ft 9 in | 11 ft 5 in | 15 m | 2 |
| **+D** | 2 ft 0 in | 13 ft 5 in | 17 m | 3 |
| **+E** | 3 ft 9 in | 17 ft 2 in | 20 m | 4 |
| **+F** | 6 ft 11 in | 24 ft 1 in | 30 m | 5 |

24 ft 1 in per radial. Two radials = two sets, about 48 ft of wire.

---

## Setup

1. Whip to **Whip start**, radials flat at 5 ft, tensioned.
2. Tune with the whip only, trimming down. **Soil → whip** is how far the resonant whip moves between
   good and poor soil — a fraction of an inch at this height.
3. 60/40 m: fit the MO-3, extend the whip fully, use the full 24 ft 1 in stack, tune on the coil.
4. Record whip length per band per site.

## Build

- **Joints collinear, never hanging** — a hanging joint takes wire out of the span, so the radial
  no longer reaches the length it was cut to. (The size of the effect has not been modelled.) [^4]
- **Measure assembled, not loose segments.** Build A, measure it, cut B to bring the assembly to
  9 ft 8 in, and so on.
- **UL 1015 #18 at 4–5 lb tension** → about 1.6–2.1 in of sag on the longest run, 24 ft 1 in
  (wL²/8T). w = 9.2–9.7 lb per 1000 ft, DERIVED from the wire's dimensions: 16 × 30 AWG copper,
  PVC 0.110 in OD, PVC density 1.30–1.45 g/cm³ assumed. No weight is held for this wire; the
  supplier page in `research/sources/datasheets/` lists none. The copper breaks at about 38–44 lb and
  yields near 13 lb (annealed copper, 30–35 ksi and 10 ksi assumed), so 4–5 lb is well inside it.
- **Cut one master, then copy the master.** Or build a jig. Don't re-read the tape.
- **Label B, C and D** — at 14, 21 and 24 in they are easy to confuse in a field bag.

---

[^1]: On 60/40 m, R, SWR and line loss are modelled at coil **Q 47**, in the model of this hardware
    described in [^3]. That is KA7OEI's measured HF Q
    of the *sibling* JPC-7/12 stainless coil (about 22 µH at 6.6 MHz), not of the JPC-350
    (`research/measurements/2026-10-03-jpc350-coil-nanovna.md`). The JPC-350's Q is unmeasured above
    1.2 MHz: its only readings, Q 4–25 at the full 49 µH from 0.1 to 1.12 MHz, are lower bounds
    (fixture loss). The model also assumes one Q at every slider setting. Coil loss adds to the feed
    resistance, so a lossier coil matches better and radiates less. At Q 25: 60 m 42.1 Ω (1.19:1),
    40 m 40.2 Ω (1.24:1). At Q 100: 26.8 Ω (1.86:1) and 34.4 Ω (1.45:1). A lossless coil would give
    21.8 Ω (2.30:1) and 32.4 Ω (1.54:1). All are within reach of a tuner, and the reflected power is
    not lost: the real cost of the mismatch is the **Extra line loss** column.

[^2]: If your rig folds back on 10 m (check its manual — no fold-back threshold is assumed here),
    run a **single** radial (the one-radial cut): 37.9 Ω over average soil, 1.32:1. At this height
    that costs no efficiency — NEC average gain (4π basis, average soil, including far-field
    reflection loss, AGT-corrected) is −4.0 dB with one radial against −5.3 dB with two on 10 m.
    What one radial costs is a skewed azimuth pattern (reference §6.4), not watts.

[^3]: On 60/40 m use the full 24 ft 1 in stack: the coil makes up the difference.
    - **Coil value.** The table's coil resonates the stack at Q 47 ([^1]: KA7OEI's figure for the
      sibling JPC-7/12; the JPC-350 is unmeasured above 1.2 MHz) in the rev-4 sweep engine's model of
      this hardware (`sweep/models.py`; rev-4 measured mount/coil geometry and conductor loss,
      `docs/project-mandate.md` §6.3): the owner-measured whip, 14 sections tapering 20 → 6 mm; the
      0.500 in × 56.25 in bracket-to-coil MO-3 stack; the 8.0 in JPC-350 coil assembly with its
      measured 1 pF, drawn at the MO-3's 0.25 in radius; UL 1015 radials; no coax in the model (an
      ideal choke). R and gain are AGT-corrected as the engine does it (R × AGT): the
      stack geometries read −0.02 dB (60 m) and −0.01 dB (40 m), so uncorrected R would be about
      0.4% and 0.3% high. The coil value is the least certain number here. The model's coil value is
      biased high by a known amount, not uncertain by a symmetric one: it sits about 2.8% above the
      inductance the model's own radiation pattern implies at the 0.5 ft segmentation used here,
      3.6% above it at 0.25 ft and about 5% at 0.125 ft, an artefact of NEC-2's load model at the
      steps in radius and segment length beside the coil's segment (promotion report §1.1; its review
      §2.3; choke-load report §2.3; choke-fix review §G). Beyond that bias it is unvalidated: no
      measurement of the slider setting at resonance exists on this antenna. Halving the segment
      length leaves it at 12.9 and 4.0 µH, while R and gain move by under 1% and 0.02 dB. An error of
      ±1 mm in every whip section, or ±1/16 in in the MO-3, moves it by under 0.15 µH.
      Start the slider low and tune.
    - **The stack is not free.** It needs more inductance than quarter-wave, full-length radials
      (45 ft 11 in and 34 ft 5 in take 7.2 and 1.5 µH): 1.8× on 60 m and 2.7× on 40 m, so the coil
      dissipates more. NEC average gain over average soil, AGT-corrected, stack against
      full-length radials, 60 m / 40 m: Q 25, stack 0.92 / 0.56 dB worse; **Q 47, 0.57 / 0.31 dB
      worse**; Q 100, 0.26 / 0.15 dB worse. With a lossless coil the stack is within 0.2 dB of them.
      The AGT correction moves these penalties by about 0.01 dB.
      Dedicated radials buy back 0.31–0.57 dB at Q 47 for about 22 ft (60 m) or 10 ft (40 m) more
      wire per radial; this chart trades that away for a single segment ladder.
    - **Radial-length tolerance.** At Q 47, ±15% of stack length, with the coil retuned, gives SWR
      1.40–1.66 on 60 m and 1.25–1.48 on 40 m.

[^4]: Contact resistance is irrelevant. Each of the two radials carries at most half the feed
    current, and less at the joints, because the current falls toward the tip; take half as the
    worst case. Two radials × 5 joints × 10 mΩ × (½)² = 25 mΩ in series with the feed. Against the
    lowest R of a five-joint band (60 m, 32.6 Ω): 10·log(1 + 0.025/32.6) = 0.0033 dB. At 50 mΩ per
    joint, 125 mΩ: 0.017 dB. Joint *geometry* is what matters.

[^5]: Radial lengths, whip lengths and R are modelled over average soil (0.005 S/m, εr 13). Good
    (0.03/20) and poor (0.001/5) soil move the resonant whip by the **Soil → whip** amount; the
    **Whip start** is the longest of the three, rounded up to the inch.

[^6]: Modelled with NEC-2 (the rebuilt PyNEC) over real soil, Sommerfeld/Norton ground, in the sweep
    engine's model of the hardware in the header (`sweep/models.py`, `sweep/compute.py`): the whip as
    14 stepped sections, 20 → 6 mm; UL 1015 radials as in [^9]; on 60/40 m the MO-3 and coil
    ([^3]), the coil at Q 47 ([^1]). On 30–10 m each cut is the engine's symmetric solution: whip =
    radial, resonant over average soil. On 60/40 m the radial columns are the free-space quarter
    wave, the engine's full-length radial for those bands. Every R is R × AGT; on 30–10 m the AGT
    reads +0.14 to +0.34 dB. Halving the segment length moves every 30–10 m cut by under 0.6 in
    and R × AGT by under 0.2%. That ground model reproduces N6LF's NEC-4D low-dipole curves
    (*QEX* Mar/Apr 2012 Fig 5) to within 0.4% at every height and soil, so no soil correction is
    applied. Regenerate with `tools/radial_flat.py --chart`; the audit is
    `docs/audit/2026-10-03-accuracy-audit.md`.

[^7]: This is the **flat-radial** case. Pegging the ends near ground level is a different antenna,
    with radials up to about a quarter shorter on the high bands (10 m: KJ6ER's 6.4 ft against
    8 ft 6 in here, 25% shorter). See `portable-vertical-reference.md` §6.13 Case 1.

[^8]: Extra loss in 25 ft of RG-58 caused by the SWR shown, over and above its matched loss
    (ARRL formula, `tools/coax_loss.py` data). An earlier edition showed mismatch loss,
    −10·log(1 − |Γ|²), in this column. That is the fraction reflected at the feedpoint, and it is
    not dissipated.

[^9]: **Insulated radials.** The radials are modelled as the owner's UL 1015 18 AWG PVC wire
    (OD 0.110 in over a 0.048 in stranded conductor, b/a 2.29) with W4RNL's distributed-inductance
    model at PVC εr 3.5: NEC LD type 2 on the radials, the sweep engine's physics
    (`sweep/models.py`). ARRL Vol 1 §5.4.1 says the model's absolute accuracy "has not been
    established". PVC's εr at HF is known only to about 3–4.5. On 20 m, εr 3.0 lengthens the cut by
    0.2 in and εr 4.5 shortens it by 0.3 in (30 m: +0.3 / −0.4 in). The owner's existing 20 m cut,
    16 ft 9.5 in of this wire, is 4.5 in shorter than the 17 ft 2.0 in modelled here; over it the
    whip resonates at 17 ft 5.1 in, so it still tunes with the whip.
