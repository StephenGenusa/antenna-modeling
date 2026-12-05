#!/usr/bin/env python3
"""Generate sweep/options.xlsx -- the editable input to the modelling sweep.

Run once to create the workbook. After that the WORKBOOK is the source of
truth: edit it, not this script. Re-running overwrites your edits (it refuses
unless --force).

    .venv/bin/python sweep/build_options.py [--force]

Revision 2 (2026-10-03) applies docs/audit/2026-10-03-sweep-plan-review.md
(workbook changes 1-12) and the owner's measurements: JPC-350 coil range and Q
(research/measurements/2026-10-03-jpc350-coil-nanovna.md), UL 1015 radial wire.

Conventions: every option row has `enabled` (Y/N) and `applies_to`
(all | loaded | unloaded | a comma list of bands). The runner expands the
Cartesian product of enabled rows that apply to the band, drops combinations
that violate a stated constraint (logging them), and skips anything already
in sweep/results.sqlite. See sweep/PLAN.md.
"""
import argparse
import math
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "options.xlsx")

HEAD = Font(bold=True, color="FFFFFF")
HEADFILL = PatternFill("solid", fgColor="44546A")
OFF = PatternFill("solid", fgColor="EDEDED")

# --------------------------------------------------------------------- bands
# Edges verified against eCFR 47 CFR 97.301/303/305/313 as of 2026-10-01 and
# the ARRL band plan (research/sources/ecfr-47cfr97.30*.txt, arrl-band-plan.txt;
# review E1). freq_mhz = segment midpoint. erp_cap_W is the legal ERP limit
# where one applies (60 m), else blank.
BANDS = [
    # band, mode, lo, hi, freq, loaded, in_scope, erp_cap_W, note
    ("160 m", "CW",  1.800, 1.840, 1.820, "Y", "N", None,
     "ARRL band plan CW. OUT OF SCOPE: owner-measured JPC-350 maximum is 49 uH; 160 m needs far more."),
    ("160 m", "SSB", 1.843, 2.000, 1.9215, "Y", "N", None, "ARRL band plan SSB. Out of scope, as above."),
    ("80 m",  "CW",  3.500, 3.600, 3.550, "Y", "Y", None,
     "97.301(b) '80 m' 3.500-3.600 with 97.305(c)(3) RTTY/data (CW everywhere)."),
    ("80 m",  "SSB", 3.600, 4.000, 3.800, "Y", "Y", None,
     "97.301(b) '75 m' Extra phone 3.600-4.000; General 3.800-4.000 (midpoint 3.900)."),
    ("60 m",  "band (CW/USB/data)", 5.3515, 5.3665, 5.3590, "Y", "Y", 9.15,
     "97.303(h)(3) band; 97.313(i) 9.15 W ERP (relative to a half-wave dipole). Scored as TX power "
     "needed to reach the cap, not as a signal score."),
    ("60 m",  "channels (CW/USB/data)", 5.3320, 5.4050, 5.3685, "Y", "Y", 100,
     "Centres 5.332 / 5.348 / 5.373 / 5.405 MHz remain (97.303(h)(3)); 100 W ERP (97.313(i)). One "
     "model frequency spans +/-0.7%; retune per channel."),
    ("40 m",  "CW",  7.000, 7.125, 7.0625, "Y", "Y", None, "97.305(c)(3) CW/data 7.000-7.125 (Region 2)."),
    ("40 m",  "SSB", 7.125, 7.300, 7.2125, "Y", "Y", None,
     "Extra phone 7.125-7.300; General 7.175-7.300 (midpoint 7.2375)."),
    ("30 m",  "CW",  10.100, 10.150, 10.125, "N", "Y", None,
     "CW/data only; 97.313(c)(1) 200 W PEP limit (no effect at 100 W)."),
    ("20 m",  "CW",  14.000, 14.150, 14.075, "N", "Y", None, "97.305(c)(3) CW/data."),
    ("20 m",  "SSB", 14.150, 14.350, 14.250, "N", "Y", None,
     "Extra phone 14.150-14.350; General 14.225-14.350 (midpoint 14.2875)."),
    ("17 m",  "CW",  18.068, 18.110, 18.089, "N", "Y", None, "97.305(c)(3) CW/data."),
    ("17 m",  "SSB", 18.110, 18.168, 18.139, "N", "Y", None, "Phone 18.110-18.168."),
    ("15 m",  "CW",  21.000, 21.200, 21.100, "N", "Y", None, "97.305(c)(3) CW/data."),
    ("15 m",  "SSB", 21.200, 21.450, 21.325, "N", "Y", None,
     "Extra phone 21.200-21.450; General 21.275-21.450 (midpoint 21.3625)."),
    ("12 m",  "CW",  24.890, 24.930, 24.910, "N", "Y", None, "97.305(c)(3) CW/data."),
    ("12 m",  "SSB", 24.930, 24.990, 24.960, "N", "Y", None, "Phone 24.930-24.990."),
    ("10 m",  "CW",  28.000, 28.300, 28.150, "N", "Y", None, "97.305(c)(3) CW/data."),
    ("10 m",  "SSB", 28.300, 28.500, 28.400, "N", "Y", None,
     "97.305(c)(3) sub-band 28.300-28.500 (ARRL plan phone 28.300-29.300). Electrically immaterial."),
    ("6 m",   "CW",  50.000, 50.100, 50.050, "N", "Y", None,
     "CW-only by rule (97.305(c)(4): phone starts at 50.1). 25 ft whip = 1.27 lambda here: always collapsed."),
    ("6 m",   "SSB", 50.100, 50.300, 50.200, "N", "Y", None, "ARRL band plan SSB 50.100-50.300 (calling 50.125)."),
]

