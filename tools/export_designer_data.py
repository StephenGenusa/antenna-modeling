#!/usr/bin/env python3
"""Emit build/designer-data.js -- every constant the interactive designer uses.

WHY THIS FILE EXISTS
  During development of the reference document a coax figure was switched from
  one source to another and a stale copy survived in a second section for hours,
  because two places held the same number. The designer must make that
  structurally impossible, so it retypes nothing: every value below is imported
  from tools/configurations.py, tools/coax_loss.py, tools/radial_voltage.py,
  tools/ground_screen.py or tools/nec_grid.json, or is a published figure quoted
  once here with its citation attached to the value itself.

THE SHAPE OF EVERY VALUE
  Never a bare number. Always

      {"v": <number|null>, "tag": <MATH|MEASURED|MODELLED|STANDARD|DERIVED|NODATA>,
       "src": <citation>, "note": <what a reader must be told>, ...}

  so a number cannot reach the screen without its provenance travelling with it.

THE NEC-2 BOUNDARY -- ENFORCED, NOT DOCUMENTED
  N6LF (QEX Mar/Apr 2012 Pt 1) on the paper this package's elevated-radial data
  comes from: NEC-2 programs "do not properly model the ground-antenna
  interaction". He used NEC-4D. PyNEC is NEC-2. So this package's own NEC-2
  results are allowed for antenna-side geometry over perfect ground and for
  nothing else.

  guard_nec_boundary() walks the finished tree and EXITS NON-ZERO if:
    1. a value sourced from this package's NEC-2 run appears anywhere under a
       ground-system path;
    2. a MODELLED value appears under a ground-system path without naming its
       engine AND stating how it transfers;
    3. any value is missing a tag, a source, or carries an unknown tag.

  Prove the guard still bites:   python3 tools/export_designer_data.py --self-test

RUN
  .venv/bin/python tools/export_designer_data.py            # writes build/designer-data.js
  .venv/bin/python tools/export_designer_data.py --print    # dump the tree as JSON
"""
import argparse, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build", "designer-data.js")
sys.path.insert(0, HERE)

import configurations as cfg
import coax_loss as cx
import radial_voltage as rv
import ground_screen as gs
import nec_grid
import radial_geometry as rgeo
import ground_reflection as grefl
import nec_radial_grid as nrg

VALID_TAGS = {"MATH", "MEASURED", "MODELLED", "STANDARD", "DERIVED", "ASSUMED", "USER-ENTERED",
              "NODATA"}

# The radial counts the UI offers. Declared once: the ground-loss table and the
# radial tip-voltage table must cover the SAME counts, or selecting one of them
# silently produces a row with no number in it.
COUNT_OFFERED = (1, 2, 3, 4, 8, 12, 16, 32, 64)

# Appendix D's five categories plus NODATA, which the designer needs because it
# is interactive: the reference document only ever prints combinations somebody
# published, and the designer lets you select ones nobody did.
TAGS = {
    "MATH":     {"glyph": "●", "name": "Closed form",
                 "meaning": "Reproducible from first principles. If it is wrong, it is an "
                            "arithmetic error and tools/verify_tables.py should catch it."},
    "MEASURED": {"glyph": "▲", "name": "Published measurement",
                 "meaning": "Somebody measured it and published it. If it is wrong, the "
                            "experiment was flawed and nothing here would reveal that."},
    "MODELLED": {"glyph": "■", "name": "Simulation",
                 "meaning": "A NEC or similar result, with its engine and ground assumption "
                            "stated. If it is wrong, the model was misapplied."},
    "STANDARD": {"glyph": "◆", "name": "Standard or datasheet",
                 "meaning": "A published specification. If it is wrong, the part changed or "
                            "the wrong row was read."},
    "DERIVED":  {"glyph": "◐", "name": "Arithmetic on a cited value",
                 "meaning": "Inherits the source's uncertainty plus this tool's arithmetic."},
    # Added 2026-10-04 (designer fixes, recurring mistake #13): a value somebody CHOSE --
    # a reference ground loss, a tuner range -- is neither a measurement nor a model.
    "ASSUMED":  {"glyph": "◇", "name": "Assumption",
                 "meaning": "A value this page assumes because no source gives it for this "
                            "case. It is stated, it is selectable where it matters, and every "
                            "figure that rests on it shows it as its weakest link."},
    # Added 2026-10-19 (designer round 4, owner decision 2): the Custom coil. A number the
    # READER typed is neither a source nor an assumption of this page.
    "USER-ENTERED": {"glyph": "✎", "name": "Your entry",
                 "meaning": "A value you typed in (the Custom coil). This page has no source "
                            "for it; every figure computed from it carries this mark as its "
                            "weakest link."},
    "NODATA":   {"glyph": "△", "name": "No published figure",
                 "meaning": "No published figure for this combination was found in this "
                            "package's sources. The nearest published anchor is shown instead, "
                            "and named. It has not been interpolated."},
}

# Citations written once. A value refers to a key; the key's text is the only copy.
SRC = {
    "arrl-v1":        "ARRL Antenna Book for Radio Communications, Vol 1",
    "arrl-v3-2112":   "ARRL Antenna Book Vol 3, §21.1.2 (short-whip radiation resistance, empirical fit)",
    "jpc350":         "research/measurements/2026-10-03-jpc350-coil-nanovna.md (owner NanoVNA, JPC-350 coil alone)",
    "ka7oei":         "KA7OEI, Rewinding the stainless steel coils on the JPC-7 and JPC-12 antennas (blog, 31 Jul 2024), via research/measurements/2026-10-03-jpc350-coil-nanovna.md",
    "coil-net":       "docs/audit/scripts/coil_net.py (NEC-2, perfect ground, lossy coil, series ground loss), reported in portable-vertical-reference.md §5.3",
    "sweep-station":  "sweep/score.py station defaults (radio_atu_range 3.0, atu_inductor_Qu 50), mirrored here so the designer and the sweep engine agree",
    "review-agt":     "docs/audit/2026-10-04-designer-review.md §5 (AGT-corrected NEC average gain, 20 m, four elevated quarter-wave radials at 0.06 λ, average soil)",
    "acc-audit-f15":  "N6LF QEX Mar/Apr 2012 Part 1, Fig 12, as read in docs/audit/2026-10-03-accuracy-audit.md F15",
    "arrl-v1-327":    "ARRL Antenna Book Vol 1, Figure 3.27 (3.5 MHz, 1500 W, radials 8 ft high, 69.7 ft long)",
    "arrl-v1-319":    "ARRL Antenna Book Vol 1, Figure 3.19",
    "arrl-v3-234":    "ARRL Antenna Book Vol 3, Table 23.4 (Donovan W3LPL, 2008)",
    "arrl-v3-cm":     "ARRL Antenna Book Vol 3, on common-mode path length",
    "doc-46":         "portable-vertical-reference.md §4.6 (common-mode path length, with ARRL's path-to-ground condition)",
    "n6lf-2009p3-t3": "N6LF, QEX Mar/Apr 2009 Part 3, Table 3 (NEC)",
    "n6lf-2009p3-t4": "N6LF, QEX Mar/Apr 2009 Part 3, Table 4 (measured)",
    "n6lf-2010-t1":   "N6LF, QST Mar 2010, Table 1 (measured)",
    "abbott-1952":    "Frank Abbott, Design of Optimum Buried-Conductor RF Ground System, IRE Proc. July 1952",
    "n6lf-2009p6":    "N6LF, QEX Nov/Dec 2009 Part 6 (measured, four bands)",
    "g6xn": "G6XN, summary quoted in the RSGB Technical Topics Scrapbook",
    "n6lf-2010p7": "N6LF, QEX Jan/Feb 2010 Part 7 (measured)",
    "n6lf-2009p2": "N6LF, QEX Jan/Feb 2009 Part 2 (measured)",
    "n6lf-2009p3-t1": "N6LF, QEX Mar/Apr 2009 Part 3, Table 1 (measured feed-point impedance)",
    "n6lf-2012p1":    "N6LF, QEX Mar/Apr 2012 Part 1",
    "n6lf-2012-choke":"N6LF, QEX May/Jun 2012",
    "n6lf-0to64":     "N6LF, 0 to 64 radials at 7.2 MHz",
    "sevick-1973":    "Sevick W2FMI, QST Mar 1973 (ground-mounted 40 m verticals, 115-radial field)",
    "iaru-r1":        "IARU Region 1 Technical Recommendation R.1",
    "k9yc":           "K9YC, common-mode choking guidance",
    "nec2-local":     "tools/nec_model.py -- PyNEC / NEC-2, perfectly conducting ground",
    "nec2-sommerfeld": "tools/nec_radial_grid.py -- PyNEC / NEC-2 with the fixed Sommerfeld-Norton "
                       "real ground, ELEVATED wires only; validated against N6LF QEX Mar/Apr 2009 "
                       "Pt 3 Table 1 (measured R) and N6LF QEX Mar/Apr 2012 Fig 5 (NEC-4D, "
                       "tools/radial_flat.py --validate)",
    "amateur":        "standard amateur practice",
    "doc-53":         "portable-vertical-reference.md §5.3 (ARRL mobile-whip tables)",
    "doc-32":         "portable-vertical-reference.md §3.2",
    "doc-33":         "portable-vertical-reference.md §3.3",
    "maxwell":        "Walt Maxwell W2DU, Reflections III",
    "hallas":         "Hallas W1ZR, ARRL Guide to Antenna Tuners, Table 4-1",
    "doc-31":         "portable-vertical-reference.md §3.1, the Configuration A/B table",
    "ka7oei-rewind":  "KA7OEI, Rewinding the stainless steel coils with silver-plated copper wire on the JPC-7 and JPC-12 antennas (blog, 31 Jul 2024), research/sources/ka7oei-jpc-coil-rewind-silver.txt",
    "ka7oei-jpc12":   "KA7OEI, Observations, analysis and modifications of the JPC-12 (blog, 2024), research/sources/ka7oei-jpc12-observations.txt",
    "jpc350-search":  "research/jpc350-coil-spec-search.md (2026-10-19: no published JPC-350 range; two physical cross-checks put the full coil at about 46-55 µH)",
    "user":           "your entry (the Custom coil)",
    "designer-round5": "assumed in designer round 5 (docs/audit/2026-10-19-designer-fixes-round5.md): no published figure; the owner may change it",
    "owner-2026-10-19": "owner decision 2026-10-19 (designer round 4): the range of an external tuner or a feedpoint match, mirrored from no published figure",
    "rev4-sweep": "this project's rev-4 PyNEC / NEC-2 sweeps (fixed Sommerfeld-Norton real ground, AGT- and energy-checked; sweep/results.sqlite, sweep/results_fine.sqlite, sweep/efhw_matrix.sqlite; docs/project-mandate.md §6)",
    "rg400-awc": "sweep/score.py (AWC RG-400 datasheet, 0.37·sqrt(f) dB/100 ft, VF 0.69, extrapolated below 50 MHz)",
    "efhw-xfmr": "docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md §1.1 (typical 49:1–64:1 FT240-43 autotransformer loss, ASSUMED selectable)",
}


# Round 5 (round-4 review B2, #11/#13): ONE statement of what the elevated grid's R was
# validated on, used by the grid's note, transfer and precision and by the Smith panel.
# The validation was N6LF's full-size 34 ft vertical (a uniform wire in the model), so
# it covers the elevated-radial GROUND side for a full-size λ/4 -- not the owner's
# stepped whip, which has no measured validation point yet.
NEC_GRID_VALIDATION = (
    "The method's R was validated to 0.8 Ω mean (1.2 Ω worst) against N6LF's measured "
    "feed-point R for his full-size 34 ft vertical over four elevated 35 ft radials at 6, "
    "12 and 48 in, 7.2 MHz (QEX Mar/Apr 2009 Pt 3 Table 1), modelled as a uniform wire: "
    "that validates the elevated-radial GROUND side for a full-size λ/4. The ANTENNA side "
    "is not validated: the owner's stepped whip, and short loaded whips, have no measured "
    "validation point yet (the owner's 10 m base-impedance measurement is queued, "
    "docs/queued-verification-work.md).")
