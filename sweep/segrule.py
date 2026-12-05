#!/usr/bin/env python3
"""Segmentation rule v2 for the sweep's NEC builder, STAGED outside the engine (plan item 1.3,
docs/audit/2026-10-19-sweep-hygiene.md).

PROMOTED 2026-10-19 (plan item 1.6, docs/audit/2026-10-19-sweep-promotion.md): models.build now takes
the rule from models.RULES; the engine's rule "v2" is this module's v2 plus the coil wire at the MO-3's
radius and the grounded drop at the kernel floor. This module is kept, unchanged in behaviour, so the
hygiene report's tables stay reproducible: its "legacy" equals models.build_legacy (tested), and its
"v2" is the STAGED rule (0.8 in coil wire, grid-segmented drop) that report used. The text below is
as written for item 1.3.

Why it exists. The 10 m 5/8 lambda row and its lambda/4 comparators at the 5 ft feed over two radials did
not converge (2026-10-04 report, GEN:conv): the 5/8 minus lambda/4 window gain went +1.3 -> +1.0 -> +0.6
dB as the segment length went 0.5 -> 0.25 -> 0.125 ft. The diagnosis found two causes in
models.build:

  1. THE CHOKE SITS ON THE SOURCE JUNCTION. The K9YC choke is a lumped load on the FIRST segment of
     the 0.3 m coax stub, the segment that touches the feed junction where the source segment (whip
     segment 1) and the radials also meet. Refining the grid moves the load's gap toward the source
     gap (its centre is seg/2 from the junction: 76, 38, 19, 9.5 mm). The AGT twin (perfect ground)
     then loses 9-19 % of the input power that no lossless structure can absorb, and the AGT
     "correction" inflates the real-ground gain: the lambda/4 row's corrected window gain rose
     -0.34 -> -0.10 -> +0.31 -> +0.85 dB at 0.5 -> 0.0625 ft. With the choke on the stub's OUTER
     segment (centre 0.3 m - seg/2 from the feed) the same row reads -0.51 / -0.50 / -0.49 / -0.48
     (choke moved, no floor; docs/audit/scripts/sweep-hygiene/diag3.txt).
  2. NO THIN-WIRE FLOOR. Segment length was the same on every wire, so the 20 mm whip's bottom
     sections fell to delta/a = 7.6 at 0.25 ft and 3.8 at 0.125 ft, below the NEC-2 thin-wire kernel's
     working range (delta/a >= 8 is the usual guidance for the standard kernel; PyNEC's extended-kernel
     switch changed nothing here). The AGT then drifts away from 1 with refinement (ideal choke,
     10 m: +0.15 -> +0.34 -> +0.76 -> +1.72 dB), pushing finely segmented rows out of the +/-1 dB
     tolerance. v2 floors every wire's segment length at KERNEL_K x its radius.

Neither change alters the 0.5 ft grid's WHIP segmentation (every whip section already has delta/a
>= 13.6 at 0.5 ft), but change 1 alters every shielded row at every segmentation: it is a
geometry change of the model (the choke moves about 0.3 m out along the stub), not only a
numerical one. That is why it is staged here and not in models.py: editing models.py changes the
engine's code hash (store.CODE_FILES) and the scoring hash (score.file_hash), which marks the whole
47,844-row grid and scoring pass 6 stale. Promoting v2 into models.build is a lead decision that
comes with a full grid re-run (about 2.7 h wall at 22 workers, meta run_4138c9a3).

build(a, rule=...) is a copy of models.build with the two rule switches. With rule="legacy" it
reproduces models.build exactly (test_segrule_legacy_reproduces_engine), which is the guard
against the copy drifting. active(rule) swaps models.build for the duration of a with-block, so
models.zin / solve / agt and compute.run_config use the rule without any engine edit.
"""
import contextlib
import math

import models as M
from models import FT, IN, RG400_SHIELD_R, MO3_IN, MO3_R, COIL_IN, CM_PROBE_OHM
from models import COIL_R_LEGACY as COIL_R      # the staged rule kept the 0.8 in coil wire (promotion: models.RULES)