# ------------------------------------------------------------------ geometry
# (variable, value, enabled, applies_to, units, notes)
G = []
def g(var, val, en="Y", applies="all", units="", note=""):
    G.append((var, val, en, applies, units, note))

g("radial_count", 1, note="Pattern skew (§6.4); scored on worst, mean and aimed azimuth.")
g("radial_count", 2, note="Opposed (180 deg). The chart's configuration.")
g("radial_count", 3, note="120 deg spacing.")
g("radial_count", 4, note="90 deg spacing. N6LF's elevated reference.")
g("radial_layout", "even", note="360/n spacing.")
g("radial_layout", "pair90",
  note="Two radials 90 deg apart (n = 2 only; other counts skipped and logged): what a site that will not allow "
       "180 deg forces (code review F10c, 2026-10-04).")
g("feedpoint_height_ft", 1, units="ft", note="Mandate 5c (2026-11-14): the lowest feed the owner uses. Radial tips stay at 0.5 ft or above.")
g("feedpoint_height_ft", 2, units="ft", note="Mandate 5c.")
g("feedpoint_height_ft", 3, units="ft")
g("feedpoint_height_ft", 4, units="ft", note="Mandate 5c: fills the 3 to 5 ft gap, where interpolation missed 0.25 dB.")
g("feedpoint_height_ft", 5, units="ft", note="The station as built.")
g("feedpoint_height_ft", 6, units="ft", note="Mandate 5c: fills the 5 to 8 ft gap.")
g("feedpoint_height_ft", 8, units="ft", note="ARRL's 8 ft tip-safety height (§8.3).")
g("feedpoint_height_ft", 10, units="ft", note="Code review F10b: 8 ft won at the grid edge; is a taller support worth it?")
g("feedpoint_height_ft", 12, units="ft", note="Code review F10b.")
g("feedpoint_height_ft", 16, en="N", applies="unloaded", units="ft",
  note="HEIGHT BRACKET (round 2, N10): 12 ft was still the grid edge. Three radials, flat, 1.00 x sym, unloaded "
       "bands only (Station 'height_bracket_ft'). Modelled, uncalibrated above 4 ft (C7); not a build recommendation.")