# Round 5 (round-4 review B3): the Q 47 is KA7OEI's RESONATOR-method figure (NanoVNA,
# W7ZOI's "Measuring Resonator Q", 27 pF, about 6.6 MHz). His LATER INSTRUMENT
# measurement of the same stainless coil (Update 2, 12/24, HP 4275A LCR meter with an
# HP 4191A cross-check) is lower. Wording checked against
# research/sources/ka7oei-jpc-coil-rewind-silver.txt.
KA7OEI_UPDATE2 = (
    "Q 47 is from KA7OEI's resonator method (NanoVNA, W7ZOI's parallel and series "
    "methods, 27 pF, about 6.6 MHz). His later instrument measurement of the same "
    "stainless coil at the 40 m mark (Update 2, 12/24: HP 4275A LCR meter, cross-checked "
    "with an HP 4191A) gave Q 41 / 28 / 28 at 1 / 2 / 4 MHz, and about 35 at 7 MHz by his "
    "interpolation of the 4 and 10 MHz values (the 10 MHz one flagged for possible "
    "self-resonance); after his 20 m-mark measurements he writes that the stainless "
    "coil's Q is 'still pretty bad - never exceeding about 35'. So 47 is the higher of "
    "his two measurements.")
NEC_GRID_X_PRECISION = (
    "X is not validated against a measurement: on N6LF's full-size vertical NEC-2 gave "
    "+27.9 Ω against a measured +6.4 Ω at 6 in. The whip is the owner's stepped whip; its "
    "NEC-2 stepped-radius uncertainty is about ±17 % (x_uncertainty, NEC-2 against NEC-2).")


def Q(v, tag, src, note, **extra):
    """The only way a number enters this file."""
    assert tag in VALID_TAGS, tag
    assert src in SRC, f"unknown citation key {src!r}"
    d = {"v": v, "tag": tag, "src": SRC[src], "note": note}
    d.update({k: x for k, x in extra.items() if x is not None})
    return d


def r3(x, n=4):
    return None if x is None else round(x, n)


# ================================================================ bands
# All ten HF/6 m bands from the rev-4 sweeps (docs/project-mandate.md §1, §6.4).
# The five original bands keep tools/configurations.py's exact design frequencies so
# verify_tables.py group 22 stays aligned; sweep_f_mhz carries the exact rev-4 sweep frequencies.
_CFG_BANDS = {nm.replace(" ", "").lower(): f for nm, f in (cfg.BANDS_B + cfg.BANDS_A)}
_CFG_BANDS.update({"60m": 5.359, "30m": 10.125, "17m": 18.11, "12m": 24.93, "6m": 50.125})
BAND_ORDER = ["80m", "60m", "40m", "30m", "20m", "17m", "15m", "12m", "10m", "6m"]
BAND_LABEL = {
    "80m": "80 m", "60m": "60 m", "40m": "40 m", "30m": "30 m", "20m": "20 m",
    "17m": "17 m", "15m": "15 m", "12m": "12 m", "10m": "10 m", "6m": "6 m",
}
BAND_CONFIG = {
    "80m": "B", "60m": "B", "40m": "B",
    "30m": "A", "20m": "A", "17m": "A", "15m": "A", "12m": "A", "10m": "A", "6m": "A",
}
SWEEP_FREQS = {
    "80m": [3.55, 3.8], "60m": [5.359, 5.3685], "40m": [7.0625, 7.2125],
    "30m": [10.125], "20m": [14.075, 14.25], "17m": [18.089, 18.139],
    "15m": [21.1, 21.325], "12m": [24.91, 24.96], "10m": [28.15, 28.4], "6m": [50.05, 50.2],
}
FIVE8_BANDS = {"12m", "10m", "6m"}


def build_bands():
    out = []
    for bid in BAND_ORDER:
        f = _CFG_BANDS[bid]
        qw = cfg.quarter_wave_ft(f)
        lam = cfg.wavelength_ft(f)
        halves = [r3(lam / 2 * k, 2) for k in range(1, 7) if lam / 2 * k <= 140]
        if BAND_CONFIG[bid] == "A":
            dflt = {"whip_ft": Q(min(25.0, round(qw, 1)), "MATH", "doc-31",
                                 "Configuration A: a telescoping whip set to the free-space quarter "
                                 "wave, 246/f, capped at the 25 ft whip. No coil."),
                    "loading": "none"}
        else:
            dflt = {"whip_ft": Q(17.0, "STANDARD", "doc-31",
                                 "Configuration B: a 17 ft whip (or 25 ft with MO-3 in sweep mode), "
                                 "short for the band, with a loading coil."),
                    "loading": "base"}
        out.append({
            "id": bid,
            "label": BAND_LABEL[bid],
            "sweep_band": BAND_LABEL[bid],
            "sweep_f_mhz": SWEEP_FREQS[bid],
            "has_five8": bid in FIVE8_BANDS,
            "loaded_band": BAND_CONFIG[bid] == "B",
            "config": BAND_CONFIG[bid],
            "default_whip": dflt,
            "f_mhz": Q(f, "STANDARD", "amateur",
                       "the design frequency this package uses for the band"),
            "quarter_wave_ft": Q(r3(qw, 3), "MATH", "amateur",
                                 f"{cfg.QUARTER_FT_MHZ:.0f}/f -- the free-space quarter wave, "
                                 "where the whip lands over flat ELEVATED radials (NEC-2 over "
                                 "real soil, 246.3-246.6/f; reference document §3.1, §6.13). "
                                 "Over perfect ground it lands ~4% shorter (~236/f); the old "
                                 "234/f rule fits only that case."),
            "wavelength_ft": Q(r3(lam, 3), "MATH", "amateur",
                               f"{cfg.LAMBDA_FT_MHZ:.0f}/f -- for DISTANCES expressed in "
                               "wavelengths. Never for cutting an element."),
            "cm_half_waves_ft": Q(halves, "MATH", "arrl-v3-cm",
                                  "free-space λ/2 multiples of the common-mode path. No "
                                  "velocity factor: this path is on the outside of the shield, "
                                  "in air."),
        })
    return out


