#!/usr/bin/env python3
"""Read sweep/options.xlsx and expand it into NEC configurations.

The workbook is the source of truth (sweep/build_options.py documents its
columns). Product axes are the Geometry rows whose `variable` is in AXES; every
enabled row that `applies_to` the band contributes a value. Everything else on
the Geometry sheet is a setting. Constraints (PLAN 'Constraints') are applied
here, and EVERY dropped combination is returned with its reason.

Decisions taken where the workbook is silent (stated in the pilot report):
  * 'sym' is solved ONCE per (band, radial count) for the owner's wire at the
    station geometry (5 ft, flat, average soil). That is the wire the owner cuts;
    sloped, re-heighted and other-soil rows use the same physical length and the
    whip re-tunes (as slope_match.py did). eps_r sensitivity rows keep the
    eps_r 3.5 cut and change only the insulation model.
  * 'lambda/4' on loaded bands is the free-space quarter wave 983.57/4f.
  * whip_solve (X = 0, min SWR) gives two OPERATING POINTS per configuration,
    not two configurations.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OPTIONS = os.path.join(HERE, "options.xlsx")
LAMBDA_FT = 983.571

AXES = ("radial_count", "radial_layout", "feedpoint_height_ft", "radial_tip_height_ft", "radial_length",
        "radial_wire_eps_r", "whip_mode", "loading", "coil_Q", "soil")
BASE_EPS_R = 3.5


def _rows(ws):
    it = ws.iter_rows(values_only=True)
    head = [h for h in next(it)]
    for r in it:
        if r and r[0] is not None:
            yield dict(zip(head, r))


def read(path=OPTIONS):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    bands = [r for r in _rows(wb["Bands"])]
    geom = [r for r in _rows(wb["Geometry"])]
    station = {r["variable"]: r["value"] for r in _rows(wb["Station"]) if r["enabled"] == "Y"}
    scoring = {r["variable"]: r["value"] for r in _rows(wb["Scoring"]) if r["enabled"] == "Y"}
    calib = [r for r in _rows(wb["Calibration"])]
    opts = {"bands": bands, "geometry": geom, "station": station, "scoring": scoring,
            "calibration": calib}
    opts["not_implemented"] = audit_rows(opts)
    for msg in opts["not_implemented"]:
        print(f"WARNING options.xlsx: {msg}", file=sys.stderr)
    return opts


# ------------------------------------------------------------------ review F8
# Every ENABLED workbook row is either READ by the code, or CHECKED against the engine
# constant that implements it (a contradiction raises), or reported as NOT IMPLEMENTED.
def _num_range(v):
    a, b = str(v).split("-")
    return (float(a), float(b))


def _checks():
    import models as M
    return {
        "Geometry": {
            "read": {"radial_count", "radial_layout", "feedpoint_height_ft", "radial_tip_height_ft", "radial_length",
                     "radial_wire_eps_r", "whip_mode", "loading", "coil_Q", "soil", "max_slope_deg",
                     "whip_offset_pct"},
            "check": {

                "radial_wire": lambda v: str(v).startswith("UL1015") and "b/a 2.29" in v and "eps_r 3.5" in v
                and abs(M.UL1015[0] - 2.29) < 0.005 and M.UL1015[1] == 3.5,
                "whip_model": lambda v: v == "stepped_20_6mm_14sec" and M.WHIP_NSEC == 14
                and M.WHIP_DIA_MM[0] == 20 and M.WHIP_DIA_MM[-1] == 6,
                "whip_collapse_order": lambda v: v == "from_top",
                "whip_max_ft": lambda v: float(v) == M.WHIP_MAX_FT,
                "coil_L_range_uH": lambda v: _num_range(v) == M.COIL_L_RANGE,
                "coil_self_C_pF": lambda v: float(v) == M.COIL_C_PF,
                "coil_solver": lambda v: v == "scan then bisect",
                "whip_solve": lambda v: v in ("resonance_X0", "min_SWR"),
                "freq_sweep_points": lambda v: int(v) == 11,
            }},
        "Station": {
            "read": {"tx_power_W", "radio_atu_range", "atu_inductor_Qu", "coax_length_ft", "coax_attenuation",
                     "choke_R_S", "coax_radio_end", "height_bracket_ft"},
            "check": {
                "match_class": lambda v: "direct" in v and "internal ATU" in v and "feedpoint match" in v,
                "atu_model": lambda v: "L-network" in v,
                "radio_foldback": lambda v: str(v).strip().lower() == "none",
                "coax_type": lambda v: v == "RG-400",
                "extra_loss_model": lambda v: "Maxwell" in v,
                "choke": lambda v: "K9YC" in v and "coax shield IN" in v,
                "choke_f0_MHz": lambda v: str(v) == f"{M.CHOKE_F0[13]:g} (13 t), {M.CHOKE_F0[16]:g} (16 t)",
                "choke_Q": lambda v: float(v) == M.CHOKE_Q,
                "choke_check": lambda v: "1000 / 2000" in v and "ideal" in v and "66" in v,  # choke_check.py
            }},
        "Scoring": {
            "read": {"agt_tolerance_dB", "dx_window_deg", "regional_window_deg", "nvis_window_deg",
                     "tie_threshold_dB", "marginal_threshold_dB", "display_decimals_dB", "sky_wave_fraction",
                     "bandwidth"},
            "check": {
                "agt_correction": lambda v: "10 log AGT" in v,
                "elevation_step_deg": lambda v: float(v) == M.D_TH,
                "window_average": lambda v: v == "linear power",
                "azimuth_columns": lambda v: "worst" in v and "mean" in v and "aimed" in v,
                "score": lambda v: "eta_coax" in v and "G_corrected" in v,
            }},
    }


def audit_rows(opts):
    """Returns 'not implemented' messages; raises ValueError on a contradiction."""
    msgs = []
    C = _checks()
    rows = {"Geometry": [(r["variable"], r["value"]) for r in opts["geometry"] if r["enabled"] == "Y"],
            "Station": list(opts["station"].items()), "Scoring": list(opts["scoring"].items())}
    for sheet, lst in rows.items():
        for var, val in lst:
            if var in C[sheet]["read"]:
                continue
            chk = C[sheet]["check"].get(var)
            if chk is None:
                msgs.append(f"{sheet}/{var} = {val!r} is enabled but NOT IMPLEMENTED by the sweep code")
            elif not chk(val):
                raise ValueError(f"options.xlsx {sheet}/{var} = {val!r} contradicts the engine "
                                 "(sweep/models.py or score.py); change the code or the workbook")
    return msgs


def applies(row_applies, band, loaded):
    row_applies = (row_applies or "all").strip()
    if row_applies == "all":
        return True
    if row_applies == "loaded":
        return loaded
    if row_applies == "unloaded":
        return not loaded
    return band in [s.strip() for s in row_applies.split(",")]


def values(opts, var, band, loaded):
    return [r["value"] for r in opts["geometry"]
            if r["variable"] == var and r["enabled"] == "Y" and applies(r["applies_to"], band, loaded)]


def setting(opts, var, band="20 m", loaded=False):
    v = values(opts, var, band, loaded)
    return v[0] if v else None


def parse_soil(s):
    """'avg 0.005/13' -> ('avg', (0.005, 13.0))"""
    name, rest = s.split()
    sig, er = rest.split("/")
    return name, (float(sig), float(er))


def parse_length(s):
    """-> ('sym', factor) | ('quarter', 1.0) | ('fixed', ft)"""
    s = str(s)
    if "lambda/4" in s:
        return ("quarter", 1.0)
    m = re.match(r"\s*([\d.]+)\s*x\s*sym", s)
    if m:
        return ("sym", float(m.group(1)))
    m = re.match(r"\s*([\d.]+)\s*ft", s)
    if m:
        return ("fixed", float(m.group(1)))
    raise ValueError(f"unparseable radial_length {s!r}")


def whip_mode_key(s):
    s = str(s)
    if s.startswith("5/8"):
        return "5/8"
    if s.startswith("3/4"):
        return "3/4"
    return "1/4"


def loading_key(s):
    return "base" if "no MO-3" in str(s) or "at the feedpoint" in str(s) else "mo3"


def layout_key(s):
    return "pair90" if str(s).startswith("pair90") else "even"


def choke_setting(opts):
    """Station 'choke_R_S': 'K9YC ...' -> 'k9yc' (the tabulated 13-turn choke), 'ideal' -> None,
    a number -> that R_S in ohm."""
    v = opts["station"].get("choke_R_S", "K9YC")
    if v in (None, "", "ideal"):
        return None
    if str(v).upper().startswith("K9YC"):
        return "k9yc"
    return float(v)


def max_slope_deg(opts):
    v = setting(opts, "max_slope_deg")
    return 45.0 if v is None else float(v)


def expand(opts, sym_ft, band_filter=None, mode_filter=None, soil_filter=None):
    """Yield (configs, skipped). sym_ft(band_row, n) -> resonant symmetric length (ft)
    or None. A config is a plain dict of every input value."""
    configs, skipped = [], []
    for b in opts["bands"]:
        band, mode = b["band"], b["mode"]
        if b["in_scope"] != "Y":
            continue
        if band_filter and band not in band_filter:
            continue
        if mode_filter and not any(mode.startswith(m) for m in mode_filter):
            continue
        loaded = b["loaded"] == "Y"
        f = float(b["freq_mhz"])
        V = {ax: values(opts, ax, band, loaded) for ax in AXES}
        eps_list = [BASE_EPS_R] + [float(e) for e in V["radial_wire_eps_r"] if float(e) != BASE_EPS_R]
        q_list = [float(q) for q in V["coil_Q"]] if loaded else [None]
        soils = [parse_soil(s) for s in V["soil"]]
        if soil_filter:
            soils = [s for s in soils if s[0] in soil_filter]
        slope = max_slope_deg(opts)
        choke_r = choke_setting(opts)
        coax_ft = float(opts["station"].get("coax_length_ft", 25))
        radio_end = str(opts["station"].get("coax_radio_end", "ground")).split()[0]
        bracket = [float(x) for x in str(opts["station"].get("height_bracket_ft", "") or "").replace(",", " ").split()]
        import math
        for n in [int(x) for x in V["radial_count"]]:
            for fh in [float(x) for x in V["feedpoint_height_ft"]]:
                for tip in V["radial_tip_height_ft"]:
                    flat = str(tip) == "flat"
                    tipv = None if flat else float(tip)
                    base = dict(band=band, mode=mode, n=n, feed_ft=fh, tip=str(tip))
                    if fh in bracket and (not flat or n != 3 or loaded):
                        # round 2 (N10): 16/20 ft are a height BRACKET, three radials flat, unloaded bands
                        skipped.append({**base, "reason": "height bracket: 3 radials, flat, unloaded bands only"})
                        continue
                    if not flat and tipv > fh:
                        skipped.append({**base, "reason": "tip above feedpoint"})
                        continue
                    if not flat and tipv == fh:
                        skipped.append({**base, "reason": "tip at feed height duplicates 'flat'"})
                        continue
                    if not flat and tipv < 0.5:
                        skipped.append({**base, "reason": "wire below 0.5 ft (outside Fig 5 validation)"})
                        continue
                    for rl in V["radial_length"]:
                        kind, val = parse_length(rl)
                        b2 = {**base, "radial_length": str(rl)}
                        if fh in bracket and not (kind == "sym" and val == 1.0):
                            skipped.append({**b2, "reason": "height bracket: 1.00 x sym only"})
                            continue
                        if kind == "quarter":
                            if n != 4:
                                skipped.append({**b2, "reason": "lambda/4 radials on loaded bands only with 4 radials"})
                                continue
                            L = LAMBDA_FT / 4 / f
                        elif kind == "sym":
                            if val != 1.0 and not (flat or tipv == 2.0):
                                skipped.append({**b2, "reason": "0.85/1.15 x sym only with flat or 2 ft tips"})
                                continue
                            s = sym_ft(b, n)
                            if s is None:
                                skipped.append({**b2, "reason": "symmetric resonance not found"})
                                continue
                            L = val * s
                        else:
                            L = val
                            if band == "80 m" and n == 1 and val < 24.0:
                                # mandate 5c: one 16 or 20 ft radial on 80 m needs more than the coil's 49.2 uH
                                skipped.append({**b2, "reason": "80 m, one radial shorter than 24 ft: beyond the coil's range"})
                                continue
                        if not flat and not (fh - tipv < L * math.sin(math.radians(slope))):
                            skipped.append({**b2, "radial_ft": round(L, 3),
                                            "reason": f"drop {fh - tipv:g} ft not < radial x sin {slope:g} "
                                                      f"({L * math.sin(math.radians(slope)):.2f} ft)"})
                            continue
                        lays = [layout_key(x) for x in V["radial_layout"]] or ["even"]
                        lds = [loading_key(x) for x in V["loading"]] if loaded else [None]
                        for lay in lays:
                          if fh in bracket and lay != "even":
                              continue
                          if lay == "pair90" and n != 2:
                              skipped.append({**b2, "reason": "pair90 layout only with 2 radials"})
                              continue
                          for ld in lds:
                           for wm in V["whip_mode"]:
                            wk = whip_mode_key(wm)
                            for er in eps_list:
                                # Owner decision 2026-10-04: eps_r sensitivity rows only on the
                                # 0.85/1.15 x sym subset (unloaded). Loaded bands have no sym
                                # factors, so there the same geometric subset is used: feed 5 ft,
                                # flat or 2 ft tips.
                                if er != BASE_EPS_R:
                                    if kind == "sym" and val == 1.0:
                                        continue
                                    if kind != "sym" and not (fh == 5.0 and (flat or tipv == 2.0)):
                                        continue
                                for q in (q_list if ld != "base" else [None]):
                                    for sname, soil in soils:
                                        configs.append(dict(
                                            band=band, mode=mode, f_mhz=f, loaded=loaded,
                                            seg_lo=float(b["seg_lo_mhz"]), seg_hi=float(b["seg_hi_mhz"]),
                                            erp_cap_W=b.get("erp_cap_W"),
                                            n=n, feed_ft=fh, tip_ft=tipv, radial_length=str(rl),
                                            radial_kind=kind, radial_factor=val, radial_ft=L,
                                            whip_mode=wk, eps_r=er, coil_Q=q, layout=lay, loading=ld,
                                            choke_ohm=choke_r, coax_ft=coax_ft, radio_end=radio_end,
                                            kind="grid",
                                            soil_name=sname, soil=list(soil)))
    return configs, skipped