KERNEL_K = 8.0               # minimum segment length / wire radius (NEC-2 standard thin-wire kernel)
RULES = {
    "legacy": {"kernel_k": 0.0, "choke_at": "junction"},     # models.build as of 2026-10-04
    "v2": {"kernel_k": KERNEL_K, "choke_at": "stub_end"},
}


def nseg(length_m, seg_ft, radius_m, kernel_k, n_min=1):
    """Segments for one wire: round(length / seg_ft) as the engine does, but never so many that a
    segment is shorter than kernel_k x radius (floor, not round: the floor is a limit). kernel_k = 0
    is the engine's rule exactly."""
    n = round(length_m / (seg_ft * FT))
    if kernel_k:
        n = min(n, max(1, math.floor(length_m / (kernel_k * radius_m))))
    return max(n_min, n)


def build(a, coil_load=None, rule="v2"):
    """models.build with the segmentation rule made explicit. Returns (ctx, info)."""
    from PyNEC import nec_context
    r = RULES[rule] if isinstance(rule, str) else rule
    kk, choke_at = r["kernel_k"], r["choke_at"]
    c = nec_context()
    g = c.get_geometry()
    h = a.feed_ft * FT
    z = h
    tag = 1
    info = {"coil_tag": None, "radial_tags": [], "rule": dict(r)}
    if a.loaded:
        # legacy: round(MO3_IN / 12 / seg_ft) segments (same as nseg with kernel_k = 0)
        ns = nseg(MO3_IN * IN, a.seg_ft, MO3_R, kk)
        g.wire(tag, ns, 0, 0, z, 0, 0, z + MO3_IN * IN, MO3_R, 1, 1)
        z += MO3_IN * IN
        tag += 1
        g.wire(tag, 1, 0, 0, z, 0, 0, z + COIL_IN * IN, COIL_R, 1, 1)
        info["coil_tag"] = tag
        z += COIL_IN * IN
        tag += 1
    for L, rad in M.whip_sections(a.whip_ft, a.whip, a.seg_ft):
        ns = nseg(L, a.seg_ft, rad, kk)
        g.wire(tag, ns, 0, 0, z, 0, 0, z + L, rad, 1, 1)
        z += L
        tag += 1
    tip = a.feed_ft if a.tip_ft is None else a.tip_ft
    for az in M.radial_azimuths(a):
        cx, sy = math.cos(az), math.sin(az)
        if a.rise_to_ft is not None:
            dz = (a.rise_to_ft - a.feed_ft) * FT
            l1 = abs(dz) * math.sqrt(2)
            n1 = nseg(l1, a.seg_ft, a.radial_r, kk, 2)
            g.wire(tag, n1, 0, 0, h, abs(dz) * cx, abs(dz) * sy, h + dz, a.radial_r, 1, 1)
            info["radial_tags"].append(tag)
            tag += 1
            l2 = a.radial_ft * FT - l1
            n2 = nseg(l2, a.seg_ft, a.radial_r, kk, 3)
            x0 = abs(dz)
            g.wire(tag, n2, x0 * cx, x0 * sy, h + dz, (x0 + l2) * cx, (x0 + l2) * sy, h + dz,
                   a.radial_r, 1, 1)
        else:
            drop = (a.feed_ft - tip) * FT
            horiz = math.sqrt((a.radial_ft * FT) ** 2 - drop ** 2)
            nr = nseg(a.radial_ft * FT, a.seg_ft, a.radial_r, kk, 3)
            g.wire(tag, nr, 0, 0, h, horiz * cx, horiz * sy, h - drop, a.radial_r, 1, 1)
        info["radial_tags"].append(tag)
        tag += 1
    info.update(shield_tag=None, probe_tag=None, foot_tag=None, end_tag=None, choke_xyz=None)
    if a.coax_choke is not None:
        ph = M.shield_azimuth(a)
        zl = 0.5 * FT
        stub = 0.3
        x1, y1 = stub * math.cos(ph), stub * math.sin(ph)
        ns = nseg(stub, a.seg_ft, RG400_SHIELD_R, kk, 2)
        if choke_at == "junction":
            # legacy: one stub wire; the choke loads its FIRST segment, which touches the feed junction
            g.wire(tag, ns, 0, 0, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
            info["shield_tag"] = tag
            info["choke_xyz"] = (0.5 * x1 / ns, 0.5 * y1 / ns, h)
            tag += 1
        elif choke_at == "stub_end":
            # v2: the same ns equal segments, split so the OUTER one is its own tag carrying the choke
            # (lumped_losses reads the first segment of info['shield_tag'], so it reads the choke)
            f = (ns - 1) / ns
            g.wire(tag, ns - 1, 0, 0, h, f * x1, f * y1, h, RG400_SHIELD_R, 1, 1)
            tag += 1
            g.wire(tag, 1, f * x1, f * y1, h, x1, y1, h, RG400_SHIELD_R, 1, 1)
            info["shield_tag"] = tag
            fc = (ns - 0.5) / ns
            info["choke_xyz"] = (fc * x1, fc * y1, h)
            tag += 1
        else:
            raise ValueError(f"choke_at {choke_at!r}")
        g.wire(tag, nseg(h - zl, a.seg_ft, RG400_SHIELD_R, kk, 2), x1, y1, h, x1, y1, zl, RG400_SHIELD_R, 1, 1)
        tag += 1
        L2 = max(1.0, a.coax_ft * FT - stub - (h - zl) - zl)
        xe, ye = x1 + L2 * math.cos(ph), y1 + L2 * math.sin(ph)
        g.wire(tag, nseg(L2, a.seg_ft, RG400_SHIELD_R, kk, 3), x1, y1, zl, xe, ye, zl, RG400_SHIELD_R, 1, 1)
        info["foot_tag"] = tag
        tag += 1
        n_end = nseg(zl, a.seg_ft, RG400_SHIELD_R, kk, 2)
        g.wire(tag, n_end, xe, ye, zl, xe, ye, 0.0, RG400_SHIELD_R, 1, 1)
        info["end_tag"] = tag
        info["end_nseg"] = n_end
        if a.radio_end == "open":
            info["probe_tag"] = tag
        tag += 1
    c.geometry_complete(1 if a.coax_choke is not None else 0)
    if a.soil is None:
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    else:
        c.gn_card(2, 0, a.soil[1], a.soil[0], 0, 0, 0, 0)
    if a.insul is not None:
        Lp = M.insul_Lp(a.insul)
        for t in info["radial_tags"]:
            c.ld_card(2, t, 0, 0, 0, Lp, 0)
    if a.loaded:
        zc = coil_load if coil_load is not None else M.coil_z(a.f_mhz, a.coil_uH, a.coil_Q, a.coil_C_pF)
        c.ld_card(4, info["coil_tag"], 1, 1, zc.real, zc.imag, 0)
    if info["shield_tag"] is not None and a.coax_choke != 0:
        zc = complex(a.coax_choke)
        c.ld_card(4, info["shield_tag"], 1, 1, zc.real, zc.imag, 0)
    if info["probe_tag"] is not None:
        ne = info["end_nseg"]
        c.ld_card(4, info["probe_tag"], ne, ne, CM_PROBE_OHM, 0.0, 0)
    if a.base_uH:
        c.ld_card(0, 1, 1, 1, 0.0, a.base_uH * 1e-6, 0)
    c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, a.f_mhz, 0)
    return c, info


@contextlib.contextmanager
def active(rule="v2"):
    """Route models.build (and so zin, solve, agt, CoilSurrogate and compute.run_config) through
    this module's builder with `rule`, restoring the engine's own builder on exit."""
    orig = M.build
    M.build = lambda a, coil_load=None: build(a, coil_load, rule)
    try:
        yield
    finally:
        M.build = orig