# ================================================================ antenna side
def build_antenna():
    grid = nec_grid.load()
    # keep the grid exactly as cached; attach provenance to the container
    nec = {
        "lengths_ft": grid["lengths_ft"],
        "x_uncertainty": Q(grid["x_uncertainty"], "MODELLED", "nec2-local",
                           "The largest relative change in the whip's NEC-2 reactance, over the "
                           "span the page reads, between 0.5 and 0.35 ft segments and against a "
                           "uniform wire of the whip's equivalent radius: NEC-2's stepped-radius "
                           "error. NEC-2 against NEC-2, not a measurement.",
                           engine=grid["engine"], ground=grid["ground"]),
        "bands": {b: {"f_mhz": d["f_mhz"], "points": d["points"],
                      "resonant_ft": d["resonant_ft"]}
                  for b, d in grid["bands"].items()},
        "meta": Q(None, "MODELLED", "nec2-local",
                  "Feed-point R and X of THE OWNER'S STEPPED WHIP (14 sections, 20 -> 6 mm, "
                  "collapsed from the top, sweep/models.whip_sections) over perfectly "
                  "conducting ground, NEC-2, R corrected by the Average Gain Test (R x AGT, "
                  f"AGT {grid['numerical_checks']['agt_lo']:.3f}-"
                  f"{grid['numerical_checks']['agt_hi']:.3f}). The engine reproduces ARRL's "
                  "36.6 Ω before use; the stepped whip resonates on 20 m at "
                  f"{grid['bands']['20m']['resonant_r_corr']:.1f} Ω.",
                  engine=grid["engine"], ground=grid["ground"],
                  x_precision=grid["x_precision"],
                  whip=grid["whip"],
                  precision="R to about " + f"{100 * grid['r_uncertainty']:.0f}" + " % and X to "
                            "about " + f"{100 * grid['x_uncertainty']:.0f}" + " % between "
                            "segmentations and against an equivalent uniform wire (NEC-2 "
                            "against NEC-2). The whip is the owner's, so X is a design value to "
                            "that precision; it is not validated against a measurement, and you "
                            "tune the coil in the field.",
                  allowed_use=grid["allowed_use"]),
    }
    return {
        "nec": nec,
        "r_quarter": Q(cfg.R_QUARTER, "MATH", "arrl-v1",
                       "Radiation resistance of a vertical monopole close to λ/4 resonance "
                       "over a perfect ground system -- one half of a λ/2 dipole's 73.2 Ω.",
                       applies_to="config-a",
                       measured_on="full-size quarter-wave monopole over perfect ground",
                       precision="3 significant figures as published"),
        # Retagged 2026-10-04 (accuracy audit F30, designer review D-07): an empirical
        # FIT, in Vol 3 §21.1.2, not a measurement; it reads about 12% low against NEC
        # (380 against 395 (h/λ)²), so the designer now uses the NEC perfect-ground R
        # across the whole slider and shows this fit only as a cross-check.
        "rrad_short_form": Q(273e-8, "DERIVED", "arrl-v3-2112",
                             "Short-whip fit Rr = 273 (l·f)² × 10⁻⁸ with l in "
                             "INCHES. An empirical fit, published for l < 0.1 λ. It reads "
                             "about 12% below NEC-2 over perfect ground at 0.1 λ.",
                             applies_to="config-b",
                             precision="2 significant figures; past 0.1 λ it is being pushed "
                                       "beyond its stated validity and is flagged as such"),
        "sevick_bracket": Q([5.5, 7.5], "MEASURED", "sevick-1973",
                            "Measured R_rad of base-loaded 40 m verticals at 15 ft 7 in and "
                            "18 ft 9 in, over a 115-radial field -- enough copper that earth "
                            "loss is negligible and what the bridge reads IS the radiation "
                            "resistance. A 17 ft whip sits between them, which is what "
                            "corroborates the ARRL fit at that ONE length.",
                            applies_to="config-b",
                            measured_on="ground-mounted base-loaded 40 m verticals",
                            precision="2 significant figures as published", unit="Ω"),
        "rrad_short_limit_lambda": Q(0.1, "DERIVED", "arrl-v3-2112",
                                     "The fit's stated validity limit. A 17 ft whip on 40 m is "
                                     "0.124 λ -- already past it."),
        # Sevick measured loading POSITION directly, on the right antenna class.
        "loading_positions": [
            {"id": "none", "label": "none (whip is long enough)",
             "r_mult": Q(1.0, "MATH", "amateur", "no coil, no multiplier, no coil loss."),
             "has_coil": False},
            {"id": "base", "label": "base coil",
             "r_mult": Q(1.0, "MEASURED", "sevick-1973",
                         "Sevick's base-loaded 18 ft 9 in vertical measured 7.5 Ω. Every "
                         "multiplier below is against that row.",
                         applies_to="config-b",
                         measured_on="ground-mounted 40 m verticals at about 19 ft over a "
                                     "115-radial field"),
             "has_coil": True},
            {"id": "centre", "label": "centre coil",
             "r_mult": Q(16.5 / 7.5, "DERIVED", "sevick-1973",
                         "Midpoint coil measured 16.5 Ω against base loading's 7.5 Ω at "
                         "the same height. The document's §5.3 caveat applies: three feet up "
                         "a 17 ft whip is 18% of its height, not the centre, so expect nearer "
                         "1.4× in the field.",
                         applies_to="config-b",
                         measured_on="Sevick's 19 ft 8 in midpoint-loaded vertical",
                         precision="a ratio of two published measurements, 2 significant figures"),
             "has_coil": True},
            {"id": "threequarter", "label": "¾-point coil",
             "r_mult": Q(22.0 / 7.5, "DERIVED", "sevick-1973",
                         "Three-quarter-point coil measured 22 Ω. Raising the coil further "
                         "beats centre loading -- a result most portable-antenna advice omits.",
                         applies_to="config-b",
                         measured_on="Sevick's 19 ft 2 in ¾-point-loaded vertical",
                         precision="a ratio of two published measurements, 2 significant figures"),
             "has_coil": True},
            {"id": "tophat", "label": "top hat (capacitive, no coil)",
             "r_mult": Q(23.5 / 7.5, "DERIVED", "sevick-1973",
                         "A 7 ft top-hat wheel measured 23.5 Ω with NO coil, so no coil loss "
                         "at all. Capacitive top loading beat every inductive option at the same "
                         "height.",
                         applies_to="config-b",
                         measured_on="Sevick's 19 ft 2 in top-hatted vertical",
                         precision="a ratio of two published measurements, 2 significant figures"),
             "has_coil": False},
        ],
        # X_L IS NO LONGER A FREE CHOICE (designer review D-06). The designer takes it
        # from the whip's own reactance at the band, X_L = -X_whip, so the coil
        # resonates the whip it is on. Since round 4 (2026-10-19) that reactance is the
        # owner's stepped 20 -> 6 mm whip in BOTH NEC tables (tools/nec_grid.py,
        # tools/nec_radial_grid.py), not a uniform wire.
        #
        # THE COILS (round 4, owner decision 2). One entry per coil, each with its OWN
        # inductance range and Q bracket, so a better coil can be modelled. A preset ships
        # only where its range is sourced (recurring mistake #13). The control and the model
        # both read THIS list: there is no second copy.
        "coils": [
            {"id": "jpc350", "label": "JPC-350 (measured)",
             "range_uh": Q([0.6, 49.2], "MEASURED", "jpc350",
                           "JPC-350 inductance range by owner NanoVNA: about 0.6 µH to "
                           "49 µH; a 49.2 µH, 1 pF fit reproduces every reading 3.5-10 MHz "
                           "to 0.5%. No published figure exists; two physical cross-checks "
                           "(turn count and Wheeler) put the full coil at about 46-55 µH "
                           "(research/jpc350-coil-spec-search.md).",
                           measured_on="the JPC-350 coil alone, out of the antenna",
                           unit="µH"),
             "q_options": [
                 Q(25.0, "ASSUMED", "jpc350",
                   "Pessimistic bound: the owner's estimate for the JPC-350 at its working "
                   "setting. His fixture added series resistance, so his measured Q is a lower "
                   "bound.",
                   label="pessimistic (owner estimate)"),
                 # Round 2 (re-review NF-8, recurring mistake #13): measured on a DIFFERENT
                 # coil, so DERIVED with the transfer stated, not MEASURED.
                 Q(47.0, "DERIVED", "ka7oei",
                   "Central case. KA7OEI MEASURED unloaded Q 47 on the sibling JPC-7/12 "
                   "stainless coil at the 40 m mark (about 22 µH, 6.6 MHz), by two methods. "
                   "Transferred to the JPC-350 because both are non-magnetic (austenitic) "
                   "stainless slider coils (owner's magnet check). Q of the JPC-350 itself at "
                   "its working settings (3-45 µH, 3.75-14 MHz) is unmeasured. " + KA7OEI_UPDATE2,
                   measured_on="JPC-7/12 stainless slider coil, about 22 µH, 6.6 MHz",
                   transfer="same wire material and construction family as the JPC-350; Q at "
                            "the JPC-350's own working settings is unmeasured",
                   label="measured, sibling coil (central case)"),
                 Q(100.0, "ASSUMED", "jpc350",
                   "Optimistic bound. Rewound in silver-plated copper the same coil measured Q "
                   "199-221 (KA7OEI); 100 stands for a better coil than the one in the kit.",
                   label="optimistic bound"),
             ],
             "q_default": 47.0},
            {"id": "jpc712", "label": "JPC-7/12 coil (KA7OEI)",
             # The MAXIMUM is published (approximately); the MINIMUM is not.
             "range_uh": Q([0.5, 22.0], "ASSUMED", "ka7oei-jpc12",
                           "Maximum about 22 µH: KA7OEI measured the JPC-12 coil's maximum as "
                           "'a bit over 20uH' (JPC-12 observations) and set its 40 m mark to "
                           "'around 22 uH' (rewind article). The MINIMUM is NOT published: "
                           "0.5 µH is ASSUMED (a slider at its first turn, like the JPC-350's "
                           "measured 0.6 µH). The range as a whole is therefore tagged ASSUMED, "
                           "its weaker end.",
                           measured_on="the JPC-7/12 slider coil (32-34 turns of 1 mm stainless, "
                                       "about 4 Ω DC), maximum only",
                           unit="µH", parts={"min": "ASSUMED", "max": "MEASURED"}),
             "q_options": [
                 Q(29.0, "MEASURED", "ka7oei-rewind",
                   "The stock STAINLESS coil, unloaded Q 29 measured by KA7OEI at about "
                   "2.2 MHz: a 270 pF silver mica capacitor lowered the resonance to about "
                   "2.2 MHz, measured by his method 2 (series) and confirmed by method 1 to "
                   "within a few percent (resonator method, NanoVNA). Below every band here, "
                   "so on this page it is a transfer: his own note is that the stainless "
                   "coil's Q falls at the lower frequencies.",
                   measured_on="JPC-7/12 stainless coil at the 40 m mark, about 2.2 MHz",
                   measured_band="none",
                   label="stock stainless, measured at 2.2 MHz"),
                 Q(47.0, "MEASURED", "ka7oei-rewind",
                   "The stock STAINLESS coil, unloaded Q 47 measured by KA7OEI at about "
                   "6.6 MHz with the slider at the 40 m mark (about 22 µH), by two methods "
                   "that agreed. Measured near 40 m; on any other band it is a transfer. "
                   + KA7OEI_UPDATE2,
                   measured_on="JPC-7/12 stainless coil, about 22 µH, 6.6 MHz",
                   measured_band="40m",
                   label="stock stainless, measured at 6.6 MHz"),
                 Q(199.0, "MEASURED", "ka7oei-rewind",
                   "The same coil REWOUND in silver-plated copper: unloaded Q 199 by KA7OEI's "
                   "first (parallel) method at about 6.6 MHz, about 22 µH.",
                   measured_on="JPC-7/12 coil rewound in silver-plated wire, about 22 µH, 6.6 MHz",
                   measured_band="40m",
                   label="silver-plated rewind, method 1"),
                 Q(221.0, "MEASURED", "ka7oei-rewind",
                   "The same rewound coil: unloaded Q 221 by KA7OEI's second (series) method, "
                   "which he calls a bit conservative, at about 6.6 MHz.",
                   measured_on="JPC-7/12 coil rewound in silver-plated wire, about 22 µH, 6.6 MHz",
                   measured_band="40m",
                   label="silver-plated rewind, method 2"),
             ],
             "q_default": 47.0},
            {"id": "custom", "label": "Custom (your coil)", "custom": True,
             "range_uh": Q([0.6, 49.2], "USER-ENTERED", "user",
                           "Your coil's inductance range. The starting values are the JPC-350's "
                           "measured range; replace them with your own coil's.", unit="µH"),
             "q_options": [Q(47.0, "USER-ENTERED", "user",
                             "Your coil's unloaded Q at the band. The starting value is the "
                             "central case of the JPC-350 bracket; replace it with your own.",
                   label="your entry")],
             "q_default": 47.0,
             "input_limits": Q({"l_min": 0.05, "l_max": 500.0, "q_min": 5.0, "q_max": 1000.0},
                               "ASSUMED", "user",
                               "The limits of the Custom entry boxes: wide enough for any HF "
                               "loading coil; an entry outside them is refused with the reason, "
                               "never clamped.")},
        ],
        "coil_default": "jpc350",
        # A coil higher up the whip needs MORE inductance than a base coil for the
        # same whip. Sevick's Table I gives the turns he used at each position on
        # verticals of about 19 ft: 10 at the base, 15 at the midpoint, 24 at the
        # three-quarter point. On a fixed-pitch former inductance grows at least in
        # proportion to turns, so the turns ratio is a LOWER bound on the inductance
        # ratio -- and the coil loss the designer charges higher up is a lower bound.
        "position_xl_factor": {
            "centre": Q(15.0 / 10.0, "DERIVED", "sevick-1973",
                        "Turns at the midpoint over turns at the base, Sevick Table I "
                        "(15 at 19 ft 8 in against 10 at 18 ft 9 in). A LOWER bound on the "
                        "inductance ratio, so the coil loss shown for a centre coil is a "
                        "lower bound.",
                        applies_to="config-b",
                        measured_on="Sevick's ground-mounted 40 m verticals, 115 radials",
                        precision="ratio of turn counts; inductance rises at least this much"),
            "threequarter": Q(24.0 / 10.0, "DERIVED", "sevick-1973",
                              "Turns at the three-quarter point over turns at the base, "
                              "Sevick Table I (24 at 19 ft 2 in against 10). A LOWER bound "
                              "on the inductance ratio.",
                              applies_to="config-b",
                              measured_on="Sevick's ground-mounted 40 m verticals, 115 radials",
                              precision="ratio of turn counts; inductance rises at least "
                                        "this much"),
        },
        # Accuracy audit F23: ARRL's 0.31 / 2.44 dB are for an 8 ft MOBILE whip with
        # the coil at the TRUE centre, computed from ARRL's table -- not measured, and
        # not this antenna. Kept only with those conditions attached; the figures
        # for THIS antenna are the NEC ones below.
        "centre_loading_net": [
            Q(0.31, "DERIVED", "doc-53",
              "ARRL 8 ft mobile whip, coil at the true centre, 40 m, no ground loss: doubling "
              "R_rad and doubling coil loss nearly cancel. Computed from ARRL Vol 3 Table 21.1; "
              "not this antenna.", applies_to="8 ft mobile whip",
              condition="ARRL's 8 ft mobile whip, true centre, no ground loss"),
            Q(2.44, "DERIVED", "doc-53",
              "ARRL 8 ft mobile whip, coil at the true centre, against ARRL's 10.65 Ω of loss "
              "-- a VEHICLE BODY. Not this antenna.", applies_to="8 ft mobile whip",
              condition="ARRL's 8 ft mobile whip, true centre, 10.65 Ω vehicle-body loss"),
        ],
        "coil_height_nec": [
            Q([0.1, 0.2], "MODELLED", "coil-net",
              "A coil 3 ft up a 17 ft whip on 40 m against base loading, NO ground loss: "
              "+0.1 to +0.2 dB. R_rad goes 6.45 -> 8.75 Ω (1.36x) and needs 18% more "
              "inductance.", engine="NEC-2 (PyNEC), perfect ground, lossy coil",
              transfer="17 ft whip at 7.15 MHz only", condition="no ground loss", unit="dB"),
            Q([0.7, 0.7], "MODELLED", "coil-net",
              "A coil 3 ft up a 17 ft whip on 40 m, 10 Ω of series ground loss: +0.7 dB.",
              engine="NEC-2 (PyNEC), perfect ground, lossy coil",
              transfer="17 ft whip at 7.15 MHz only", condition="10 Ω ground loss", unit="dB"),
            Q([1.0, 1.0], "MODELLED", "coil-net",
              "A coil 3 ft up a 17 ft whip on 40 m, 25 Ω of series ground loss: +1.0 dB "
              "(+1.4 dB at 4.5 ft).", engine="NEC-2 (PyNEC), perfect ground, lossy coil",
              transfer="17 ft whip at 7.15 MHz only", condition="25 Ω ground loss", unit="dB"),
        ],
    }


