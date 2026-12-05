#!/usr/bin/env python3
"""NEC-2 builder for the owner's end-fed half wave (MyAntennas EFHW-4010-1K-ICAS) and the 17 m
vertical lambda/2 wire, with the coax shield, the counterpoise and the K9YC choke modelled over the
return-path axis R1-R6 (spec docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md, Q-B4).

This module does NOT edit the engine. It imports sweep/models.py's helpers (nseg, choke_z, window,
integrate_pattern, the pattern grid, KERNEL_K, RG400_SHIELD_R, SOILS, the agt_parts constants) and
lays its own wires, so the engine hash of scoring pass 8 (store.CODE_FILES) is untouched.

GEOMETRY (feet in the dataclass, metres inside NEC; MODELLED, ASSUMED where stated)
  Radiator: 63 ft (vendor "~63 feet") of #16 AWG (vendor: "Stealth #16 AWG XLPE"), modelled INSULATED (lead decision
  D1, 2026-10-19) at the #16 conductor radius 0.0254 in with the sweep's LD 2 insulation model, OD 0.090 in and eps_r
  2.3 ASSUMED (the XLPE's dimensions are not stated in the sources
  here; `insul` adds the sweep's LD 2 distributed-inductance model for a sensitivity run). The wire
  leaves the feed along +x. Shapes (feed F at the transformer):
    sloper_low   F at feed_ft (5), straight up to the far end at end_ft (= apex 25/29/30)
    sloper_high  F at feed_ft (25-30, the support), straight down to end_ft (5/10)
    invL         vertical from feed_ft to top_ft (29), then the rest horizontal (end_ft = top_ft) or
                 drooping to end_ft (15) at the tie-off
    invV         two legs of wire_ft/2 (31.5 ft): up to the apex top_ft (29), down to end_ft (0.5/5/10)
    horiz        F and far end at feed_ft (25; low case 10)
    vert         the 17 m lambda/2 wire, vertical from feed_ft (3) up; its length is wire_ft
  The 4010's 20/15/10 m rows are the same wire on its harmonics, not re-cut.
  Counterpoise (R1-R3): cp_ft of #16 wire (revised decision (f): the shield-radius variant only as the RES-RETURN
  rows' numerical companion; pilot report Rv.6), insulated as the radiator, from the return node J along
  azimuth cp_az_deg (180: away from the radiator). 'ground': drops vertically to 0.5 ft, then runs at
  0.5 ft; 'hang': a straight wire from J whose end is at 0.5 ft. A counterpoise shorter than the drop
  hangs vertically and ends above 0.5 ft (flag CP-SHORT).
  Coax shield: RG-400's outer surface (0.0975 in radius, the sweep's), from J along coax_az_deg
  (270: perpendicular to the radiator; ASSUMED route): the engine's rule-v3 stub (0.75 m at feed
  height, an odd number >= 5 of equal segments), a vertical drop to 0.5 ft, a run at 0.5 ft, and the
  radio end grounded through a 0.5 ft drop at the thin-wire floor (the engine's end_seg 'floor');
  radio_end='open' ends the run at 0.5 ft (for tools/flux_partition.py, which refuses wires that
  reach the soil). coax_ft is the TOTAL shield length; where it cannot reach the ground with 1 m to
  spare (feeds above about 12 ft at 15 ft of coax), the run along the ground is coax_ft instead and
  the row is flagged COAX-SHORT and the shield hangs down the support and ends in the air at coax_ft (B1, 2026-10-19:
  the earlier COAX-EXT substitution of a ground run made the coax axis non-monotonic); a length that would end
  within MIN_RUN_M of the ground run is refused.

THE FEED. An open wire end cannot take a source, so the source sits between the radiator's end and
the return node J where the shield (and the counterpoise) meet, as the transformer does:
  P1  the 1 V source on the radiator's first segment, which touches J;
  P1 and P3 carry the source on a fixed gap_m (5 cm, ASSUMED) segment with 2:1-graded neighbours at every grid (D3).
  P2  the source on a separate 0.15 m "box" lead (ONE segment at every grid) of the radiator's radius from J to the radiator's
      start, perpendicular to it (+y): the radiator moves 0.15 m (a geometry change as well);
  P3  the same geometry as P1, the source on the radiator's SECOND segment (one segment out from J).
The two are compared in the pilot (report section 2). The transformer is not modelled: Z_feed is the
antenna side; its loss (<= 0.6 dB VENDOR) is a separate bracketed budget term.

RETURN-PATH AXIS (spec Q-B4)
  R1 counterpoise + choke at the box   R2 counterpoise + choke choke_at_ft down the line
  R3 counterpoise, no choke            R4 shield only (vendor set-up)
  R5 shield only, choke at the box     R6 shield only, choke choke_at_ft (5/10/20) down the line
  Choke: models.choke_z: 'k9yc' (the 13-turn RG-400 #31 choke, R_S 4.8-5.0 kOhm 40-15 m, 3.5 kOhm
  10 m ASSUMED, X from the parallel-resonance model), a number = that R_S at every band (1/2/5 kOhm
  brackets), 'ideal' = 1 MOhm resistive with the shield kept, or 'cut' (diagnostic). At the box the choke is
  the centre segment of the v3 stub (0.375 m from J). Down the line it is placed by place_choke(): its
  own one-segment wire, centred at choke_at_ft of shield arclength, on a straight run, with >= 2
  segments of the same run on each side whose length is within 10 % of its own (rule v3's
  constraints: never beside a bend, a junction, a radius step or a length step). A position that
  cannot satisfy them raises PlacementError; nothing is moved silently.

SEGMENTATION: segrule's (= the engine's) nseg at seg_ft, every wire floored at KERNEL_K x its radius.

AGT: the twin is the same wires over perfect ground with the choke's REAL impedance and its booked
dissipation added back; with a lossy choke, two more twins (R x 4, x 16) give the line T(c) and the AGT
applied is T at the row's own shield share where the line is linear (models.agt_parts' rule and
constants, re-implemented here for this builder).

UNITS of the outputs: ohms; dBi over the stated soil; A and V RMS at 100 W delivered to the antenna
side (NEC's P_in x AGT), W at 100 W. NEC's phasors are PEAK (P_in = 1/2 Re(V I*)).
"""
import math
import time
from dataclasses import dataclass, replace, asdict

