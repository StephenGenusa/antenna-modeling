#!/usr/bin/env python3
"""Closure guard for every lumped load in a sweep model (plan item 1.9,
docs/audit/2026-10-19-choke-load-fix.md).

WHY. NEC-2 books a lumped load's dissipation as |I|^2 R at the centre of its segment. Where the
segment sits beside a step (a radius change, a length change, a bend), the structure acts on the load
as if its impedance were scaled, and the booked I^2 R is wrong by that factor: the JPC-350 coil on a
0.8 in wire was booked at 0.65 of the pattern's loss (promotion report section 1), and the K9YC choke
beside the stub's bend 2.8-4.7 % high (this item). Neither showed in the AGT of the lossless twin.

WHAT IT MEASURES. For each lossy LD type 4 load of the model (the coil, the choke, the open-end probe,
and any future card loaded the same way: a transformer's or an L-network's loss resistance), the
guard cuts out the load's own CHAIN of wires (every wire reachable from the load's wire without
passing through a junction of three or more wires) and feeds it cleanly: a riser of the chain's own
radius from the perfect ground plane up to the junction point, the 1 V source on the riser's bottom
segment. The load keeps its segmentation, its neighbours and every step around it; what is removed
is the rest of the antenna, in particular the feed junction, where the MO-3's 0.25 in radius meets
the 0.0975 in shield and the radials and NEC-2 mis-books the power that flows into the shield
(report section 1.4). Over the clean feed, from two runs (the load's R x 1 and x 4, reactance kept):

  T(c) = T0 (1 + e c),  T = (sky + booked loss of every load) / P_in,  c = the tested load's share,

and e is the load's booking error, as a fraction of its own dissipation: a load NEC books right adds
exactly its own dissipation to the budget (the canonical tests: 0.02 % at any segment length; the
shield chain with the choke on a straight run: -0.2 % at every grid). The model passes if
|e| <= LOAD_TOL[load] or if |e| times the share the load takes is under IMMATERIAL of P_in (a load that
dissipates almost nothing cannot bias a budget). A load whose chain cannot be cut out (bounded by
more than one junction) fails: the guard never skips.

The second check, agt_line(a), tests the assumption models.agt_parts rests on: the twin's T is linear in
the shield share between the choke's R x 0.25 and x 4 (slopes from the two halves agree within
LINE_TOL relative, or within LINE_ABS absolute).

    .venv/bin/python sweep/closure.py            # the guard on the reference set (80/40/20 m, coil rows)

Units: metres inside NEC, feet in Antenna; MHz; ohms. MODELLED, NEC-2 (PyNEC, FIXED Sommerfeld pin
not needed: perfect ground only).
"""
import contextlib
import math
import os
import sys
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import models as M   # noqa: E402

# Stated tolerances (fraction of the load's own dissipation). The coil's is its documented signed bias:
# k = 1.028 at the 0.5 ft grid from the 0.25 -> 0.39 in radius step to the whip above it (promotion
# report section 1.1; its review section 2.3). Every other load, including any future one: 1 %.
# Revision 4 (2026-11-14): the measured stack's 8 in coil wire, two segments at the grid's 0.5 ft: +1.9 % there (the
# 4.5 in one-segment wire: +2.5 %), +3.85 % at 0.25 ft and +3.6 % at 0.125 ft (4.5 in wire: +3.0 and +4.5 %). The
# tolerance covers the finer grids; the unit test holds the grid's own 0.5 ft to 2.5 %.
LOAD_TOL = {"coil": 0.04, "choke": 0.01, "probe": 0.01}
DEFAULT_TOL = 0.01
IMMATERIAL = 0.002          # of P_in: 0.01 dB
LINE_TOL, LINE_ABS = 0.10, 0.005
R_SCALE = 4.0
MIN_DEPTH = 2


class ClosureFailure(AssertionError):
    pass


# ------------------------------------------------------------------ the deck, recorded from models.build
class _Geom:
    def __init__(self, g, wires):
        self._g, self._w = g, wires

    def wire(self, tag, ns, x1, y1, z1, x2, y2, z2, r, rdel, rrad):
        if rdel != 1 or rrad != 1:
            raise ClosureFailure("tapered wires are not supported by the closure guard")
        self._w.append((tag, ns, (x1, y1, z1), (x2, y2, z2), r))
        return self._g.wire(tag, ns, x1, y1, z1, x2, y2, z2, r, rdel, rrad)

    def __getattr__(self, k):
        if k in ("arc", "helix", "move", "reflect", "scale") or "patch" in k:
            raise ClosureFailure(f"geometry call {k}() is not supported by the closure guard; it must fail, not skip")
        return getattr(self._g, k)