# ================================================================ ground system
# Two independent deltas, each against its own named reference, never spliced
# into one figure. Interpolation between them does not exist in this file and
# must not exist in the JavaScript either.
def build_ground():
    REF = ("four flat elevated radials at 48 in "
           "(N6LF, QEX Mar/Apr 2009 Part 3, Table 4 reference row)")
    N6LF_ANTENNA = "full-size 34 ft vertical at 7.2 MHz"
    TRANSFER_GROUND_LOSS = ("conservative to a loaded whip: N6LF measures that a shorter, more "
                            "heavily loaded antenna gains MORE from its ground system, not less "
                            "(§6.3).")

    geometry = {
        "elevated|flat|48": Q(0.0, "MEASURED", "n6lf-2009p3-t4",
                              "The reference row. Z_in measured 39 + j6 Ω.",
                              applies_to="config-a", measured_on=N6LF_ANTENNA,
                              transfer=TRANSFER_GROUND_LOSS),
        "elevated|slope7|48": Q(-0.47, "MEASURED", "n6lf-2009p3-t4",
                                "Base at ground level, tips raised to 48 in. Z_in 36 + j6 Ω. "
                                "The 6.6° is arithmetic on N6LF's stated 35 ft radials, not a "
                                "separate measurement.",
                                applies_to="config-a", measured_on=N6LF_ANTENNA,
                                transfer=TRANSFER_GROUND_LOSS),
        "elevated|gullwing45|48": Q(-0.65, "MEASURED", "n6lf-2009p3-t4",
                                    "Gullwing: steep rise at the base, then flat. 45° is "
                                    "stated in ARRL Vol 1 Fig 3.28C. Z_in 29 − j11 Ω.",
                                    applies_to="config-a", measured_on=N6LF_ANTENNA,
                                    transfer=TRANSFER_GROUND_LOSS),
        "elevated|halflength|48": Q(-0.36, "MEASURED", "n6lf-2009p3-t4",
                                    "Half-length elevated radials plus a series inductor -- "
                                    "nearly all the performance at half the wire, and the row "
                                    "popular summaries omit.",
                                    applies_to="config-a", measured_on=N6LF_ANTENNA,
                                    transfer=TRANSFER_GROUND_LOSS),
        "ground|long|0": Q(-5.19, "MEASURED", "n6lf-2009p3-t4",
                           "Four 35 ft radials LYING ON THE GROUND. Z_in 132 + j22 Ω. Near "
                           "resonance, and they suffer for it (§6.2).",
                           applies_to="config-a", measured_on=N6LF_ANTENNA,
                           transfer=TRANSFER_GROUND_LOSS),
        "ground|short|0": Q(-1.79, "MEASURED", "n6lf-2009p3-t4",
                            "Four 21 ft radials on the ground -- a sensibly chosen on-ground "
                            "system. N6LF notes this row is from an earlier run under different "
                            "ground conditions, so it is not perfectly comparable with the rest "
                            "of the table.",
                            applies_to="config-a", measured_on=N6LF_ANTENNA,
                            transfer=TRANSFER_GROUND_LOSS),
    }

    # Radial COUNT, each against the four-radial case of the SAME placement.
    count_elevated = {
        4: Q(0.0, "MEASURED", "n6lf-2009p3-t4",
             "Four is the reference. It is also the knee: N6LF's own follow-up moved his "
             "recommendation to 10-12 radials, for repeatability rather than dB.",
             applies_to="config-a", measured_on=N6LF_ANTENNA),
        1: Q(-3.34, "MODELLED", "n6lf-2009p3-t3",
             "One elevated radial, worst direction. The range is −0.77 dB toward the radial, "
             "−1.51 dB broadside, −3.34 dB away from it. PEAK gain barely moves -- which "
             "is why one signal report cannot tell you whether your radials are working.",
             applies_to="config-a", measured_on=N6LF_ANTENNA + ", NEC",
             engine="NEC (as published by N6LF; engine version not stated in the paper)",
             transfer="UNKNOWN. This is PATTERN ASYMMETRY, not ground loss, so §6.3's "
                      "argument does not cover it, and how it scales with radiator length is "
                      "unmeasured. Indicative for a full-size vertical, unquantified for a "
                      "loaded whip.",
             range_db=[-0.77, -3.34],
             precision="as published"),
    }
    count_onground = {
        4: Q(0.0, "MEASURED", "n6lf-2010-t1",
             "Four 21 ft radials on the ground is the reference for this column.",
             applies_to="config-a", measured_on=N6LF_ANTENNA),
        8: Q(0.60, "MEASURED", "n6lf-2010-t1",
             "4 → 8 radials at 21 ft on the ground.",
             applies_to="config-a", measured_on=N6LF_ANTENNA),
        16: Q(0.87, "MEASURED", "n6lf-2010-t1",
              "4 → 16 radials at 21 ft on the ground. Note the increment: the second "
              "doubling buys 0.27 dB against the first doubling's 0.60 dB. That is diminishing "
              "returns, measured, in one table.",
              applies_to="config-a", measured_on=N6LF_ANTENNA),
    }

    return {
        "reference": REF,
        "geometry": geometry,
        "count": {"elevated": {str(k): v for k, v in count_elevated.items()},
                  "ground": {str(k): v for k, v in count_onground.items()}},
        "count_offered": list(COUNT_OFFERED),
        # Corrected 2026-10-04 (designer review): the elevated list said [4] was "the
        # only elevated radial count MEASURED" while the same file carried N6LF Part 6's
        # MEASURED 4/8/16/32 elevated counts. And the on-ground list omitted 32.
        "measured_counts": {
            "elevated": Q([4, 8, 16, 32], "MEASURED", "n6lf-2009p6",
                          "Elevated radial counts MEASURED in this package's sources: N6LF Part "
                          "6, 33 ft radials with the base 6 ft up, at 7.2 MHz (where 33 ft is "
                          "a quarter wave) and at three higher bands."),
            "ground": Q([4, 8, 16, 32], "MEASURED", "n6lf-2009p2",
                        "On-ground radial counts measured at two lengths, 33 ft and 21 ft, "
                        "QEX Jan/Feb 2009 Part 2 Table 4 (= QST Mar 2010 Table 1)."),
        },
        "modelled_counts": {
            "elevated": Q([1, 2, 4, 8, 16], "MODELLED", "n6lf-2012p1",
                          "Elevated radial counts in Severns' Figure 12 average-gain curves "
                          "(NEC-4). One radial also appears in N6LF Pt 3 Table 3 as a "
                          "pattern-asymmetry figure, which is a different quantity.",
                          engine="NEC-4 (Severns, after Burke & Miller)",
                          transfer="read at each count's best radial length"),
        },
        "measured_height_in": Q(48.0, "MEASURED", "n6lf-2009p3-t4",
                                "The only elevated radial height in this dataset. It is 0.035 "
                                "λ on 40 m.",
                                applies_to="config-a", measured_on=N6LF_ANTENNA,
                                transfer=TRANSFER_GROUND_LOSS),
        "slopes": [
            {"id": "flat", "label": "flat", "deg": Q(0.0, "MATH", "n6lf-2009p3-t4",
                                                     "the reference geometry.")},
            {"id": "slope7", "label": "tips raised",
             "deg": Q(r3(cfg.slope_angle_deg(48, 35.0), 2), "DERIVED", "n6lf-2009p3-t4",
                      "asin(48 in / 420 in) from N6LF's stated 35 ft radials. Arithmetic on his "
                      "geometry, not a separate measurement.")},
            {"id": "gullwing45", "label": "gullwing",
             "deg": Q(45.0, "MEASURED", "n6lf-2009p3-t4",
                      "45° is stated directly in ARRL Vol 1 Fig 3.28C.")},
        ],
        "slope_span_db": Q(0.65 - 0.47, "DERIVED", "n6lf-2009p3-t4",
                           "The ENTIRE measured span across the three geometries. Slope always "
                           "costs; shallower costs less; there is no published optimum angle "
                           "because three points is all the data there is."),
        "choke": {
            # Accuracy audit F27: this is N6LF's NEC average gain, not a measurement.
            "penalty_4_elevated": Q(-0.5, "MODELLED", "n6lf-2012-choke",
                                    "Without a feedpoint choke a 4-radial elevated system "
                                    "typically loses 0.25-0.5 dB or more over lossy soil, in "
                                    "N6LF's NEC modelling. The worse end is used here.",
                                    applies_to="config-a", measured_on=N6LF_ANTENNA + ", NEC",
                                    engine="NEC (N6LF, QEX May/Jun 2012)",
                                    transfer=TRANSFER_GROUND_LOSS,
                                    range_db=[-0.25, -0.5]),
            # Accuracy audit F29: no source puts a number on the impedance of a
            # resonant common-mode path; the old "a few hundred ohms" was unsourced.
            "target_ohms": Q(5000.0, "STANDARD", "k9yc",
                             "K9YC's choking-impedance target. How low a half-wave-resonant "
                             "common-mode path goes is not quantified in the sources here; the "
                             "target is set high so the choke dominates whatever it is."),
        },
        # F27 and F17: NEC on one asymmetric fan, and the "+2.7 to +3.3 dB" was stakes
        # with NO radials, not a stake added to four on-ground radials.
        "stake_elevated": Q(-0.5, "MODELLED", "n6lf-2012-choke",
                            "Running a wire from an ELEVATED radial junction down to a ground "
                            "stake made things 0.5 dB worse and increased current asymmetry, in "
                            "N6LF's NEC model of one asymmetric fan. It does not transfer to "
                            "radials lying on the ground: there, one to three stakes with NO "
                            "radials at all measured +2.67 dB against four 33 ft radials (QEX "
                            "Jan/Feb 2009 Pt 2, Table 3), and adding stakes to four radials was "
                            "'a substantial improvement' (Fig 3, not quantified in a table).",
                            applies_to="config-a", measured_on=N6LF_ANTENNA + ", NEC",
                            engine="NEC (N6LF, QEX May/Jun 2012), one asymmetric fan",
                            transfer=TRANSFER_GROUND_LOSS),
        "zero_to_64": [
            Q(2.6, "MEASURED", "n6lf-0to64", "Full-size λ/4 vertical, single ground stake to "
              "64 radials.", applies_to="config-a", measured_on="full-size λ/4 vertical"),
            Q(3.4, "MEASURED", "n6lf-0to64", "λ/8 base-loaded vertical.",
              applies_to="config-b", measured_on="λ/8 base-loaded vertical"),
            Q(6.0, "MEASURED", "n6lf-0to64",
              "40 m mobile whip (~7.5 ft), coil-loaded -- \"nearly +6 dB\". The only measurement "
              "in this package taken on a short coil-loaded whip, and it gains more than twice "
              "what the full-size antenna gains.",
              applies_to="config-b", measured_on="40 m coil-loaded mobile whip, about 7.5 ft",
              precision="1 significant figure; the source says \"nearly 6 dB\""),
        ],
        # THE ONE ABSOLUTE ASSUMPTION ON THE PAGE (designer fixes, 2026-10-04).
        # The ground rows are RELATIVE (dB against four flat elevated λ/4 radials). To
        # say what a ground system costs a SHORT whip -- whose R_rad may be 1.5 Ω --
        # the page needs the reference system's loss in OHMS, which no source here
        # gives for an elevated fan. So it is assumed, selectable, tagged ASSUMED,
        # and every figure that rests on it says so. It replaces the 3.1 Ω "MEASURED"
        # floor, which was real-ground R_in minus perfect-ground R_rad (mistake #2).
        # When the sweep engine's AGT-corrected NEC average gain is available it
        # replaces this through DesignerModel.absoluteAnchor (see designer/model.js).
        "rg_assumptions": [
            Q(2.0, "ASSUMED", "review-agt",
              "ASSUMED loss of the REFERENCE ground system (four flat elevated quarter-wave "
              "radials). About what one AGT-corrected NEC run gives on 20 m at 0.06 λ over "
              "average soil (Ga -5.24 dB against a -5.00 dB Fresnel floor, roughly 2 Ω on "
              "36.6 Ω). One point, one band: an assumption, not a measurement."),
            Q(5.0, "ASSUMED", "doc-32",
              "ASSUMED: a lossier reference -- low radials, poor soil, a lower band."),
            Q(10.0, "ASSUMED", "doc-32",
              "ASSUMED: §3.2's illustrative headline case, as a pessimistic bound."),
        ],
        "screen_curve_quarter": Q([[r, d] for r, d in gs.CURVE_QUARTER], "MODELLED", "arrl-v1-319",
                                  "Efficiency in dB against ground-screen radius in wavelengths, "
                                  "h = 0.25 λ, 3.5 MHz over 0.005/13 ground. ARRL computed "
                                  "this from Rg and Rr; it is not a measurement.",
                                  engine="ARRL's own computation from Fig 3.18's Rg and Table "
                                         "3.2's Rr -- not NEC, and not this package's model",
                                  transfer="config-b gains far more: the h = 0.05 λ curve "
                                           "starts near −8.5 dB",
                                  applies_to="config-a",
                                  precision="absolute values read from a figure, ±0.2 dB; "
                                            "the DELTAS are exact from ARRL's body text"),
        "screen_max_gain": Q(r3(gs.gain_over(0.5), 3), "MODELLED", "arrl-v1-319",
                             "The MOST any ground screen can return on a full-size λ/4 whip: "
                             "the whole curve. The folklore claim of \"an S unit or even more\" "
                             "is 6 dB, which exceeds this by more than two to one.",
                             engine="ARRL's computation from Fig 3.18 and Table 3.2",
                             transfer="config-b gains far more; the claim is plausible there",
                             applies_to="config-a",
                             precision="absolute values read from a figure, ±0.2 dB"),
    }


