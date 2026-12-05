#!/usr/bin/env python3
"""Closure guard for the EFHW builder's lumped loads (extends sweep/closure.py; does not weaken it).

sweep/closure.py records models.build only (deck_of), so its reference set is the engine's. This module
records sweep/efhw_models.build the same way (closure._recording) and applies closure's own machinery
(segments, clean_deck, _run, _line) and tolerances (LOAD_TOL['choke'] 1 %, IMMATERIAL 0.002 of P_in):

  load_closure(e)   the K9YC choke's booking error e in its clean-fed chain: the shield cut out of the
                    twin and fed by a riser of the shield's radius from the perfect ground plane to the
                    return node J. Where J is a junction of >= 3 wires (R1-R3: radiator, counterpoise,
                    shield) this is exactly closure.clean_deck; where J joins only the radiator and the
                    shield (R5, R6) closure.clean_chain would return the whole antenna (no junction bounds
                    the chain), so the shield is cut at J explicitly. Both are asserted to agree where both
                    apply. The guard never skips: an unknown lossy load or a chain it cannot cut raises.
  agt_line(e, c)    the assumption agt_parts rests on: the whole twin's T is linear in the choke's share
                    between R x 1, x 4, x 16 (LINE_TOL 10 % or LINE_ABS), or the correction at the row's
                    share is immaterial.
  twin_budget(e)    the whole lossless twin's budget (sky + booked choke) / P_in: what the AGT corrects.

    .venv/bin/python sweep/efhw_closure.py [workers]   # the reference set at the matrix's grids; exit 0 = PASS
"""
import os
import sys
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import closure as CL          # noqa: E402
import efhw_models as E       # noqa: E402
import models as M            # noqa: E402

ClosureFailure = CL.ClosureFailure


def deck_of(e):
    """Record efhw_models.build(e): wires, LD cards, the EX card, info (closure's deck format). The source
    tag is asserted to be 1 (closure.clean_deck hard-codes (1, 1) for a chain with no 3-wire junction;
    review gap 3): a builder change that moved it fails here."""
    deck = {"wires": [], "ld": [], "f": e.f_mhz, "ex": []}
    import PyNEC
    real = PyNEC.nec_context
    with CL._recording(deck):
        inner = PyNEC.nec_context

        class _Ex:
            def __init__(self):
                self._c = inner()

            def ex_card(self, *a):
                deck["ex"].append(a)
                return self._c.ex_card(*a)

            def __getattr__(self, k):
                return getattr(self._c, k)
        PyNEC.nec_context = _Ex
        try:
            _, info = E.build(e)
        finally:
            PyNEC.nec_context = inner
    assert PyNEC.nec_context is real
    if [(x[1], x[2]) for x in deck["ex"]] != [(1, 1)]:
        raise ClosureFailure(f"the source is not tag 1 segment 1: {deck['ex']}")
    deck["info"] = info
    return deck


def _shield_cut(deck):
    """The shield's wires fed by a riser at J (the shield's first point), shield radius."""
    info = deck["info"]
    roles = {w["tag"]: w["role"] for w in info["W"]}
    W = [w for w in deck["wires"] if roles[w[0]].startswith("sh_") or roles[w[0]] == "choke"]
    first = min(W, key=lambda w: w[0])
    J = first[2]
    seg = float(np.linalg.norm(np.subtract(first[3], first[2]))) / first[1]
    rt = max(w[0] for w in deck["wires"]) + 1
    riser = (rt, max(2, round(J[2] / seg)), (J[0], J[1], 0.0), tuple(J), first[4])
    return {"f": deck["f"], "info": info, "src": (rt, 1), "wires": [riser] + W,
            "ld": [ld for ld in deck["ld"] if ld[1] in {w[0] for w in W}]}


def load_roles(e, deck):
    info = deck["info"]
    segs = CL.segments(deck)
    idx = {(s[0], s[1]): k for k, s in enumerate(segs)}
    roles = {}
    if info["choke_tag"] is not None and complex(info["zc"]).real > 0:
        roles["choke"] = ([idx[(info["choke_tag"], 1)]], complex(info["zc"]))
    known = {(info["choke_tag"], 1)}
    for ld in deck["ld"]:
        # every LD card type must be known: 4 (lumped R + jX) only on a load with a role, 2 (distributed
        # series R-L-C, the insulation's L') only lossless; LD 0/1/3/5 and anything else fail (review gap 1)
        if ld[0] not in (2, 4):
            raise ClosureFailure(f"LD type {ld[0]} ({ld}) is not supported by the EFHW closure guard")
        if ld[0] == 2 and ld[4] != 0:
            raise ClosureFailure(f"lossy distributed LD 2 card {ld} has no role in the EFHW closure guard")
        if ld[0] == 4 and ld[4] != 0 and (ld[1], ld[2]) not in known:
            raise ClosureFailure(f"lossy LD card {ld} has no role in the EFHW closure guard")
    src = [w for w in info["W"] if w["tag"] == 1][0]
    if src["role"] not in ("rad", "box"):
        raise ClosureFailure("the source must be on tag 1 (the radiator's first segment or the box lead)")
    return roles, segs