class _Ctx:
    def __init__(self, real, deck):
        self._c, self._d = real(), deck

    def get_geometry(self):
        return _Geom(self._c.get_geometry(), self._d["wires"])

    def ld_card(self, *args):
        self._d["ld"].append(args)
        return self._c.ld_card(*args)

    def __getattr__(self, k):
        if k in ("nt_card", "tl_card"):
            raise ClosureFailure(f"{k}: network cards are not supported by the closure guard; it must fail, not skip")
        return getattr(self._c, k)


@contextlib.contextmanager
def _recording(deck):
    import PyNEC
    real = PyNEC.nec_context
    PyNEC.nec_context = lambda: _Ctx(real, deck)
    try:
        yield
    finally:
        PyNEC.nec_context = real


def deck_of(a):
    """Record models.build(a) (as the engine builds it): wires, LD cards and the load roles."""
    deck = {"wires": [], "ld": [], "f": a.f_mhz}
    with _recording(deck):
        _, info = M.build(a)
    deck["info"] = info
    return deck


def segments(deck):
    """[(tag, index 1.., p1, p2, radius, length)] in NEC order."""
    out = []
    for tag, ns, p1, p2, r in deck["wires"]:
        p1, p2 = np.array(p1, float), np.array(p2, float)
        for i in range(ns):
            a, b = p1 + (p2 - p1) * i / ns, p1 + (p2 - p1) * (i + 1) / ns
            out.append((tag, i + 1, a, b, r, float(np.linalg.norm(b - a))))
    return out


def _key(p):
    return tuple(np.round(np.asarray(p, float), 6))


def clean_chain(deck, tag):
    """The wires reachable from wire `tag` without passing a junction of >= 3 wire ends, and the one
    junction point that bounds them (None if the chain is the whole structure)."""
    wires = {w[0]: w for w in deck["wires"]}
    ends = {}
    for w in deck["wires"]:
        for p in (w[2], w[3]):
            ends.setdefault(_key(p), []).append(w[0])
    comp, todo, junctions = set(), [tag], set()
    while todo:
        t_ = todo.pop()
        if t_ in comp:
            continue
        comp.add(t_)
        for p in (wires[t_][2], wires[t_][3]):
            nb = ends[_key(p)]
            if len(nb) >= 3:
                junctions.add(_key(p))
                continue
            todo += [x for x in nb if x not in comp]
    if len(junctions) > 1:
        raise ClosureFailure(f"the chain of wire {tag} is bounded by {len(junctions)} junctions; the guard cannot "
                             "cut it out and must fail")
    return comp, (next(iter(junctions)) if junctions else None)


def clean_deck(deck, tag):
    """The chain of wire `tag`, fed cleanly by a riser from the ground plane to its junction."""
    comp, jp = clean_chain(deck, tag)
    out = {"f": deck["f"], "info": deck["info"], "src": (1, 1)}
    W = [w for w in deck["wires"] if w[0] in comp]
    if jp is None:
        out["wires"], out["ld"] = W, [ld for ld in deck["ld"] if ld[1] in comp]
        out["src"] = (1, 1)
        return out
    wj = [w for w in W if _key(w[2]) == jp or _key(w[3]) == jp][0]
    seg = float(np.linalg.norm(np.subtract(wj[3], wj[2]))) / wj[1]
    if jp[2] <= 1e-6:
        raise ClosureFailure("the chain's junction is at the ground plane: no riser can feed it")
    rt = max(w[0] for w in deck["wires"]) + 1
    riser = (rt, max(2, round(jp[2] / seg)), (jp[0], jp[1], 0.0), tuple(jp), wj[4])
    out["wires"] = [riser] + W
    out["ld"] = [ld for ld in deck["ld"] if ld[1] in comp]
    out["src"] = (rt, 1)
    return out


# ------------------------------------------------------------------ runs on the recorded deck
def _run(deck, loads, src=(1, 1)):
    """Perfect ground. loads: [(type, tag, m1, m2, R, X)] (LD 2 insulation cards are kept from the deck).
    Returns sky, P_in and {(tag, seg): I}."""
    from PyNEC import nec_context
    c = nec_context()
    g = c.get_geometry()
    for tag, ns, p1, p2, r in deck["wires"]:
        g.wire(tag, ns, *p1, *p2, r, 1, 1)
    c.geometry_complete(1)
    c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
    for ld in deck["ld"]:
        if ld[0] == 2:
            c.ld_card(*ld)
    for t, tag, m1, m2, R, X in loads:
        c.ld_card(t, tag, m1, m2, R, X, 0)
    c.ex_card(0, src[0], src[1], 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, deck["f"], 0)
    c.rp_card(0, M.N_TH, M.N_PH, 0, 0, 0, 0, 0.0, 0.0, M.D_TH, M.D_PH, 0, 0)
    G = np.array(c.get_radiation_pattern(0).get_gain(), dtype=float)
    if G.shape == (M.N_PH, M.N_TH):
        G = G.T
    sky = M.integrate_pattern(np.maximum(G, -999.0))
    ip = c.get_input_parameters(0)
    pin = 0.5 * float(np.sum((np.array(ip.get_voltage()) * np.conj(np.array(ip.get_current()))).real))
    sc = c.get_structure_currents(0)
    tags, I = np.array(sc.get_current_segment_tag()), np.array(sc.get_current())
    cnt, cur = {}, {}
    for t, i in zip(tags, I):
        cnt[int(t)] = cnt.get(int(t), 0) + 1
        cur[(int(t), cnt[int(t)])] = complex(i)
    return sky, pin, cur