# ================================================================ feedline
def build_coax():
    cables = []
    for name in cx.CABLES:                       # already in ascending loss order
        per_band = {}
        for bid in BAND_ORDER:
            f = _CFG_BANDS[bid]
            exact = f in cx.FREQS
            per_band[bid] = Q(
                r3(cx.matched_loss(name, f, 100.0), 4),
                "MEASURED" if exact else "DERIVED", "arrl-v3-234",
                ("Tabulated directly at this frequency." if exact else
                 f"Log-log interpolated between the table's bracketing entries to "
                 f"{f:g} MHz, this package's design frequency for the band. Exact at every "
                 f"tabulated point."),
                unit="dB/100 ft",
                precision="as published")
        cables.append({"id": name, "label": name, "db100": per_band})
    # Add RG-400 (the feedline modelled in the rev-4 sweeps; sweep/score.py: 0.37*sqrt(f))
    rg400 = {}
    for bid in BAND_ORDER:
        f = _CFG_BANDS[bid]
        rg400[bid] = Q(
            r3(0.37 * math.sqrt(f), 4), "DERIVED", "rg400-awc",
            f"0.37·√({f:g}) dB/100 ft (AWC RG-400 datasheet, extrapolated below 50 MHz; "
            "same formula as sweep/score.py).",
            unit="dB/100 ft", precision="extrapolated below 50 MHz")
    cables.insert(3, {"id": "RG-400", "label": "RG-400 (sweep default)", "db100": rg400})
    return {
        "cables": cables,
        "cross_check": Q(4.0, "DERIVED", "arrl-v3-234",
                         "A two-term fit α = k₁√f + k₂f to the RSGB Radio Data "
                         "Reference Book (5th ed. 1985) RG table reproduces these RG-58 figures "
                         "to within 4% across 80-10 m. Two datasets, twenty-three years apart.",
                         precision="1 significant figure"),
        "swr_extra_form": Q(None, "MATH", "amateur",
                            "Extra dissipation under standing waves: "
                            "10·log₁₀[(a²−ρ²)/(a(1−"
                            "ρ²))], a = 10^(ML/10)."),
        "swr_at_radio_form": Q(None, "MATH", "maxwell",
                               "A lossy line attenuates the reflected wave twice, so the SWR read "
                               "at the radio is always BETTER than the SWR at the antenna: "
                               "|Γ_in| = |Γ_load|·10^(−ML/10). The round trip costs 2·ML dB of "
                               "RETURN LOSS, and return loss is 20log|Γ| — which is why the "
                               "exponent is ML/10 and not 2·ML/10."),
        "cm_margin_pct": Q(10.0, "MATH", "arrl-v3-cm",
                           "How close to a λ/2 multiple this tool calls \"near\". The "
                           "threshold is a display choice, not a published boundary."),
        "tuner_spread_db": Q(8.3, "DERIVED", "hallas",
                             "Ten T-network tunings of ONE load -- 25.6 Ω + 100 Ω capacitive "
                             "at 3.7 MHz -- span 8.3 dB of loss, and every one of them reads "
                             "1:1 on the meter. This is the package's central evidence that a "
                             "flat SWR reading tells you nothing about efficiency. Whether "
                             "Hallas's table is a bench measurement or a computed table is not "
                             "verified (accuracy audit open question 6), so it is not tagged "
                             "MEASURED.",
                             applies_to="any",
                             measured_on="one load, ten T-network tunings at 3.7 MHz",
                             precision="as published", unit="dB"),
        "cm_third_order": Q(None, "STANDARD", "k9yc",
                            "With an effective 5 kΩ choke this is a THIRD-order effect. "
                            "Choke quality first, length-for-loss second, resonance third."),
    }


# ============================================ elevated NEC grid (compact)
def build_nec_radial_grid():
    """Ship the 38,610-point elevated grid WITHOUT its keys.

    The generated JSON stores one string key per point --
    "80m|poor|1.0|1|0.05|0.0005" -- which is most of its 1.9 MB. Nested arrays
    indexed by axis position carry the same information in a fraction of the
    space, and the page is a single self-contained offline file, so its size is
    a real constraint rather than a detail.

    Layout: v[band][soil][whip][count][len][height] = [R, X], rounded to 0.1 Ω.
    Axis orders travel with it so the reader is never guessing.
    """
    path = os.path.join(ROOT, "tools", "nec_radial_grid.json")
    if not os.path.exists(path):
        return {"available": Q(False, "NODATA", "nec2-sommerfeld",
                               "The elevated NEC grid has not been generated. Run "
                               "tools/nec_radial_grid.py --regen.")}
    gd = json.load(open(path))
    G, GM = gd["grid"], gd["meta"]
    # Round 4: the grid carries the AGT of every geometry (its lossless perfect-ground
    # twin). The exported R is R x AGT, the sweep engine's correction (recurring #9).
    A = gd.get("agt")
    agts = [a for a in (A or {}).values() if a is not None]
    bands = list(GM["bands"]); soils = list(GM["soils"])
    whips = GM["whip_fractions"]; counts = GM["counts"]
    lens = GM["len_lambda"]; hs = GM["h_lambda"]

    v, missing = [], 0
    for b in bands:
        vb = []
        for so in soils:
            vs = []
            for w in whips:
                vw = []
                for n in counts:
                    vn = []
                    for L in lens:
                        vl = []
                        for h in hs:
                            cell = G.get(f"{b}|{so}|{w}|{n}|{L}|{h}")
                            if cell is not None and A is not None:
                                a = A.get(f"{b}|{w}|{n}|{L}|{h}")
                                cell = None if a is None else [cell[0] * a, cell[1]]
                            if cell is None:
                                missing += 1
                                vl.append(None)
                            else:
                                vl.append([round(cell[0], 1), round(cell[1], 1)])
                        vn.append(vl)
                    vw.append(vn)
                vs.append(vw)
            vb.append(vs)
        v.append(vb)

    return {
        "available": Q(True, "MODELLED", "nec2-sommerfeld",
            f"{GM['points']} points. ELEVATED radial systems only; NEC-2 is excluded on "
            "the ground, where the same comparison gives 21.1 Ω mean, 92.9 Ω worst. "
            + NEC_GRID_VALIDATION + " "
            + (f"Whip: {GM['whip']}. R is corrected by the Average Gain Test of each "
               f"geometry's lossless perfect-ground twin (R x AGT; AGT {min(agts):.3f}-"
               f"{max(agts):.3f})." if A else "Whip: a uniform 1 mm wire."),
            engine=GM["engine"], ground=GM["ground"],
            transfer="R validated 0.8 Ω mean, 1.2 Ω worst against N6LF QEX 2009 Pt 3 "
                     "Table 1 (measured) on his full-size 34 ft vertical: the elevated-"
                     "radial ground side for a full-size λ/4 only; the owner's stepped "
                     "whip is not validated against a measurement. NEC-2 is EXCLUDED on "
                     "the ground, where the same comparison gives 21.1 Ω mean and 92.9 Ω "
                     "worst.",
            precision=NEC_GRID_X_PRECISION),
        "validation_scope": NEC_GRID_VALIDATION,
        "bands": bands, "soils": soils, "whip_fractions": whips,
        # Round 2: the grid's soils by CONSTANTS. Its "poor" (0.001/5) is the page's
        # "very poor" and its "good" (0.015/30) the page's "very good"; matching by name
        # scored the page's "poor" and "good" on the wrong soil.
        "soil_constants": {k: list(nrg.SOILS[k]) for k in soils},
        "counts": counts, "len_lambda": lens, "h_lambda": hs,
        "v": v, "missing": missing,
        "order": "v[band][soil][whip][count][len_lambda][h_lambda] = [R, X] in ohms",
        # REMOVED 2026-10-04: "dense_residual_ohm", a 3.1 Ω "MEASURED" floor that was
        # 39.7 Ω (64 radials ON the ground, real soil) minus 36.6 Ω (perfect-ground
        # theory) -- recurring mistakes #2, #11 and #13 at once (designer review
        # D-04). The grid now supplies IMPEDANCE only (R and the sign of X for the
        # SWR and the Smith chart); it no longer supplies efficiency at all.
        #
        # The lowest height validated against measurement: N6LF's 6 in at 7.2 MHz,
        # 0.0037 λ (completion plan P3.5). Below it the grid is extrapolation.
        "validated_h_min_lambda": Q(0.0037, "DERIVED", "nec2-sommerfeld",
            "The lowest radial height at which this grid was validated against N6LF's "
            "measured feed-point R: 6 in at 7.2 MHz. Below it the designer refuses the "
            "grid rather than report an extrapolated impedance.",
            engine=GM["engine"], ground=GM["ground"],
            transfer="height in wavelengths; the validation is at 7.2 MHz only",
            unit="λ"),
    }


# ================================================ far-field reflection floor
def build_reflection():
    """The loss no radial system can fix.

    Severns is explicit that his Ga counts only "the power radiated towards the
    ionosphere, power in the ground-wave is considered a loss". So power leaving
    R_rad is RADIATED, but some of it reflects off the soil or goes into the
    ground wave and never reaches the ionosphere. That is this number.

    It matters for labelling as much as for arithmetic: the designer's "gets out
    as radio" row has been computing P x eta, which is the RADIATED fraction, and
    therefore overstating what actually gets out -- by 3 to 7 dB depending on
    soil and band.
    """
    soils = {}
    for name, (sig, er) in grefl.SOILS.items():
        per_band = {}
        for bid in BAND_ORDER:
            per_band[bid] = r3(grefl.reflection_loss_db(_CFG_BANDS[bid], sig, er), 2)
        soils[name] = Q(per_band, "MATH", "amateur",
            f"Far-field reflection loss over {name} soil (sigma {sig} S/m, er {er}), "
            "vertical polarisation, two-ray Fresnel integrated over the hemisphere. "
            "This is the FLOOR: no radial system changes it, because it happens after "
            "the power has already been radiated. Surface-wave (Norton) terms are "
            "omitted, so treat grazing angles as a bound.",
            applies_to="config-a", unit="dB")
    return {
        "by_soil": soils,
        "options": [
            Q({"id": k, "sigma": v[0], "er": v[1]}, "STANDARD", "amateur",
              f"{k}: conductivity {v[0]} S/m, relative permittivity {v[1]}. The named "
              f"categories are the conventional amateur ones; real soil varies with "
              f"moisture, and N6LF measured his own site changing between runs.",
              unit="")
            for k, v in grefl.SOILS.items()],
        "default_soil": Q("average", "STANDARD", "amateur",
                          "The default soil: average ground (0.005 S/m, er 13). The floor's "
                          "spread across HF is about 1.3 dB at one soil and 2.5-3 dB across "
                          "soils."),
        "measured_on_soil": Q("very good", "MEASURED", "n6lf-2009p2",
            "IMPORTANT: the measured ground-system data in this package was taken on "
            "N6LF's own site (about 0.015–0.020 S/m, εr 30 — good to very good: 0.015 in "
            "Part 2, 0.020 in Part 4) and on Severns' "
            "0.005/13. Changing the soil control moves the FAR-FIELD FLOOR, which is "
            "computed from Fresnel and genuinely soil-dependent. It does NOT rescale his "
            "measured radial-system numbers: they were measured on his soil, not yours. "
            "N6LF notes that poorer soil would show MORE improvement from shortening "
            "radials, so his figures are conservative for most sites."),
        "explain": Q(None, "MATH", "amateur",
            "Power leaving R_rad is RADIATED. Some of it reflects off the soil or goes "
            "into the ground wave and never reaches the ionosphere. That part is lost "
            "after radiation, so no ground system recovers it — which is why it is shown "
            "separately from the radial-system loss you CAN fix."),
    }