def load_closure(e):
    """{load: dict(error, tol, share, ok, cut)} for every lossy load of e's twin. Never skips."""
    twin = e.perfect_lossless()
    deck = deck_of(twin)
    roles, segs = load_roles(e, deck)
    out = {}
    for name, (place, Z) in roles.items():
        tag = segs[place[0]][0]
        try:
            comp, jp = CL.clean_chain(deck, tag)
        except ClosureFailure:
            raise
        if jp is not None:
            cd = CL.clean_deck(deck, tag)
            mine = _shield_cut(deck)
            if sorted(w[0] for w in cd["wires"][1:]) != sorted(w[0] for w in mine["wires"][1:]):
                raise ClosureFailure("closure.clean_deck and the explicit shield cut disagree on the chain")
            how = "closure.clean_deck (J is a junction of >= 3 wires)"
        else:
            cd = _shield_cut(deck)
            how = "explicit shield cut at J (J joins radiator and shield only)"
        csegs = CL.segments(cd)
        cidx = {(s[0], s[1]): k for k, s in enumerate(csegs)}
        own = {(segs[k][0], segs[k][1]) for k in place}
        cplace = [cidx[key] for key in sorted(own)]
        t0, m, c1 = CL._line(cd, csegs, own, cplace, Z)
        err = m / t0
        tol = CL.LOAD_TOL.get(name, CL.DEFAULT_TOL)
        out[name] = dict(error=err, tol=tol, share=c1, T0=t0, cut=how, n_wires=len(cd["wires"]),
                         ok=abs(err) <= tol or abs(err) * c1 <= CL.IMMATERIAL)
    if not out and e.choke_imp() not in (None, "ideal"):
        raise ClosureFailure("a model with a lossy choke yielded no load to check")
    return out


def agt_line(e, shield_frac=None):
    """(s_14, s_416, correction at the row's share, ok) for the whole twin (closure.agt_line's test)."""
    zc = complex(e.choke_imp())
    pts = []
    for s in (1.0, CL.R_SCALE, CL.R_SCALE ** 2):
        T, c = E.agt_twin(replace(e, choke_rs=("Z", zc.real * s, zc.imag)))
        pts.append((c, T))
    s14 = (pts[0][1] - pts[1][1]) / (pts[0][0] - pts[1][0])
    s416 = (pts[1][1] - pts[2][1]) / (pts[1][0] - pts[2][0])
    corr = 0.0 if shield_frac is None else s14 * (shield_frac - pts[0][0])
    ok = abs(s14 - s416) <= max(CL.LINE_ABS, CL.LINE_TOL * abs(s14)) or abs(corr) < CL.IMMATERIAL
    return s14, s416, corr, ok, pts


def twin_budget(e):
    """The whole twin: (sky, booked choke share, T = sky + choke)."""
    r = E.run_nec(e.perfect_lossless())
    return r["sky"], r["choke_frac"], r["sky"] + r["choke_frac"]


GRIDS = {"40 m": (0.5, 0.25), "20 m": (0.5, 0.25), "17 m": (0.5, 0.25), "15 m": (0.25, 0.125), "10 m": (0.25, 0.125)}  # the matrix's
FALLBACK_STAKE = 0.5           # dB: an AGT-line fallback with more than this at stake fails here, and its row's AGT-scaled
                               # cells print n/q in sweep/efhw_report.py (review F4, F16)