import numpy as np

import models as M
from models import FT, IN, RG400_SHIELD_R, KERNEL_K, nseg

R16 = 0.0508 * IN / 2                  # #16 AWG conductor radius (0.0254 in, 0.645 mm)
WIRE_FT = 63.0
LOW_FT = 0.5                           # lowest wire height in the validated span
BOX_M = 0.15                           # P2: the transformer box lead
STUB_M = M.STUB_RUN_M                  # 0.75 m, rule v3
NEIGHBOUR_TOL = 0.10                   # choke's neighbours within 10 % of its length
CHOKE_CLEAR_M = 0.40                   # a down-the-line choke centre stays >= this from a bend (> 2.5 segments at
                                       # 0.5 ft, the same at every grid); a request inside it is moved, flagged
XLPE = (0.090 / 0.0508, 2.3)           # D1: the vendor's XLPE (OD 0.090 in, eps_r 2.3 ASSUMED: not stated in the sources)
BANDS = {"40 m": 7.0625, "20 m": 14.075, "17 m": 18.089, "15 m": 21.1, "10 m": 28.15,
         # single-band half waves, each its own wire (owner 2026-11-15); the vertical grid's CW centres
         "80 m": 3.55, "60 m": 5.359, "30 m": 10.125, "12 m": 24.91, "6 m": 50.05}
DESIGN_R = 2800.0                      # ~56:1 x 50 ohm (vendor)
IDEAL_CHOKE_OHM = 1e6                  # the "ideal choke" bracket: 1 MOhm resistive WITH the shield in the model
EPS0 = 8.8541878128e-12
GAP_M = 0.05                           # D3: the source segment's fixed physical length, ASSUMED (the vendor page gives no
                                       # terminal spacing); 2:1-graded neighbours; the same at every grid
MIN_RUN_M = 0.5                        # B1: shortest ground run the shield may have; less and the row is COAX-SHORT or refused
V_K = (1.5, 2.0, 3.0, 5.0, 8.0)        # B2: side-path potential, sampled k radii below the wire axis, log-fit to k = 1
AGT_MAX_DB = 1.0                       # B3: the sweep's AGT acceptance (score.py, |AGT| <= 1 dB)
G_RATIO = (0.2, 5.0)                   # B3: twin input conductance / row's: outside it the twin sits on a resonance
V_QS_DIV = 12.0                        # B2: a voltage to soil is reported only where the path is <= lambda / 12 high
RES_RETURN = 2.5                       # B3: (|I_cp| + |I_sh|) / |I_f| above this = a resonant return; budget check owed


class PlacementError(ValueError):
    """The choke cannot be placed under rule v3's constraints at the requested position."""


@dataclass(frozen=True)
class EFHW:
    f_mhz: float
    shape: str = "sloper_low"
    feed_ft: float = 5.0
    top_ft: float = 29.0
    end_ft: float = 29.0
    wire_ft: float = WIRE_FT
    wire_r: float = R16
    insul: tuple = XLPE                # D1 (lead 2026-10-19): insulated as the vendor states; None = bare
    ret: str = "R1"
    cp_ft: float = 13.0
    cp_route: str = "ground"
    cp_r: float = R16                  # revised decision (f), 2026-10-19 (Option A): the real #16 wire by default; only
                                       # rows flagged RES-RETURN get a companion with cp_r = RG400_SHIELD_R (the numerical
                                       # variant that removes the radius step at J); both are reported as the bracket
    cp_insul: tuple = XLPE             # the counterpoise: the same wire, ASSUMED
    choke_rs: object = "k9yc"
    choke_at_ft: float = 10.0          # R2 / R6 only
    coax_ft: float = 25.0
    coax_az_deg: float = 270.0
    cp_az_deg: float = 180.0
    radio_end: str = "ground"
    soil: tuple = M.SOILS["avg"]
    seg_ft: float = 0.5
    feed: str = "P1"
    shield_r: float = RG400_SHIELD_R
    stub_r: float = None               # None = shield_r; else the 0.75 m stub's radius (junction experiment)
    ex_type: int = 0                   # NEC EX type: 0 delta-gap (central), 5 current-slope discontinuity (check)
    gap_m: float = GAP_M               # P1 / P3 source segment length (m); None = one grid segment (pilot 1)
    taper_n: int = 0                   # >0: the radiator's (and counterpoise's) first taper_n segments graded
                                       # geometrically from shield_r down to their own radius (junction fix)

    def __post_init__(self):
        # B4: a counterpoise no longer than its drop hangs vertically whatever the route: one row, not two
        if self.ret in ("R1", "R2", "R3") and self.cp_ft <= self.feed_ft - LOW_FT + 1e-9 and self.cp_route != "vertical":
            object.__setattr__(self, "cp_route", "vertical")

    @property
    def has_cp(self):
        return self.ret in ("R1", "R2", "R3")

    @property
    def choke_where(self):
        """'box', 'line' or None (no choke)."""
        return {"R1": "box", "R5": "box", "R2": "line", "R6": "line"}.get(self.ret)

    def choke_imp(self):
        """Complex series impedance; None for no choke; 'ideal' -> 1 MOhm (shield kept); 'cut' -> the string 'ideal' (open cut)."""
        if self.choke_where is None:
            return None
        if self.choke_rs == "ideal":
            return complex(IDEAL_CHOKE_OHM, 0.0)       # shield kept, choke 1 MOhm (coordinator 2026-10-19)
        if self.choke_rs == "cut":
            return "ideal"                             # shield cut at the choke (NOT the ideal bracket)
        if isinstance(self.choke_rs, tuple) and self.choke_rs[0] == "Z":      # explicit R, X (the twin line)
            return complex(self.choke_rs[1], self.choke_rs[2])
        return M.choke_z(self.f_mhz, self.choke_rs)

    def perfect_lossless(self):
        """The AGT twin: perfect ground; the choke keeps its real impedance (agt adds its loss back)."""
        return replace(self, soil=None)