def load_roles(a, deck):
    """{name: (segment indices in segments(deck), total impedance Z)} for every lossy LD 4 load."""
    info = deck["info"]
    segs = segments(deck)
    idx = {(s[0], s[1]): k for k, s in enumerate(segs)}
    roles = {}
    if info.get("coil_tag") is not None and a.loaded and a.coil_Q:
        n = info["coil_nseg"]
        roles["coil"] = ([idx[(info["coil_tag"], i)] for i in range(1, n + 1)],
                         M.coil_z(a.f_mhz, a.coil_uH, a.coil_Q, a.coil_C_pF))
    if info.get("shield_tag") is not None and a.coax_choke and complex(a.coax_choke).real > 0:
        roles["choke"] = ([idx[(info["shield_tag"], 1)]], complex(a.coax_choke))
    if info.get("probe_tag") is not None:
        roles["probe"] = ([idx[(info["probe_tag"], info["end_nseg"])]], complex(M.CM_PROBE_OHM, 0.0))
    known = {(t, m) for v in roles.values() for t, m in [(segs[k][0], segs[k][1]) for k in v[0]]}
    for ld in deck["ld"]:                  # any other lossy LD card: unknown to the guard, so it fails
        if ld[0] in (0, 4) and ld[4] != 0 and (ld[1], ld[2]) not in known:
            raise ClosureFailure(f"lossy LD card {ld} has no role in the closure guard; add it, do not skip it")
    return roles, segs


def _deck_loads(deck):
    """The deck's LD type 4 cards, one per segment: {(tag, seg): (R, X)} (the twin's own loads)."""
    out = {}
    for ld in deck["ld"]:
        if ld[0] == 4:
            for m in range(ld[2], ld[3] + 1):
                out[(ld[1], m)] = (ld[4], ld[5])
        elif ld[0] not in (2,):
            raise ClosureFailure(f"LD type {ld[0]} is not supported by the closure guard; it must fail, not skip")
    return out


def _line(deck, segs, own, place, Z, scale=R_SCALE):
    """T(c) through the tested load at R x 1 and R x scale on `place` (Z/n per segment). `own`: the tested
    load's segments in the deck, removed from it; every other load stays as the twin has it. T counts the
    booked loss of every load; c is the tested load's share."""
    base = {k: v for k, v in _deck_loads(deck).items() if k not in own}
    pts = []
    for s in (1.0, scale):
        z = complex(Z.real * s, Z.imag) / len(place)
        L = dict(base)
        for k in place:
            L[(segs[k][0], segs[k][1])] = (z.real, z.imag)
        sky, pin, cur = _run(deck, [(4, t_, m_, m_, R, X) for (t_, m_), (R, X) in L.items()], deck.get("src", (1, 1)))
        booked = {key: 0.5 * abs(cur[key]) ** 2 * R for key, (R, X) in L.items()}
        c = sum(booked[(segs[k][0], segs[k][1])] for k in place) / pin
        pts.append((c, (sky + sum(booked.values()) / pin)))
    (c1, t1), (c2, t2) = pts
    m = (t1 - t2) / (c1 - c2) if abs(c1 - c2) > 1e-9 else 0.0
    return t1 - m * c1, m, c1


def load_closure(a):
    """The guard for one model. Returns {load: dict(error, tol, share, ok, ...)}; never skips."""
    twin = a.perfect_lossless()
    deck = deck_of(twin)
    roles, segs = load_roles(a, deck)
    out = {}
    for name, (place, Z) in roles.items():
        cd = clean_deck(deck, segs[place[0]][0])
        csegs = segments(cd)
        cidx = {(s[0], s[1]): k for k, s in enumerate(csegs)}
        own = {(segs[k][0], segs[k][1]) for k in place}
        cplace = [cidx[key] for key in sorted(own, key=lambda x: (x[0], x[1]))]
        t0, m, c1 = _line(cd, csegs, own, cplace, Z)
        err = m / t0
        tol = LOAD_TOL.get(name, DEFAULT_TOL)
        out[name] = dict(error=err, tol=tol, share=c1, T0=t0, chain=sorted({csegs[k][0] for k in range(len(csegs))}),
                         ok=abs(err) <= tol or abs(err) * c1 <= IMMATERIAL)
    if not out and (a.coax_choke or (a.loaded and a.coil_Q)):
        raise ClosureFailure("a model with a lumped load yielded no load to check")
    return out