# ============================================ radial length, height, sectors
def build_radials():
    """Measured radial geometry. Everything here is from a printed table or a
    curve reading, and the two are tagged differently.

    The designer used to treat radial LENGTH as nearly inert. N6LF measures it
    as the single largest lever in his data: shortening four on-ground radials
    from 33 ft to about 23 ft measured about 2.8-3.6 dB (the 3.74 dB below is
    inferred from feed R), and Severns' Figure 12 shows Ga falling about 2 dB
    (8 radials) to 4.5-5 dB (4 radials) below its peak near half a wavelength.
    """
    # --- COUNT x LENGTH (QEX 2009 Pt 2 Table 4 = QST 2010 Table 1, PRINTED)
    count_len = {}
    for n, (r33, r21, d33, d21) in rgeo.P2_T4.items():
        count_len[str(n)] = {
            "r33": Q(r33, "MEASURED", "n6lf-2009p2", f"Feed-point R, {n} x 33 ft radials.",
                     unit="Ω", applies_to="config-a"),
            "r21": Q(r21, "MEASURED", "n6lf-2009p2", f"Feed-point R, {n} x 21 ft radials.",
                     unit="Ω", applies_to="config-a"),
            "db33": Q(d33, "MEASURED", "n6lf-2009p2",
                      f"|S21| for {n} x 33 ft radials, against four 33 ft radials.",
                      unit="dB", applies_to="config-a"),
            "db21": Q(d21, "MEASURED", "n6lf-2009p2",
                      f"|S21| for {n} x 21 ft radials, against four 33 ft radials. "
                      + ("SHORTER RADIALS WIN HERE by "
                         f"{d21 - d33:.2f} dB." if d21 > d33 else
                         f"Longer radials edge ahead by {d33 - d21:.2f} dB."),
                      unit="dB", applies_to="config-a"),
        }

    # --- GROUND STAKES instead of radials (Pt 2 Table 3, PRINTED)
    stakes = {}
    for n, (r, x, vs33, vs21) in rgeo.P2_T3_STAKES.items():
        stakes[str(n)] = Q(vs33, "MEASURED", "n6lf-2009p2",
            f"{n} ground stake{'s' if n > 1 else ''} and NO radials, against four 33 ft "
            f"radials. Feed-point {r} + j{x} Ω. It BEATS the four long radials by "
            f"{vs33:.2f} dB, and is {abs(vs21):.2f} dB behind four 21 ft radials.",
            applies_to="config-a", re_zi=r, unit="dB",
            measured_on="34 ft vertical, 7.2 MHz",
            transfer="N6LF's soil is 'very good'; stakes work far less well in poor soil, "
                     "and he says so")
    # --- ELEVATED HEIGHT, measured two ways (Fig 17 gain, Table 1 impedance)
    heights = {}
    for ft, db in rgeo.FIG17_READ.items():
        inches = ft * 12
        heights[str(int(inches))] = Q(db, "MEASURED", "n6lf-2012p1",
            f"Measured gain change with four radials at {inches:.0f} in "
            f"({inches/12/ (984.0/7.2):.4f} λ at 7.2 MHz), against the same antenna with "
            f"radials on the ground. Read from Figure 17. The impedance route in "
            f"ground_resistance.py gives the same series to within 0.08 dB, from a "
            f"completely separate measurement.",
            applies_to="config-a", height_lambda=r3(inches / 12 / (984.0 / 7.2), 5),
            measured_on="33.5 ft vertical, 33 ft radials, no ground stakes, choke isolated",
            precision="read from a plotted curve, about +/-0.2 dB",
            unit="dB")

    # --- SECTORS: what a blocked fan costs (QEX 2010 Pt 7, PRINTED)
    sector = {}
    for f, (toward, away, left, right) in rgeo.P7_SECTOR_180.items():
        sector[str(f)] = Q(away, "MEASURED", "n6lf-2010p7",
            f"A 180° sector ground system at {f} MHz, measured AWAY from the receiver "
            f"(the worst direction). Toward the receiver it is only {toward:.2f} dB; "
            f"broadside {left:.2f} / {right:.2f} dB.",
            applies_to="config-a", toward=toward, left=left, right=right, unit="dB",
            measured_on="33 ft radials on the ground, good to very good soil")
    repairs = {k: Q(v, "MEASURED", "n6lf-2010p7",
                    f"{k}, against the full 32-radial fan, at 7.2 MHz.", unit="dB",
                    applies_to="config-a")
               for k, v in rgeo.P7_REPAIRS.items()}

    return {
        "count_by_length": count_len,
        # Round 2 (re-review NF-3): the conditions every on-ground figure was measured
        # under. Off them the designer tags the on-ground row NODATA, and refuses it on
        # salt water.
        # Round 3 (review of round 2, NR2-5): N6LF gives two values for his own soil.
        # Part 2: "approximately σ = 0.015 S/m and εr = 30" (ground-probe measurement);
        # Part 4: "σ = 0.02 S/m and ... er = 30. I will refer to this as 'N6LF soil'",
        # and "for N6LF soil at 7.2 MHz, σ = 0.020 S/m and εr = 30". The designer gates
        # on the page soil NEAREST to that range, not on equality with one value.
        "n6lf_site": Q({"sigma": [0.015, 0.020], "er": 30.0, "f_mhz": 7.2}, "MEASURED", "n6lf-2009p2",
            "N6LF's site: soil about 0.015-0.020 S/m and εr 30 -- 'approximately 0.015 S/m' in QEX "
            "Jan/Feb 2009 Part 2, and 0.020 S/m ('N6LF soil') in QEX May/Jun 2009 Part 4 -- "
            "'quite a bit better than average'. All runs at 7.2 MHz. On this page the nearest soil "
            "is 'very good'.", applies_to="config-a"),
        "fig12_soil": Q({"sigma": rgeo.FIG12_CONDITIONS["sigma"], "er": rgeo.FIG12_CONDITIONS["er"],
                         "f_mhz": rgeo.FIG12_CONDITIONS["f_mhz"]}, "MODELLED", "n6lf-2012p1",
            "The soil Severns modelled Figure 12 over: 0.005 S/m, εr 13 at 3.65 MHz. On this page "
            "that is the 'average' soil.", engine="NEC, after Burke & Miller, redone by Severns",
            transfer="one soil; the count curves are not rescaled for other soils",
            applies_to="config-a"),
        "stakes": stakes,
        "heights_in": heights,
        "sector_180": sector,
        "sector_repairs": repairs,
        # Table 5: the vertical's own resonant height moves when the ground
        # system changes -- and it moves a LOT with near-resonant radials.
        "retune": {str(n): Q({"long_in": a, "short_in": b}, "MEASURED", "n6lf-2009p2",
            f"With {n} radials the vertical resonated at {a} in using 33 ft radials and "
            f"{b} in using 21 ft ones. Across 4 to 32 radials the 33 ft case moves 20 "
            f"inches; the 21 ft case moves one inch. Near-resonant radials couple to the "
            f"vertical and drag its tuning with them; short ones barely do.",
            applies_to="config-a", unit="in",
            measured_on="SteppIR vertical, on-ground radials, 7.2 MHz")
            for n, (a, b) in rgeo.P2_T5_HEIGHT_IN.items()},
        "retune_span_in": Q(20.0, "MEASURED", "n6lf-2009p2",
            "How far the vertical's resonant height moves between 4 and 32 on-ground "
            "radials of 33 ft. With 21 ft radials the same change moves it one inch. If "
            "you add radials in the field, re-check resonance before you blame the "
            "antenna.", applies_to="config-a", unit="in"),
        # Accuracy audit F15: Severns' "as much as -7 dB" is the ABSOLUTE Ga at the
        # bottom of the 8-radial curve, not a loss. Relative to each curve's own peak
        # the dip is about 0.65 / 2.2 / 4.2 / 5.6 dB for 16 / 8 / 4 / 2 radials.
        "notch": Q(rgeo.FIG12_STATED["dip_worst_db"], "MODELLED", "n6lf-2012p1",
            "Radials near HALF a wavelength fall into a notch. Severns' 'as much as -7 dB' "
            "is an ABSOLUTE average gain (the bottom of the 8-radial curve), not a loss. "
            "Against each curve's own peak the dip is about 0.65 dB with 16 radials, 2.2 dB "
            "with 8, 4.2-4.7 dB with 4 and 5.6 dB with 2. The four-radial figure has two readings "
            "of one plotted curve: 4.2 dB here (radial_geometry.FIG12_READ: dip -9.3, peak -5.1) "
            "and about 4.6-4.7 dB in accuracy audit F15 (dip -9.6, peaks near -5); each point reads "
            "to about +/-0.2 dB. The designer charges the FIG12_READ value. More radials push the notch to longer lengths and make it shallower; going "
            "short is cheap.",
            engine="NEC, after Burke & Miller, redone by Severns",
            ground="0.005 S/m / er 13, H = 68 ft, J = 8 ft, 3.65 MHz",
            transfer="the notch position scales with wavelength; its depth depends on N",
            unit="dB"),
        "peak_length_lambda": {str(n): Q(v, "MODELLED", "n6lf-2012p1",
            f"Best radial length with {n} radials, as a fraction of a free-space "
            f"wavelength. Severns: 'the maximum is very broad', so being a few percent "
            f"off this costs very little -- going LONG toward half a wave is what hurts.",
            engine="NEC, after Burke & Miller, redone by Severns",
            ground="0.005 S/m / er 13, H = 68 ft, J = 8 ft, 3.65 MHz",
            transfer="stated in wavelengths, so it carries across bands; the depth of the "
                     "notch either side of it depends on the radial count",
            unit="λ")
            for n, v in rgeo.FIG12_STATED["peak_L_by_N"].items()},
        # The bottom of each count's notch, against FOUR radials at their best length
        # -- the same reference as count_elevated_ga -- so a radial set that falls in
        # the notch can be charged a figure instead of nothing.
        "notch_floor_rel4": {str(n): Q(r3(rgeo.FIG12_READ[n][3] - rgeo.FIG12_READ[4][1], 2),
            "MODELLED", "n6lf-2012p1",
            f"Bottom of the {n}-radial notch (Ga {rgeo.FIG12_READ[n][3]} dB at "
            f"{rgeo.FIG12_READ[n][2]} λ) against four radials at their best length "
            f"(Ga {rgeo.FIG12_READ[4][1]} dB). Read from Figure 12, about ±0.2 dB. The "
            "notch POSITION moves with count, so this is the worst the curve reaches near "
            "half a wave, not the value at your exact length.",
            engine="NEC, after Burke & Miller, redone by Severns",
            ground="0.005 S/m / er 13, H = 68 ft, J = 8 ft, 3.65 MHz",
            transfer="the notch position scales with wavelength; its depth depends on N",
            applies_to="config-a", unit="dB")
            for n in (2, 4, 8, 16)},
        # Average gain by ELEVATED radial count. Separate from pattern asymmetry.
        "count_elevated_ga": {str(n): Q(v, "MODELLED", "n6lf-2012p1",
            f"Average gain with {n} elevated radial{'s' if n != 1 else ''}, at that "
            f"count's own best radial length, against four radials. Read from Figure 12. "
            f"NOTE: this is AVERAGE GAIN, not pattern asymmetry. Ga barely moves with "
            f"radial count once the radials are a sensible length -- 1 to 16 radials span "
            f"only about 0.9 dB. A single radial's -3.34 dB figure is its WORST-DIRECTION "
            f"pattern skew, a different quantity, and it must not be charged as though it "
            f"were average gain.",
            engine="NEC, after Burke & Miller, redone by Severns",
            ground="0.005 S/m / er 13, H = 68 ft, J = 8 ft, 3.65 MHz",
            transfer="read at each curve's own optimum length; near the half-wave notch "
                     "the spread between counts is far larger",
            precision="read from a plotted curve, about +/-0.2 dB -- the 8 and 16 radial "
                      "figures are inside that, so treat them as 'no better than four'",
            applies_to="config-a", unit="dB")
            for n, v in rgeo.FIG12_COUNT_REL_DB.items()},
        # MEASURED elevated counts, four bands. Better evidence than the Fig 12
        # curve readings where they overlap, and it reaches 32.
        "count_elevated_measured": {
            str(f): {str(n): Q(v, "MEASURED", "n6lf-2009p6",
                f"{n} elevated radials of 33 ft at {f} MHz, |S21| against four quarter-wave "
                f"radials per band. 33 ft is {33.0/(984.0/f):.2f} λ here." +
                ("" if f == 7.2 else " Note this band's numbers are dominated by the radial "
                 "LENGTH going resonant, not by the count: more radials mainly rescue the "
                 "notch."),
                applies_to="config-a", unit="dB",
                measured_on="SteppIR vertical re-resonated per band, radials elevated",
                transfer="one site, one soil; N6LF notes his soil is good to very good")
                for n, v in row.items() if v is not None}
            for f, row in rgeo.P6_ELEVATED_COUNT.items()},
        "g6xn_height": Q(0.5, "MEASURED", "g6xn",
            "Independent of N6LF: G6XN reports ground losses 'virtually zero at 14 MHz "
            "for heights more than 4 ft, and only just over 0.5 dB for a height of 2 ft'. "
            "2 ft at 14 MHz is 0.0285 λ; N6LF's 48 in at 7.2 MHz is 0.0293 λ. The same "
            "ELECTRICAL height, from two experimenters on two bands -- which is why this "
            "axis belongs in wavelengths, not inches.",
            unit="dB", applies_to="config-a"),
    }