# ------------------------------------------------------------------ geometry
def _v(*a):
    return np.array(a, dtype=float)


def radiator_points(e, F):
    """Polyline of the radiator from its feed end F (metres)."""
    L = e.wire_ft * FT
    h0, top, end = e.feed_ft * FT, e.top_ft * FT, e.end_ft * FT
    x = _v(1, 0, 0)
    z = _v(0, 0, 1)
    if e.shape in ("sloper_low", "sloper_high"):
        dz = end - h0
        if abs(dz) >= L:
            raise ValueError("sloper: the height difference exceeds the wire")
        return [F, F + x * math.sqrt(L * L - dz * dz) + z * dz]
    if e.shape == "horiz":
        return [F, F + x * L]
    if e.shape == "vert":
        return [F, F + z * L]
    if e.shape == "invL":
        v = top - h0
        lh = L - v
        drop = top - end
        if lh <= abs(drop):
            raise ValueError("invL: the horizontal leg cannot droop that far")
        P1 = F + z * v
        return [F, P1, P1 + x * math.sqrt(lh * lh - drop * drop) - z * drop]
    if e.shape == "invV":
        leg = L / 2
        d1, d2 = top - h0, top - end
        if d1 >= leg or d2 >= leg:
            raise ValueError("invV: a leg is shorter than its height change")
        A = F + x * math.sqrt(leg * leg - d1 * d1) + z * d1
        return [F, A, A + x * math.sqrt(leg * leg - d2 * d2) - z * d2]
    raise ValueError(f"shape {e.shape!r}")


def _uniform(p1, p2, n, r, role):
    return [dict(p1=p1, p2=p2, ns=n, r=r, role=role)]


def place_choke(L_run, s_local, seg_m, r):
    """Split a straight run of length L_run (m) so that a one-segment choke is centred at s_local with
    nA segments of exactly its own length before it and nB1 (2-4) of exactly its length after it; the
    rest of the run (B2, collinear, its own segmentation) starts at least two segments away, so the
    only length step on the run is not beside the load. Returns (nA, delta, nB1, LB2) or raises."""
    dg = max(seg_m, KERNEL_K * r)
    nA = int(round(s_local / dg - 0.5))
    if nA < 2:
        raise PlacementError(f"choke {s_local:.3f} m into a {L_run:.3f} m run: fewer than 2 segments before it")
    d = s_local / (nA + 0.5)
    if d < KERNEL_K * r * (1 - 1e-9):
        nA -= 1
        d = s_local / (nA + 0.5)
        if nA < 2:
            raise PlacementError("choke too close to the run start at the thin-wire floor")
    LB = L_run - (nA + 1) * d
    nfit = int(math.floor(LB / d + 1e-9))
    if nfit < 2:
        raise PlacementError(f"choke {s_local:.3f} m into a {L_run:.3f} m run: fewer than 2 segments after it")
    nB1 = min(4, nfit)
    LB2 = LB - nB1 * d
    if 1e-9 < LB2 < 0.5 * d:                  # a sliver: give B2 one more segment's worth
        if nB1 > 2:
            nB1 -= 1
            LB2 += d
        else:
            raise PlacementError("choke: the run ends within half a segment of its neighbours")
    if abs(LB2) <= 1e-9:
        LB2 = 0.0
    return nA, d, nB1, LB2


def _gapped(a, b, e):
    """D3: the radiator's first straight piece with the source on a fixed gap_m segment (P1: touching J; P3: one gap
    length out, a plain gap_m segment between), its neighbours graded 2:1 towards the grid length, then the grid.
    The source wire is listed first (tag 1)."""
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    g = e.gap_m
    dg = max(e.seg_ft * FT, KERNEL_K * e.wire_r)
    lens = []
    x = g
    if g < dg:
        while 2 * x <= dg * 1.0001:
            x *= 2
            lens.append(x)
    else:
        while x / 2 >= dg * 0.9999:
            x /= 2
            lens.append(x)
    pre = [g] if e.feed == "P3" else []
    used = sum(pre) + g + sum(lens)
    if used + dg > L:
        raise ValueError("radiator piece too short for the graded source")
    out, z0 = [], 0.0
    if pre:
        out.append(dict(p1=a, p2=a + u * g, ns=1, r=e.wire_r, role="rad"))
        z0 = g
    src = dict(p1=a + u * z0, p2=a + u * (z0 + g), ns=1, r=e.wire_r, role="rad")
    z0 += g
    for x in lens:
        out.append(dict(p1=a + u * z0, p2=a + u * (z0 + x), ns=1, r=e.wire_r, role="rad"))
        z0 += x
    out.append(dict(p1=a + u * z0, p2=b, ns=nseg(L - z0, e.seg_ft, e.wire_r, KERNEL_K, 2), r=e.wire_r, role="rad"))
    return [src] + out