g("feedpoint_height_ft", 20, en="N", applies="unloaded", units="ft", note="Height bracket, as 16 ft. Mandate 5c: 12 ft is the highest feed the owner uses; 16 and 20 ft are no longer run.")
g("radial_tip_height_ft", 2, units="ft", note="0.03 lambda on 20 m: the §6.7 bare minimum. High-voltage ends: insulate.")
g("radial_tip_height_ft", 3, units="ft")
g("radial_tip_height_ft", 4, units="ft")
g("radial_tip_height_ft", 5, units="ft")
g("radial_tip_height_ft", 8, units="ft", note="Added with the 10/12 ft feeds (F10b). 45 deg drop rule still applies.")
g("radial_tip_height_ft", 10, units="ft", note="Added with the 12 ft feed (F10b).")
g("radial_tip_height_ft", "flat", units="ft", note="Tips at feedpoint height. Always generated.")
g("max_slope_deg", 45, units="deg",
  note="Constraint: drop (feed - tip) must be < radial length x sin 45. Skipped combinations are logged (review F8).")
# Radial length, per band class (review F6). 'sym' = the symmetric (whip = radial)
# resonant length for this geometry and wire, solved by the runner.
g("radial_length", "0.85 x sym", applies="unloaded",
  note="Short radials. Subset: flat and 2 ft tips, at EVERY feed height (code review F10d; was 5 ft only).")
g("radial_length", "0.925 x sym", applies="unloaded", note="Mandate 5c: three lengths missed every tolerance. Subset as for 0.85.")
g("radial_length", "1.00 x sym", applies="unloaded", note="Resonant (the cut chart's basis, insulated wire).")
g("radial_length", "1.075 x sym", applies="unloaded", note="Mandate 5c. Subset as for 0.85.")
g("radial_length", "1.15 x sym", applies="unloaded", note="Long radials. Subset as for 0.85.")
g("radial_length", "16 ft", applies="loaded", units="ft", note="Mandate 5c: the loaded bands' radial length from 16 to 50 ft. Not with one radial on 80 m (the coil cannot resonate it).")
g("radial_length", "20 ft", applies="loaded", units="ft", note="Mandate 5c. Not with one radial on 80 m.")
g("radial_length", "24.25 ft (stack)", applies="loaded", units="ft", note="The segment stack (chart [^3]).")
g("radial_length", "28 ft", applies="loaded", units="ft", note="Mandate 5c.")
g("radial_length", "32 ft", applies="loaded", units="ft", note="Mandate 5c.")
g("radial_length", "35 ft", applies="loaded", units="ft", note="N6LF's T4 radial length.")
g("radial_length", "38 ft", applies="loaded", units="ft", note="Mandate 5c.")
g("radial_length", "42 ft", applies="loaded", units="ft", note="Mandate 5c.")
g("radial_length", "46 ft", applies="loaded", units="ft", note="Mandate 5c.")
g("radial_length", "50 ft", applies="loaded", units="ft", note="4 x 50 ft beat the stack by 1.0 dB on 80 m (review E4).")
g("radial_length", "1.00 x sym (lambda/4)", applies="loaded", units="ft",
  note="Loaded bands with n = 4 only (69 ft on 80 m). 'Resonant' is not automatically best (review E4).")
g("radial_wire", "UL1015 18 AWG PVC (b/a 2.29, eps_r 3.5)",
  note="OWNER'S WIRE: UL 1015, 16-strand 18 AWG, PVC 0.031 in, OD 0.110 in. W4RNL distributed-L model "
       "(NEC LD type 2); ARRL Vol 1 5.4.1: accuracy 'has not been established'. ~3.5% shorter than bare.")
g("radial_wire_eps_r", 3.0, applies="20 m,40 m",
  note="Sensitivity rows: PVC eps_r bracket (review change 12). Owner decision 2026-10-04: run only on the "
       "0.85/1.15 x sym subset (loaded bands: feed 5 ft, flat or 2 ft tips).")
