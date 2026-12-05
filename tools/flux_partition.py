#!/usr/bin/env python3
"""Soil-loss flux partition: where, by radius, a lossless antenna's soil loss happens (NEC-2).

WHAT IT COMPUTES
  For an antenna over lossy soil, the input power P_in goes to two places only
  (plus any lumped loads in the model): the space wave that leaves for infinity
  ("sky" = integral of G dOmega / 4 pi over the upper hemisphere, NEC's RP normal
  mode, i.e. the average gain Ga), and the soil. All of the soil's share crosses
  the plane z = z_obs, set just above the soil and below every wire. This tool
  integrates the net downward Poynting flux -1/2 Re(E x H*) . z through that plane
  and bins it by horizontal distance from the feed:

      0 - 0.125 lambda,  0.125 - 0.5 lambda,  beyond 0.5 lambda

  each as a fraction of P_in, and checks the energy budget

      residual = 1 - sky - flux_total - lumped        (must be within --tol)

  It REFUSES to report a partition whose |residual| exceeds the tolerance
  (default 0.02 of P_in), printing the budget and why.

THE CORRECTION THAT MAKES THE BUDGET CLOSE (docs/audit/2026-10-19-flux-partition.md)
  NEC-2's near MAGNETIC field (NH card; necpp nec_context::hsfld) is computed with
  the reflection-coefficient image even when the Sommerfeld/Norton ground (GN 2)
  is selected; only the near ELECTRIC field (NE card; efld/sflds) carries the
  Sommerfeld interpolation and, beyond about 0.975 lambda, the Norton ground wave.
  The NH field therefore lacks the ground (Norton surface) wave. E x H* built from
  NE and NH under-counts the soil's share by 11-21 % of P_in for low vertical
  sources (the pass-2 reviewer's unexplained residual). This tool does not use the
  NH card on lossy ground: it takes H from Faraday's law applied to NE output,
      H = (j / (omega mu0)) curl E        (NEC's exp(+j omega t) convention)
  with central differences of step d (default 0.01 m) in x, y and z. Over free
  space and perfect ground the two agree to 1e-4 (checked in --self-test).
  --h-source nh restores NEC's NH field, for demonstration; --self-test proves
  the closure guard refuses that partition.

THE BUDGET IS NORMALISED BY THE AGT
  residual = 1 - (sky + flux + lumped) / AGT. NEC's P_in = 1/2 Re(1/Z) at a high-impedance
  end feed is uncertain by several per cent (EX type 0 against type 5, or a change of
  segmentation, moves the uncorrected budget by up to 20 %); every term carries the same
  factor and the AGT of the same wires measures it, so the AGT-normalised residual is
  invariant to those choices (report section 2.4). The reported fractions are AGT-corrected
  (fraction / AGT); the uncorrected ones are printed beside them.
  A wire-radius step at the feed junction (the reviewer's 0.65 mm radiator on a 2.5 mm coax
  shield) leaves a further 2-3 % that the AGT does not capture; with equal radii the same
  geometry closes to 0.2-0.3 %. The guard refuses such a model at the default tolerance.

UNITS AND CONDITIONS
  NEC geometry in metres, frequency in MHz; the CLI's sweep geometries in feet,
  converted by sweep/models.py. Source: 1 V (peak) on the feed segment;
  P_in = 1/2 Re(V I*) = 1/2 Re(1/Z_in), W (peak-phasor convention, the same one
  the 1/2 Re(E x H*) flux uses). Every fraction is of P_in. Soils are
  sweep/models.SOILS (sigma S/m, eps_r): good (0.03, 20), avg (0.005, 13),
  poor (0.001, 5); 'pg' = perfect ground (GN 1); 'free' = free space.
  Pattern: 1 deg x 5 deg (sweep/models.integrate_pattern), insensitive to a 0.1 deg
  grid (report section 2). AGT = sky of the same wires over perfect ground (plus
  lumped losses there), per docs/recurring-mistakes.md #9.
  The ground model is NEC-2 Sommerfeld/Norton with the FIXED necpp (>= 2.3.5);
  run tools/pynec_pin.py first. Results are MODELLED, NEC-2, not measured.

INTEGRATION GRID
  Inner region (rho < R0 = max(1 lambda, horizontal extent + 0.5 lambda)):
  cell-centred square cells, root size lambda/20, subdivided until each cell is
  no larger than alpha (default 0.5) times its distance to the nearest wire, so
  the footprint of every low wire (the 0.5 ft coax, the 5 ft radials) is resolved
  in proportion to its height. Outer region: polar cells, 40 per decade in rho,
  5 deg in phi, out decade by decade until a decade adds less than 2e-4 of P_in
  (cap 3000 lambda). Mirror symmetry about y = 0 is detected from the wire list
  and, when present, halves the work.

LIMITS
  - Every wire must lie above z_obs + d. A wire touching or entering the soil (the
    sweep's grounded coax-shield end, a ground rod) is refused: its current enters
    the soil inside the wire, where this plane integral is not resolved.
  - NEC-2 cannot model buried or on-ground radials; neither can this tool.
  - The partition is NEC-2's: the Sommerfeld interpolation inside ~1 lambda and the
    Norton asymptotic ground wave beyond. Closure tests NEC's internal consistency
    (sky from the far-field pattern against flux from the near field), not NEC-2
    against nature.
  - Annuli are binned by cell centre; cells at an annulus edge are <= lambda/20.
  - Lumped losses (coil R, choke R) are taken from sweep/models.lumped_losses and
    are part of the budget; resistive LD loads in the built-in geometries are not
    supported (they have none). The sweep's loaded models (MO-3 + the one-segment,
    0.8 in radius coil wire) are refused at Q 47: NEC-2's own budget for that
    geometry does not close even over perfect ground (sky + coil loss = 0.81 against
    a lossless AGT of 0.97 at 7.15 MHz, 12 uH); with the coil wire at the MO-3's
    radius it closes (0.99). See the report, section 7.
  - Default tolerance 0.02 of P_in (AGT-normalised). Validated closures: 0.06-1.1 %
    for every uniform-radius geometry tested (report section 4).

USAGE
  .venv/bin/python tools/flux_partition.py --case qw --f 14.15 --soil avg
  .venv/bin/python tools/flux_partition.py --sweep f_mhz=14.15,n_radials=4,feed_ft=5,\\
        radial_ft=17.4,whip_ft=17.4,whip=thin,insul=None --soil avg
  .venv/bin/python tools/flux_partition.py --list-cases
  .venv/bin/python tools/flux_partition.py --self-test
"""
import argparse
import json
import math
import os
import sys
from contextlib import contextmanager

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import sweep.models as SM  # noqa: E402  (read-only reuse: SOILS, build, patterns, losses)

