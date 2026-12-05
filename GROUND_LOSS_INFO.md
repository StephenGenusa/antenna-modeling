# Where Does the RF Go? How Much Power Heats the Earth

When you open the interactive designer (`build/antenna-designer.html`) and look at the **Where the Power Goes** bar for a full-size 20 m elevated λ/4 vertical over average soil, it reports roughly **26–30 W radiated to the sky** and **70–74 W lost as heat** (mostly in the soil) out of 100 W transmitted.

That figure surprises many operators at first glance — especially when they have built a full-size quarter-wave whip with elevated radials and a low SWR. Yet it is **one of the oldest, most thoroughly measured and mathematically established facts in radio engineering**.

The apparent paradox disappears once you separate the **two completely different physical mechanisms** by which RF energy is absorbed by the earth. Amateur-radio folklore almost always talks about the first one and ignores the second.

---

## 1. The Two Mechanisms of Ground Loss

| Mechanism | Where it happens | Typical share on 20 m elevated λ/4 (average soil) | Can radials fix it? | Primary literature |
|---|---|---|---|---|
| **Near-field ground loss** | Within ~0.5 λ of the antenna (return currents + intense reactive E/H fields in soil directly beneath the radiator and radials) | **~15–21%** of delivered power (much higher — **50–80%+** — for short loaded whips or on-ground radials) | **Yes** — elevate radials, add more radials, or lengthen the radiator | Brown, Lewis & Epstein (*Proc. IRE* 1937); Wait & Pope (1954); Sevick W2FMI (*QST* 1973); Severns N6LF (*QEX/QST* 2009–2012) |
| **Far-field reflection absorption** | Beyond ~0.5 λ out to many wavelengths (the Fresnel reflection zone, tens to hundreds of yards away) | **~45–56%** of delivered power | **No** — only high-conductivity ground (saltwater, marsh) or an impractically huge multi-wavelength metal screen recovers it | Sommerfeld (*Ann. Physik* 1909); Norton (*Proc. IRE* 1936–1937); ARRL *Antenna Book* Vol. 1; Severns N6LF (*QEX* 2012) |

### Mechanism A — Near-field ground loss (what your radials control)
Any monopole or vertical antenna drives return current back to the feedpoint, and any wire close to the ground couples intense reactive electric and magnetic fields into the soil directly underneath it.

- **On-ground radials & short loaded verticals:** When radials lie directly on lossy soil or when a short loaded whip has a very low radiation resistance (`R_rad ≈ 5.8 Ω` on 40 m vs. `36.6 Ω` for a full-size λ/4, `portable-vertical-reference.md` §3.1–§3.3), near-field ground resistance dominates the feedpoint and easily converts **50–80%+** of transmitter power directly into heat right under the antenna.
- **Elevated radials & longer radiators:** Raising 2–4 radials off the earth — or lengthening the radiator — sharply reduces this near-field share. In this repository's closed-budget Poynting-flux partitions (`tools/flux_partition.py`, documented in `portable-vertical-reference.md` §3a.4, **[MODELLED]** over average soil `σ = 0.005 S/m, εr = 13`, unvalidated on the antenna side):
  - **10 m λ/4 vertical** (2 radials flat at 5 ft): **20.8%** (`0.208`) of delivered power enters the soil within `0.5 λ`.
  - **17 m vertical EFHW** (R1 return, 13 ft counterpoise + K9YC choke): **22.5%** within `0.5 λ` at 0.5 ft bottom height, dropping to **17.2%** on a 29 ft mast and **13.3%** at `0.1 λ` bottom height.
  - **10 m 5/8 λ vertical** (2 radials flat at 5 ft): only **2.3%** (`0.023`) enters the soil within `0.5 λ`.

### Mechanism B — Far-field reflection absorption (what no portable radial system can fix)
Roughly **half** of the electromagnetic energy leaving an antenna propagates *downward* toward the earth.

- Over a **perfect conductor** (or nearly so over **seawater**, `σ ≈ 4–5 S/m`), that downward wave reflects cleanly back into the upper hemisphere and reinforces the upward wave.
- Over **real inland soil** (average soil: `σ = 0.005 S/m, εr = 13`), the earth behaves as a lossy dielectric/conductor. For **vertical polarization**, the Fresnel reflection coefficient drops steeply near the **pseudo-Brewster angle** (typically ~10–25° elevation on HF), causing the earth to absorb most of the downward-going vertically polarized wave across the Fresnel zone — extending tens to hundreds of yards outward from the antenna.
- Even if you buried **120 copper radials** out to `0.5 λ` under a lossless quarter-wave vertical, **roughly half of your total power would still be absorbed by the earth beyond `0.5 λ`**.
- In this repository's Poynting-flux partition (`portable-vertical-reference.md` §3a.4, **[MODELLED]**), the soil **beyond `0.5 λ`** absorbs **49.4% to 56.3%** of delivered power on the 17 m vertical EFHW over average soil — and raising the wire's bottom end actually *increases* the far-field share slightly (from 49.4% to 56.3%) as near-field loss shrinks and more energy reaches the distant reflection zone.