g("radial_wire_eps_r", 4.5, applies="20 m,40 m", note="")
g("radial_wire", "#18 bare", en="N", note="Chart reference only.")
g("whip_model", "stepped_20_6mm_14sec",
  note="Owner-measured 20 mm base, 6 mm top; 14 sections (Chameleon SS25); linear steps assumed. "
       "Every geometry gets an AGT pass; scores are AGT-corrected (review F1).")
g("whip_model", "thin_18awg", en="N", note="Validation subset only.")
g("whip_collapse_order", "from_top",
  note="Thick sections stay out (stiffer, slightly lower loss). Owner default accepted 2026-10-03.")
g("whip_max_ft", 25, units="ft", note="SS25 fully extended.")
g("whip_mode", "lambda/4 (resonant)", note="Default on every unloaded band.")
g("whip_mode", "5/8 lambda + base L", applies="12 m,10 m,6 m",
  note="+0.9 to +1.4 dB at 5-20 deg (review E5); needs ~0.6-1.75 uH at the FEED. CONFIRMED by the owner 2026-10-04: "
       "the JPC-350 sits at the feedpoint as a base coil on 10 m and 6 m; 12 m uses the same hardware. Scored with the "
       "coil at the base. CONDITIONAL (code review F4): the coil is unmeasured above 10 MHz and self-resonates at "
       "~16-23 MHz; its Q at 25-50 MHz is the 25/47/100 bracket by assumption. Where 0.625 lambda would need less "
       "than 0.6 uH (6 m), the whip is shortened until the coil at its minimum resonates it (F5).")
g("whip_mode", "3/4 lambda (resonant)", applies="6 m", note="1.1:1 and +3.8 dBi at 20-45 deg on 6 m (review E5).")
g("loading", "MO-3 + JPC-350 at its top, whip full 25 ft", applies="loaded",
  note="MO-3 0.500 in x 54 in (DXE listing); coil 4.5 in long (vendor). Coil as an LD card with R = X/Q. If the "
       "antenna is inductive even at 0.6 uH (long radials on 40 m), the coil sits at 0.6 uH and the whip is shortened "
       "(owner decision 2026-10-04).")
g("loading", "JPC-350 at the feedpoint (no MO-3), whip full 25 ft", applies="loaded",
  note="Base loading, carrying less (code review F10a). Coil as a series element at the feed, R = X/Q, Q scenarios "
       "25/47/100 applied post-NEC; its 4.5 in length is ignored. Whip shortened if the coil's 0.6 uH is too much.")
g("coil_L_range_uH", "0.6-49.2", applies="loaded", units="uH",
  note="MEASURED (owner NanoVNA). Solver rejects L outside this range.")
g("coil_self_C_pF", 1.0, applies="loaded", units="pF", note="MEASURED fit; ~1% effect at 80-40 m settings.")
g("coil_Q", 25, en="N", applies="loaded",
  note="Pessimistic floor: owner's NanoVNA via thin sparse-braid leads (leads read as coil loss).")
g("coil_Q", 47, applies="loaded",
  note="CENTRAL CASE. KA7OEI NanoVNA, stock stainless JPC-7/12 coil, ~22 uH, 6.6 MHz: Qu 47; owner's coil is the "
       "same non-magnetic stainless.")
g("coil_Q", 100, en="N", applies="loaded", note="Optimistic bound. Mandate 5c: Q 25 and 100 are no longer modelled on the MO-3 rows; the Q 47 row gives them by rule (docs/audit/scripts/rerun-proposal/qrule.txt). Post-NEC base coils are still scored at 25 / 47 / 100.")
g("coil_solver", "scan then bisect", applies="loaded",
  note="Bisect only a -X -> +X crossing with |R| < 500 ohm; plain bisection finds the coil-whip parallel resonance "
       "(review E4).")