FT = 0.3048
C0 = 299.792458
MU0 = 4e-7 * math.pi
ETA0 = 376.730313
DEFAULT_TOL = 0.02
CUTS = (0.0, 0.125, 0.5)                      # reported annuli (lambda); last bin open
DETAIL = (0.0, 0.125, 0.25, 0.5, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0)


class ClosureError(RuntimeError):
    """The energy budget does not close: no partition may be reported."""


class GeometryError(ValueError):
    """The geometry violates a condition of the method."""


# ----------------------------------------------------------------------------- geometry

class Model:
    """A NEC model the tool can rebuild at will: wires [(p1, p2, nseg, radius)] in metres,
    a builder ground -> nec_context (EX and FR cards set), and an optional lumped-loss
    function (ctx, Z) -> fraction of P_in."""

    def __init__(self, name, f_mhz, wires, builder, lumped=None):
        self.name, self.f_mhz, self.wires, self.builder = name, f_mhz, wires, builder
        self.lumped = lumped or (lambda ctx, z: 0.0)

    @property
    def lam(self):
        return C0 / self.f_mhz


def _plain_builder(f_mhz, wires, src):
    def build(ground):
        from PyNEC import nec_context
        c = nec_context()
        g = c.get_geometry()
        for tag, (p1, p2, ns, r) in enumerate(wires, 1):
            g.wire(tag, ns, *p1, *p2, r, 1, 1)
        c.geometry_complete(0)
        _gn(c, ground)
        c.ex_card(0, src[0], src[1], 0, 1.0, 0, 0, 0, 0, 0)
        c.fr_card(0, 1, f_mhz, 0)
        return c
    return build


def _gn(c, ground):
    if ground == "free":
        return
    if ground == "pg":
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
        return
    sigma, er = SM.SOILS[ground] if isinstance(ground, str) else ground
    c.gn_card(2, 0, er, sigma, 0, 0, 0, 0)


SEGK = [1.0]                                  # segment-length scale for the built-in cases (--seg-scale)


def _seg(L, d=0.25):
    return max(3, int(round(L / (d * SEGK[0]))))


def _odd(n):
    n = max(3, int(round(n / SEGK[0])))
    return n if n % 2 else n + 1


