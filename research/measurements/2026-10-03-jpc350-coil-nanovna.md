# JPC-350 slider coil — owner NanoVNA measurements, 2026-10-03

**Provenance: MEASURED by the owner (NanoVNA), coil alone, out of the antenna.** Readings and the
owner's notes are reproduced as supplied; the reviewer's assessment follows.

## Inductance range and self-resonance (S11)

- Range: about **0.6 µH to 49 µH** (80:1).
- Maximum setting: 50.3 µH apparent at 3.5 MHz, rising to 55.6 µH at 7.7 MHz and 60 µH at 9.9 MHz. A fit
  of L = 49.2 µH with about 1 pF winding capacitance reproduces every reading 3.5–10 MHz to 0.5%.
  *Reviewer check:* L_app = L/(1 − ω²LC) gives 60.7 µH at 9.9 MHz (measured 60); the self-resonance
  1/(2π√LC) = 22.7 MHz. The observed impedance peak (~7 kΩ near 16 MHz) is lower; the owner attributes
  this, and readings above ~18 MHz, to a 22.5 MHz cable-and-strap artifact.
- A second calibration (0.1–3.5 MHz) reads 49.8–50.5 µH, agreeing with the first.

## Q at maximum setting (series-through)

| MHz | R (Ω) | X (Ω) | Q |
|---|---|---|---|
| 0.10 | 8.0 | 33 | 4 |
| 0.27 | 9.0 | 87 | 10 |
| 0.44 | 10.3 | 141 | 14 |
| 0.61 | 11.6 | 194 | 17 |
| 0.78 | 12.7 | 247 | 19 |
| 0.95 | 13.6 | 300 | 22 |
| 1.12 | 14.2 | 352 | 25 |

Above ~1.2 MHz the derived R falls with frequency (to 4.7 Ω at 3.5 MHz), which a real coil cannot do;
the uncalibrated shield strap's phase error dominates at |Z| > 400 Ω. **Q above 1.2 MHz is not measured.**

## Reviewer assessment

- 80 m needs 15–24 µH (model): within range. 160 m needs far more than 49 µH: out of range, now on
  measured grounds.
- Self-capacitance changes the effective inductance by ~1% at 80–40 m working settings; negligible.
- Q at the working settings and frequencies (3.5–7 MHz, 3–24 µH) is **unmeasured**. A √f extrapolation
  of the 0.27–1.1 MHz resistance (R ≈ 4.0 + 9.6·√f, f in MHz) gives ~22 Ω and Q ≈ 50 at 3.6 MHz at full
  inductance; the owner's estimate is 25–30. Both are estimates. Either way Q is far below the 100–300
  first assumed. The sweep's coil_Q bracket is changed to 25 / 50 / 100 until the series-resonance
  measurement (100 pF C0G, THRU calibrated with the strap in place, slider at each band's working
  setting) is made. Open question: are unused turns shorted or floating on this coil?

## Published data for the same coil family (found after the owner's measurement)

- **Manufacturer:** the JPC-350 instruction sheet (`research/sources/jpc350-instructions.pdf`) gives no
  inductance or Q, only "SWR ≤ 1.5 across the operating frequency range" and 100 W SSB.
- **KA7OEI, *Rewinding the stainless steel coils … on the JPC-7 and JPC-12 antennas*** (blog, 31 Jul
  2024; `research/sources/ka7oei-jpc-coil-rewind-silver.{html,txt}`). The stock JPC-7/12 coil is
  1 mm (18 AWG) austenitic stainless steel, "about 4 ohms" end to end at DC. NanoVNA, W7ZOI
  resonator methods, slider at the 40 m mark (~22 µH), ~6.6 MHz: **"Original stainless steel coil
  unloaded Qu: 47"** by both the parallel and the series method, about 19.4 Ω of loss. Rewound with
  silver-plated copper: Qu 199–221. HP 4275A on the stainless coil at the 40 m mark: Q 41 / 28 / 28
  at 1 / 2 / 4 MHz. One end of the slider is insulated "to prevent the shorting the unused turns".
  He also measured that the lossy coil *improves* the SWR: feed R 38 Ω (1.32:1) with stainless
  against 15 Ω (3.4:1) silver-plated, the package's thesis in one measurement.
- **K4FMH, *Get a load of this* (revised)**, k4fmh.com, 2025: LCR-meter Q at 200 kHz only. JPC-7
  2.3–5.2, Silver Bullet 1000 2.3–14.3, MFJ air coil 26–92. Low-frequency Q; not used for HF.

**Bracket adopted for the sweep: Q = 25 / 47 / 100.** 25 is the owner's estimate; 47 is KA7OEI's
measured HF Q for the sibling coil; 100 is an optimistic bound. Caveat: the owner's coil reads more
loss at 1.1 MHz (14 Ω at 49 µH) than a scaled-up JPC-7/12 coil would (~5 Ω), so the JPC-350 may be
wound differently. Two quick owner checks would settle which end applies: a magnet on the winding
(stainless is non-magnetic; magnetic wire would be far worse), and the wire diameter.

**Owner check, 2026-10-03:** a magnet does not attract the winding: non-magnetic (austenitic)
stainless, the same material as the JPC-7/12 coil KA7OEI measured. Bracket stays 25 / 47 / 100;
the owner's higher 1.1 MHz loss keeps the low end in play.

**Fixture note (owner, 2026-10-03):** the coil was connected through a short, thin coax with sparse
braid, so connection quality was probably poor. Series resistance from the leads and the return path
that the calibration did not fully remove reads as coil loss, so **the owner's R values are an upper
bound and his Q values a lower bound.** That plausibly explains the excess over a scaled-up JPC-7/12
coil (~14 Ω measured against ~5 Ω expected at 1.1 MHz). With the non-magnetic stainless check, the
sweep treats **Q 47 as the central case**, 25 as a pessimistic bound and 100 as an optimistic bound,
and reports every loaded-band result at all three.