def _tapered(a, b, n, nt, r0, r1, role):
    """A straight wire of n equal segments whose first nt are one-segment wires with radii graded
    geometrically from r0 (at a) towards r1 (step ratio (r0/r1)^(1/(nt+1))); the rest at r1."""
    nt = min(nt, n - 1)
    q = (r1 / r0) ** (1.0 / (nt + 1))
    d = (b - a) / n
    out = [dict(p1=a + d * i, p2=a + d * (i + 1), ns=1, r=r0 * q ** (i + 1), role=role) for i in range(nt)]
    out.append(dict(p1=a + d * nt, p2=b, ns=n - nt, r=r1, role=role))
    return out


def shield_runs(e, J):
    """[(name, p1, p2)] of the shield's straight runs from J, plus flags."""
    flags = []
    uc = _v(math.cos(math.radians(e.coax_az_deg)), math.sin(math.radians(e.coax_az_deg)), 0)
    zl = LOW_FT * FT
    h = J[2]
    S1 = J + uc * STUB_M
    S2 = _v(S1[0], S1[1], zl)
    end_len = zl if e.radio_end == "ground" else 0.0
    total = e.coax_ft * FT                                  # B1: the shield's total length is coax_ft, always
    run = total - STUB_M - (h - zl) - zl                    # the total counts the 0.5 ft end drop
    if run >= MIN_RUN_M:
        S3 = S2 + uc * run
        runs = [("stub", J, S1), ("drop", S1, S2), ("run", S2, S3)]
        if end_len:
            runs.append(("end", S3, _v(S3[0], S3[1], 0.0)))
        return runs, flags
    hang = total - STUB_M
    if run < 0 and hang >= 2 * max(e.seg_ft * FT, KERNEL_K * e.shield_r) and hang < h - zl:
        # COAX-SHORT: the coax cannot reach the ground; it hangs down the support and ends in the air at coax_ft
        flags.append("COAX-SHORT")
        return [("stub", J, S1), ("drop", S1, _v(S1[0], S1[1], h - hang))], flags
    raise PlacementError(f"coax {e.coax_ft:g} ft from a {h / FT:g} ft feed: ends within {MIN_RUN_M} m of the ground "
                         "run or inside the stub (refused, not substituted)")