def reference_set():
    """(label, EFHW, expect) at the grids the matrix uses (both grids on every band). expect None: every check must pass
    (a line fallback with at most FALLBACK_STAKE dB at stake is recorded; more fails). expect a set of flags: a detection case, which passes
    only if run_row raises every flag in it (B3: the resonant-return and resonant-twin guards must bite)."""
    out = []
    for band in ("40 m", "20 m", "15 m", "10 m"):        # the matrix's central choke (review F16)
        for ret in ("R1", "R5", "R6"):
            out.append((f"{band} sloper 29 ft {ret} k9yc", E.EFHW(E.BANDS[band], "sloper_low", feed_ft=5.0, end_ft=29.0, ret=ret,
                                                                  choke_rs="k9yc"), None))
    shapes = (("inverted-L 29 ft horizontal", dict(shape="invL", feed_ft=5.0, top_ft=29.0, end_ft=29.0)),
              ("inverted-V apex 29 ft end 5 ft", dict(shape="invV", feed_ft=5.0, top_ft=29.0, end_ft=5.0)),
              ("horizontal 25 ft", dict(shape="horiz", feed_ft=25.0, top_ft=25.0, end_ft=25.0)))
    for band in ("40 m", "10 m"):
        for nm, kw in shapes:
            for ret in ("R1", "R5", "R6"):
                out.append((f"{band} {nm} {ret} k9yc", E.EFHW(E.BANDS[band], ret=ret, choke_rs="k9yc", **kw), None))
    for ret in ("R1", "R5", "R6"):
        out.append((f"17 m vertical 29 ft mast {ret} k9yc", E.EFHW(E.BANDS["17 m"], "vert", feed_ft=29.0 - 26.425, wire_ft=26.425,
                                                                   ret=ret, choke_rs="k9yc"), None))
    for band in ("40 m", "20 m", "15 m", "10 m"):
        for ret in ("R1", "R5", "R6"):
            out.append((f"{band} sloper 29 ft {ret}", E.EFHW(E.BANDS[band], "sloper_low", feed_ft=5.0, end_ft=29.0, ret=ret,
                                                             choke_rs=5000.0), None))
    for band in ("40 m", "10 m"):
        out.append((f"{band} sloper feed-high 29->5 R6 5 ft (choke on the drop)",
                    E.EFHW(E.BANDS[band], "sloper_high", feed_ft=29.0, end_ft=5.0, ret="R6", choke_at_ft=5.0,
                           choke_rs=5000.0, coax_ft=35.0), None))
    out.append(("15 m sloper 29 ft R2, 13 ft counterpoise (resonant return)",
                E.EFHW(E.BANDS["15 m"], "sloper_low", end_ft=29.0, ret="R2", cp_ft=13.0, cp_route="ground",
                       choke_rs=5000.0, choke_at_ft=10.0), {"RES-RETURN"}))
    out.append(("40 m sloper 29 ft R3, 13 ft counterpoise (twin on a resonance)",
                E.EFHW(E.BANDS["40 m"], "sloper_low", end_ft=29.0, ret="R3", cp_ft=13.0, cp_route="ground"), {"NO-AGT"}))
    return out


def check(lab, e0, expect):
    """[(label, grid, check, status, detail)]; status ok | fallback | FAIL."""
    rows = []
    band = [b for b, f in E.BANDS.items() if abs(f - e0.f_mhz) < 1e-6][0]
    for sg in GRIDS[band]:
        e = replace(e0, seg_ft=sg)
        row = E.run_row(e)
        if expect:
            miss = set(expect) - set(row["flags"])
            rows.append((lab, sg, "detection", "FAIL" if miss else "ok",
                         f"flags {row['flags']}; expected {sorted(expect)}" + (f"; reject: {row['agt_reject']}" if row["agt_reject"] else "")))
            continue
        rows.append((lab, sg, "AGT acceptance", "FAIL" if row["agt_reject"] else "ok",
                     f"AGT {row['agt_dB']:+.2f} dB, twin G ratio {row['twin_G_ratio']:.2f}" + (f": {row['agt_reject']}" if row["agt_reject"] else "")))
        if row.get("agt_line") is False:              # F16: the fallback's stake, enforced
            sdb = 10 * np.log10(1 + abs(row["agt_stake"]))
            rows.append((lab, sg, "fallback stake", "FAIL" if sdb > FALLBACK_STAKE else "ok",
                         f"{sdb:.2f} dB at stake (limit {FALLBACK_STAKE} dB)"))
        for name, d in load_closure(e).items():
            rows.append((lab, sg, f"{name} booking", "ok" if d["ok"] else "FAIL",
                         f"{100 * d['error']:+.2f} % (tol {100 * d['tol']:.1f} %), share {d['share']:.3f}, {d['cut']}"))
        if e.choke_imp() not in (None, "ideal"):
            s14, s416, corr, ok, _ = agt_line(e, E.run_nec(e)["choke_frac"])
            st = "ok" if ok else "fallback"        # agt_parts' defined behaviour; the stake is the row's AGT-FALLBACK flag
            rows.append((lab, sg, "agt line", st, f"slopes {s14:+.4f} / {s416:+.4f}, correction at the row's share {corr:+.4f}"
                         + (" (agt_parts uses the single twin)" if not ok else "")))
    return rows


def _job(a):
    return check(*a)


def main(workers=None):
    import multiprocessing as mp
    refs = reference_set()
    if workers and workers > 1:
        with mp.Pool(workers) as pool:
            res = pool.map(_job, refs)
    else:
        res = [check(*r) for r in refs]
    bad = 0
    for rows in res:
        for lab, sg, chk, st, det in rows:
            bad += st == "FAIL"
            print(f"{lab:<62} {sg:5.3f} ft  {chk:<15} {st:<8} {det}")
    nf = sum(st == "fallback" for rows in res for _, _, _, st, _ in rows)
    print(f"EFHW closure guard: {'PASS' if not bad else f'FAIL ({bad})'} ({nf} AGT-line fallbacks recorded with their stake)")
    return bad


if __name__ == "__main__":
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sys.exit(1 if main(nw) else 0)