g("whip_solve", "resonance_X0", note="Whip (or coil) for X = 0 at the operating frequency, on AGT-corrected R.")
g("whip_solve", "min_SWR", note="Whip (or coil) for lowest SWR at the radio.")
for pct in (-2, -1, -0.5, 0.5, 1, 2):
    g("whip_offset_pct", pct, units="%", note="Sensitivity only (kHz per %, SWR per %); not an operating point."
      if pct == -2 else "")
g("soil", "good 0.03/20", units="S/m / eps_r", note="Site variable. Results reported per soil.")
g("soil", "mid 0.01225/16.1", units="S/m / eps_r", note="Mandate 5c: the geometric midpoint of average and good (docs/audit/2026-11-14-soil-pilot.md).")
g("soil", "avg 0.005/13", units="S/m / eps_r")
g("soil", "poor 0.001/5", units="S/m / eps_r", note="Dry, sandy, rocky.")
g("freq_sweep_points", 11, note="Across the segment at the tuned whip: SWR bandwidth.")

STATION = [
    # variable, value, enabled, units, notes
    ("tx_power_W", 100, "Y", "W", "Scores are relative; power sets absolute numbers and the 60 m cap check."),
    ("radio_atu_range", 3.0, "Y", ":1", "Default per owner (typical internal ATU). Alternative 10 for wide-range ATUs."),
    ("match_class", "direct / internal ATU / feedpoint match", "Y", "",
     "Every row is scored; the class records what it takes to load it (review F2). No row is dropped for SWR."),
    ("atu_model", "L-network from Z at the radio", "Y", "",
     "Loss computed per row (review F11). Hallas's 0.11 dB is a TLW-computed external L-network on one load, "
     "not a measurement of an internal ATU."),
    ("atu_inductor_Qu", 50, "Y", "", "Assumption for the internal ATU's inductor."),
    ("feed_match_loss_dB", 0.2, "N", "dB", "SUPERSEDED 2026-10-04 (code review F7): the feedpoint network's loss is now "
     "COMPUTED as an L-network at the feed from Z, inductor Qu = atu_inductor_Qu, and the network counts as an item "
     "to carry. Was a flat 0.2 dB assumption."),
    ("radio_foldback", "none", "Y", "", "Default per owner."),
    ("coax_type", "RG-400", "Y", "", "Per owner. Also the K9YC choke cable (13 t on #31 2.4 in, >= 5 kOhm 80-20 m)."),
    ("coax_length_ft", 25, "Y", "ft",
     "Round 2 (N6): wired into the NEC model (the shield's length) AND the loss scoring AND the cache key; changing "
     "it re-runs NEC. 66 ft is a sensitivity in choke_check."),
    ("coax_radio_end", "ground", "Y", "",
     "Round 2 (N2): the shield's radio end is connected to the soil (K9YC's NEC modelling advice) in every grid row. "
     "'open' (to ground through a 100 kOhm probe, which gives the radio-end voltage) is a sensitivity in choke_check."),
    ("height_bracket_ft", "16, 20", "Y", "ft",
     "Feed heights run only as a bracket: three radials, flat, 1.00 x sym, unloaded bands (round 2, N10)."),
    ("coax_attenuation", "0.37 * sqrt(f_MHz) dB/100 ft", "Y", "dB/100 ft",
     "EXTRAPOLATED from 50-200 MHz data (research/sources/datasheets/awc-rg400-m17-128.pdf and web pages). "
     "Replace when an HF datasheet is found (review F12)."),
    ("extra_loss_model", "Maxwell Eq 6-1 (tools/coax_loss.py)", "Y", "", "Already verified in the package."),
    ("choke", "K9YC series R_S (spreadsheet), coax shield IN the NEC model", "Y", "",
     "Code review F3 and round 2: every grid row models the RG-400 shield (coax_length_ft: 0.3 m out from the feed "
     "along the bisector of the largest radial gap, down the support to 0.5 ft, along the ground at 0.5 ft, then to "
     "the soil at the radio end -- coax_radio_end) with the choke as a series impedance at the feed. The choke is "
     "R_S + jX_S: R_S from K9YC's spreadsheet 'RG400 on a Single 2.4-in o.d. #31 Toroid' "
     "(research/sources/k9yc-chokes-2r4in-rg400.csv): the 16-turn row on 80 m, the 13-turn row above (mandate 5a); "
     "6 m is beyond the spreadsheet (500 ohm ASSUMED). X_S = -Q(f/f0 - f0/f) R_S (parallel-resonance shape; f0 from "
     "the rows, Q ASSUMED)."),
    ("choke_R_S", "K9YC spreadsheet, RG-400 on #31 2.4 in: 16 t on 80 m, 13 t above", "Y", "ohm",
     "Central case for EVERY grid row. Bracketed at R_S 1 and 2 kOhm, no choke and ideal in choke_check."),
    ("choke_f0_MHz", "11 (13 t), 3.5 (16 t)", "Y", "MHz",
     "Where each spreadsheet row's R_S peaks (parabola through its three highest points); the reactance is zero there, "
     "inductive below, capacitive above. Until revision 4: 7 MHz, ASSUMED."),
    ("choke_Q", 0.4, "Y", "", "Reactive-part shape only (ASSUMED). The spreadsheet rows imply 0.13-0.6 (13 t) and 0.7-1.5 "
     "(16 t). Sensitivity: docs/audit/2026-11-14-builder-revision-4.md section 3."),
    ("choke_check", "R_S 1000 / 2000 ohm, no choke, ideal; coax 25 and 66 ft; radio end ground and open", "Y", "",
     "Sensitivity subset (sweep/choke_check.py; config kind 'choke_check'): every radial length on 80/60/40 m (MO-3 and "
     "base loading), 20/17/15/10 m at 1.00 x sym; n = 2, 3 and 4; feed 5, 8 and 12 ft flat; three soils; Q 47. Stores "
     "choke dissipation and common-mode current/voltage at 100 W."),
]