---

## 2. Putting the Full Power Budget Together

For a typical **100 W** transmission into the designer's default **20 m full-size λ/4 vertical** (4 elevated radials at 4 ft, 25 ft RG-400 coax, average soil `0.005 S/m, εr = 13`), the complete energy budget breaks down approximately as follows (**[MODELLED]** rev-4 NEC-2 + **[DERIVED]** line/ATU loss):

| Where the power goes | Approximate share (out of 100 W) | Controllable in the field? |
|---|---|---|
| **Coax + tuner / mismatch loss** | ~10 W | Partly (shorter/better coax, resonant whip) |
| **Near-field soil + conductor/choke loss** (within `~0.5 λ`) | ~15–20 W | **Yes** — radial count, height, and radiator length |
| **Far-field earth reflection absorption** (beyond `~0.5 λ`) | ~45–50 W | **No** (except by siting over saltwater / marsh) |
| **Radiated to the sky (upper hemisphere, space wave)** | **~26–30 W** | What actually reaches the ionosphere (`Ga ≈ −5.3 dBi` → `10^(−5.3/10) ≈ 29.5%` **[MATH]**) |

### Why doesn't the ground feel warm?
Because ~65–70 W dissipated over tens of thousands of square feet of soil averages to **milliwatts per square foot** — completely imperceptible thermally, yet entirely real electromagnetically. That missing ~5.3 dB is literally why setting up the exact same vertical on a **saltwater beach** feels like switching on a 3–5× linear amplifier at low DX angles: seawater reflects nearly all of that downward 50% back into the sky instead of turning it into heat.

---

## 3. How Saltwater and High-Conductivity Soil Recover Far-Field Loss (and Why It Is Directional)

A common follow-up question is: *how does saltwater or high-conductivity soil "recover" far-field reflection loss when the ground a mile away isn't necessarily saltwater?* The short answer is that **it only recovers the loss in the directions where the saltwater (or rich soil) actually lies underneath the reflection zone.**

### The reflection physics (Fresnel coefficient & pseudo-Brewster angle)
When a vertically polarized wave hits the earth at elevation angle $\theta$, the complex Fresnel reflection coefficient $\Gamma_v(\theta)$ determines both how much energy reflects vs. enters the earth as heat, and its phase relative to the direct upward wave:

- **Average inland soil ($\sigma = 0.005\text{ S/m}, \varepsilon_r = 13$) at 14 MHz:**
  - The **pseudo-Brewster angle** sits near **~15°**. Around that angle, most of the downward vertically polarized wave penetrates into the soil and turns into heat.
  - Below ~15°, the reflected wave's phase swings toward **180° out of phase** with the direct wave, partially cancelling the signal at the lowest DX angles (0–10°).
- **Seawater ($\sigma \approx 4\text{–}5\text{ S/m}, \varepsilon_r = 80$, ~1,000× more conductive):**
  - Seawater acts almost like a metallic mirror at HF. The pseudo-Brewster angle plunges to **~1–2°**.
  - Above ~2–3°, $|\Gamma_v| \approx 0.90\text{–}0.98$ with **nearly 0° phase shift**: the downward 50% of the wave bounces off the water instead of heating it, and adds **in phase** with the upward wave — producing a real **+5 to +8 dB** low-angle boost relative to average inland soil.

### Where the reflection happens (the Fresnel zone)
The far-field reflection does not happen uniformly around the antenna — it takes place in an elongated patch (**the first Fresnel zone**) stretching **outward along the azimuth toward the distant station**:

- For low DX elevation angles (5–15°), the dominant reflection zone extends from roughly **$1\,\lambda$ out to $10\text{–}30\,\lambda$** (and farther below 5°):
  - **20 m** ($\lambda \approx 69\text{ ft}$): roughly **70 ft to 1,000–2,000+ ft** along the signal path.
  - **40 m** ($\lambda \approx 138\text{ ft}$): roughly **140 ft to half a mile or more** along the signal path.

This geometry produces three practical field consequences:

1. **On a coastline, the "saltwater amplifier" is directional:** Looking **out over the ocean**, the Fresnel zone sits over miles of seawater and delivers the full low-angle recovery (+5 to +8 dB). Looking **back inland**, the Fresnel zone sits over dry sand, dirt, and hills — wet sand right under the tripod improves only *near-field* return loss, not inland far-field absorption.
2. **You do not need to stand in the surf:** Setting up 50–150 ft back on dry beach dunes still places the 5–10° Fresnel reflection zone squarely over the water toward the ocean, preserving most of the low-angle saltwater gain (provided your radials handle the near-field loss on the dry sand directly beneath the antenna).
3. **Small wet patches and freshwater lakes do not replicate saltwater:** A wet backyard is far smaller than a low-angle Fresnel zone, and **freshwater** has poor-to-average conductivity ($\sigma \approx 0.001\text{–}0.01\text{ S/m}$), roughly 500–4,000× less conductive than seawater, so it does not collapse the pseudo-Brewster angle.