def geometry(e):
    """Wires [dict(tag, ns, p1, p2, r, role)] and info (source, loads, probes). Tag 1 carries the source."""
    seg = e.seg_ft * FT
    kk = KERNEL_K
    h = e.feed_ft * FT
    J = _v(0, 0, h)
    W, info, flags = [], {"flags": []}, []
    # --- source side
    if e.feed in ("P1", "P3"):
        F = J
    elif e.feed == "P2":
        F = J + _v(0, BOX_M, 0)
        W.append(dict(p1=J, p2=F, ns=1, r=e.wire_r, role="box"))
    else:
        raise ValueError(f"feed {e.feed!r}")
    pts = radiator_points(e, F)
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        n = nseg(float(np.linalg.norm(b - a)), e.seg_ft, e.wire_r, kk, 3)
        if k == 0 and e.gap_m and e.feed in ("P1", "P3"):
            W += _gapped(a, b, e)
        elif k == 0 and e.taper_n and e.feed == "P1":
            W += _tapered(a, b, n, e.taper_n, e.shield_r, e.wire_r, "rad")
        elif k == 0 and e.feed == "P3":
            # P3: the same wire; the source on its SECOND segment (listed first, so it is tag 1)
            d = (b - a) / n
            W += [dict(p1=a + d, p2=a + 2 * d, ns=1, r=e.wire_r, role="rad"),
                  dict(p1=a, p2=a + d, ns=1, r=e.wire_r, role="rad"),
                  dict(p1=a + 2 * d, p2=b, ns=n - 2, r=e.wire_r, role="rad")]
        else:
            W.append(dict(p1=a, p2=b, ns=n, r=e.wire_r, role="rad"))
    # --- counterpoise
    if e.has_cp:
        uc = _v(math.cos(math.radians(e.cp_az_deg)), math.sin(math.radians(e.cp_az_deg)), 0)
        Lc = e.cp_ft * FT
        drop = h - LOW_FT * FT
        if Lc <= drop + 1e-9:                   # also e.cp_route == "vertical" (B4)
            flags.append("CP-SHORT")
            W.append(dict(p1=J, p2=J - _v(0, 0, Lc), ns=nseg(Lc, e.seg_ft, e.cp_r, kk, 3), r=e.cp_r, role="cp"))
        elif e.cp_route == "ground":
            P = J - _v(0, 0, drop)
            n = nseg(drop, e.seg_ft, e.cp_r, kk, 2)
            if e.taper_n and n > e.taper_n:
                W += _tapered(J, P, n, e.taper_n, e.shield_r, e.cp_r, "cp")
            else:
                W.append(dict(p1=J, p2=P, ns=n, r=e.cp_r, role="cp"))
            W.append(dict(p1=P, p2=P + uc * (Lc - drop), ns=nseg(Lc - drop, e.seg_ft, e.cp_r, kk, 2), r=e.cp_r,
                          role="cp"))
        elif e.cp_route == "hang":
            hx = math.sqrt(Lc * Lc - drop * drop)
            W.append(dict(p1=J, p2=J + uc * hx - _v(0, 0, drop), ns=nseg(Lc, e.seg_ft, e.cp_r, kk, 3), r=e.cp_r,
                          role="cp"))
        else:
            raise ValueError(f"cp_route {e.cp_route!r}")
    # --- shield
    runs, f2 = shield_runs(e, J)
    flags += f2
    zc = e.choke_imp()
    s_choke = None
    if e.choke_where == "box":
        s_choke = STUB_M / 2
    elif e.choke_where == "line":
        s_choke = e.choke_at_ft * FT
    if e.choke_where == "line":
        bounds, a0 = [], 0.0
        for name, a, b in runs:
            L = float(np.linalg.norm(b - a))
            bounds.append((a0, a0 + L))
            a0 += L
        for lo, hi in bounds:
            if lo <= s_choke <= hi:
                want = min(max(s_choke, lo + CHOKE_CLEAR_M), hi - CHOKE_CLEAR_M)
                if hi - lo < 2 * CHOKE_CLEAR_M:
                    raise PlacementError(f"no straight run of {2 * CHOKE_CLEAR_M} m around {s_choke:.3f} m")
                if abs(want - s_choke) > 1e-9:
                    flags.append(f"CHOKE-MOVED {s_choke / FT:.2f}->{want / FT:.2f} ft")
                    s_choke = want
                break
    acc = 0.0
    cut = False
    sr = lambda name: (e.stub_r if (name == "stub" and e.stub_r is not None) else e.shield_r)
    for name, a, b in runs:
        L = float(np.linalg.norm(b - a))
        u = (b - a) / L
        nmin = {"stub": 5, "drop": 2, "run": 3}.get(name, 2)
        here = s_choke is not None and acc < s_choke < acc + L
        if here:
            rr = sr(name)
            nA, d, nB1, LB2 = place_choke(L, s_choke - acc, seg, rr)
            pA = a + u * nA * d
            pC = pA + u * d
            pB = pC + u * nB1 * d
            W.append(dict(p1=a, p2=pA, ns=nA, r=rr, role="sh_" + name))
            info["choke_s_m"] = acc + (nA + 0.5) * d
            info["choke_run"] = name
            info["choke_nbr"] = (d, nA, nB1, LB2)
            if zc == "ideal":
                cut = True
                info["cut_at_m"] = acc + nA * d
                break
            W.append(dict(p1=pA, p2=pC, ns=1, r=rr, role="choke"))
            W.append(dict(p1=pC, p2=pB if LB2 else b, ns=nB1, r=rr, role="sh_" + name))
            if LB2:
                W.append(dict(p1=pB, p2=b, ns=nseg(LB2, e.seg_ft, rr, kk, 1), r=rr, role="sh_" + name))
        else:
            rr = sr(name)
            if name == "stub":
                n = nseg(L, e.seg_ft, rr, kk, 5)
                n = n - 1 if n % 2 == 0 else n
            elif name == "end":
                n = max(2, math.floor(L / (KERNEL_K * rr)))
            else:
                n = nseg(L, e.seg_ft, rr, kk, nmin)
            W.append(dict(p1=a, p2=b, ns=n, r=rr, role="sh_" + name))
        acc += L
    if s_choke is not None and "choke_s_m" not in info:
        raise PlacementError(f"choke at {s_choke:.3f} m is beyond the shield ({acc:.3f} m)")
    info["shield_len_m"] = acc if not cut else info["cut_at_m"]
    for k, w in enumerate(W, 1):
        w["tag"] = k
    info["flags"] = flags
    info["zc"] = zc
    info["grounded"] = any(min(w["p1"][2], w["p2"][2]) <= 1e-9 for w in W)
    lows = [min(w["p1"][2], w["p2"][2]) for w in W if w["role"] != "sh_end"]
    info["lowest_m"] = min(lows)
    return W, info


def build(e):
    """(ctx, info). Source: tag 1 segment 1 (P1: the radiator's first segment, beside J; P2: the box lead)."""
    from PyNEC import nec_context
    W, info = geometry(e)
    c = nec_context()
    g = c.get_geometry()
    for w in W:
        g.wire(w["tag"], w["ns"], *map(float, w["p1"]), *map(float, w["p2"]), float(w["r"]), 1, 1)
    c.geometry_complete(1 if info["grounded"] else 0)
    if e.soil is None:
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        c.gn_card(2, 0, e.soil[1], e.soil[0], 0, 0, 0, 0)
    for roles, ins in ((("rad", "box"), e.insul), (("cp",), e.cp_insul if e.has_cp else None)):
        if ins is not None:
            Lp = M.insul_Lp(ins)
            for w in W:
                if w["role"] in roles:
                    c.ld_card(2, w["tag"], 0, 0, 0, Lp, 0)
    tags = {r: [w["tag"] for w in W if w["role"] == r] for r in {w["role"] for w in W}}
    info["W"] = W
    info["tags"] = tags
    info["choke_tag"] = tags.get("choke", [None])[0]
    if info["choke_tag"] is not None:
        zc = complex(info["zc"])
        c.ld_card(4, info["choke_tag"], 1, 1, zc.real, zc.imag, 0)
    c.ex_card(e.ex_type, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, e.f_mhz, 0)
    return c, info


def zin(e):
    c, _ = build(e)
    c.xq_card(0)
    return complex(c.get_input_parameters(0).get_impedance()[0])


# ------------------------------------------------------------------ one NEC run and its bookkeeping
def _pattern(c):
    c.rp_card(0, M.N_TH, M.N_PH, 0, 0, 0, 0, 0.0, 0.0, M.D_TH, M.D_PH, 0, 0)
    G = np.array(c.get_radiation_pattern(0).get_gain(), dtype=float)
    if G.shape == (M.N_PH, M.N_TH):
        G = G.T
    G = np.maximum(G, -999.0)
    return G[::-1, :], M.integrate_pattern(G)