SCORING = [
    ("agt_tolerance_dB", 1.0, "Y", "dB",
     "|10 log AGT| > 1.0 dB triggers a uniform-6 mm-whip cross-check (unloaded) or excludes the row (code review F6, "
     "round 2: was linear 0.25 = -1.25/+0.97 dB). Rows whose lumped losses exceed the input power fail the energy check "
     "and are excluded too (round 2, N4)."),
    ("agt_correction", "G - 10 log AGT; R x AGT for SWR", "Y", "", "Applied to every geometry (review F1)."),
    ("elevation_step_deg", 1, "Y", "deg", "1 deg steps (review F9). Azimuth 5 deg."),
    ("window_average", "linear power", "Y", "", "Windows averaged in power, then converted to dB."),
    ("dx_window_deg", "5-20", "Y", "deg", ""),
    ("regional_window_deg", "20-45", "Y", "deg", ""),
    ("nvis_window_deg", "60-90", "Y", "deg",
     "80/60/40 m only. Reported plainly: a vertical has a zenith null (ARRL Vol 2 §14.2)."),
    ("azimuth_columns", "worst / mean / aimed", "Y", "",
     "'aimed' is the BEST azimuth of the window (code review F16): toward the radial for one radial at low angles, "
     "not necessarily at NVIS angles."),
    ("score", "P_radio x eta_coax(SWR) x eta_ATU x G_corrected(window)", "Y", "",
     "G from one NEC model over real soil already includes ground loss; nothing is added to it (recurring-mistakes #6)."),
    ("sky_wave_fraction", "integral G dOmega / 4 pi, AGT-corrected", "Y", "",
     "Labelled 'sky-wave fraction, not efficiency'. Not used for ranking (review F10)."),
    ("tie_threshold_dB", 0.5, "Y", "dB", "Within 0.5 dB of the best: tied; rank ties by practicality."),
    ("marginal_threshold_dB", 1.0, "Y", "dB", "0.5-1 dB marginal; > 1 dB real only if the sign holds on all soils and the Q bracket."),
    ("display_decimals_dB", 1, "Y", "", "Owner-facing output; full precision stays in the database."),
    ("bandwidth", "SWR < 2:1 span at tuned whip", "Y", "kHz",
     "Reported (export Full/Summary) as the part of the band segment under 2:1 at the feed, from the 11-point sweep."),
]