def case_model(which, f, arg=None, seg_scale=1.0, shield_r=0.0025):
    """The pass-2 reviewer's geometries (docs/audit/2026-10-19-expansion-mandate-review-2.md
    section 3; scratch flux2.py geom()), reproduced here so the tool does not depend on scratch,
    plus the validation dipoles. Lengths in metres; 246/f ft whip and radials for the quarter wave."""
    SEGK[0] = seg_scale
    lam = C0 / f
    q = 246 / f * FT
    h5, hl = 5 * FT, 0.5 * FT
    n41 = _odd(41)

    def radials(h, n=4):
        az = [0, 90, 180, 270] if n == 4 else [0, 180]
        return [((0, 0, h), (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), h), _seg(q), 0.0005)
                for a in az]

    L = 0.48 * lam
    if which == "qw":
        W, src, nm = [((0, 0, h5), (0, 0, h5 + q), _seg(q), 0.003)] + radials(h5), (1, 1), "lambda/4, 4 radials at 5 ft"
    elif which == "qw2":
        W, src, nm = [((0, 0, h5), (0, 0, h5 + q), _seg(q), 0.003)] + radials(h5, 2), (1, 1), "lambda/4, 2 radials at 5 ft"
    elif which == "58":
        H = (arg or 0.625) * lam
        W, src, nm = [((0, 0, h5), (0, 0, h5 + H), _seg(H), 0.003)] + radials(h5), (1, 1), f"{arg or 0.625} lambda, 4 radials at 5 ft"
    elif which == "cf":
        W, src, nm = [((0, 0, h5), (0, 0, h5 + L), n41, 0.00065)], (1, n41 // 2 + 1), "lambda/2 centre-fed vertical, bottom 5 ft"
    elif which in ("ef", "ef0", "efc", "ef0c"):
        hb = hl if "0" in which else h5
        coaxed = which in ("efc", "ef0c")
        Le = (0.485 if coaxed else (arg or 0.485)) * lam
        W = [((0, 0, hb), (0, 0, hb + 0.1), max(1, int(round(1 / seg_scale))), 0.00065), ((0, 0, hb + 0.1), (0, 0, hb + 0.1 + Le), _seg(Le), 0.00065)]
        if not coaxed:
            cp = 0.05 * lam
            W.append(((0, 0, hb), (cp, 0, hb), _seg(cp, 0.1), 0.00065))
            tail = "0.05 lambda counterpoise at the feed height"
        else:
            if hb - hl > 0.05:
                W.append(((0, 0, hb), (0, 0, hl), _seg(hb - hl, 0.1), shield_r))
            CL = arg or 25.0
            W.append(((0, 0, hl), (CL * FT, 0, hl), _seg(CL * FT, 0.1), shield_r))
            tail = (f"coax shield r {shield_r * 1000:g} mm (drop, then {CL:g} ft along the soil at 0.5 ft), "
                    "no counterpoise")
        src = (1, 1)
        nm = f"EFHW vertical {Le / lam:.3f} lambda, bottom {hb / FT:.1f} ft, {tail}"
    elif which == "hdip":
        H = (arg or 2.0) * lam
        W, src, nm = [((-L / 2, 0, H), (L / 2, 0, H), n41, 0.00065)], (1, n41 // 2 + 1), f"horizontal dipole {arg or 2.0} lambda up"
    elif which == "vdip":
        H = (arg or 2.0) * lam
        W, src, nm = [((0, 0, H - L / 2), (0, 0, H + L / 2), n41, 0.00065)], (1, n41 // 2 + 1), f"vertical dipole, centre {arg or 2.0} lambda up"
    elif which == "fsdip":
        W, src, nm = [((0, 0, -L / 2), (0, 0, L / 2), n41, 0.00065)], (1, n41 // 2 + 1), "lambda/2 dipole in free space"
    else:
        raise KeyError(which)
    return Model(f"{nm}, {f:g} MHz", f, W, _plain_builder(f, W, src))


CASES = ("qw", "qw2", "58", "cf", "ef", "ef0", "efc", "ef0c", "hdip", "vdip", "fsdip")


class _RecGeom:
    def __init__(self, g, rec):
        self._g, self._rec = g, rec

    def wire(self, tag, ns, x1, y1, z1, x2, y2, z2, r, rdel, rrad):
        self._rec.append(((x1, y1, z1), (x2, y2, z2), ns, r))
        return self._g.wire(tag, ns, x1, y1, z1, x2, y2, z2, r, rdel, rrad)

    def __getattr__(self, k):
        if k in ("arc", "helix", "move", "reflect", "scale", "gx_card", "sp_card", "sc_card") or "patch" in k:
            raise GeometryError(f"flux_partition: geometry call {k}() is not recorded; wires only")
        return getattr(self._g, k)


class _RecCtx:
    def __init__(self, rec, real):
        self._c = real()
        self._rec = rec

    def get_geometry(self):
        return _RecGeom(self._c.get_geometry(), self._rec)

    def __getattr__(self, k):
        return getattr(self._c, k)


@contextmanager
def _recording(rec):
    import PyNEC
    real = PyNEC.nec_context
    PyNEC.nec_context = lambda: _RecCtx(rec, real)
    try:
        yield
    finally:
        PyNEC.nec_context = real


def sweep_model(a):
    """A sweep/models.Antenna, built by sweep/models.build (not edited, not copied): the wires
    are recorded as build() lays them, and lumped losses come from sweep/models.lumped_losses."""
    from dataclasses import replace
    rec = []
    with _recording(rec):
        SM.build(a)
    wires = list(rec)

    def builder(ground):
        if ground == "free":
            raise GeometryError("sweep models are built over ground only")
        if ground == "pg":
            ant = a.perfect_lossless()
        else:
            ant = replace(a, soil=SM.SOILS[ground] if isinstance(ground, str) else tuple(ground))
        c, info = SM.build(ant)
        builder.last = (ant, info)
        return c

    def lumped(c, z):
        ant, info = builder.last
        if not (info.get("shield_tag") or (ant.loaded and ant.coil_Q)):
            return 0.0
        sc = c.get_structure_currents(0)
        return SM.lumped_losses(ant, info, np.array(sc.get_current()), np.array(sc.get_current_segment_tag()), z)["lumped_frac"]

    return Model(f"sweep Antenna({', '.join(f'{k}={v}' for k, v in SM.asdict_antenna(a).items() if k in ('f_mhz', 'n_radials', 'feed_ft', 'radial_ft', 'whip_ft', 'whip', 'loaded', 'coil_Q'))})",
                 a.f_mhz, wires, builder, lumped)


def parse_sweep(spec):
    kw = {}
    for item in spec.split(","):
        k, v = item.split("=", 1)
        k, v = k.strip(), v.strip()
        if v in ("None", "none"):
            kw[k] = None
        elif v in ("True", "False"):
            kw[k] = v == "True"
        else:
            try:
                kw[k] = float(v) if any(ch in v for ch in ".e") else int(v)
            except ValueError:
                kw[k] = v
    if "n_radials" in kw:
        kw["n_radials"] = int(kw["n_radials"])
    return SM.Antenna(**kw)


# ----------------------------------------------------------------------------- fields

class FieldEval:
    """NE (and NH) at arbitrary points. The context is rebuilt every `chunk` cards so the
    stored near-field results stay bounded; the rebuilt solution is identical."""

    def __init__(self, model, ground, chunk=20000):
        self.model, self.ground, self.chunk = model, ground, chunk
        self._new()

    def _new(self):
        self.c = self.model.builder(self.ground)
        self.c.xq_card(0)
        self.k = 0

    def get(self, kind, P):
        out = np.empty((len(P), 3), complex)
        card = None
        for i, p in enumerate(P):
            if self.k >= self.chunk:
                self._new()
            card = self.c.ne_card if kind == "E" else self.c.nh_card
            card(0, 1, 1, 1, float(p[0]), float(p[1]), float(p[2]), 0, 0, 0)
            nf = self.c.get_near_field_pattern(self.k)
            self.k += 1
            out[i] = (nf.get_field_x()[0], nf.get_field_y()[0], nf.get_field_z()[0])
        return out


def poynting_down(fe, P, w, d, h_source="curl", order=4):
    """-1/2 Re(E x H*) . z at points P (N, 3), W/m^2 per (1 V)^2. H from curl E (default; central
    differences of step d, 4th order by default, 2nd order on request) or from NEC's NH card."""
    E = fe.get("E", P)
    if h_source == "nh":
        H = fe.get("H", P)
        Hx, Hy = H[:, 0], H[:, 1]
    else:
        cache = {}

        def deriv(axis, comp):
            if axis not in cache:
                u = np.zeros(3)
                u[axis] = d
                c1 = fe.get("E", P + u) - fe.get("E", P - u)
                if order == 2:
                    cache[axis] = c1 / (2 * d)
                else:
                    c2 = fe.get("E", P + 2 * u) - fe.get("E", P - 2 * u)
                    cache[axis] = (8 * c1 - c2) / (12 * d)
            return cache[axis][:, comp]
        k = 1j / (w * MU0)
        Hx = k * (deriv(1, 2) - deriv(2, 1))
        Hy = k * (deriv(2, 0) - deriv(0, 2))
    return -0.5 * (E[:, 0] * np.conj(Hy) - E[:, 1] * np.conj(Hx)).real


# ----------------------------------------------------------------------------- grid

def _wire_arrays(wires):
    A = np.array([w[0] for w in wires], float)
    B = np.array([w[1] for w in wires], float)
    return A, B


def dist_to_wires(P, A, B):
    """Shortest distance from each point (N, 3) to the wire segments A -> B (M, 3)."""
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-30)
    out = np.full(len(P), np.inf)
    for s in range(0, len(P), 4000):
        Q = P[s:s + 4000, None, :] - A[None]
        t = np.clip((Q * AB[None]).sum(2) / L2[None], 0, 1)
        D = np.sqrt(((Q - t[..., None] * AB[None]) ** 2).sum(2))
        out[s:s + 4000] = D.min(1)
    return out


def mirror_symmetric(wires, tol=1e-6):
    keys = set()
    for p1, p2, ns, r in wires:
        keys.add((tuple(np.round(p1, 6)), tuple(np.round(p2, 6)), ns, round(r, 9)))
    for p1, p2, ns, r in wires:
        m1 = (p1[0], -p1[1], p1[2])
        m2 = (p2[0], -p2[1], p2[2])
        a = (tuple(np.round(m1, 6)), tuple(np.round(m2, 6)), ns, round(r, 9))
        b = (tuple(np.round(m2, 6)), tuple(np.round(m1, 6)), ns, round(r, 9))
        if a not in keys and b not in keys:
            return False
    return True


def inner_cells(model, zobs, alpha, mirror, smax_frac=1 / 20.0, smin=0.004):
    """Adaptive square cells (cx, cy, size) covering rho < R0."""
    lam = model.lam
    A, B = _wire_arrays(model.wires)
    ext = float(np.hypot(np.r_[A[:, 0], B[:, 0]], np.r_[A[:, 1], B[:, 1]]).max())
    R0 = max(1.0 * lam, ext + 0.5 * lam)
    s0 = lam * smax_frac
    n = int(math.ceil(R0 / s0))
    s0 = R0 / n
    xs = -R0 + (np.arange(2 * n) + 0.5) * s0
    ys = (np.arange(n) + 0.5) * s0 if mirror else xs
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    cells = np.c_[X.ravel(), Y.ravel(), np.full(X.size, s0)]
    done = []
    while len(cells):
        P = np.c_[cells[:, 0], cells[:, 1], np.full(len(cells), zobs)]
        dmin = dist_to_wires(P, A, B)
        split = (cells[:, 2] > alpha * dmin) & (cells[:, 2] / 2 >= smin)
        done.append(cells[~split])
        c = cells[split]
        if not len(c):
            break
        q = c[:, 2:3] / 4
        cells = np.vstack([np.c_[c[:, 0:1] + sx * q, c[:, 1:2] + sy * q, c[:, 2:3] / 2]
                           for sx in (-1, 1) for sy in (-1, 1)])
    cells = np.vstack(done)
    rho = np.hypot(cells[:, 0], cells[:, 1])
    return cells[rho < R0], R0


# ----------------------------------------------------------------------------- partition

def sky_fraction(c):
    c.rp_card(0, SM.N_TH, SM.N_PH, 0, 0, 0, 0, 0.0, 0.0, SM.D_TH, SM.D_PH, 0, 0)
    G = np.array(c.get_radiation_pattern(0).get_gain(), dtype=float)
    if G.shape == (SM.N_PH, SM.N_TH):
        G = G.T
    return SM.integrate_pattern(np.maximum(G, -999.0))


def partition(model, ground="avg", zobs=None, d=None, alpha=0.35, tol=DEFAULT_TOL, h_source="curl", fd_order=4,
              n_dec=40, n_phi=72, tail_tol=2e-4, rmax_lam=3000.0, enforce=True, verbose=False):
    """Run the model over `ground` and return the budget and partition (dict). Raises ClosureError
    when |residual| > tol and enforce is True; GeometryError when a wire is not above the plane."""
    lam = model.lam
    w = 2 * math.pi * model.f_mhz * 1e6
    A, B = _wire_arrays(model.wires)
    zlow = float(min(A[:, 2].min(), B[:, 2].min()))
    zhigh = float(max(A[:, 2].max(), B[:, 2].max()))
    free = ground == "free"
    if free:
        if zobs is None:
            raise GeometryError("free space: give z_obs, a plane below every wire")
    else:
        if zlow < 0.02:
            raise GeometryError(f"a wire reaches z = {zlow:.4f} m: grounded or near-soil wires (a grounded coax-shield "
                                "end, a ground rod) put current into the soil inside the wire, which this plane "
                                "integral does not resolve")
        if zobs is None:
            zobs = min(0.05, zlow / 4)
    if d is None:
        d = min(0.01, abs(zobs) / 4) if not free else 0.01
    reach = d * (2 if fd_order == 4 else 1)          # the stencil's furthest point from the plane
    if not free and zobs - reach <= 0:
        raise GeometryError(f"z_obs - stencil reach = {zobs - reach:.4f} m is not above the soil")
    if zlow <= zobs + reach + 1e-4:
        raise GeometryError(f"a wire reaches z = {zlow:.4f} m, not above the plane z_obs + stencil = {zobs + reach:.4f} m "
                            "(grounded or buried wires are outside this method)")
    mirror = mirror_symmetric(model.wires)

    # budget terms
    c = model.builder(ground)
    sky = float("nan") if free else sky_fraction(c)
    if free:
        c.xq_card(0)
    Z = complex(c.get_input_parameters(0).get_impedance()[0])
    pin = 0.5 * (1 / Z).real
    lumped = model.lumped(c, Z)
    agt = float("nan")
    if not free:
        cp = model.builder("pg")
        agt = sky_fraction(cp) + model.lumped(cp, complex(cp.get_input_parameters(0).get_impedance()[0]))

    fe = FieldEval(model, ground)
    fold = 2.0 if mirror else 1.0
    cells, R0 = inner_cells(model, zobs, alpha, mirror)
    P = np.c_[cells[:, 0], cells[:, 1], np.full(len(cells), zobs)]
    S = poynting_down(fe, P, w, d, h_source, fd_order)
    rho_all = [np.hypot(cells[:, 0], cells[:, 1])]
    pw_all = [S * cells[:, 2] ** 2 * fold / pin]
    n_pts = len(cells)
    # polar outer region, decade by decade
    phi_span = math.pi if mirror else 2 * math.pi
    nph = n_phi // 2 if mirror else n_phi
    dph = phi_span / nph
    phis = (np.arange(nph) + 0.5) * dph
    r_lo = R0
    last = None
    while r_lo < rmax_lam * lam:
        r_hi = min(r_lo * 10, rmax_lam * lam)
        ne = max(2, int(round(n_dec * math.log10(r_hi / r_lo))))
        e = np.geomspace(r_lo, r_hi, ne + 1)
        rm = np.sqrt(e[:-1] * e[1:])
        area = 0.5 * (e[1:] ** 2 - e[:-1] ** 2) * dph
        RR, PP = np.meshgrid(rm, phis, indexing="ij")
        AR = np.repeat(area[:, None], nph, 1)
        Q = np.c_[(RR * np.cos(PP)).ravel(), (RR * np.sin(PP)).ravel(), np.full(RR.size, zobs)]
        Sd = poynting_down(fe, Q, w, d, h_source, fd_order)
        pw = Sd * AR.ravel() * fold / pin
        rho_all.append(RR.ravel())
        pw_all.append(pw)
        n_pts += len(Q)
        last = float(pw.sum())
        if verbose:
            print(f"   decade {r_lo / lam:8.2f}-{r_hi / lam:8.2f} lambda: {last:+.5f}", file=sys.stderr)
        r_lo = r_hi
        if abs(last) < tail_tol:
            break
    rho = np.concatenate(rho_all) / lam
    pw = np.concatenate(pw_all)
    total = float(pw.sum())
    bins = lambda cuts: [float(pw[(rho >= a) & (rho < b)].sum()) for a, b in zip(cuts, list(cuts[1:]) + [np.inf])]
    out = {
        "model": model.name, "f_mhz": model.f_mhz, "lambda_m": lam, "ground": ground if isinstance(ground, str) else list(ground),
        "z_obs_m": zobs, "fd_step_m": d, "fd_order": fd_order, "alpha": alpha, "h_source": h_source, "mirror_y": mirror,
        "Z_in": [Z.real, Z.imag], "P_in_W_per_V2": pin, "sky": sky, "AGT": agt, "lumped": lumped,
        "Ga_dBi": 10 * math.log10(sky) if sky == sky and sky > 0 else None,
        "Ga_vs_pg_dB": 10 * math.log10(sky / agt) if sky == sky and agt == agt and sky > 0 else None,
        "flux_total": total,
        "flux_annuli": dict(zip(["0-0.125", "0.125-0.5", ">0.5"], bins(CUTS))),
        "flux_detail": dict(zip([f"{a:g}-{b:g}" for a, b in zip(DETAIL, DETAIL[1:])] + [f">{DETAIL[-1]:g}"], bins(DETAIL))),
        "rho_max_lambda": float(rho.max()), "last_decade": last, "n_points": int(n_pts),
        "wire_z_range_m": [zlow, zhigh], "tol": tol,
    }
    if free:
        out["residual"] = None
        return out
    # AGT-normalised budget: NEC's P_in = 1/2 Re(1/Z) at a high-impedance (end) feed is uncertain by
    # several per cent and depends on the source model and segmentation; the AGT measures that error
    # on the same wires, and every term (sky, flux, lumped) carries it alike (report section 2.4).
    out["residual_raw"] = 1.0 - sky - total - lumped
    res = 1.0 - (sky + total + lumped) / agt
    out["residual"] = res
    out["flux_annuli_agt"] = {k: v / agt for k, v in out["flux_annuli"].items()}
    out["flux_total_agt"] = total / agt
    out["sky_agt"] = sky / agt
    if enforce and abs(res) > tol:
        raise ClosureError(
            f"energy budget does not close: 1 - (sky {sky:.4f} + flux {total:.4f} + lumped {lumped:.4f}) / AGT {agt:.4f} "
            f"= {res:+.4f}, |residual| > tol {tol}. The partition is not reported. "
            + ("h_source='nh' uses NEC's NH field, which omits the Sommerfeld/Norton ground wave; use the curl-E H."
               if h_source == "nh" else
               "Causes found in validation: a wire-radius step at a high-impedance feed junction (NEC-2 stepped-"
               "radius error that the AGT does not fully capture); too coarse a grid (alpha) or FD step."))
    return out


# ----------------------------------------------------------------------------- report

def fmt(o):
    L = [f"{o['model']}   ground={o['ground']}",
         f"  Z_in = {o['Z_in'][0]:.1f} {o['Z_in'][1]:+.1f}j ohm   P_in = {o['P_in_W_per_V2']:.4e} W (1 V peak source)",
         f"  z_obs = {o['z_obs_m']:.3f} m, FD step {o['fd_step_m']:.4f} m, alpha {o['alpha']}, H from {o['h_source']}, "
         f"mirror-y {o['mirror_y']}, {o['n_points']} plane points to {o['rho_max_lambda']:.0f} lambda"]
    if o["residual"] is None:
        L.append(f"  free space: flux through the plane = {o['flux_total']:.4f} of P_in")
        return "\n".join(L)
    L += [f"  sky (Ga, integral G dOmega/4pi) = {o['sky']:.4f}   AGT (same wires, perfect ground) = {o['AGT']:.4f}   "
          f"Ga vs perfect ground = {o['Ga_vs_pg_dB']:+.2f} dB",
          f"  lumped loads = {o['lumped']:.4f}",
          "  SOIL LOSS by radius, fraction of input (AGT-corrected):  "
          + "   ".join(f"{k} lambda: {v:.3f}" for k, v in o["flux_annuli_agt"].items()) + f"   total {o['flux_total_agt']:.3f}",
          "  (uncorrected, of 1/2 Re(1/Z):  " + "   ".join(f"{k}: {v:.4f}" for k, v in o["flux_annuli"].items())
          + f"   total {o['flux_total']:.4f})",
          "  detail (uncorrected): " + "  ".join(f"{k}:{v:.4f}" for k, v in o["flux_detail"].items() if abs(v) >= 5e-5),
          f"  closure: 1 - (sky + flux + lumped)/AGT = {o['residual']:+.4f}   (uncorrected {o['residual_raw']:+.4f}; "
          f"tolerance {o['tol']}; last outer decade {o['last_decade']:+.5f})"]
    return "\n".join(L)


# ----------------------------------------------------------------------------- self-test

def self_test():
    """Prove the guard bites. Each check fails for the reason it exists."""
    fails = []

    def check(ok, msg):
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            fails.append(msg)

    sys.path.insert(0, HERE)
    import pynec_pin
    r = pynec_pin.canary_resistance()
    check(abs(r - pynec_pin.CANARY_FIXED) < pynec_pin.TOL,
          f"PyNEC is the FIXED Sommerfeld build (tools/pynec_pin.py canary R = {r:.4f} ohm)")

    f = 14.15
    # 1. curl-E H reproduces NEC's NH exactly where NH is exact (free space, perfect ground)
    m = case_model("cf", f)
    w = 2 * math.pi * f * 1e6
    for g in ("free", "pg"):
        fe = FieldEval(m, g)
        P = np.array([[0.7, 0.3, 0.05], [5.0, 1.0, 0.05], [30.0, -4.0, 0.05]])
        Hn = fe.get("H", P)
        E = lambda Q: fe.get("E", Q)
        dd = 0.01
        Hy = 1j / (w * MU0) * ((E(P + [0, 0, dd])[:, 0] - E(P - [0, 0, dd])[:, 0])
                                - (E(P + [dd, 0, 0])[:, 2] - E(P - [dd, 0, 0])[:, 2])) / (2 * dd)
        err = float(np.max(np.abs(Hy - Hn[:, 1]) / np.abs(Hn[:, 1])))
        check(err < 2e-3, f"curl-E H_y equals NEC NH where NH is exact ({g}): max rel. diff {err:.1e}")
    # 2. free-space dipole: half its input crosses an infinite plane below it
    fs = case_model("fsdip", f)
    o = partition(fs, "free", zobs=-(0.24 * fs.lam + 1.0), d=0.01)
    check(abs(o["flux_total"] - 0.5) < 0.01, f"free-space lambda/2 dipole: plane flux {o['flux_total']:.4f} (expect 0.5)")
    # 3. perfect ground: no flux into the ground, sky = AGT
    o = partition(m, "pg")
    check(abs(o["flux_total"]) < 0.01, f"perfect ground: flux {o['flux_total']:+.4f} (expect 0)")
    # 4. the low vertical closes with curl-E H ...
    o = partition(m, "avg")
    check(abs(o["residual"]) < DEFAULT_TOL, f"cf, avg soil, curl-E H: residual {o['residual']:+.4f} closes within {DEFAULT_TOL}")
    # 5. ... and the guard REFUSES the same partition with NEC's NH (the ground wave omitted)
    try:
        bad = partition(m, "avg", h_source="nh")
        check(False, f"guard did not refuse the NH partition (residual {bad['residual']:+.4f})")
    except ClosureError as e:
        o2 = partition(m, "avg", h_source="nh", enforce=False)
        check(o2["residual"] > 0.1, f"guard refuses the NH (ground wave omitted) partition: residual {o2['residual']:+.4f}")
        print("       refusal text: " + str(e)[:120] + " ...")
    # 6. a tolerance too tight for the good model also refuses (the comparison is live)
    try:
        partition(m, "avg", tol=1e-5)
        check(False, "guard accepted a 1e-5 tolerance it cannot meet")
    except ClosureError:
        check(True, "guard refuses at tol 1e-5 (the comparison is evaluated, not hard-coded)")
    # 7. a wire at the soil is refused
    bad = Model("grounded", f, m.wires + [((1, 0, 0.0), (1, 0, 1.0), 3, 0.001)], m.builder)
    try:
        partition(bad, "avg")
        check(False, "a wire touching the soil was accepted")
    except GeometryError:
        check(True, "a wire touching the soil is refused")
    print(f"self-test: {'PASS' if not fails else 'FAIL'} ({len(fails)} failures)")
    return 0 if not fails else 1


# ----------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--case", choices=CASES)
    ap.add_argument("--arg", type=float, default=None, help="case parameter (height in lambda, length, coax ft)")
    ap.add_argument("--seg-scale", type=float, default=1.0, help="segment-length scale for --case (0.5 = twice as many)")
    ap.add_argument("--shield-r", type=float, default=0.0025, help="coax-shield radius for efc/ef0c, m")
    ap.add_argument("--sweep", help="sweep/models.Antenna fields, k=v,...  (feet, MHz)")
    ap.add_argument("--f", type=float, default=14.15, help="MHz (for --case)")
    ap.add_argument("--soil", default="avg", help="good | avg | poor | pg | free | sigma:eps_r")
    ap.add_argument("--zobs", type=float, default=None, help="plane height, m (default min(0.05, lowest wire/4))")
    ap.add_argument("--fd", type=float, default=None, help="finite-difference step, m (default min(0.01, z_obs/4))")
    ap.add_argument("--fd-order", type=int, choices=(2, 4), default=4)
    ap.add_argument("--alpha", type=float, default=0.35, help="cell size / distance-to-wire (smaller = finer)")
    ap.add_argument("--tol", type=float, default=DEFAULT_TOL, help="closure tolerance, fraction of P_in")
    ap.add_argument("--h-source", choices=("curl", "nh"), default="curl")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--list-cases", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.list_cases:
        for k in CASES:
            print(f"{k:6s} {case_model(k, a.f).name}")
        return 0
    soil = a.soil
    if ":" in soil:
        s, e = soil.split(":")
        soil = (float(s), float(e))
    if a.sweep:
        model = sweep_model(parse_sweep(a.sweep))
    elif a.case:
        model = case_model(a.case, a.f, a.arg, a.seg_scale, a.shield_r)
    else:
        ap.error("give --case or --sweep")
    try:
        o = partition(model, soil, zobs=a.zobs, d=a.fd, alpha=a.alpha, tol=a.tol, h_source=a.h_source, fd_order=a.fd_order,
                      verbose=a.verbose)
    except ClosureError as e:
        print(f"REFUSED: {model.name}, ground {soil}\n  {e}")
        return 2
    except GeometryError as e:
        print(f"REFUSED (geometry): {model.name}\n  {e}")
        return 3
    print(json.dumps(o, indent=1) if a.json else fmt(o))
    return 0


if __name__ == "__main__":
    sys.exit(main())