def _seg_index(info, tags):
    """{tag: [indices into NEC's segment order]}."""
    out = {}
    for i, t in enumerate(tags):
        out.setdefault(int(t), []).append(i)
    return out


def run_nec(e, pattern=True, charges=False):
    """One NEC run. Returns Z, P_in (NEC, 1/2 Re VI*), sky, G[elev, az], currents I (peak, 1 V), the
    choke's share of P_in and the bookkeeping indices."""
    c, info = build(e)
    if charges:
        c.pq_card(0, 0, 0, 0)
    out = {"info": info}
    if pattern:
        out["G"], out["sky"] = _pattern(c)
    else:
        c.xq_card(0)
    ip = c.get_input_parameters(0)
    Z = complex(ip.get_impedance()[0])
    out["Z"] = Z
    out["p_in"] = 0.5 * float((complex(ip.get_voltage()[0]) * np.conj(complex(ip.get_current()[0]))).real)
    sc = c.get_structure_currents(0)
    I = np.array(sc.get_current())
    tags = np.array(sc.get_current_segment_tag())
    out["I"], out["tags"] = I, tags
    idx = _seg_index(info, tags)
    out["idx"] = idx
    pc = 0.0
    if info["choke_tag"] is not None:
        ich = I[idx[info["choke_tag"]][0]]
        pc = 0.5 * abs(ich) ** 2 * complex(info["zc"]).real
        out["I_choke"] = ich
    out["choke_frac"] = pc / out["p_in"]
    if charges:
        out["q"] = np.array(sc.get_q_density())
    return out


# ------------------------------------------------------------------ AGT
def agt_twin(e):
    """(T, shield share) over perfect ground: (sky + booked choke) / P_in, choke at its real impedance."""
    r = run_nec(e.perfect_lossless(), pattern=True)
    return r["sky"] + r["choke_frac"], (r["choke_frac"] if r["info"]["choke_tag"] is not None else None)


def agt_parts(e, shield_frac=None):
    """models.agt_parts' rule for this builder: single twin, or the line T(c) through the choke's R x 1,
    x 4, x 16 evaluated at the row's own shield share where linear (LINE_REL / LINE_ABS) and in reach."""
    T1, c1 = agt_twin(e)
    out = {"agt": T1, "agt_twin": T1, "slope": None, "c_twin": c1, "line": None}
    zc = e.choke_imp()
    if shield_frac is None or zc in (None, "ideal") or complex(zc).real <= 0:
        return out
    zc = complex(zc)
    pts = [(c1, T1)]
    for s in (M.SHIELD_R_SCALE, M.SHIELD_R_SCALE ** 2):
        T, c = agt_twin(replace(e, choke_rs=("Z", zc.real * s, zc.imag)))
        pts.append((c, T))
    pts.sort()
    (a0, T0), (a1, T1_), (a2, T2) = pts
    out["line"] = pts
    if a1 - a0 < 1e-4 or a2 - a1 < 1e-4:
        return out
    s01, s12 = (T1_ - T0) / (a1 - a0), (T2 - T1_) / (a2 - a1)
    out["s01"], out["s12"] = s01, s12
    reach = M.LINE_REACH * (a2 - a0)
    if abs(s01 - s12) > max(M.LINE_ABS, M.LINE_REL * abs(s12)) or not (a0 - reach <= shield_frac <= a2 + reach):
        out["line_ok"] = False
        # the correction the fallback forgoes (either slope, at the row's share): the row's stated AGT uncertainty
        out["stake"] = max(abs(s01 * (shield_frac - a1)), abs(s12 * (shield_frac - a1))) / T1_
        return out
    s = s01 if shield_frac <= a1 else s12
    out.update(agt=T1_ + s * (shield_frac - a1), slope=s, line_ok=True)
    return out