CALIBRATION = [
    ("C1", "N6LF QEX 3/12 Fig 5 low dipole", "resonant half-length vs height and soil",
     "MODELLED (NEC-4D)", "In the gate (radial_flat.py --validate): worst 0.4%."),
    ("C2", "Owner analyser: SS25 at 17 ft 7 in over two 16 ft 9.5 in UL 1015 radials flat at 5 ft",
     "f at X = 0, R, 2:1 edges; one radial; coax moved", "MEASURED (OPTIONAL, pending)",
     "Not a gate. Frequency checks the SUM of the whip and insulated-wire length errors only; R and the coax-moved "
     "check are the gross-error test of the owner's own hardware (loss, common mode). Predictions in results.sqlite."),
    ("C3", "N6LF QEX 3/2009 Pt 2 T1: 4 x 33 ft radials at 6 / 12 / 48 in; T4 cfg 1 flat at 48 in",
     "feed Z (e.g. T4 cfg 1: 39 + j6.3)", "MEASURED", "Tolerance R +/-10% (the measurement's own repeatability)."),
    ("C4", "N6LF QEX 3/2009 Pt 3 T4: cfg 2 (straight slope) - cfg 1 (-0.47 dB); cfg 3 (gullwing) - cfg 1 "
     "(-0.65 dB); cfg 4 - cfg 1 (-0.36 dB)", "relative |S21| / gain at 8 deg", "MEASURED",
     "Tolerance +/-0.15 dB. Cfg 1 and cfg 4 go in the gate. Raw and AGT-corrected both recorded (code review F2)."),
    ("C6", "N6LF QEX 3/2009 Pt 3: 8 vs 4 elevated radials in configuration 1 ('about +0.2 dB', earlier experiment)",
     "relative |S21|", "MEASURED", "Calibrates the radial-count lever (code review F13). Tolerance +/-0.15 dB."),
    ("C7", "N6LF QEX 3/2009 Pt 3 Fig 2: 4 radials + base at 6 / 12 / 48 in ('read by eye: 5.0 / 5.2 / 5.9 dB')",
     "relative |S21|", "MEASURED (figure)", "Calibrates the height lever near the ground (F13). +/-0.15 dB plus "
     "the +/-0.1 dB figure reading."),
    ("C5", "JPC-350 coil (owner NanoVNA; KA7OEI for the sibling coil)", "L 0.6-49.2 uH; C_self ~1 pF; Q",
     "MEASURED (Q partial)", "Q bracket 25 / 47 / 100, central 47. 80 m conclusions reported at all three."),
]


def sheet(wb, title, header, rows, widths, flag_col=None):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill = HEAD, HEADFILL
    for r in rows:
        ws.append(list(r))
        if flag_col is not None and r[flag_col] == "N":
            for c in ws[ws.max_row]:
                c.fill = OFF
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    return ws


def applies(row_applies, band, loaded):
    if row_applies == "all":
        return True
    if row_applies == "loaded":
        return loaded
    if row_applies == "unloaded":
        return not loaded
    return band in [s.strip() for s in row_applies.split(",")]