### What NEC-2 models vs. mixed paths
Standard NEC-2 Sommerfeld-Norton ground (`GN 2`, used in this project's rev-4 sweeps) assumes a **single homogeneous flat earth extending to infinity in every direction**. That is a good representation of wide inland plains (e.g., miles of poor rocky desert vs. miles of good Midwest farmland, where our sweeps show a real ~2–3 dB DX difference across `poor`–`good` soils). Modelling a **mixed path** (such as dry beach transitioning to seawater, or a cliff overlooking the ocean) requires a two-medium ground model (such as NEC-2's `GD` second-medium card or a Fresnel-zone terrain tool such as HFTA / N6LF's mixed-ground studies).

---

## 4. Two Important Nuances

### 1. Sky wave vs. surface (ground) wave
NEC-2's upper-hemisphere average gain (`Ga`, and the designer's **Sky radiation efficiency**) integrates only the **space wave** that survives to infinity (`r → ∞`).
- For **HF skywave operating** (DX, POTA, SOTA, regional NVIS), this is the exact physical quantity that matters: energy coupled into the lossy surface wave decays exponentially over a few miles of inland soil and ends up as earth heat without ever reaching the ionosphere.
- For **local ground-wave** reception (such as AM broadcast within ~10–30 miles), some of the energy that never enters the sky wave does useful local work before dissipating in the ground.

### 2. Why horizontal wires show higher sky radiation efficiency — and the catch
Over lossy soil, **horizontally polarized** waves have a much higher Fresnel reflection coefficient than vertically polarized waves (no pseudo-Brewster absorption dip). As a result, a **horizontal 20 m EFHW at 25 ft** puts roughly **60–68%** of antenna-side power into the upper hemisphere (`Ga ≈ −1.7 to −2.3 dBi` **[MODELLED]**, `portable-vertical-reference.md` §3a.5) versus **~29%** (`Ga ≈ −5.3 dBi`) for the elevated λ/4 vertical.

The catch is **where in the sky that power goes**:
- On **40 m**, a horizontal wire at 25 ft sends most of that extra sky power straight up (**45–90°**, NVIS/regional), while the vertical still leads at low DX angles (**5–20°**) despite its lower total sky-radiated fraction.
- On **20 m and higher**, a horizontal wire at 25–30 ft starts reaching low angles broadside to the wire — which is why `build/antenna-designer.html` ranks all three radiators on **DX horizon gain (5–20°)** and shows **Regional gain (20–45°)** right beside it, rather than judging an antenna by total radiated percentage or SWR alone.

---

## 5. Key References (Primary Literature & This Repository)

- **A. Sommerfeld (1909)**, *"Über die Ausbreitung der Wellen in der drahtlosen Telegraphie"*, *Annalen der Physik* 28:665–736 — exact analytical formulation of fields over a lossy half-space (implemented via the Sommerfeld-Norton ground model in fixed PyNEC / NEC-2).
- **K. A. Norton (1936–1937)**, *"The Propagation of Radio Waves over the Surface of the Earth and in the Upper Atmosphere"*, *Proc. IRE* 24(10) & 25(9).
- **G. H. Brown, R. F. Lewis & J. Epstein (1937)**, *"Ground Systems as a Factor in Antenna Efficiency"*, *Proc. IRE* 25(6):753–787 — classic experimental measurements of near-field radial losses.
- **J. R. Wait & W. A. Pope (1954)**, *"The Characteristics of a Vertical Antenna with a Radial Conductor Ground System"*, *Applied Scientific Research* B4:177–195.
- **J. Sevick W2FMI (1973)**, *"The Ground-Image Vertical Antenna"*, *QST* March 1973 — measured base resistance of short verticals over dense radial fields.
- **R. Severns N6LF (2009–2012)**, *QEX* / *QST* elevated and on-ground radial series (cached in `research/sources/`), especially his measurements of near-field ground loss vs. radial height/count/length and his 2012 *QEX* analysis of far-field soil reflection.
- **ARRL *Antenna Book*** (25th ed.), Vol. 1 (*Effects of the Earth*) and Vol. 3 (*HF Verticals* / *End-Fed Wires*).
- **This repository:**
  - `portable-vertical-reference.md` §3a.2 (Ga and far-field reflection), §3a.4 (`Q-B0` Poynting-flux soil-loss partitions), §3a.5 (band-by-band three-radiator gains), §6 (ground systems), and Appendix D.3 (NEC-2 boundary).
  - `tools/flux_partition.py` (closed-budget Poynting-flux partition of sky, choke, and soil within/beyond `0.5 λ`).
  - `build/antenna-designer.html` (live sky-efficiency and power-budget bar across all three radiators and poor–good soils).