# ------------------------------------------------------------------ the row
def run_row(e, with_agt=True):
    """All per-run outputs of the brief (deliverable 1). See module docstring for units."""
    t0 = time.time()
    r = run_nec(e, pattern=True, charges=False)
    info = r["info"]
    W, idx, I, Z = info["W"], r["idx"], r["I"], r["Z"]
    lam = M.C0 / e.f_mhz
    ap = agt_parts(e, r["choke_frac"] if info["choke_tag"] is not None else None) if with_agt else \
        {"agt": float("nan"), "agt_twin": float("nan"), "slope": None}
    agt = ap["agt"]
    adb = 10 * math.log10(agt) if agt == agt else float("nan")
    G = r["G"]
    dxw, dxm, dxa, dxi = M.window(G, 5, 20)
    rgw, rgm, rga, rgi = M.window(G, 20, 45)
    pk = float(G.max())
    pe, pa = np.unravel_index(int(G.argmax()), G.shape)
    # scale: peak phasor at 1 V -> RMS at 100 W delivered to the antenna side (P_in x AGT)
    P = r["p_in"] * (agt if agt == agt else 1.0)
    s = math.sqrt(100.0 / P) / math.sqrt(2)
    src = I[idx[1][0]]
    tag_of = {w["tag"]: w for w in W}

    def first_seg(role):
        """Segment of a role's first wire that touches J (the wire's first segment)."""
        tg = [w["tag"] for w in W if w["role"] == role or w["role"].startswith(role)]
        return I[idx[tg[0]][0]] if tg else None

    i_cp = first_seg("cp") if e.has_cp else None
    i_sh = first_seg("sh_")
    sh_tags = [w["tag"] for w in W if w["role"].startswith("sh_") or w["role"] == "choke"]
    sh_I = np.concatenate([I[idx[t]] for t in sh_tags])
    past = [t for t in sh_tags if info["choke_tag"] is not None and t > info["choke_tag"]]
    sh_past = np.concatenate([I[idx[t]] for t in past]) if past else None
    end_tag = [w["tag"] for w in W if w["role"] == "sh_end"]
    i_end = I[idx[end_tag[0]][-1]] if end_tag else None
    zc = info["zc"]
    zf = complex(Z.real * agt, Z.imag)
    v_feed = math.sqrt(100.0 * abs(zf) ** 2 / zf.real)              # across the transformer terminals, RMS at 100 W
    # B2: radiator-end potentials to the local soil by the side path, both ends (and the counterpoise / J side)
    F0 = [w for w in W if w["role"] == "box"][0]["p2"] if e.feed == "P2" else (0.0, 0.0, e.feed_ft * FT)
    pts = radiator_points(e, np.asarray(F0, float))
    u0 = (pts[1] - pts[0]) / np.linalg.norm(pts[1] - pts[0])
    u1 = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])
    Pn, Pf = pts[0] + u0 * 0.30, pts[-1] - u1 * 0.10
    c2, _ = build(e)
    c2.xq_card(0)
    kk = [0]
    v_near = side_potential(c2, Pn, u0, e.wire_r, kk) * s
    v_far = side_potential(c2, Pf, u1, e.wire_r, kk) * s
    v_cp = None
    if e.has_cp:
        cpw = [w for w in W if w["role"] == "cp"][0]          # the counterpoise's first wire, 0.3 m from J: J's side
        q1, q2 = np.asarray(cpw["p1"], float), np.asarray(cpw["p2"], float)
        uc = (q2 - q1) / np.linalg.norm(q2 - q1)
        v_cp = side_potential(c2, q1 + uc * min(0.30, 0.5 * np.linalg.norm(q2 - q1)), uc, e.cp_r, kk) * s
    qs = lam / V_QS_DIV          # B2: the side path is a potential only this low (validated within 15 %: vcheck_rev.txt)
    # complex return-current split at J (outward currents; KCL: -(I_cp + I_sh) = I_f, so the Re parts sum to ~1)
    r_cp = (-i_cp / src) if i_cp is not None else None
    r_sh = -i_sh / src
    circ = (abs(i_cp) if i_cp is not None else 0.0) / abs(src) + abs(i_sh) / abs(src)
    # B3: AGT acceptance
    zt = zin(e.perfect_lossless())
    g_ratio = (zt.real / abs(zt) ** 2) / (Z.real / abs(Z) ** 2)
    reasons = []
    if not (agt == agt and agt > 0 and abs(adb) <= AGT_MAX_DB):
        reasons.append(f"|AGT| > {AGT_MAX_DB} dB")
    if zt.real <= 0:
        reasons.append("twin R <= 0")
    if not (G_RATIO[0] <= g_ratio <= G_RATIO[1]):
        reasons.append(f"twin conductance x{g_ratio:.3g} of the row's (twin on a resonance)")
    flags = list(info["flags"])
    if ap.get("line_ok") is False:
        flags.append(f"AGT-FALLBACK +-{abs(10 * math.log10(1 + ap['stake'])):.2f} dB")
    if reasons:
        flags.append("NO-AGT")
    if circ > RES_RETURN:
        flags.append("RES-RETURN")
    out = {
        "R": Z.real, "X": Z.imag, "agt": agt, "agt_dB": adb, "agt_twin": ap["agt_twin"], "agt_slope": ap["slope"],
        "agt_line": ap.get("line_ok"), "agt_stake": ap.get("stake"), "agt_reject": "; ".join(reasons) or None, "twin_Z": [zt.real, zt.imag],
        "twin_G_ratio": g_ratio,
        "R_corr": Z.real * agt, "sky": r["sky"], "Ga_dBi": 10 * math.log10(r["sky"]) - adb,
        "dx_mean": dxm - adb, "dx_best": dxa - adb, "dx_worst": dxw - adb, "dx_best_az": dxi * M.D_PH,
        "reg_mean": rgm - adb, "reg_best": rga - adb, "reg_worst": rgw - adb, "reg_best_az": rgi * M.D_PH,
        "peak_dBi": pk - adb, "peak_el": int(pe) * M.D_TH, "peak_az": int(pa) * M.D_PH,
        "I_feed_A": abs(src) * s,
        "cp_share": (abs(i_cp) / abs(src)) if i_cp is not None else None,
        "sh_share": abs(i_sh) / abs(src),
        "cp_re": r_cp.real if r_cp is not None else None, "sh_re": r_sh.real, "circ": circ,
        "I_sh_J_A": abs(i_sh) * s, "I_sh_max_A": float(np.abs(sh_I).max()) * s,
        "I_sh_past_choke_A": (float(np.abs(sh_past).max()) * s) if sh_past is not None else None,
        "I_end_A": abs(i_end) * s if i_end is not None else None,
        "I_choke_A": abs(r["I_choke"]) * s if "I_choke" in r else None,
        "choke_frac": r["choke_frac"],
        "choke_W": 100.0 * r["choke_frac"] / agt if agt == agt else None,
        "choke_Vcm": abs(r["I_choke"]) * s * abs(complex(zc)) if "I_choke" in r else None,
        "V_feed": v_feed, "V_near_soil": abs(v_near), "V_far_soil": abs(v_far),
        "V_cp_soil": abs(v_cp) if v_cp is not None else None,
        "V_near_minus_cp": abs(v_near - v_cp) if v_cp is not None else None,
        "h_near_ft": float(Pn[2]) / FT, "h_far_ft": float(Pf[2]) / FT,
        "gamma_2800": abs((zf - DESIGN_R) / (zf + DESIGN_R)),
        "nseg": int(sum(w["ns"] for w in W)), "flags": flags,
        "lowest_ft": info["lowest_m"] / FT, "shield_ft": info["shield_len_m"] / FT,
        "choke_s_ft": info.get("choke_s_m", float("nan")) / FT if "choke_s_m" in info else None,
        "runtime_s": None,
    }
    if Pf[2] > qs:
        out["flags"].append("V-NONQS-FAR")
    if Pn[2] > qs:
        out["flags"].append("V-NONQS-NEAR")
    if e.feed_ft > 4.0:
        out["flags"].append("HT-UNCAL")
    out["runtime_s"] = time.time() - t0
    return {k: _plain(v) for k, v in out.items()}