def run_plan_rows():
    """Configurations per band and mode from the runner's own expansion (constraints applied;
    'sym' approximated as 0.245 lambda here, which matters only to the 45 deg drop rule).

    This is an ESTIMATE and is labelled so. The runner expands with the NEC-solved symmetric lengths,
    which differ from 0.245 lambda per band and radial count; round 2 planned 41,025 here and ran
    41,094 (+69: fewer 10/15/17 m sloped combinations fail 'drop < L sin 45')."""
    import tempfile
    sys.path.insert(0, HERE)
    import options as O
    tmp = os.path.join(tempfile.mkdtemp(), "o.xlsx")
    _write(tmp, with_runplan=False)
    opts = O.read(tmp)
    cfgs, _ = O.expand(opts, lambda b, n: 0.245 * 983.571 / float(b["freq_mhz"]))
    from collections import Counter
    c = Counter((x["band"], x["mode"], x["f_mhz"]) for x in cfgs)
    rows = [(b, m, f, n) for (b, m, f), n in c.items()]
    rows.append(("TOTAL", "", "", sum(c.values())))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if os.path.exists(OUT) and not a.force:
        sys.exit(f"{OUT} exists and is the source of truth now; use --force to overwrite your edits.")
    _write(OUT)
    print(f"wrote {OUT}")
    print("configurations:", run_plan_rows()[-1][3])


def _write(path, with_runplan=True):
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for line in [
        "Portable vertical modelling sweep -- input workbook (revision 3, 2026-10-04: owner decisions and code review F1-F17)",
        "",
        "Edit `enabled` (Y/N) and values. Do not rename sheets or headers.",
        "Bands: one row per band and mode; freq_mhz is the model frequency (segment midpoint); erp_cap_W where the rules cap ERP.",
        "Geometry: one row per option value; `applies_to` = all | loaded | unloaded | comma list of bands.",
        "The runner takes every enabled combination that applies, applies the constraints (tip <= feed; drop < L sin 45;",
        "  lambda/4 radials on loaded bands only with 4 radials; 0.85/1.15 x sym only with flat or 2 ft tips; pair90 only",
        "  with 2 radials; eps_r 3.0/4.5 only on the 0.85/1.15 subset), logs what it skips. Every ENABLED row is read or",
        "  checked by the code at load time; an unimplemented enabled row is reported (sweep/options.py audit_rows).",
        "  logs what it skips, and stores raw NEC results in sweep/results.sqlite.",
        "Station and Scoring rows re-score from the database without new NEC runs.",
        "Plan: sweep/PLAN.md. Review: docs/audit/2026-10-03-sweep-plan-review.md.",
        "Generated by sweep/build_options.py; after creation THIS WORKBOOK is the source of truth.",
    ]:
        ws.append([line])
    ws.column_dimensions["A"].width = 120
    sheet(wb, "Bands", ["band", "mode", "seg_lo_mhz", "seg_hi_mhz", "freq_mhz", "loaded", "in_scope",
                        "erp_cap_W", "notes"], BANDS, [7, 20, 11, 11, 10, 8, 9, 10, 90], flag_col=6)
    sheet(wb, "Geometry", ["variable", "value", "enabled", "applies_to", "units", "notes"], G,
          [22, 40, 9, 14, 11, 90], flag_col=2)
    sheet(wb, "Station", ["variable", "value", "enabled", "units", "notes"], STATION,
          [22, 44, 9, 12, 90], flag_col=2)
    sheet(wb, "Scoring", ["variable", "value", "enabled", "units", "notes"], SCORING,
          [22, 52, 9, 10, 90])
    sheet(wb, "Calibration", ["id", "reference", "quantity", "kind", "notes"], CALIBRATION,
          [5, 62, 36, 20, 70])
    if with_runplan:
        sheet(wb, "RunPlan", ["band", "mode", "freq_mhz",
                              "configurations, ESTIMATE (options.expand with sym = 0.245 lambda; the runner "
                              "uses the NEC-solved sym, which moves the 45 deg drop rule: see results.xlsx)"],
              run_plan_rows(), [7, 20, 10, 36])
    wb.save(path)


if __name__ == "__main__":
    main()