def agt_line(a, shield_frac=None):
    """models.agt_parts' assumption: the twin's T is linear in the shield share. Slopes from the choke's
    (R x 1, R x 4) and (R x 4, R x 16): they must agree within LINE_TOL (relative) or LINE_ABS, unless the
    correction agt_parts applies at this row's share is immaterial (< IMMATERIAL). Returns
    (slope_14, slope_416, correction, ok)."""
    zc = complex(a.coax_choke)
    pts = []
    for s in (1.0, R_SCALE, R_SCALE ** 2):
        T, c = M.agt_twin(replace(a, coax_choke=complex(zc.real * s, zc.imag)))
        pts.append((c, T))
    s14 = (pts[0][1] - pts[1][1]) / (pts[0][0] - pts[1][0])
    s416 = (pts[1][1] - pts[2][1]) / (pts[1][0] - pts[2][0])
    corr = 0.0 if shield_frac is None else s14 * (shield_frac - pts[0][0])
    ok = abs(s14 - s416) <= max(LINE_ABS, LINE_TOL * abs(s14)) or abs(corr) < IMMATERIAL
    return s14, s416, corr, ok


# ------------------------------------------------------------------ the reference set
def reference_set():
    """The shielded loaded rows where the choke matters (80 m, 40 m), a 20 m shielded row, and a coil
    row with the ideal choke; each at its own operating point (solved here, rule of the engine)."""
    import compute as SC
    base = dict(mode="CW", erp_cap_W=None, eps_r=3.5, soil_name="avg", soil=[0.005, 13.0], radial_kind="sym",
                radial_factor=1.0, radial_length="1.00 x sym", offsets_pct=[], n=2, feed_ft=5.0, tip_ft=None,
                whip_mode="1/4", coax_ft=25.0, radio_end="ground")
    cfgs = {
        "80 m stack, K9YC choke": dict(base, band="80 m", f_mhz=3.55, seg_lo=3.5, seg_hi=3.6, loaded=True,
                                       coil_Q=47.0, radial_ft=24.25, loading="mo3", choke_ohm="k9yc"),
        "40 m stack, K9YC choke": dict(base, band="40 m", f_mhz=7.0625, seg_lo=7.0, seg_hi=7.125, loaded=True,
                                       coil_Q=47.0, radial_ft=24.25, loading="mo3", choke_ohm="k9yc"),
        "20 m 2 x 17.3 ft, K9YC choke": dict(base, band="20 m", f_mhz=14.075, seg_lo=14.0, seg_hi=14.15,
                                             loaded=False, coil_Q=None, radial_ft=17.3, choke_ohm="k9yc"),
        "60 m stack, ideal choke": dict(base, band="60 m", f_mhz=5.3565, seg_lo=5.33, seg_hi=5.405, loaded=True,
                                        coil_Q=47.0, radial_ft=24.1667, loading="mo3", choke_ohm=None),
    }
    out = {}
    for lab, cfg in cfgs.items():
        r = SC.run_config(cfg, sweep=False)
        op = r["ops"][0]
        out[lab] = replace(SC.antenna_of(cfg), whip_ft=op["whip_ft"],
                           coil_uH=op["coil_uH"] if cfg["loaded"] else 0.0)
    return out


def main():
    bad = 0
    for lab, a in reference_set().items():
        for name, d in load_closure(a).items():
            bad += not d["ok"]
            print(f"{lab:<30} {name:<6} booking error {100 * d['error']:+6.2f} % (tol {100 * d['tol']:.1f} %), "
                  f"share {d['share']:.4f} (clean-fed chain of {len(d['chain'])} wires): {'ok' if d['ok'] else 'FAIL'}")
        if a.coax_choke:
            sf = M.solve(a)["shield_frac"]
            s14, s416, corr, ok = agt_line(a, sf)
            bad += not ok
            print(f"{lab:<30} agt line: slope {s14:+.4f} (R x1-4) against {s416:+.4f} (R x4-16); correction at the "
                  f"row's share {corr:+.4f}: {'ok' if ok else 'FAIL'}")
    print("closure guard:", "PASS" if not bad else f"FAIL ({bad})")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