# REMOVED 2026-10-04: build_rground(). It shipped absolute "R_ground" values from
# Re(Z_in) minus an assumed 36.6 Ω R_rad and called the radial-count ratios
# "ASSUMPTION-FREE" -- but radial count is part of the antenna (recurring mistake
# #2), and nothing on the page read it. Dead data carrying a false claim.


# ================================================================ safety
PLOTTED_COUNTS = (4, 12, 32)          # the three curves Figure 3.27 actually draws


def _tip_note(n):
    """Why this row's number is what it is, in the reader's terms.

    Figure 3.27 plots three counts. Every other count the UI offers is the 1/N
    current-division law extended to it -- which is a DERIVATION from a stated
    law, not an interpolation of a measured curve, and the law is checked
    against the figure's own 12-radial curve (1800 x 4/12 = 600 V) before use.
    It still is not a reading, so it is tagged NODATA and says which way it is
    likely to be wrong."""
    if n in PLOTTED_COUNTS:
        return ("Read from the plotted curve at the radial tip and scaled by √P. ARRL computed "
                "Fig 3.27; it is not a field measurement, and independent estimates put it 2-3x "
                "lower (accuracy audit open question 1), so read it as an UPPER bound -- the "
                "safe direction.")
    lo, hi = min(PLOTTED_COUNTS), max(PLOTTED_COUNTS)
    if n < lo:
        where = (f"EXTRAPOLATED BELOW the plotted counts {lo}, 12 and {hi}. The error could run "
                 "either way: a lower feedpoint resistance means more base current and HIGHER "
                 "voltages, while a single radial makes the system an asymmetric dipole, raising "
                 "R and lowering V.")
    elif n > hi:
        where = (f"EXTRAPOLATED ABOVE the plotted counts {lo}, 12 and {hi}. Beyond about 32 the "
                 "radials stop dividing the current cleanly and the real voltage falls off more "
                 "slowly than 1/N, so treat this as an optimistic floor.")
    else:
        where = (f"BETWEEN the plotted counts {lo}, 12 and {hi} — no curve is drawn at {n}.")
    return (f"{n} radials is {where} Obtained by 1/N scaling of the 4-radial curve, the same law "
            "the figure confirms at N = 12 (1800 × 4/12 = 600 V). An order of magnitude, not a "
            "reading. The figure it scales from is itself an UPPER bound: independent estimates "
            "put four radials at 1500 W 2-3x lower (accuracy audit open question 1).")


def build_safety():
    rows = {}
    for n in COUNT_OFFERED:
        measured = n in PLOTTED_COUNTS
        rows[str(n)] = Q(
            {str(p): r3(rv.tip_volts(n, p), 1) for p in (5, 100, 1000, 1500)},
            "MODELLED" if measured else "NODATA", "arrl-v1-327",
            _tip_note(n),
            applies_to="config-a",
            measured_on="four elevated radials, 3.5 MHz, 1500 W, 8 ft high, 69.7 ft long, "
                        "full-size λ/4",
            engine="ARRL's own computation behind Figure 3.27" if measured else None,
            transfer="a short loaded whip draws MORE base current for the same power, so its "
                     "voltages are HIGHER, not lower",
            precision="plotted peak read from a figure; the prose's \"nearly 2000\" is the axis "
                      "top, not the curve",
            unit="V RMS")
    return {
        "tip_volts": rows,
        "anchor": Q(rv.V_REF, "MODELLED", "arrl-v1-327",
                    f"The 4-radial curve peaks near {rv.V_REF:.0f} V at the tip under Fig 3.27's "
                    "stated conditions. This tool anchors on the plotted value, not on the "
                    "prose's rhetorical \"nearly 2000\". UPPER BOUND: a transmission-line model "
                    "gives about 850 V and a NEC near-field integral about 610 V for the same case "
                    "(accuracy audit open question 1).",
                    engine="ARRL's own computation behind Figure 3.27",
                    transfer="a short loaded whip draws more base current, so higher",
                    applies_to="config-a", unit="V RMS"),
        "peak_factor": Q(math.sqrt(2), "MATH", "amateur",
                         "These are RMS. Peak is √2 higher."),
        "measured_counts": Q(list(PLOTTED_COUNTS), "MODELLED", "arrl-v1-327",
                             "The three radial counts Figure 3.27 actually plots.",
                             engine="ARRL's own computation behind Figure 3.27",
                             transfer="see the tip-voltage rows"),
        "band_caveat": Q(None, "NODATA", "arrl-v1-327",
                         "Figure 3.27 is 80 m, 8 ft high, full-size λ/4. Other bands and "
                         "heights will differ and this package has no figure for them."),
    }


# ================================================================ s-meter
def build_smeter():
    """Geometry lifted from diagrams/gen/gen_d16.py so the dial matches the
    document and the deck exactly."""
    return {
        "db_per_s": Q(1.0 / cfg.s_units(1.0), "STANDARD", "iaru-r1",
                      "One S-unit is 6 dB by definition. Reporting a dB figure in S-units is "
                      "division.", precision="exact by definition"),
        "s_min": 1, "s_max": 9, "s9_frac": 0.62, "over": 40,
        "a0": 150.0, "a1": 30.0,
        "geometry_src": Q(None, "MATH", "amateur",
                          "Arc sweep, tick fractions and needle positions are the same "
                          "expressions as diagrams/gen/gen_d16.py, so this dial and the "
                          "document's D16 read alike."),
        # "ledger" REMOVED 2026-10-04 (designer review D-36): exported, never drawn.
        #
        # THE NEEDLE'S DECLARED CHAIN (designer review D-01). The needle reads a
        # signal RELATIVE to a stated reference station on the same band and soil
        # (so the far-field reflection floor cancels): 100 W into a resonant λ/4 whip
        # over four flat elevated λ/4 radials, choke fitted, through a lossless
        # matched feedline, with the reference ground loss assumed in
        # ground.rg_assumptions. That station reads S9.
        "reference": {
            "power_w": Q(100.0, "ASSUMED", "amateur",
                         "The reference station's transmitter power. Changing YOUR power "
                         "moves the needle by 10·log(P/100 W)."),
            "s_units": Q(9.0, "ASSUMED", "iaru-r1",
                         "The reference station reads S9 by definition here, so 1000 W can "
                         "reach the over-S9 arc and the losses read downward from S9."),
            "atu_range": Q(3.0, "ASSUMED", "sweep-station",
                           "The radio's internal tuner matches up to 3:1 at the radio. Beyond "
                           "that the antenna needs an external tuner or a matching network at "
                           "the feedpoint (external_range)."),
            # Round 4 (diagnosis S4/RC-3, owner decision 3): the 3:1 cliff made a BETTER
            # coil remove the reading. Between atu_range and this, the needle reads with the
            # L-network loss charged and is labelled; only beyond it is it refused.
            "external_range": Q(10.0, "ASSUMED", "owner-2026-10-19",
                                "An external tuner at the radio, or an L-network at the "
                                "feedpoint, is assumed to match up to 10:1 at the radio. "
                                "Between 3:1 and 10:1 the needle reads, charged the same "
                                "L-network loss (inductor Q atu_qu) as the radio's tuner, and is "
                                "labelled 'needs an external tuner or a feedpoint match'. Beyond "
                                "10:1 it is refused."),
            # Round 5 (round-4 review B1): beyond external_range AT THE RADIO, a resonated
            # (resistive) load is matched by an L-network AT THE FEEDPOINT, which sees the
            # antenna's own R and is not bound by the radio-side limit. Its loss is charged;
            # the needle is refused only where no network can be computed or it loses more
            # than this.
            "feedpoint_loss_max_db": Q(3.0, "ASSUMED", "designer-round5",
                                       "Beyond 10:1 at the radio, a RESONATED load is scored "
                                       "with an L-network at the feedpoint (inductor Q atu_qu, "
                                       "lossless capacitor: a lower bound), and the line is "
                                       "then matched. Above 3 dB in that network, half the "
                                       "power, the page refuses rather than lean on a "
                                       "lower-bound loss model."),
            "direct_swr": Q(1.5, "ASSUMED", "sweep-station",
                            "Up to 1.5:1 at the radio the transmitter runs without its tuner, "
                            "and only the extra line loss is charged."),
            "atu_qu": Q(50.0, "ASSUMED", "sweep-station",
                        "Unloaded Q of the tuner's inductor (capacitor lossless), the sweep "
                        "engine's station default. Tuner loss is a LOWER bound: Hallas measured "
                        "8.3 dB of spread across T-network settings of one load."),
        },
    }


# ================================================================ the stack
def build_stack():
    """Careless against considered, from §2.1. Summed here, never retyped.

    Note the path: these five are NOT ground-system LOOKUPS, they are the
    document's published ledger rows. The sum is the argument the whole package
    turns on -- no single move is an S-unit, but a stack is a power ratio."""
    # Corrected 2026-10-03: an earlier stack also carried "One radial or cloth ->
    # four (worst direction)", 3.34 dB. That double-counted the radial upgrade
    # already in the first row (which ends at four elevated radials) and used the
    # worst azimuth, giving 9.96 dB. See docs/audit/2026-10-03-accuracy-audit.md.
    parts = [
        (5.19, "Four λ/4 radials on the ground → four elevated at 48 in", "n6lf-2009p3-t4", "MEASURED"),
        (0.50, "No feedpoint choke → choked (upper end of 0.25–0.5)", "n6lf-2012-choke", "MODELLED"),
        (0.63, "Coil Q 100 → 300, over the good ground you now have", "doc-33", "DERIVED"),
        (0.30, "50 ft → 25 ft of RG-58", "arrl-v3-234", "MEASURED"),
    ]
    total = sum(p[0] for p in parts)
    return {
        "parts": [Q(v, tag, s, lab, applies_to="config-b") for v, lab, s, tag in parts],
        "total_db": Q(r3(total, 2), "DERIVED", "doc-33",
                      "The sum of the four rows above, applied to one careless Configuration B "
                      "deployment. An UPPER ESTIMATE: the rows come from different experiments, "
                      "each against its own reference, and they INTERACT unfavourably -- fix the "
                      "ground first and the coil upgrade is worth less. With sensible 21 ft "
                      "on-ground radials as the starting point the first row is 1.79 dB and the "
                      "sum about 3 dB.",
                      precision="2 decimal places, as tools/verify_tables.py group 18 computes it"),
        "power_ratio": Q(r3(10 ** (total / 10), 2), "MATH", "amateur",
                         "The stack expressed as a power ratio, the way it is actually felt."),
    }