def side_potential(c, P, u, a, counter, ks=V_K, n=120):
    """B2 (the reviewer's estimator, docs/audit/2026-10-19-efhw-pilot-review.md B.4): the complex potential of the wire
    at P (direction u, radius a) to the local soil: E_z integrated on the vertical from z = 2 mm up to k radii below the
    wire's axis (k / cos of the wire's slope), for k in ks (for a near-vertical wire, a vertical path at a horizontal
    offset of k radii, up to P's height), then a least-squares fit of V(k) = V0 + V1 ln k and V0 taken
    (k = 1, the wire's surface). Phasors per 1 V peak; multiply by the row's scale. Valid as a potential only while the
    path is quasi-static: P at or below lambda / 12, where |V_rad - V_cp| matched the source voltage within -5 to +13 %
    on 40 / 20 m and failed by ~50 % at 0.14 lambda (10 m, 5 ft); flagged V-NONQS above it."""
    cosn = math.sqrt(max(1e-9, 1 - u[2] ** 2))
    vertical = cosn < 0.5                     # a near-vertical wire: the path runs up beside it at k radii, to P's height
    side = np.cross(u, (1.0, 0.0, 0.0)) if abs(u[0]) < 0.9 else np.cross(u, (0.0, 1.0, 0.0))
    side = side / np.linalg.norm(side)
    vals = []
    for k in ks:
        if vertical:
            x0, y0, ztop = P[0] + side[0] * k * a, P[1] + side[1] * k * a, P[2]
        else:
            x0, y0, ztop = P[0], P[1], P[2] - k * a / cosn
        z = np.sort(np.r_[0.002, ztop - np.geomspace(ztop - 0.002, 1e-5, n)])
        Ez = []
        for z_ in z:
            c.ne_card(0, 1, 1, 1, float(x0), float(y0), float(z_), 0, 0, 0)
            Ez.append(complex(c.get_near_field_pattern(counter[0]).get_field_z()[0]))
            counter[0] += 1
        vals.append(-np.trapezoid(np.array(Ez), z))
    A = np.c_[np.ones(len(ks)), np.log(ks)]
    return complex(np.linalg.lstsq(A, np.array(vals), rcond=None)[0][0])


def _plain(v):
    """numpy scalars -> Python (the rows go to JSON and sqlite)."""
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def solve_vert_length(e, lo=0.44, hi=0.52, n=17):
    """Length (ft) of a vertical end-fed wire at X_f = 0 near its antiresonance (R > 1 kOhm), e fixed."""
    lam_ft = M.LAMBDA_FT / e.f_mhz
    xs = np.linspace(lo * lam_ft, hi * lam_ft, n)
    zs = [zin(replace(e, wire_ft=float(x))) for x in xs]
    for i in range(n - 1):
        if (zs[i].imag > 0) != (zs[i + 1].imag > 0) and min(zs[i].real, zs[i + 1].real) > 1000:
            fn = lambda L: zin(replace(e, wire_ft=L)).imag
            return M.root_bracketed(fn, xs[i], xs[i + 1], zs[i].imag, zs[i + 1].imag, xtol=1e-3), zs
    return None, zs


# ------------------------------------------------------------------ tools/flux_partition.py adapter
def flux_model(e):
    """A tools/flux_partition.Model of e (radio end must be 'open': the tool refuses grounded wires)."""
    import tools.flux_partition as FP
    if e.radio_end != "open":
        raise ValueError("flux_partition refuses wires that reach the soil: use radio_end='open'")
    W, info = geometry(e)
    wires = [(tuple(map(float, w["p1"])), tuple(map(float, w["p2"])), w["ns"], float(w["r"])) for w in W]

    def builder(ground):
        if ground == "pg":
            ee = e.perfect_lossless()
        else:
            ee = replace(e, soil=M.SOILS[ground] if isinstance(ground, str) else tuple(ground))
        c, inf = build(ee)
        builder.last = inf
        return c

    def lumped(c, z):
        inf = builder.last
        if inf["choke_tag"] is None:
            return 0.0
        sc = c.get_structure_currents(0)
        I = np.array(sc.get_current())
        tags = np.array(sc.get_current_segment_tag())
        i0 = I[0]
        ich = I[np.where(tags == inf["choke_tag"])[0][0]]
        return abs(ich) ** 2 * complex(inf["zc"]).real / (abs(i0) ** 2 * z.real)

    return FP.Model(f"EFHW {e.shape} {e.f_mhz} MHz {e.ret}", e.f_mhz, wires, builder, lumped)


def describe(e):
    d = asdict(e)
    d["soil"] = list(e.soil) if e.soil is not None else None
    d["insul"] = list(e.insul) if e.insul is not None else None
    if isinstance(e.choke_rs, tuple):
        d["choke_rs"] = list(e.choke_rs)
    return d
