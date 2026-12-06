# Portable HF Antenna Modeling & Interactive Designer

> **An experimental engineering, research, and software project** exploring how far automated primary-source RF research, Sommerfeld-fixed NEC-2 antenna modeling, and self-contained offline tooling can be pushed to analyze real portable HF antennas — and to produce a complete, verifiable set of field and reference deliverables from a single dataset.

**Try it live:** **[Open the Interactive Portable HF Antenna Designer](https://stephengenusa.github.io/antenna-modeling/)** *(hosted directly from `build/antenna-designer.html` — or download it and run 100% offline from disk/USB).*

<p align="center">
  <a href="https://stephengenusa.github.io/antenna-modeling/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/designer-hero-dark.png">
      <source media="(prefers-color-scheme: light)" srcset="assets/designer-hero-light.png">
      <img alt="Portable HF Antenna Interactive Designer showing 20 m vertical controls, KPI strip, scale drawing, Signal Budget, S-meter, and RF power loss breakdown" src="assets/designer-hero-light.png" width="100%">
    </picture>
  </a>
</p>

---

## What This Experiment Is

This repository started as an experiment across four areas:

1. **Primary-source RF research & mechanical verification:** Testing whether an antenna reference can be built strictly from closed-form physics, published measurements (Severns N6LF, Sevick W2FMI, Brown/Lewis/Epstein, K9YC, Hallas W1ZR, ARRL *Antenna Book*, ITU-R P.372), and explicit provenance tagging — backed by automated scripts that re-derive published tables and reject unverified numbers.
2. **Large-scale real-ground NEC-2 modeling:** Running ~260,000 Sommerfeld-Norton NEC-2 configurations (using a patched PyNEC / `necpp >= 2.3.5` library verified by `tools/pynec_pin.py`, AGT-checked and energy-checked) across **three portable radiators treated as equals** — the **λ/4 vertical** (full-size & loaded), the **5/8 λ vertical**, and the **end-fed half wave (EFHW)** — over poor through good inland soils across all 10 HF/6 m bands (80–6 m).
3. **Offline browser engineering:** Seeing whether a full multi-radiator interactive antenna designer can live inside **one self-contained HTML file** (`build/antenna-designer.html`, ~8.7 MB) with zero network requests, zero CDNs, zero external fonts, native `DecompressionStream('gzip')` data unpacking, live S-meter and SVG drawings, real soil interpolation, cross-radiator Pin & Compare, and hover/focus provenance on every displayed number.
4. **End-to-end derived deliverables:** Testing whether a master reference, a station cut & setup chart PDF, two printable field/bench cheatsheets, 17 script-generated technical diagrams, a ground-loss physics note, and a 63-slide club presentation deck can all be generated and mechanically cross-checked from the same underlying data.

### Current Validation Status (Important)

- **Modelled vs. measured:** The elevated-radial NEC-2 method is cross-checked against N6LF's published elevated-radial measurements (*QEX* 2009) and NEC-4D curves (*QEX* 2012). However, **none of the three modelled radiators has yet been validated with measured NanoVNA feed sweeps on the owner's physical hardware** (stepped 25 ft whip + MO-3/JPC-350, 5/8 λ whip, EFHW-4010). Every radiator in the interactive designer is explicitly badged **`MODELLED (unvalidated)`** until those field measurements are recorded.
- **NEC-2 physical boundary:** NEC-2 is **hard-blocked** for radials lying directly on lossy soil (~21 Ω mean error). On-ground radials and out-of-sweep selections route to published N6LF measurements on a clearly separated scale, and cross-boundary comparisons are refused.

---

## Deliverables

| Deliverable | File(s) | Description |
|---|---|---|
| **Offline Interactive Designer** | [build/antenna-designer.html](build/antenna-designer.html) *(pre-built; rebuild via `build_designer.py`)* | Self-contained offline HTML app (~8.7 MB) comparing **λ/4 vertical** (80–6 m, full-size & loaded), **5/8 λ vertical** (12/10/6 m, 0.25 ft fine grid), and **EFHW** (80–6 m, R1–R6 return paths, unun ratio, in-band SWR) on one absolute DX horizon-gain scale (`0 dBi = S9 at 100 W`) with light/dark workbench UI and Pin & Compare. |
| **Master Technical Reference** | [portable-vertical-reference.md](portable-vertical-reference.md) | Comprehensive reference covering propagation arrival angles, full-size vs. loaded verticals, §3a three-radiator comparison, TX/RX noise asymmetry, loading coils, ground systems, mechanical stiffness/threads, safety voltages, and provenance appendices. |
| **Station Cut & Setup Chart** | [PortVert_MO3JPC350.md](PortVert_MO3JPC350.md) → [PortVert_MO3JPC350.pdf](PortVert_MO3JPC350.pdf) | Rev-4 modelled cut lengths, segment ladder, coil values, and setup notes for a 25 ft stepped whip, MO-3 + JPC-350 coil (60/40 m), and UL 1015 insulated flat elevated radials at 5 ft. |
| **Build Bench Cheatsheet** | [cheatsheet-build-bench.svg](cheatsheet-build-bench.svg) → `build/cheatsheet-build-bench.pdf` | One-page US Letter bench reference: thread standards, riser stiffness, K9YC choke recipe, radial height table, coil Q, 5/8 λ & EFHW rules, cut-and-trim, verified parts, and tradeoff ledger. |
| **Field Deploy Card** | [cheatsheet-field-deploy.svg](cheatsheet-field-deploy.svg) → `build/cheatsheet-field-deploy.pdf` | Two-panel 5.5 × 8.5 in laminated field card: setup order, radiator selection, radial lengths & tip heights, SWR troubleshooting tree, RF tip-voltage safety table, and pack checklist. |
| **17 Script-Generated Diagrams** | `diagrams/D01–D17*.svg` (`diagrams/gen/`) | Scale-computed vector diagrams (antenna anatomy, V/I profiles, radial geometry, pattern skew, fold-back, true-scale thread pitches, screen area squares, coax shield surfaces, coil Q, riser stiffness, S-meter, and rev-4 NEC-2 current distributions in `D17`). |
| **Club Presentation Deck** | [portable-verticals-club-talk.pptx](portable-verticals-club-talk.pptx) (`build_deck.py`) | 63-slide 16:9 presentation with speaker notes on every slide, embedding the generated diagrams and tracing every decimal figure back to the master reference. |
| **Earth-Absorption Explainer** | [GROUND_LOSS_INFO.md](GROUND_LOSS_INFO.md) | Explains why 50–75% of HF vertical RF power heats the earth over inland soil (near-field radial loss vs. far-field Fresnel/pseudo-Brewster reflection absorption) and why coastal saltwater recovery is directional. |

---

## Quick Start: Open or Rebuild the Designer

**Try online:** Open the live interactive designer at **[stephengenusa.github.io/antenna-modeling](https://stephengenusa.github.io/antenna-modeling/)**.

**Run offline:** [build/antenna-designer.html](build/antenna-designer.html) is pre-built and checked in — download it and open it directly in any modern browser (zero network requests, runs from disk or USB).

**Rebuild from source:** Requires only **Python 3** (no PyNEC or SQLite databases needed — it compiles directly from the checked-in rev-4 lookup tables in `tools/`):

```bash
python3 tools/export_designer_data.py
python3 tools/pack_sweep_data.py
python3 build_designer.py
```

Then open `build/antenna-designer.html` in any modern browser (offline, directly from disk or USB).

---

## Regenerating Diagrams, Cheatsheets, Cut Chart, and Slides

Optional tools for regenerating derived deliverables:
- **Python packages:** `python-pptx`, `Pillow` (plus `PyNEC` built from patched `necpp >= 2.3.5` if re-running NEC-2 models)
- **System tools:** `rsvg-convert` (`librsvg2-bin`), `pandoc`, and `playwright` (Chromium) for PDF rendering and browser testing

```bash
# Diagrams & printable cheatsheet PDFs
for g in diagrams/gen/gen_*.py; do python3 "$g"; done
./diagrams/render.sh
rsvg-convert -f pdf cheatsheet-build-bench.svg  -o build/cheatsheet-build-bench.pdf
rsvg-convert -f pdf cheatsheet-field-deploy.svg -o build/cheatsheet-field-deploy.pdf

# Cut chart PDF (embeds source SHA-256)
python3 tools/build_cutchart_pdf.py

# Club presentation PPTX
python3 build_deck.py
```

---

## Verification Gate

This repository enforces a two-tier mechanical verification gate in `tools/check_all.sh`:

```bash
./tools/check_all.sh          # Default pre-commit gate: PyNEC Sommerfeld pin, rev-4 engine & EFHW
                              # unit/mutation/closure suites, D1 table integrity, D5 practical
                              # lookup accuracy (>= 99% within buildable-antenna tolerances),
                              # designer build/offline audit, layout audit, browser & mutation tests
./tools/check_all.sh --docs   # D7 deliverables gate: verify_tables, factcheck, check_claims,
                              # verify_nec --self-test, cut chart PDF integrity, D17 current check
./tools/check_all.sh --all    # Full end-to-end verification across everything
```

---

## Repository Layout

```text
designer/                       Interactive designer source (HTML, CSS, JS, lookup & sweep engine)
tools/                          Data exporters, rev-4 lookup tables, calculators, and verification suites
sweep/                          Rev-4 PyNEC/NEC-2 sweep engine, EFHW matrix solvers, and unit/mutation tests
diagrams/                       17 vector diagrams (D01–D17) and their Python generators (diagrams/gen/)
portable-vertical-reference.md  Master technical reference
PortVert_MO3JPC350.md / .pdf    Station cut and setup chart
cheatsheet-*.svg                Build Bench & Field Deploy printable sheets
portable-verticals-club-talk.pptx / build_deck.py  Club presentation deck and generator
GROUND_LOSS_INFO.md             Near-field vs. far-field ground loss & Fresnel-zone explainer
research/                       Research notes, measurements, and claims ledger
build/antenna-designer.html     Pre-built self-contained offline interactive designer (other build/ outputs gitignored)
assets/                         README preview screenshots (light & dark themes)
```

---

## Units, Conventions & Credits

- **Units:** Feet primary (metric in parentheses); bands in metres; frequencies in MHz; impedance in ohms.
- **Length constants:** Wavelength distances use `λ(ft) = 984 / f(MHz)`; flat elevated whip and radial lengths use `246 / f(MHz)` (free-space quarter wave), not the 5%-short `234 / f` rule used over large ground planes (see `portable-vertical-reference.md` Appendix D.1).
- **Primary technical sources:** Rudy Severns N6LF (*QEX*/*QST* ground-system series), Tom Rauch W8JI, Jim Brown K9YC, Brown/Lewis/Epstein (1937), Jerry Sevick W2FMI, Joel Hallas W1ZR, Walt Maxwell W2DU, ARRL *Antenna Book*, and ITU-R P.372-17.

---

## License

- **Code** (`designer/`, `tools/`, `sweep/`, `diagrams/gen/`, `build_*.py`, `run_kit.py`, `research/*.py`, and generated app code in `build/antenna-designer.html`): [MIT License](LICENSE).
- **Documentation, diagrams, cheatsheets, slides, and research notes**: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) (see [LICENSE](LICENSE)).
- Third-party photographs included in the presentation remain the copyright of their respective owners and are credited inline.