# ================================================================ assemble
def build():
    return {
        "meta": {
            "title": "Portable HF Antenna — Interactive Designer",
            "companion": "portable-vertical-reference.md",
            "generated_by": "tools/export_designer_data.py",
            "rule": "No number reaches the screen without its provenance travelling with it.",
        },
        "tags": TAGS,
        # JSON sorts keys, which would put DERIVED first and read as nonsense in
        # a legend. This is Appendix D's own order: what you can check yourself,
        # then what you are trusting somebody for, weakest last.
        "tag_order": ["MATH", "MEASURED", "MODELLED", "STANDARD", "DERIVED", "ASSUMED",
                      "NODATA"],
        "bands": build_bands(),
        "antenna": build_antenna(),
        "ground": build_ground(),
        "radials": build_radials(),
        "reflection": build_reflection(),
        "necgrid": build_nec_radial_grid(),
        "coax": build_coax(),
        "safety": build_safety(),
        "smeter": build_smeter(),
        "stack": build_stack(),
        "sweep_meta": {
            "source": Q(True, "MODELLED", "rev4-sweep",
                        "Rev-4 PyNEC / NEC-2 sweeps over Sommerfeld-Norton real ground, AGT- and "
                        "energy-checked. Covers elevated λ/4 verticals (1–12 ft feed, 1–4 radials, "
                        "poor–good soil), 5/8 λ verticals (12/10/6 m, 0.25 ft fine grid), and EFHW "
                        "across all 10 bands. Hardware-unvalidated on the antenna side until "
                        "measured feed sweeps are recorded (mandate §7 D6).",
                        engine="PyNEC / NEC-2 (fixed Sommerfeld-Norton)",
                        ground="Sommerfeld-Norton real ground, elevated wires only (on-ground radials excluded)",
                        transfer="absolute DX (5–20°) and regional (20–45°) horizon gain in dBi; "
                                 "not comparable across the boundary to the N6LF relative scale"),
            "soils": [
                {"id": "poor", "label": "Poor (0.001 S/m, εr 5)", "sigma": 0.001, "er": 5},
                {"id": "avg",  "label": "Average (0.005 S/m, εr 13)", "sigma": 0.005, "er": 13},
                {"id": "mid",  "label": "Good-average (0.01225 S/m, εr 16.1)", "sigma": 0.01225, "er": 16.1},
                {"id": "good", "label": "Good (0.030 S/m, εr 20)", "sigma": 0.030, "er": 20},
            ],
            "efhw_ratios": [
                {"v": 49, "label": "49:1 (2,450 Ω nominal)"},
                {"v": 56, "label": "56:1 (2,800 Ω, owner unit)"},
                {"v": 64, "label": "64:1 (3,200 Ω nominal)"},
            ],
            "efhw_xfmr_loss_db": Q(0.6, "ASSUMED", "efhw-xfmr",
                                   "Assumed impedance-transformer insertion loss (typical FT240-43 "
                                   "49:1–64:1 autotransformer is ~0.5–0.8 dB on HF). Selectable.",
                                   unit="dB"),
            "choke_16t_band": "80m",
            "validation": {
                "quarter": "MODELLED (unvalidated on owner's stepped whip)",
                "five8":   "MODELLED (unvalidated; 5/8-COND coil behaviour above 10 MHz unmeasured)",
                "efhw":    "MODELLED (unvalidated on owner's EFHW-4010)",
            },
        },
        "copy": {
            # Round 4 (diagnosis S7): the caption said "X only for its sign" beside a cell
            # that prints X in ohms and an SWR computed from it. It now says what is true.
            "smith": ("TWO SOURCES, NAMED BESIDE THE POINT. Where the elevated NEC-2 grid "
                      "covers your geometry, R and X come from it. The method's R was validated "
                      "(0.8 Ω mean) against N6LF's measured feed-point R for his full-size "
                      "34 ft vertical, which covers the elevated-radial ground side; the "
                      "owner's stepped whip has no measured validation point yet. X is MODELLED, not "
                      "validated against a measurement, and it IS used, with R, for the SWR "
                      "shown. Where the grid does not cover it, the point is a LUMPED "
                      "ESTIMATE, R_rad + R_ground + R_coil with X from NEC-2 over perfect "
                      "ground, and the R_ground in it rests on an assumption. Both model the "
                      "owner's stepped whip. Neither is a measurement of your antenna: read the "
                      "SWR as an estimate."),
            "nodata": ("No published figure for this combination was found in this package's "
                       "sources. The nearest published anchor is shown and named. Nothing has "
                       "been interpolated — a smooth curve through sparse ground-system data "
                       "would be a fabrication."),
        },
    }


# ================================================================ the guard
# Restated NEC-2 boundary (docs/project-mandate.md §3, 2026-11-28):
#   - NEC-2 is HARD-BLOCKED on ON-GROUND radial paths (~21 ohm mean error).
#   - Rev-4 Sommerfeld-fixed NEC-2 sweeps are ALLOWED and REQUIRED on elevated
#     radials (1-12 ft, 1-4 radials, poor-good soil), 5/8 lambda, and EFHW,
#     provided engine, Sommerfeld ground model, and transfer/scope are stated.
GROUND_PATH = re.compile(r"ground|radial|soil|screen|stake|counterpoise|earth|necgrid|sweep_meta", re.I)
ONGROUND_PATH = re.compile(r"on_ground|ground\|long|count_by_length|stakes", re.I)
LOCAL_NEC = re.compile(r"PyNEC|nec_model|NEC-2", re.I)
PATH_EXEMPT = re.compile(r"^(antenna\.|tags\.|copy\.|meta\.|reflection\.)")


def walk(node, path=""):
    """Yield (path, value_dict) for every provenance-carrying value."""
    if isinstance(node, dict):
        if "tag" in node and "src" in node and "v" in node:
            yield path, node
            return
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def guard_nec_boundary(tree):
    """Fail the build if the NEC-2 boundary, or the provenance contract, is broken.

    A comment is not sufficient. This is the check."""
    fails = []
    seen = 0
    for path, q in walk(tree):
        seen += 1
        tag, src = q.get("tag"), q.get("src") or ""
        if tag not in VALID_TAGS:
            fails.append((path, f"unknown provenance tag {tag!r}"))
        if not src.strip():
            fails.append((path, "no citation"))
        if not (q.get("note") or "").strip():
            fails.append((path, "no note"))

        ground_path = bool(GROUND_PATH.search(path)) and not PATH_EXEMPT.match(path)
        if not ground_path:
            continue

        # RULE 1a -- NEC-2 is ALWAYS hard-blocked on on-ground radial paths (mandate §3).
        if ONGROUND_PATH.search(path) and LOCAL_NEC.search(src):
            fails.append((path, f"NEC-2 value on an ON-GROUND radial path: {src!r} "
                                "(NEC-2 is ~21 ohm out on wires lying on soil; mandate §3)."))
        # RULE 1b -- on elevated/sweep ground paths, this package's own NEC-2 is allowed ONLY
        # as the Sommerfeld-fixed elevated/sweep model with Sommerfeld stated in ground.
        sommerfeld_ok = (src in (SRC["nec2-sommerfeld"], SRC["rev4-sweep"])
                         and "sommerfeld" in str(q.get("ground", "")).lower())
        if LOCAL_NEC.search(src) and not sommerfeld_ok:
            fails.append((path, f"NEC-2 value on a GROUND-SYSTEM quantity without Sommerfeld "
                                f"elevated-wire provenance: {src!r}."))
        # RULE 2 -- any modelled ground figure must name its engine and its transfer.
        if tag == "MODELLED":
            if not q.get("engine"):
                fails.append((path, "MODELLED ground quantity with no engine named"))
            if not q.get("transfer"):
                fails.append((path, "MODELLED ground quantity with no transfer statement"))
        # RULE 3 -- no ground figure may claim to be closed-form arithmetic.
        if tag == "MATH" and q.get("v") not in (None, 0.0, 0):
            fails.append((path, "a non-zero ground-system quantity tagged MATH -- ground "
                                "performance is measured, never derived here"))
    return seen, fails


def emit(tree):
    body = json.dumps(tree, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return ("// GENERATED by tools/export_designer_data.py -- do not edit.\n"
            "// Every value is {v, tag, src, note}. tools/verify_tables.py group 22\n"
            "// re-imports the Python modules and asserts this file still agrees with them.\n"
            "var DESIGNER_DATA = " + body + ";\n"
            "if (typeof window !== 'undefined') { window.DESIGNER_DATA = DESIGNER_DATA; }\n"
            "if (typeof module !== 'undefined') { module.exports = DESIGNER_DATA; }\n")


def self_test():
    """Prove the guard still bites. Each case must be caught."""
    print("SELF-TEST of guard_nec_boundary -- each injection must be caught\n")
    cases = [
        ("NEC-2 value on an on-ground radial path (mandate §3 hard block)",
         lambda t: t["ground"].__setitem__("on_ground_test",
             Q(4.2, "MODELLED", "rev4-sweep", "injected", engine="PyNEC",
               ground="Sommerfeld-Norton real ground", transfer="elevated"))),
        ("NEC-2 value on a ground quantity",
         lambda t: t["ground"].__setitem__("radial_loss_ohms",
             Q(4.2, "MODELLED", "nec2-local", "injected", engine="x", transfer="y"))),
        ("NEC-2 Sommerfeld value that does not state its ground model",
         lambda t: t["ground"].__setitem__("radial_loss_ohms2",
             Q(4.2, "MODELLED", "nec2-sommerfeld", "injected", engine="x", transfer="y"))),
        ("MODELLED ground quantity with no engine",
         lambda t: t["ground"].__setitem__("soil_thing",
             {"v": 1.0, "tag": "MODELLED", "src": "somewhere", "note": "injected",
              "transfer": "y"})),
        ("MODELLED ground quantity with no transfer note",
         lambda t: t["ground"].__setitem__("soil_thing2",
             {"v": 1.0, "tag": "MODELLED", "src": "somewhere", "note": "injected",
              "engine": "x"})),
        ("ground quantity tagged MATH",
         lambda t: t["ground"].__setitem__("radial_gain_db",
             {"v": 1.7, "tag": "MATH", "src": "nowhere", "note": "injected"})),
        ("value with no citation",
         lambda t: t["ground"].__setitem__("radial_mystery",
             {"v": 1.0, "tag": "MEASURED", "src": "  ", "note": "injected"})),
        ("value with an unknown tag",
         lambda t: t["ground"].__setitem__("radial_mystery2",
             {"v": 1.0, "tag": "PROBABLY", "src": "somewhere", "note": "injected"})),
    ]
    bad = 0
    for label, inject in cases:
        t = build()
        inject(t)
        _, fails = guard_nec_boundary(t)
        if fails:
            print(f"  caught   {label}\n           -> {fails[0][0]}: {fails[0][1][:88]}")
        else:
            print(f"  MISSED   {label}"); bad += 1
    t = build()
    n, fails = guard_nec_boundary(t)
    print(f"\n  clean tree: {n} provenance-carrying values, {len(fails)} failures")
    if fails:
        for p, w in fails:
            print(f"    {p}: {w}")
        bad += 1
    print("\n" + ("SELF-TEST PASSED" if not bad else f"SELF-TEST FAILED ({bad})"))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", action="store_true", help="dump the tree as JSON and stop")
    ap.add_argument("--self-test", action="store_true",
                    help="prove the NEC/provenance guard still fails the build")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())

    tree = build()
    n, fails = guard_nec_boundary(tree)
    if fails:
        print(f"BUILD FAILED -- {len(fails)} provenance violation(s):\n", file=sys.stderr)
        for p, why in fails:
            print(f"  {p}\n      {why}", file=sys.stderr)
        sys.exit(1)

    if a.print:
        print(json.dumps(tree, ensure_ascii=False, indent=2, sort_keys=True))
        return

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(emit(tree))
    print(f"wrote {os.path.relpath(OUT, ROOT)}  "
          f"({os.path.getsize(OUT)/1024:.0f} kB, {n} provenance-carrying values)")
    print(f"  NEC boundary guard: clean (NEC-2 on ground-system quantities only as the "
          f"validated elevated-wire Sommerfeld grid)")


if __name__ == "__main__":
    main()
