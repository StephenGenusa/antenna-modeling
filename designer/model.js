/* Portable HF Antenna Designer -- the model layer.
 *
 * PURE. No DOM, no globals beyond the two it exports. Everything the screen
 * shows is computed here and returned as Q objects, never as bare numbers, so
 * the renderer physically cannot put an untagged figure on the page.
 *
 *   Q = {v, txt, unit, tag, src, note, inputs[], flags[]}
 *
 * The provenance CHAIN matters as much as the tag. A closed-form expression
 * evaluated on somebody's measurement is still only as good as that
 * measurement, so every derived Q carries its inputs and the view shows the
 * weakest link beside the primary glyph.
 *
 * REWRITTEN 2026-10-04 after the independent review
 * (docs/audit/2026-10-04-designer-review.md; fixes in 2026-10-04-designer-fixes.md).
 * The S-meter, the budget TOTAL and every pin-and-compare delta now show ONE
 * declared quantity -- THE CHAIN, below -- instead of a sum of relative rows
 * that left out power, the antenna's own efficiency and mismatch and counted
 * on-ground radial shortening twice.
 *
 * THE CHAIN. Signal at a distant station, in dB, against a stated REFERENCE
 * STATION on the same band and soil (so far-field reflection cancels): 100 W
 * into a resonant λ/4 whip over four flat elevated λ/4 radials, choke fitted,
 * lossless matched feedline. The reference reads S9. Rows are CHAINED steps --
 * each evaluated in the state the previous one left -- so they add exactly
 * (recurring mistake #6):
 *
 *   power      10·log(P / 100 W)
 *   ground     ONE relative term per placement, as measured on a full-size λ/4
 *   radiator   your whip instead of a full-size λ/4, on that ground
 *   coil       the loading coil's loss, on that whip and ground
 *   choke      common-mode penalty (N6LF NEC)
 *   feedline   matched loss
 *   mismatch   extra line loss under SWR (Maxwell) + tuner loss (L-network)
 *
 * The radiator and coil rows need the ground loss in OHMS, because 2 Ω costs a
 * 1.5 Ω whip far more than a 36.6 Ω one. No source here gives an elevated
 * fan's loss in ohms, so the reference system's loss is an explicit, selectable
 * ASSUMPTION, and the selected system's relative dB is moved into ohms on
 * N6LF's full-size radiator before being applied to your whip -- recurring
 * mistake #7's prescription, with the transfer stated beside it.
 * absoluteAnchor() is where the sweep engine's AGT-corrected numbers will
 * replace that assumption.
 *
 * THE ONE RULE WITH NO EXCEPTIONS
 *   Ground-system performance is never interpolated. A selection that no
 *   source covers returns NODATA plus the nearest published anchor, named.
 */
(function (root) {
  'use strict';

  /* ------------------------------------------------------------ Q */
  var SEVERITY = { STANDARD: 0, MATH: 1, MEASURED: 2, DERIVED: 3, MODELLED: 4,
                   ASSUMED: 5, 'USER-ENTERED': 6, NODATA: 7 };

  function q(v, txt, unit, tag, src, note, opts) {
    var o = { v: v, txt: txt, unit: unit || '', tag: tag, src: src, note: note,
              inputs: (opts && opts.inputs) || [], flags: (opts && opts.flags) || [] };
    if (opts) {
      ['applies_to', 'measured_on', 'precision', 'transfer', 'engine', 'anchor',
       'range_db', 'ground'].forEach(function (k) { if (opts[k]) o[k] = opts[k]; });
    }
    return o;
  }

  /* Lift an exported {v,tag,src,note,...} straight out of designer-data.js. */
  function lift(d, txt, unit, opts) {
    var o = q(d.v, txt, unit || d.unit || '', d.tag, d.src, d.note, opts);
    ['applies_to', 'measured_on', 'precision', 'transfer', 'engine', 'range_db']
      .forEach(function (k) { if (d[k] !== undefined) o[k] = d[k]; });
    return o;
  }

  /* The weakest tag anywhere in the chain, including this node. */
  function weakest(x, seen) {
    seen = seen || [];
    if (!x || seen.indexOf(x) >= 0) return 'STANDARD';
    seen.push(x);
    var w = x.tag;
    (x.inputs || []).forEach(function (i) {
      var t = weakest(i, seen);
      if (SEVERITY[t] > SEVERITY[w]) w = t;
    });
    return w;
  }

  function fmt(v, dp) {
    if (v === null || v === undefined || !isFinite(v)) return '—';
    var s = Math.abs(v) >= 1000 ? Math.round(v).toLocaleString('en-US')
                                : v.toFixed(dp === undefined ? 2 : dp);
    return s;
  }
  function sgn(v, dp) {
    if (v === null || v === undefined || !isFinite(v)) return '—';
    var a = fmt(Math.abs(v), dp);
    if (Number(a.replace(/,/g, '')) === 0) return a;      /* never "−0.00" */
    return (v > 0 ? '+' : '−') + a;
  }
  function db(x) { return 10 * Math.log10(x); }

  /* ------------------------------------------------------------ helpers */
  function bandById(D, id) {
    for (var i = 0; i < D.bands.length; i++) if (D.bands[i].id === id) return D.bands[i];
    return D.bands[0];
  }
  function cableById(D, id) {
    var c = D.coax.cables;
    for (var i = 0; i < c.length; i++) if (c[i].id === id) return c[i];
    return c[0];
  }
  /* The coil presets (round 4, owner decision 2): each has its own range and Q. */
  function coilById(D, id) {
    var p = D.antenna.coils;
    for (var i = 0; i < p.length; i++) if (p[i].id === id) return p[i];
    for (var j = 0; j < p.length; j++) if (p[j].id === D.antenna.coil_default) return p[j];
    return p[0];
  }
  /* What a band change lands on (round 4, diagnosis S1): the Configuration table's
   * whip for the band -- 246/f with no coil on 20/15/10 m, 17 ft base-loaded on 40/80 m. */
  function bandDefault(D, id) {
    var b = bandById(D, id);
    return { whipFt: b.default_whip.whip_ft.v, loading: b.default_whip.loading };
  }
  function posById(D, id) {
    var p = D.antenna.loading_positions;
    for (var i = 0; i < p.length; i++) if (p[i].id === id) return p[i];
    return p[0];
  }
  function nearestIdx(axis, x) {
    var bi = 0;
    for (var i = 1; i < axis.length; i++) {
      if (Math.abs(axis[i] - x) < Math.abs(axis[bi] - x)) bi = i;
    }
    return bi;
  }
  /* The anchor AT OR BELOW n among numeric keys -- never a better one. Returns
   * {k, floor}: floor = true when n is below every key (an inequality, not a
   * number). Performance rises with radial count in every source here. */
  function atOrBelow(keys, n) {
    var ks = keys.map(Number).sort(function (a, b) { return a - b; });
    var lo = null;
    ks.forEach(function (k) { if (k <= n && (lo === null || k > lo)) lo = k; });
    return lo === null ? { k: ks[0], floor: true } : { k: lo, floor: false };
  }

  /* NEC-2 over PERFECT ground at any whip length. The cache is at 0.25 ft; this
   * is ANTENNA-SIDE impedance, smooth in length, so linear interpolation between
   * adjacent points is honest (it is ground-system performance that is never
   * interpolated). Returns null where the model guard rejected a point. */
  function necAt(D, bandId, ft) {
    var bobj = D.antenna.nec.bands[bandId];
    if (!bobj) return null;
    var L = D.antenna.nec.lengths_ft, P = bobj.points;
    ft = Math.max(L[0], Math.min(L[L.length - 1], ft));
    for (var i = 0; i < L.length - 1; i++) {
      if (ft >= L[i] && ft <= L[i + 1]) {
        if (!P[i] || !P[i + 1]) return null;
        var t = (ft - L[i]) / (L[i + 1] - L[i]);
        return { r: P[i][0] + t * (P[i + 1][0] - P[i][0]),
                 x: P[i][1] + t * (P[i + 1][1] - P[i][1]) };
      }
    }
    return null;
  }

  /* Over flat ELEVATED radials NEC puts the resonant whip at 246/f; over perfect
   * ground at about 236/f (reference §3.1, §6.13). The ratio is computed from
   * this package's own data, never typed in. Used only by the LUMPED impedance
   * fallback, so its resonance lands where the reference document says. */
  function elevatedShift(D) {
    var r = [];
    D.bands.forEach(function (b) {
      var nb = D.antenna.nec.bands[b.id];
      var res = nb ? nb.resonant_ft : null;
      if (res) r.push(res / b.quarter_wave_ft.v);
    });
    var s = 0; r.forEach(function (x) { s += x; });
    return r.length ? s / r.length : 1;
  }

  /* ------------------------------------------------------------ L-network
   * Same model as sweep/score.py lnet(): the best L-network from zl to 50 Ω with
   * a lossy inductor (R = X/Qu) and a lossless capacitor, solved by Newton from
   * the lossless design. Returns the loss in dB, or null if no network matches.
   * Ported, not imported: the designer is a single offline file. */
  function C(re, im) { return { re: re, im: im }; }
  function cadd(a, b) { return C(a.re + b.re, a.im + b.im); }
  function cmul(a, b) { return C(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re); }
  function cinv(a) { var d = a.re * a.re + a.im * a.im; return C(a.re / d, -a.im / d); }
  function cabs(a) { return Math.sqrt(a.re * a.re + a.im * a.im); }

  function lnetLoss(R, X, qu, z0) {
    z0 = z0 || 50;
    var zl = C(R, X);
    if (Math.abs(R - z0) < 1e-9 && Math.abs(X) < 1e-9) return 0;
    function zel(x) { return C(x > 0 ? x / qu : 0, x); }
    function zin(top, xs, xp) {
      if (top === 'shunt-at-radio') {
        var z1 = cadd(zl, zel(xs));
        return cinv(cadd(cinv(zel(xp)), cinv(z1)));
      }
      return cadd(zel(xs), cinv(cadd(cinv(zl), cinv(zel(xp)))));
    }
    function eff(top, xs, xp) {
      var zi = zin(top, xs, xp), pin = cinv(zi).re, pl;
      if (top === 'shunt-at-radio') {
        var i1 = cinv(cadd(zl, zel(xs)));
        pl = cabs(i1) * cabs(i1) * zl.re;
      } else {
        var i = cinv(zi);
        var v1 = cmul(i, cinv(cadd(cinv(zl), cinv(zel(xp)))));
        var il = cmul(v1, cinv(zl));
        pl = cabs(il) * cabs(il) * zl.re;
      }
      return pl / pin;
    }
    var starts = [], s;
    if (R <= z0) {
      [1, -1].forEach(function (sg) {
        var xt = sg * Math.sqrt(Math.max(R * (z0 - R), 0));
        var b1 = -xt / (R * R + xt * xt);
        if (Math.abs(b1) > 1e-12) starts.push(['shunt-at-radio', xt - X, 1 / b1]);
      });
    }
    var y = cinv(zl), G = y.re, B = y.im;
    if (G <= 1 / z0) {
      [1, -1].forEach(function (sg) {
        var bt = sg * Math.sqrt(Math.max(G / z0 - G * G, 0));
        var bp = bt - B, x1 = -bt / (G * G + bt * bt);
        if (Math.abs(bp) > 1e-12) starts.push(['shunt-at-load', -x1, -1 / bp]);
      });
    }
    var best = null;
    starts.forEach(function (st) {
      var top = st[0], v = [st[1], st[2]], ok = false, it, k;
      for (it = 0; it < 50; it++) {
        var f0 = zin(top, v[0], v[1]);
        var e0 = C(f0.re - z0, f0.im);
        if (cabs(e0) < 1e-9) { ok = true; break; }
        var J = [[0, 0], [0, 0]];
        for (k = 0; k < 2; k++) {
          var dv = [0, 0]; dv[k] = 1e-6 * Math.max(1, Math.abs(v[k]));
          var fk = zin(top, v[0] + dv[0], v[1] + dv[1]);
          J[0][k] = (fk.re - f0.re) / dv[k];
          J[1][k] = (fk.im - f0.im) / dv[k];
        }
        var det = J[0][0] * J[1][1] - J[0][1] * J[1][0];
        if (!isFinite(det) || Math.abs(det) < 1e-18) break;
        var r0 = -e0.re, r1 = -e0.im;
        v[0] += (r0 * J[1][1] - J[0][1] * r1) / det;
        v[1] += (J[0][0] * r1 - J[1][0] * r0) / det;
        if (!isFinite(v[0]) || !isFinite(v[1])) break;
      }
      if (!ok) return;
      var e = eff(top, v[0], v[1]);
      if (e > 0 && e <= 1 + 1e-9 && (best === null || e > best)) best = e;
    });
    return best === null ? null : -db(Math.min(1, best));
  }

  /* Maxwell, Reflections III Eq 6-1: total line loss under SWR. */
  function totalLineLoss(ml, swr) {
    if (!(swr > 1)) return ml;
    var p = (swr - 1) / (swr + 1), a = Math.pow(10, ml / 10);
    return db((a * a - p * p) / (a * (1 - p * p)));
  }
  /* |Γ_in| = |Γ_load|·10^(−ML/10): the round trip is 2·ML of return loss. */
  function swrAtRadio(swr, ml) {
    var g = (swr - 1) / (swr + 1), gi = g * Math.pow(10, -ml / 10);
    return (1 + gi) / (1 - gi);
  }
  function swrOf(R, X) {
    var g = cabs(cmul(C(R - 50, X), cinv(C(R + 50, X))));
    return g >= 1 ? Infinity : (1 + g) / (1 - g);
  }

  /* ------------------------------------------------------------ defaults
   * Whip and radials default to 246/f: the free-space quarter wave, where the
   * whip resonates over flat ELEVATED radials (reference §3.1, §6.13, and the
   * cut chart). The old default, 16.7 ft, was the PERFECT-ground resonance. */
  function defaults(D) {
    var b = bandById(D, '20m');
    var ck = coilById(D, D.antenna.coil_default), cu = coilById(D, 'custom');
    return {
      radiator: 'quarter',
      band: '20m', subband: 0, powerW: 100,
      whipFt: Math.round(b.quarter_wave_ft.v * 10) / 10,
      whipTrimPct: 0,
      loading: 'none', coil: ck.id, coilQ: ck.q_default,
      customLmin: cu.range_uh.v[0], customLmax: cu.range_uh.v[1], customQ: cu.q_default,
      whipByBand: {},
      radials: 4, layout: 'even', placement: 'elevated', radialHeightIn: 48, tipHeightIn: 48,
      slopeRadials: false,
      radialFt: Math.round(0.25 * b.wavelength_ft.v * 10) / 10,
      cable: 'RG-400', feedFt: 25, choke: true,
      rgAssumed: D.ground.rg_assumptions[0].v, smith: false, soil: 'average',
      efhwGeom: '', efhwRet: 'R1', efhwVariant: '', efhwCoaxFt: 25, efhwRatio: 49, efhwXfmrDb: 0.6
    };
  }

  /* Coerce any control set to one the data can answer. Out-of-range values fall
   * back to the default rather than throwing. Every clamp here equals the
   * matching control's own range, so a value the page can produce is never
   * altered (the 2026-10-04 review found a slider whose model clamp differed
   * from its range). */
  function normalise(c, D) {
    var d = defaults(D), o = {}, k;
    for (k in d) o[k] = (c && c[k] !== undefined && c[k] !== null && c[k] !== '')
                        ? c[k] : d[k];
    if (['quarter', 'five8', 'efhw'].indexOf(o.radiator) < 0) o.radiator = d.radiator;
    o.band = D.bands.some(function (x) { return x.id === o.band; }) ? o.band : d.band;
    if (o.radiator === 'five8' && !bandById(D, o.band).has_five8) o.band = '10m';
    o.cable = D.coax.cables.some(function (x) { return x.id === o.cable; }) ? o.cable : d.cable;
    if (o.loading !== 'mo3') o.loading = posById(D, o.loading).id;
    if (['elevated', 'ground'].indexOf(o.placement) < 0) o.placement = d.placement;
    if (['even', 'pair90'].indexOf(o.layout) < 0) o.layout = d.layout;
    ['powerW', 'whipFt', 'whipTrimPct', 'subband', 'coilQ', 'radials', 'radialHeightIn', 'radialFt',
     'feedFt', 'rgAssumed', 'tipHeightIn', 'customLmin', 'customLmax', 'customQ',
     'efhwCoaxFt', 'efhwRatio', 'efhwXfmrDb'].forEach(function (n) {
      var v = Number(o[n]);
      o[n] = isFinite(v) ? v : d[n];
    });
    o.whipFt = Math.max(4, Math.min(25, o.whipFt));
    o.whipTrimPct = Math.max(-5, Math.min(5, o.whipTrimPct));
    o.subband = o.subband ? 1 : 0;
    o.feedFt = Math.max(5, Math.min(100, o.feedFt));
    o.radialFt = Math.max(1, o.radialFt);
    o.radialHeightIn = Math.max(0, Math.min(144, o.radialHeightIn));
    o.tipHeightIn = Math.max(0, Math.min(144, o.tipHeightIn));
    if (!(o.powerW > 0)) o.powerW = d.powerW;
    o.radials = Math.max(1, Math.min(64, Math.round(o.radials)));
    if (o.soil !== 'mid' && (!D.reflection || !D.reflection.by_soil[o.soil])) o.soil = d.soil;
    if ([15, 25, 35].indexOf(o.efhwCoaxFt) < 0) o.efhwCoaxFt = d.efhwCoaxFt;
    if ([49, 56, 64].indexOf(o.efhwRatio) < 0) o.efhwRatio = d.efhwRatio;
    o.efhwXfmrDb = Math.max(0, Math.min(3, o.efhwXfmrDb));
    /* The Q select offers the SELECTED coil's options; the Custom coil's numbers are
     * kept exactly as typed (refused in computeModel if unusable, never clamped). */
    var ck = coilById(D, o.coil);
    o.coil = ck.id;
    if (!ck.custom && !ck.q_options.some(function (x) { return x.v === o.coilQ; })) {
      o.coilQ = ck.q_default;
    }
    if (!o.whipByBand || typeof o.whipByBand !== 'object') o.whipByBand = {};
    if (!D.ground.rg_assumptions.some(function (x) { return x.v === o.rgAssumed; })) {
      o.rgAssumed = d.rgAssumed;
    }
    o.slopeRadials = !!o.slopeRadials;
    if (!o.slopeRadials) o.tipHeightIn = o.radialHeightIn;
    o.slope = (o.tipHeightIn > o.radialHeightIn + 6) ? 'raised'
            : (o.tipHeightIn < o.radialHeightIn - 6) ? 'droop' : 'flat';
    o.choke = !!o.choke; o.smith = !!o.smith;
    return o;
  }

  /* ============================================================ ABSOLUTE ANCHOR
   * THE INTERFACE POINT FOR THE SWEEP ENGINE. Today it returns null and the
   * chain rests on the ASSUMED reference ground loss (ground.rg_assumptions).
   *
   * When tools/export_designer_data.py gains a block D.absolute exported from
   * the sweep's AGT-corrected NEC average gain (sweep/, owned separately), of
   * the form
   *
   *   D.absolute = {
   *     available: {v: true, tag: 'MODELLED', src, note, engine, ground, transfer},
   *     key: 'band|soil|count|len_lambda|h_lambda|whip_frac',
   *     rows: { '<key>': {v: <radiated fraction 0..1>, tag: 'MODELLED', src, note, ...} }
   *   }
   *
   * this returns the EXACT row for the selected geometry and the one for the
   * reference geometry (no interpolation, recurring mistake #1). THE ROW IS THE
   * BARE WHIP'S radiated fraction -- no loading coil, because the key carries no
   * loading or Q (round 2, re-review NF-5: the first version treated it as
   * including the coil, so Q dropped out of the needle). computeModel turns it
   * into a loss in ohms, R_rad·(1/η − 1), and puts the coil in series on top.
   * Any miss returns null and the assumed path stays, labelled as such. NEC-2
   * is 21 Ω out on the ground, so this can only ever anchor ELEVATED systems. */
  function absoluteKey(bandId, soil, count, lenL, hL, whipF) {
    return [bandId, soil, count, lenL.toFixed(3), hL.toFixed(4), whipF.toFixed(2)].join('|');
  }
  function absoluteAnchor(D, sel, ref) {
    var A = D.absolute;
    if (!A || !A.available || A.available.v !== true || !A.rows) return null;
    var a = A.rows[absoluteKey(sel.band, sel.soil, sel.count, sel.lenL, sel.hL, sel.whipF)];
    var b = A.rows[absoluteKey(ref.band, ref.soil, ref.count, ref.lenL, ref.hL, ref.whipF)];
    if (!a || !b || !(a.v > 0 && a.v <= 1) || !(b.v > 0 && b.v <= 1)) return null;
    return { sel: a, ref: b };
  }

  /* ============================================================ GROUND TERM
   * ONE relative term per placement, against the reference ground system. On
   * the ground the old code charged N6LF's "four 21 ft radials on the ground"
   * anchor AND a separate radial-length row against 33 ft, so four short
   * radials in the dirt beat four elevated quarter waves by 1.75 dB -- the
   * shortening benefit counted twice (review D-01). Now each placement has one
   * route through one dataset. */
  var REF_LAM_72 = 984.0 / 7.2;        /* N6LF's test frequency, in feet per λ */

  function groundTerm(c, D, band, relec, hLam, eff) {
    var RD = D.radials, GR = D.ground, parts = [], ref, floor = false;
    var N = c.radials;

    if (eff.placement === 'ground') {
      /* bridge, once: four ~λ/4 on-ground radials against the elevated reference
       * (Pt 3 Table 4, 35 ft), then the count x length matrix against four 33 ft
       * on-ground radials (Pt 2 Table 4, |S21|). Columns in WAVELENGTHS. */
      var site = RD.n6lf_site.v;
      var onSoil = nearestPageSoils(D, site.sigma, site.er).indexOf(c.soil) >= 0;
      var onBand = c.band === '40m';
      var cond = 'N6LF measured every on-ground figure at ' + fmt(site.f_mhz, 1) + ' MHz on soil of ' +
        'about ' + fmt(site.sigma[0], 3) + '–' + fmt(site.sigma[1], 3) + ' S/m, εr ' + fmt(site.er, 0) +
        ' (QEX 2009 Pt 2 and Pt 4; this page\'s "very good")';
      if (c.soil === 'salt water') {
        return { q: q(null, 'refused', 'dB', 'NODATA', RD.n6lf_site.src,
          'REFUSED: no on-ground radial measurement over salt water was found in this package\'s ' +
          'sources. ' + cond + '. Radials lying in sea water are a different system.', {}),
          parts: [], ref: 'no data over salt water', floor: false, refused: true };
      }
      function offCond(qq) {
        if (onSoil && onBand) return qq;
        return q(qq.v, qq.txt, qq.unit, 'NODATA', qq.src,
          'OFF ITS CONDITIONS: ' + cond + '; you are on ' + c.soil + ' soil on ' + band.label +
          '. Shown unchanged, not rescaled. ' + qq.note,
          { anchor: (qq.anchor ? qq.anchor + '; ' : '') + '7.2 MHz, N6LF\'s soil',
            inputs: qq.inputs && qq.inputs.length ? qq.inputs : [qq] });
      }
      var bridge = GR.geometry['ground|long|0'];
      var CBL = RD.count_by_length;
      var l33 = 33 / REF_LAM_72, l21 = 21 / REF_LAM_72;
      var use33 = Math.abs(relec - l33) <= Math.abs(relec - l21);
      var col = use33 ? 'db33' : 'db21', colFt = use33 ? 33 : 21, colL = use33 ? l33 : l21;
      var ab = atOrBelow(Object.keys(CBL), N);
      floor = ab.floor;
      var cell = CBL[String(ab.k)][col];
      var lenExact = Math.abs(relec - colL) <= 0.02;
      var cntExact = !ab.floor && ab.k === N;
      var cellQ = (lenExact && cntExact)
        ? lift(cell, sgn(cell.v, 2), 'dB')
        : q(cell.v, (floor ? 'worse than ' : '') + sgn(cell.v, 2), 'dB', 'NODATA', cell.src,
            'NO MEASURED FIGURE for ' + N + ' on-ground radials at ' + fmt(relec, 3) + ' λ. ' +
            'N6LF measured 4, 8, 16 and 32 radials at 33 ft (' + fmt(l33, 3) + ' λ) and 21 ft (' +
            fmt(l21, 3) + ' λ) only. Showing ' + ab.k + ' radials of ' + colFt + ' ft, the ' +
            (floor ? 'lowest count measured, as a FLOOR: yours is worse.' :
                     'anchor at or below your count, in the nearer length column.') +
            (Math.abs(relec - 0.47) <= 0.08 ? ' YOU ARE NEAR HALF A WAVE: this anchor is ' +
             'optimistic, because the matrix never reached the notch.' : ''),
            { anchor: ab.k + ' radials of ' + colFt + ' ft at 7.2 MHz',
              applies_to: cell.applies_to, inputs: [lift(cell, sgn(cell.v, 2), 'dB')],
              precision: floor ? 'lower bound only' : 'nearest measured cell' });
      parts.push({ label: 'four λ/4 radials on the ground against four elevated (Pt 3 Table 4)',
                   q: offCond(lift(bridge, sgn(bridge.v, 2), 'dB')) });
      parts.push({ label: ab.k + ' × ' + colFt + ' ft on the ground against four 33 ft ' +
                          '(Pt 2 Table 4, |S21|)', q: offCond(cellQ) });
      ref = 'vs four flat elevated λ/4 radials; N6LF, 7.2 MHz, his very good soil';
    } else {
      /* ---- count and length -------------------------------------------- */
      var PM = RD.count_elevated_measured || {};
      var bandF = { '40m': '7.2', '20m': '14.2', '15m': '21.2', '10m': '28.5' }[c.band];
      var pmRow = bandF ? PM[bandF] : null;
      var lenIs33 = Math.abs(c.radialFt - 33.0) <= 1.0;
      var nearHalf = Math.abs(relec - 0.47) <= 0.05;
      var cq;
      if (pmRow && lenIs33) {
        /* N6LF Part 6, MEASURED: 33 ft elevated radials, base 6 ft up, against
         * four quarter-wave radials on that band. On 40 m that is the count
         * series; on 20 m it is the half-wave notch, measured. */
        var ab6 = atOrBelow(Object.keys(pmRow), N);
        var pq = pmRow[String(ab6.k)];
        if (!ab6.floor && ab6.k === N) {
          cq = lift(pq, sgn(pq.v, 2), 'dB');
        } else {
          floor = ab6.floor;
          cq = q(pq.v, (floor ? 'worse than ' : '') + sgn(pq.v, 2), 'dB', 'NODATA', pq.src,
            'NO MEASURED FIGURE for ' + N + ' elevated radials of 33 ft on ' + band.label +
            '. Part 6 measured ' + Object.keys(pmRow).join(', ') + ' here. Showing ' + ab6.k +
            (floor ? ' as a FLOOR: yours is worse. On the higher bands N6LF left four 33 ft ' +
                     'radials out of his table because they performed too poorly to record.'
                   : ', the anchor at or below your count.'),
            { anchor: ab6.k + ' radials of 33 ft', applies_to: pq.applies_to,
              inputs: [lift(pq, sgn(pq.v, 2), 'dB')] });
        }
        parts.push({ label: N + ' elevated radials of 33 ft (Part 6, measured)', q: cq });
        ref = 'vs four elevated λ/4 radials on this band (N6LF Part 6, C2)';
      } else if (nearHalf) {
        /* In the notch: Severns' Fig 12 dip floor for this count, against four
         * radials at their best length (accuracy audit F15). */
        var NF = RD.notch_floor_rel4;
        var abn = atOrBelow(Object.keys(NF), N);
        var nf = NF[String(abn.k)];
        floor = abn.floor;
        cq = q(nf.v, (floor ? 'worse than ' : '') + sgn(nf.v, 2), 'dB',
          (!floor && abn.k === N) ? 'MODELLED' : 'NODATA', nf.src,
          'YOUR RADIALS ARE NEAR HALF A WAVE (' + fmt(relec, 3) + ' λ). This is the bottom of ' +
          'the ' + abn.k + '-radial notch in Severns\' Figure 12, against four radials at their ' +
          'best length. ' + nf.note + (floor ? ' One radial has no plotted notch: shown as a ' +
          'FLOOR from the two-radial curve.' : ''),
          { engine: nf.engine, ground: nf.ground, transfer: nf.transfer,
            anchor: abn.k + '-radial notch floor', inputs: [lift(nf, sgn(nf.v, 2), 'dB')] });
        parts.push({ label: 'radials in the half-wave notch (Fig 12)', q: cq });
        ref = 'vs four flat elevated radials at their best length';
      } else {
        /* Severns Fig 12 average gain, at each count's best length (NEC-4). */
        var GA = RD.count_elevated_ga;
        var abg = atOrBelow(Object.keys(GA), N);
        var g = GA[String(abg.k)];
        floor = abg.floor;
        var shortL = relec < 0.13, longL = relec > 0.30;
        var exactG = !abg.floor && abg.k === N && !shortL && !longL;
        cq = exactG
          ? lift(g, sgn(g.v, 2), 'dB')
          : q(g.v, (floor ? 'worse than ' : '') + sgn(g.v, 2), 'dB', 'NODATA', g.src,
              (abg.k !== N
                ? 'NO FIGURE for ' + N + ' elevated radials: Figure 12 plots 1, 2, 4, 8 and 16. ' +
                  'Showing ' + abg.k + ', the curve at or below your count. '
                : '') +
              (shortL ? 'Your radials (' + fmt(relec, 3) + ' λ) are shorter than this figure ' +
                'covers well: Severns\' curves converge about 0.7 dB below the four-radial peak ' +
                'by 0.05 λ, which is NOT charged here, so this reads optimistic. ' : '') +
              (longL ? 'Your radials (' + fmt(relec, 3) + ' λ) are past the best length and ' +
                'heading for the half-wave notch; the curve falls from here, so this reads ' +
                'optimistic. ' : '') + 'Nothing interpolated.',
              { anchor: abg.k + ' radials at their best length', applies_to: g.applies_to,
                engine: g.engine, ground: g.ground, transfer: g.transfer,
                inputs: [lift(g, sgn(g.v, 2), 'dB')] });
        parts.push({ label: (abg.k === N ? N : abg.k) + ' elevated radials (Fig 12 average gain)',
                     q: cq });
        ref = 'vs four flat elevated radials at their best length';
      }

      /* ---- geometry: height, or slope ---------------------------------- */
      var refH = GR.measured_height_in.v / 12 / REF_LAM_72;     /* 48 in at 7.2 MHz */
      if (eff.n6lfSlope) {
        /* N6LF's own geometry: base on the ground, tips at 48 in. What it costs to
         * put the BASE on the ground, against a flat fan at 48 in. */
        var sl = GR.geometry['elevated|slope7|48'];
        var tipL = c.tipHeightIn / 12 / band.wavelength_ft.v;
        var exactS = Math.abs(tipL - refH) <= 0.25 * refH;
        parts.push({ label: 'base on the ground, tips raised (Pt 3 Table 4)', q: exactS
          ? lift(sl, sgn(sl.v, 2), 'dB')
          : q(sl.v, sgn(sl.v, 2), 'dB', 'NODATA', sl.src,
              'N6LF measured base-on-the-ground with tips at 48 in (' + fmt(refH, 4) + ' λ at ' +
              '7.2 MHz). Your tips are at ' + fmt(tipL, 4) + ' λ, higher than his; his row is shown ' +
              'unchanged, which is conservative.',
              { anchor: 'base on the ground, tips at 48 in', applies_to: sl.applies_to,
                measured_on: sl.measured_on, inputs: [lift(sl, sgn(sl.v, 2), 'dB')] }) });
      } else {
        /* N6LF Figure 17, MEASURED gain against height, read in wavelengths, and
         * taken against the reference height (48 in at 7.2 MHz). */
        var HT = RD.heights_in, nodes = Object.keys(HT).map(function (k) {
          return { k: k, lam: Number(k) / 12 / REF_LAM_72, q: HT[k] };
        }).filter(function (n) { return n.lam > 0; })
          .sort(function (a, b) { return a.lam - b.lam; });
        var top = nodes[nodes.length - 1], lo = null;
        nodes.forEach(function (n) { if (n.lam <= hLam * 1.10) lo = n; });
        if (!lo) lo = nodes[0];
        var hv = lo.q.v - top.q.v;
        var exactH = Math.abs(hLam - lo.lam) <= 0.10 * lo.lam;
        var hq;
        if (lo === top && hLam > top.lam * 1.10) {
          hq = q(0, '0.00', 'dB', 'NODATA', top.q.src,
            'NO MEASURED FIGURE above ' + fmt(top.lam, 4) + ' λ (48 in at 7.2 MHz). You are at ' +
            fmt(hLam, 4) + ' λ. Nothing is credited for the extra height. G6XN reports ground ' +
            'loss "virtually zero" above 4 ft at 14 MHz (0.057 λ) and about 0.5 dB at 2 ft, so ' +
            'up to about half a dB may be missing here.',
            { anchor: '48 in at 7.2 MHz', inputs: [lift(top.q, sgn(0, 2), 'dB')] });
        } else if (exactH && lo === top) {
          hq = q(0, '0.00', 'dB', top.q.tag, top.q.src,
            'At the reference height, ' + fmt(top.lam, 4) + ' λ (48 in at 7.2 MHz).',
            { measured_on: top.q.measured_on });
        } else {
          hq = q(hv, sgn(hv, 2), 'dB', exactH ? 'DERIVED' : 'NODATA', lo.q.src,
            'N6LF Figure 17 (measured): four radials at ' + fmt(lo.lam, 4) + ' λ read ' +
            fmt(lo.q.v, 1) + ' dB above on-ground, against ' + fmt(top.q.v, 1) + ' dB at 48 in (' +
            fmt(top.lam, 4) + ' λ). ' + (exactH ? 'Your height is on that point.' :
            'Your ' + fmt(hLam, 4) + ' λ is between measured heights; the one AT OR BELOW it ' +
            'is shown, not interpolated.'),
            { anchor: lo.k + ' in at 7.2 MHz', measured_on: lo.q.measured_on,
              precision: lo.q.precision,
              inputs: [lift(lo.q, sgn(lo.q.v, 1), 'dB'), lift(top.q, sgn(top.q.v, 1), 'dB')] });
        }
        if (eff.shapeNote) {
          hq = q(hq.v, hq.txt, 'dB', 'NODATA', hq.src, 'SHAPE: ' + eff.shapeNote + '. ' + hq.note,
                 { anchor: (hq.anchor ? hq.anchor + '; ' : '') + 'flat at the lower end',
                   inputs: hq.inputs && hq.inputs.length ? hq.inputs : [] });
        }
        parts.push({ label: eff.shapeNote ? 'radial height, scored flat at the lower end (Fig 17)'
                                          : 'radial height (Fig 17, against 48 in at 7.2 MHz)', q: hq });
      }
    }

    /* ELEVATED ROWS OFF THEIR SOIL (round 3, NR2-2): N6LF's rows (Part 6, Fig 17,
     * Table 4) were measured on his soil, Severns' Fig 12 modelled over 0.005/13.
     * Neither is rescaled for your soil, so off it a part is NODATA, the same rule
     * as on the ground. The exact zero AT the reference height is the reference
     * itself and stays. */
    if (eff.placement === 'elevated') {
      parts = parts.map(function (p) {
        var src = /Fig 12|notch/.test(p.label) ? RD.fig12_soil.v : RD.n6lf_site.v;
        var ok = nearestPageSoils(D, src.sigma, src.er).indexOf(c.soil) >= 0;
        if (ok || p.q.v === 0 && !eff.shapeNote && p.q.tag !== 'NODATA') return p;
        if (p.q.tag === 'NODATA' && /OFF ITS SOIL/.test(p.q.note)) return p;
        var sgs = Array.isArray(src.sigma) ? fmt(src.sigma[0], 3) + '–' + fmt(src.sigma[1], 3)
                                           : fmt(src.sigma, 3);
        return { label: p.label, q: q(p.q.v, p.q.txt, p.q.unit, 'NODATA', p.q.src,
          'OFF ITS SOIL: this figure was ' + (/Fig 12|notch/.test(p.label) ? 'modelled' : 'measured') +
          ' over ' + sgs + ' S/m, εr ' + fmt(src.er, 0) + ' and is not rescaled for ' + c.soil +
          ' soil. ' + p.q.note,
          { anchor: (p.q.anchor ? p.q.anchor + '; ' : '') + 'its own soil',
            inputs: p.q.inputs && p.q.inputs.length ? p.q.inputs : [p.q] }) };
      });
    }
    var sum = 0; parts.forEach(function (p) { sum += p.q.v; });
    var G;
    if (parts.length === 1) {
      G = parts[0].q;
    } else {
      var w = 'DERIVED';
      parts.forEach(function (p) { if (SEVERITY[p.q.tag] > SEVERITY[w]) w = p.q.tag; });
      G = q(sum, (floor ? 'worse than ' : '') + sgn(sum, 2), 'dB', w === 'NODATA' ? 'NODATA'
            : 'DERIVED', parts[0].q.src,
        'ONE ground term, the sum of: ' + parts.map(function (p) {
          return p.label + ' ' + sgn(p.q.v, 2) + ' dB';
        }).join('; ') + '. ' + (eff.placement === 'ground'
          ? 'The two come from different runs of N6LF\'s experiment (Pt 3 and Pt 2), so this ' +
            'splices two afternoons; cross-check: his own four 21 ft on-ground row in Pt 3 Table ' +
            '4 reads ' + sgn(GR.geometry['ground|short|0'].v, 2) + ' dB, against ' +
            sgn(GR.geometry['ground|long|0'].v + RD.count_by_length['4'].db21.v, 2) +
            ' dB from this route.'
          : 'Two figures from different experiments added: an ESTIMATE (recurring mistake #6). ' +
            'They interact -- count matters more when the radials are low -- so it may err ' +
            'either way. They are also different METRICS: N6LF\'s |S21| is a signal at low ' +
            'elevation in one direction, Severns\' Figure 12 an average gain (#12).'),
        { inputs: parts.map(function (p) { return p.q; }),
          anchor: parts.map(function (p) { return p.q.anchor; }).filter(Boolean).join('; ') });
    }
    return { q: G, parts: parts, ref: ref, floor: floor, refused: false };
  }

  /* ============================================================ GRID IMPEDANCE
   * The elevated NEC-2 grid answers ONLY where it covers the geometry, and says
   * which axes were snapped to the nearest modelled point -- on the visible
   * row, not in a tooltip (recurring mistake #1). Otherwise it refuses, with the
   * reason, and the caller falls back to a labelled lumped estimate. */
  /* The grid's soils, matched by CONSTANTS, not by name (round 2). The grid's
   * "poor" is 0.001 S/m / εr 5 -- the page's "very poor" -- and its "good" is
   * 0.015 / 30, the page's "very good". A soil the grid lacks gets the nearest in
   * log σ, labelled (re-review NF-1: the lumped fallback made "very poor" read
   * better than "poor"). */
  function soilConstants(D, id) {
    var o = null;
    (D.reflection.options || []).forEach(function (x) { if (x.v.id === id) o = x.v; });
    return o ? [o.sigma, o.er] : null;
  }
  /* The page soil nearest (log σ, εr tiebreak) to a source's soil. A source may
   * give a RANGE of σ; every page soil nearest to any point of it qualifies. */
  function nearestPageSoils(D, sigma, er) {
    var sig = Array.isArray(sigma) ? sigma : [sigma], out = [];
    sig.forEach(function (sg) {
      var best = null, bd = Infinity;
      (D.reflection.options || []).forEach(function (o) {
        var d = Math.abs(Math.log10(o.v.sigma) - Math.log10(sg)) + 0.01 * Math.abs(o.v.er - er);
        if (d < bd) { bd = d; best = o.v.id; }
      });
      if (best && out.indexOf(best) < 0) out.push(best);
    });
    return out;
  }

  function gridSoil(D, id) {
    var g = D.necgrid, sc = soilConstants(D, id), best = 0, bd = Infinity;
    g.soils.forEach(function (k, i) {
      var gc = g.soil_constants[k];
      var d = Math.abs(Math.log10(gc[0]) - Math.log10(sc[0])) + 0.01 * Math.abs(gc[1] - sc[1]);
      if (d < bd) { bd = d; best = i; }
    });
    var gc = g.soil_constants[g.soils[best]];
    return { i: best, exact: bd < 1e-9,
             label: fmt(gc[0], 3) + ' S/m, εr ' + fmt(gc[1], 0) };
  }

  /* The Soil control's option text (round 4, diagnosis S5/RC-4). The "nearest
   * modelled soil" label is decided by the SAME constants test the model uses
   * (gridSoil), not by the soil's name: the grid's "poor" is the page's "very poor". */
  function soilOptionLabel(D, o) {
    var gs = gridSoil(D, o.v.id);
    return o.v.id + ' — ' + o.v.sigma + ' S/m, εr ' + o.v.er +
      (gs.exact ? '' : ' (impedance from the nearest modelled soil, ' + gs.label + ')');
  }

  function gridImpedance(c, D, band, ctx) {
    var g = D.necgrid, out = { ok: false, why: '', nearest: [] };
    if (!g || !g.available || g.available.v !== true) { out.why = 'the grid is not built'; return out; }
    if (ctx.placement !== 'elevated') {
      out.why = 'NEC-2 is not used for radials on the ground (21.1 Ω mean error there)';
      return out;
    }
    var bi = g.bands.indexOf(c.band);
    var gs = gridSoil(D, c.soil);
    var si = gs.i;
    if (!gs.exact) {
      out.nearest.push('soil: nearest modelled soil ' + gs.label + ' (you: ' + c.soil + ')');
    }
    /* Sloped radials keep the flat cell at the BASE height, labelled, instead of
     * switching to the lumped estimate (re-review §7). */
    if (c.slope !== 'flat') {
      out.nearest.push('radials: the grid models FLAT radials; shown at the base height, ' +
                       'your tips are ' + (c.slope === 'droop' ? 'lower' : 'higher'));
    }
    if (ctx.tophat) { out.why = 'the grid models a bare whip, not a top hat'; return out; }
    var hmin = g.validated_h_min_lambda.v;
    if (ctx.hLam < hmin) {
      out.why = 'radial height ' + fmt(ctx.hLam, 4) + ' λ is below the validated span (' +
                fmt(hmin, 4) + ' λ)';
      return out;
    }
    var ll = g.len_lambda;
    if (ctx.relec > ll[ll.length - 1] + 0.01 || ctx.relec < ll[0] - 0.01) {
      out.why = 'radial length ' + fmt(ctx.relec, 3) + ' λ is outside the grid (' + fmt(ll[0], 2) +
                '–' + fmt(ll[ll.length - 1], 2) + ' λ)';
      return out;
    }
    var W = g.whip_fractions, wmax = Math.max.apply(null, W);
    if (ctx.whipFrac > 1.1 * wmax) {
      out.why = 'a whip of ' + fmt(ctx.whipFrac, 2) + ' × λ/4 is longer than the grid\'s whip ' +
                'axis allows (up to ' + fmt(1.1 * wmax, 2) + ' × λ/4)';
      return out;
    }
    var ni = nearestIdx(g.counts, c.radials), li = nearestIdx(ll, ctx.relec);
    /* HEIGHT (round 3, review of round 2 NR2-7). Nearest-height snapping stepped
     * the needle by up to 0.19 dB per inch. The FEED-POINT IMPEDANCE is therefore
     * interpolated linearly in log(height) between the two bracketing grid
     * heights, labelled. This is impedance for the SWR and the tuner only; the
     * ground-loss figures (Fig 17, Table 4, Part 6) are never interpolated. */
    var H = g.h_lambda, hTop = H[H.length - 1], hq = Math.min(ctx.hLam, hTop);
    var hA = 0, hB = 0, th = 0;
    for (var k = 0; k < H.length - 1; k++) {
      if (hq >= H[k] && hq <= H[k + 1]) {
        hA = k; hB = k + 1;
        th = (Math.log(hq) - Math.log(H[k])) / (Math.log(H[k + 1]) - Math.log(H[k]));
        break;
      }
    }
    if (hq >= hTop) { hA = hB = H.length - 1; th = 0; }
    function cellAt(wi) {
      var c0 = g.v[bi][si][wi][ni][li][hA], c1 = g.v[bi][si][wi][ni][li][hB];
      if (!c0 || !c1) return null;
      return [c0[0] + th * (c1[0] - c0[0]), c0[1] + th * (c1[1] - c0[1])];
    }
    var hi = th < 0.5 ? hA : hB;
    /* WHIP LENGTH. Each modelled whip node whose length the perfect-ground table
     * covers gives an estimate of YOUR whip's impedance. Between two nodes: the
     * node cell plus the perfect-ground ΔZ, weighted by distance (checked against
     * direct NEC to 2.5 % in X). BELOW the lowest node (round 3, NR2-3/NR2-4): X by
     * the RATIO X_cell·X_PG(L)/X_PG(node), which the review found within 3 % of
     * direct NEC where the additive form read 7-19 % low; R HELD at the shortest
     * modelled whip's value (a short whip's feed R is mostly ground loss and barely
     * changes with length: direct NEC gives 1.9 Ω from 5 to 12 ft on 80 m; the
     * additive form read 0.4-1.1 Ω there and a ratio would read 0.5).
     * Above the top node: additive (the λ/4 node, where X changes sign). It never
     * switches to the lumped model. Whip nodes 0.15 and 0.25 × λ/4 were added to
     * the grid in round 3, so 80 m has three usable nodes. */
    var a = necAt(D, c.band, c.whipFt);
    var nodes = W.map(function (w, i) {
      var L = w * band.quarter_wave_ft.v;
      return { w: w, i: i, L: L, z: (L >= 4 && L <= 25) ? necAt(D, c.band, L) : null };
    }).filter(function (n) { return n.z && cellAt(n.i); })
      .sort(function (x, y) { return x.w - y.w; });
    if (!a || !nodes.length) { out.why = 'no modelled whip is within the perfect-ground model\'s 4–25 ft'; return out; }
    function addv(n) {
      var cl = cellAt(n.i);
      return { r: cl[0] + a.r - n.z.r, x: cl[1] + a.x - n.z.x };
    }
    function ratio(n) {
      var cl = cellAt(n.i);
      return { r: cl[0] * a.r / n.z.r, x: cl[1] * a.x / n.z.x };
    }
    var lo = null, hiN = null;
    nodes.forEach(function (n) { if (n.w <= ctx.whipFrac) lo = n; });
    nodes.slice().reverse().forEach(function (n) { if (n.w >= ctx.whipFrac) hiN = n; });
    var Zr, Zx, cellNode, form;
    if (lo && hiN && lo !== hiN) {
      var t = (ctx.whipFrac - lo.w) / (hiN.w - lo.w), e0 = addv(lo), e1 = addv(hiN);
      Zr = e0.r + t * (e1.r - e0.r); Zx = e0.x + t * (e1.x - e0.x);
      cellNode = t < 0.5 ? lo : hiN; form = 'blend';
      var r0 = ratio(lo), r1 = ratio(hiN), rFloor = r0.r + t * (r1.r - r0.r);
      if (!(Zr > rFloor)) { Zr = rFloor; form = 'blend-floorR'; }   /* never non-physical */
      out.nearest.push('whip: between modelled whips ' + fmt(lo.L, 1) + ' and ' + fmt(hiN.L, 1) +
        ' ft, each corrected to ' + fmt(c.whipFt, 1) + ' ft with the perfect-ground ΔZ and weighted');
    } else if (!lo) {
      cellNode = hiN; form = 'ratioX-holdR';
      var er = ratio(cellNode);
      Zr = cellAt(cellNode.i)[0]; Zx = er.x;      /* R HELD at the shortest modelled whip's */
      if (Math.abs(ctx.whipFrac - cellNode.w) > 0.005) {
        out.nearest.push('whip: EXTRAPOLATED below the shortest modelled whip (' + fmt(cellNode.L, 1) +
          ' ft, ' + fmt(cellNode.w, 2) + ' × λ/4) to ' + fmt(c.whipFt, 1) + ' ft: X by the ratio of ' +
          'the perfect-ground reactances; R held at that whip\'s value (a short whip\'s feed R is ' +
          'mostly ground loss and barely changes with length)');
      }
    } else {
      cellNode = lo; form = 'add';
      var e = addv(cellNode);
      Zr = e.r; Zx = e.x;
      Zr = Math.max(Zr, ratio(cellNode).r);
      if (Math.abs(ctx.whipFrac - cellNode.w) > 0.005) {
        out.nearest.push('whip: corrected from the modelled ' + fmt(cellNode.L, 1) + ' ft whip (' +
          fmt(cellNode.w, 2) + ' × λ/4) to ' + fmt(c.whipFt, 1) + ' ft with the perfect-ground ΔZ');
      }
    }
    out.form = form;
    var cell = cellAt(cellNode.i);
    var wnode = cellNode.w;
    if (g.counts[ni] !== c.radials) {
      out.nearest.push('radials: nearest modelled point ' + g.counts[ni] + ' (you: ' +
                       c.radials + ')');
    }
    if (Math.abs(ll[li] - ctx.relec) > 0.005) {
      out.nearest.push('radial length: nearest modelled ' + fmt(ll[li], 2) + ' λ (you: ' +
                       fmt(ctx.relec, 3) + ' λ)');
    }
    var hn = H[hi];
    if (ctx.hLam > hTop * 1.01) {
      out.nearest.push('height: above the modelled span; shown at ' + fmt(hTop, 4) + ' λ (you: ' +
                       fmt(ctx.hLam, 4) + ' λ)');
    } else if (hA !== hB && th > 0.01 && th < 0.99) {
      out.nearest.push('height: impedance interpolated between modelled heights ' + fmt(H[hA], 4) +
                       ' and ' + fmt(H[hB], 4) + ' λ (impedance only; ground-loss figures are never ' +
                       'interpolated)');
    }
    var R = Zr, X = Zx;
    out.ok = true; out.r = R; out.x = X;
    out.cell = { whip: wnode, count: g.counts[ni], len: ll[li], h: hn, r: cell[0], x: cell[1] };
    return out;
  }

  /* ============================================================ THE MODEL */
  function computeModel(controls, D, tables) {
    var c = normalise(controls, D);
    var tbl = tables || root.SWEEP_TABLES;
    var SE = root.SweepEngine;
    if (SE && tbl) {
      if (c.radiator === 'five8') return SE.evaluateVertical(c, D, tbl, true);
      if (c.radiator === 'efhw') return SE.evaluateEfhw(c, D, tbl);
      if (c.radiator === 'quarter' && SE.inQuarterSweep(c)) return SE.evaluateVertical(c, D, tbl, false);
    }
    // Outside rev-4 sweep span (on-ground radials, >4 radials, feed < 1 ft, or extreme soil):
    // fall back cleanly to the preserved N6LF published-measurement path (mandate §3).
    if (c.loading === 'mo3') c.loading = 'base';
    if (c.soil === 'mid') c.soil = 'good';
    var band = bandById(D, c.band);
    var f = band.f_mhz.v;
    var lam = band.wavelength_ft.v;
    var qw = band.quarter_wave_ft.v;
    var necMeta = D.antenna.nec.meta;
    var REF = D.smeter.reference;
    var m = {
      controls: c, band: band, warnings: [], notes: [],
      radiator: 'quarter',
      scale: 'relative_published',
      scaleLabel: 'Published N6LF measurements · Relative to 4 elevated λ/4 radials on same soil (outside rev-4 sweep span)',
      validationBadge: 'Published N6LF ground anchors (40 m) + unvalidated stepped whip',
      sweepFlags: ['OUTSIDE_SWEEP']
    };

    /* ---- geometry ---------------------------------------------------- */
    var elec = c.whipFt / lam;
    var qElec = q(elec, fmt(elec, 3), 'λ', 'MATH', 'wavelength in feet = ' + fmt(lam, 1) +
      ' ft on this band', 'Physical length divided by the free-space wavelength (984/f). ' +
      'This is a DISTANCE in wavelengths.',
      { inputs: [lift(band.wavelength_ft, fmt(lam, 2), 'ft')] });
    m.elec = qElec;
    m.quarterWave = lift(band.quarter_wave_ft, fmt(qw, 2), 'ft');
    m.wavelength = lift(band.wavelength_ft, fmt(lam, 1), 'ft');
    var relec = c.radialFt / lam;
    var hLam = (c.radialHeightIn / 12) / lam;
    var whipFrac = c.whipFt / qw;

    /* EFFECTIVE placement. "Elevated at 0 in" and "lying on the ground" are the
     * same wire and must score the same (review D-09). Below the lowest measured
     * elevated height the anchor at or below is the on-ground one. A raised tip
     * with the base on the ground is N6LF's sloped row, not "on the ground". */
    /* SLOPES (round 3, review of round 2 NR2-1). N6LF's one sloped row (Pt 3
     * Table 4: base AT GROUND LEVEL, tips raised to 48 in, −0.47 dB against a flat
     * fan at 48 in) measures what LOWERING THE BASE to the ground costs. It applies
     * only to that geometry: base at or below 0.0037 λ (6 in at 7.2 MHz) and tips
     * at or above three-quarters of 0.029 λ (48 in at 7.2 MHz). Any other
     * non-flat fan -- tips raised above a raised base, or a droop -- has no
     * measurement and is scored AT OR BELOW: as a flat fan at its LOWER end,
     * tagged NODATA and labelled. Raising wire can therefore never lower the
     * needle, and a droop is never scored at its (higher) base. */
    var hmin = D.necgrid.validated_h_min_lambda.v;
    var refH72 = D.ground.measured_height_in.v / 12 / REF_LAM_72;
    var tipLam = c.tipHeightIn / 12 / lam;
    var eff = { placement: c.placement, why: '', n6lfSlope: false, hScore: hLam, shapeNote: '' };
    if (c.placement === 'elevated') {
      if (c.slope === 'raised' && hLam <= hmin && tipLam >= 0.75 * refH72) {
        eff.n6lfSlope = true;
      } else if (c.slope !== 'flat') {
        eff.hScore = Math.min(hLam, tipLam);
        eff.shapeNote = (c.slope === 'droop' ? 'drooping' : 'sloped') + ' radials are scored as a ' +
          'FLAT fan at their lower end (' + fmt(eff.hScore, 4) + ' λ): no measurement of this ' +
          'shape was found, and the anchor at or below is used';
      }
      if (!eff.n6lfSlope) {
        if (eff.hScore === 0) {
          eff.placement = 'ground';
          eff.why = (c.slope === 'flat' ? 'elevated at 0 in is lying on the ground'
                     : 'the lower end of the fan is on the ground') + ', and is scored as on the ground';
        } else if (eff.hScore < hmin) {
          eff.placement = 'ground';
          eff.why = 'at ' + fmt(eff.hScore, 4) + ' λ the ' + (c.slope === 'flat' ? 'radials are' :
                    'lower end of the fan is') + ' below the lowest measured elevated height (' +
                    fmt(hmin, 4) + ' λ, 6 in at 7.2 MHz), so they are scored on the anchor at or ' +
                    'below it: lying on the ground';
        }
      }
    }
    m.effPlacement = eff.placement;
    m.placementNote = eff.why;
    m.n6lfSlope = eff.n6lfSlope;
    m.shapeNote = eff.shapeNote;

    m.radialLambda = q(relec, fmt(relec, 3), 'λ', 'MATH', 'radial ft / wavelength ft',
      'Your radial length as a fraction of a wavelength on ' + band.label + '. A 33 ft radial ' +
      'is a quarter wave on 40 m and a half wave on 20 m, and the half-wave case is the one ' +
      'that falls into the notch.', { inputs: [lift(band.wavelength_ft, fmt(lam, 1), 'ft')] });
    m.heightLambda = q(hLam, fmt(hLam, 4), 'λ', 'MATH', 'radial base height / wavelength',
      'The radial base height in wavelengths: the axis the physics runs on.', {});

    /* ---- NEC-2, antenna side over PERFECT ground ---------------------- */
    var np = necAt(D, c.band, c.whipFt);
    var necNote = necMeta.note + ' ' + necMeta.precision + ' Linearly interpolated between ' +
      'the 0.25 ft points of the cached run: this is antenna-side impedance, smooth in length.';
    m.necR = np ? q(np.r, fmt(np.r, np.r < 10 ? 2 : 1), 'Ω', 'MODELLED', necMeta.src, necNote,
                    { engine: necMeta.engine, ground: necMeta.ground, precision: necMeta.precision })
                : q(null, '—', 'Ω', 'NODATA', necMeta.src, 'The model guard rejected this point.');
    /* Round 5 (B5, #15): the magnitude, with its precision -- no longer "sign shown". */
    m.necX = np ? q(np.x, sgn(np.x, 0) + ' (' + (np.x > 0 ? 'inductive' : 'capacitive') + ')', 'Ω',
                    'MODELLED', necMeta.src,
                    'NEC-2 reactance of the owner\'s stepped whip over PERFECT ground, uncertain by ' +
                    'about ±' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % numerically. ' +
                    necMeta.x_precision,
                    { engine: necMeta.engine, ground: necMeta.ground,
                      precision: 'about ±' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % ' +
                                 '(NEC-2 against NEC-2); not validated against a measurement' })
                : q(null, '—', '', 'NODATA', necMeta.src, 'no modelled point');
    var nb = D.antenna.nec.bands[band.id];
    var resFt = nb ? nb.resonant_ft : null;
    m.necResonant = resFt === null
      ? q(null, 'outside 4–25 ft', 'ft', 'MODELLED', necMeta.src,
          'A quarter wave on this band is ' + fmt(qw, 1) + ' ft — beyond a portable whip, ' +
          'which is why this band needs loading.', { engine: necMeta.engine, ground: necMeta.ground })
      : q(resFt, fmt(resFt, 2), 'ft', 'MODELLED', necMeta.src,
          'Where X crosses zero over PERFECTLY CONDUCTING ground — a car body or a dense ' +
          'radial field. That is ' + sgn((resFt / qw - 1) * 100, 1) + '% against 246/f. Over ' +
          'flat ELEVATED radials, the antenna this package builds, NEC over real soil puts the ' +
          'whip at 246/f = ' + fmt(qw, 2) + ' ft (reference §3.1, §6.13). Set the whip to 246/f ' +
          'and adjust to your own SWR minimum.',
          { engine: necMeta.engine, ground: necMeta.ground });

    /* ---- radiation resistance (review D-07) ---------------------------
     * NEC-2 over perfect ground across the WHOLE slider. The old code switched
     * between the ARRL fit, ARRL's 36.6 Ω inside a ±5% window and NEC above, so
     * 0.1 ft of whip moved R_rad 87% (15.8 -> 15.9 ft on 20 m). The ARRL fit is
     * kept as a cross-check: it reads about 12% low (accuracy audit F30). */
    var fit = 273 * Math.pow(c.whipFt * 12 * f, 2) * 1e-8;
    var rradBase;
    if (np) {
      rradBase = q(np.r, fmt(np.r, np.r < 10 ? 2 : 1), 'Ω', 'MODELLED', necMeta.src,
        'Radiation resistance of the owner\'s stepped whip at ' + fmt(c.whipFt, 1) + ' ft over ' +
        'PERFECT ground, NEC-2. Continuous in whip length on every band. ' +
        (elec < D.antenna.rrad_short_limit_lambda.v
          ? 'Cross-check: ARRL\'s empirical short-whip fit gives ' + fmt(fit, 2) + ' Ω here ' +
            '(Vol 3 §21.1.2; it reads about 12% low). '
          : '') + 'This is a different model from the feed-point R over your soil, and the ' +
        'difference between them is NOT ground loss (recurring mistake #2).',
        { engine: necMeta.engine, ground: necMeta.ground, inputs: [qElec],
          precision: necMeta.precision });
    } else {
      rradBase = q(fit, fmt(fit, 2), 'Ω', 'DERIVED', D.antenna.rrad_short_form.src,
        'ARRL\'s empirical fit, used only because NEC has no point here.',
        { inputs: [lift(D.antenna.rrad_short_form, '273 × 10⁻⁸', ''), qElec] });
    }
    m.rradBase = rradBase;

    /* ---- loading position ----------------------------------------------- */
    var pos = posById(D, c.loading);
    m.loadingAllowed = elec < 0.2 && !!np && np.x < 0;
    if (!m.loadingAllowed && c.loading !== 'none') pos = posById(D, 'none');
    m.loadingPos = pos;
    m.tophat = pos.id === 'tophat';
    var rrad = rradBase;
    if (pos.id !== 'none' && pos.id !== 'base') {
      var mult = pos.r_mult.v;
      rrad = q(rradBase.v * mult, fmt(rradBase.v * mult, 2), 'Ω', 'DERIVED', pos.r_mult.src,
        'R_rad × ' + fmt(mult, 2) + ' for ' + pos.label + '. ' + pos.r_mult.note,
        { applies_to: 'config-b', measured_on: pos.r_mult.measured_on,
          transfer: 'Sevick measured these multipliers on ground-mounted 40 m verticals of ' +
                    'about 19 ft. Applying them to this whip on ' + band.label + ' is a transfer; ' +
                    '§5.3 and NEC put a coil 3 ft up a 17 ft whip nearer 1.4×.',
          inputs: [rradBase, lift(pos.r_mult, '×' + fmt(mult, 2), '')] });
    }
    m.rrad = rrad;
    var Rr = rrad.v;

    /* ---- ground term, and the reference loss in ohms ------------------ */
    var GT = groundTerm(c, D, band, relec, eff.hScore, eff);
    m.groundRow = GT.q;
    m.groundParts = GT.parts;
    m.groundRef = GT.ref;
    m.countIsFloor = GT.floor;
    m.groundRefused = !!GT.refused;
    /* THE REFERENCE RADIATOR (round 2, re-review NF-12): the same model's R_rad at
     * 246/f, wherever that length is on the perfect-ground table (20, 15, 10 m), so
     * the reference geometry reads a radiator row of exactly zero. On 80 and 40 m
     * a quarter wave is off the table and ARRL's 36.6 Ω stands in. */
    var refNec = (qw >= 4 && qw <= 25) ? necAt(D, c.band, qw) : null;
    var Rref = refNec ? refNec.r : D.antenna.r_quarter.v;
    m.rRefRadiator = refNec
      ? q(Rref, fmt(Rref, 1), 'Ω', 'MODELLED', necMeta.src,
          'R_rad of the reference whip, 246/f = ' + fmt(qw, 2) + ' ft, over perfect ground (NEC-2): ' +
          'the same model as your whip, so a full-size whip reads zero on the radiator row.',
          { engine: necMeta.engine, ground: necMeta.ground })
      : lift(D.antenna.r_quarter, fmt(D.antenna.r_quarter.v, 1), 'Ω');
    var rgOpt = null;
    D.ground.rg_assumptions.forEach(function (r) { if (r.v === c.rgAssumed) rgOpt = r; });
    rgOpt = rgOpt || D.ground.rg_assumptions[0];
    m.rgAssumed = lift(rgOpt, fmt(rgOpt.v, 0), 'Ω');
    var rg0 = rgOpt.v;
    /* #7: move the relative dB into ohms on the full-size reference radiator. */
    var rgSelV = GT.refused ? NaN : (Rref + rg0) * Math.pow(10, -GT.q.v / 10) - Rref;
    m.transferRefused = !(rgSelV >= 0);
    m.rgSel = m.transferRefused
      ? q(null, 'refused', 'Ω', 'NODATA', rgOpt.src, GT.refused ? GT.q.note
          : 'The ground row claims ' + sgn(GT.q.v, 2) + ' dB, more than the assumed reference loss ' +
          'of ' + fmt(rg0, 0) + ' Ω can account for on a full-size radiator. That is a contradiction ' +
          'between the assumption and the data, so it is refused, not clamped (recurring ' +
          'mistake #7). Choose a larger assumed reference loss.', {})
      : q(rgSelV, fmt(rgSelV, rgSelV < 10 ? 1 : 0), 'Ω', 'DERIVED',
          '(R_ref,rad + R_ref)·10^(−ground dB/10) − R_ref,rad',
          'The selected ground system\'s loss in OHMS at the feed: the measured RELATIVE ground ' +
          'row moved into ohms on a full-size radiator (' + fmt(Rref, 1) + ' Ω), starting from the ' +
          'ASSUMED reference loss (recurring mistake #7). TRANSFER, stated: the same ohms are then ' +
          'applied to your whip. That premise is WEAKER than it looks: N6LF measured the same ' +
          'ground change as 31 Ω on a λ/4 but about 20 Ω on a base-loaded λ/8 (QEX May/Jun 2009 ' +
          'Pt 4, Fig 3), and for stake → 64 radials this transfer overstates his λ/8 vertical\'s ' +
          'measured 3.4 dB by about 3.3 dB (Pt 4, Figs 2–3). Read it as an UPPER estimate on a ' +
          'short whip; on the ground the page shows a bracket.',
          { inputs: [m.rgAssumed, GT.q] });
    var rgSel = m.transferRefused ? null : rgSelV;

    /* ---- the bare antenna's impedance: grid, or a labelled lumped estimate */
    var ctx = { placement: eff.placement, relec: relec, hLam: hLam, whipFrac: whipFrac,
                tophat: m.tophat && m.loadingAllowed };
    var gi = gridImpedance(c, D, band, ctx);
    m.gridCell = gi.ok ? gi.cell : null;
    m.gridNearest = gi.ok ? gi.nearest : [];
    m.gridWhy = gi.ok ? '' : gi.why;
    var shift = elevatedShift(D);
    var Rb, Xb, impSrc;
    if (gi.ok) {
      Rb = gi.r; Xb = gi.x; impSrc = 'grid';
    } else {
      var xs = eff.placement === 'elevated' ? necAt(D, c.band, Math.max(4, c.whipFt * shift)) : np;
      var rs = (xs && eff.placement === 'elevated') ? xs.r * (Rr / rradBase.v) : Rr;
      Rb = rs + (rgSel === null ? rg0 : rgSel);
      Xb = ctx.tophat ? 0 : (xs ? xs.x : 0);
      impSrc = 'lumped';
    }
    m.impSource = impSrc;
    m.xBare = Xb;                    /* the bare antenna's reactance, before any coil */
    m.impSourceRow = impSrc === 'grid'
      ? q(1, 'NEC-2 grid' + (gi.nearest.length ? ', with the steps listed' : ''), '',
          gi.nearest.length ? 'NODATA' : 'MODELLED', D.necgrid.available.src,
          'R and X from the elevated NEC-2 grid over ' + c.soil + ' soil: ' + gi.cell.count +
          ' radials, ' + fmt(gi.cell.len, 2) + ' λ long, ' + fmt(gi.cell.h, 4) + ' λ high, whip ' +
          fmt(gi.cell.whip, 2) + ' × λ/4 (cell ' + fmt(gi.cell.r, 1) + ' ' +
          (gi.cell.x < 0 ? '−' : '+') + ' j' + fmt(Math.abs(gi.cell.x), 1) + ' Ω). ' +
          (gi.nearest.length ? 'HOW YOUR GEOMETRY WAS REACHED FROM THE GRID: ' +
            gi.nearest.join('; ') + '.' : 'Your geometry is on a grid point.') + ' ' +
          D.necgrid.available.precision,
          { engine: D.necgrid.available.engine, ground: D.necgrid.available.ground,
            transfer: D.necgrid.available.transfer,
            anchor: gi.nearest.length ? gi.nearest.join('; ') : null })
      : q(0, 'lumped estimate', '', 'ASSUMED', necMeta.src,
          'The NEC grid REFUSED this configuration: ' + gi.why + '. The point shown is a LUMPED ' +
          'ESTIMATE: R = R_rad (perfect ground) + R_ground (transferred from the ASSUMED ' +
          'reference loss), X from NEC-2 over perfect ground' +
          (eff.placement === 'elevated' ? ', shifted so it resonates at 246/f as reference ' +
            '§3.1 says a whip over elevated radials does (shift ×' + fmt(shift, 3) + ')' : '') +
          (ctx.tophat ? '; with a top hat, X is ASSUMED zero (the hat sized to resonate the ' +
            'whip, as Sevick\'s was)' : '') + '. Read the direction, not the digits.',
          { anchor: 'refused: ' + gi.why, inputs: [m.rgAssumed] });

    /* ---- coil (review D-06; presets round 4) ---------------------------
     * X_L = −X of the whip at this band, so the coil RESONATES the whip it is
     * on. Since round 4 both NEC tables model the OWNER'S stepped whip, so X is a
     * design value to the precision of NEC-2's stepped-radius error (the table's
     * x_precision); you still tune the coil in the field. Each coil preset has its
     * own range and Q (owner decision 2); the inductance is refused outside the
     * SELECTED coil's range, with the µH needed shown -- never snapped. */
    var coil = coilById(D, c.coil);
    m.coil = coil;
    var range, rangeQ, qv;
    var lim = coil.custom ? coil.input_limits.v : null, customWhy = '';
    if (coil.custom) {
      range = [c.customLmin, c.customLmax]; qv = c.customQ;
      if (!(range[0] >= lim.l_min && range[1] <= lim.l_max)) {
        customWhy = 'the range must lie within ' + fmt(lim.l_min, 2) + '–' + fmt(lim.l_max, 0) + ' µH';
      } else if (!(range[0] < range[1])) {
        customWhy = 'L_min must be below L_max';
      } else if (!(qv >= lim.q_min && qv <= lim.q_max)) {
        customWhy = 'Q must lie within ' + fmt(lim.q_min, 0) + '–' + fmt(lim.q_max, 0);
      }
      rangeQ = q(range, fmt(range[0], 2) + '–' + fmt(range[1], 1), 'µH', 'USER-ENTERED',
        D.antenna.coils.filter(function (x) { return x.custom; })[0].range_uh.src,
        'YOUR ENTRY: the Custom coil\'s inductance range, as you typed it. This page has no ' +
        'source for it.', {});
      m.coilQ = q(qv, fmt(qv, 0), '', 'USER-ENTERED', coil.q_options[0].src,
        'YOUR ENTRY: the Custom coil\'s unloaded Q, as you typed it. This page has no source ' +
        'for it.', {});
    } else {
      range = coil.range_uh.v;
      rangeQ = lift(coil.range_uh, fmt(range[0], 1) + '–' + fmt(range[1], 1), 'µH');
      var qOpt = null;
      coil.q_options.forEach(function (o) { if (o.v === c.coilQ) qOpt = o; });
      qOpt = qOpt || coil.q_options[0];
      qv = qOpt.v;
      m.coilQ = lift(qOpt, fmt(qv, 0), '');
      /* #13: a Q MEASURED near one band is a transfer on any other band */
      if (qOpt.tag === 'MEASURED' && qOpt.measured_band !== c.band) {
        m.coilQ.tag = 'DERIVED';
        m.coilQ.note = qOpt.note + ' TRANSFER: measured at ' + qOpt.measured_on + '; on ' +
          band.label + ' it is a transfer, so DERIVED here, not MEASURED.';
        m.coilQ.transfer = 'measured at ' + qOpt.measured_on + '; used on ' + band.label;
      }
    }
    m.coilRange = rangeQ;
    m.hasCoil = pos.has_coil && m.loadingAllowed;
    m.coilRefused = false;
    m.coilRefusedWhy = '';
    var XL = 0, Rc = 0;
    if (m.hasCoil) {
      var pf = D.antenna.position_xl_factor[pos.id];
      var factor = pf ? pf.v : 1;
      XL = Math.max(0, -Xb) * factor;
      var Luh = XL / (2 * Math.PI * f);
      m.coilXL = q(XL, fmt(XL, 0), 'Ω', 'DERIVED',
        '−X of the whip ' + (impSrc === 'grid' ? '(NEC-2 grid)' : '(NEC-2, perfect ground)') +
        (pf ? ' × the position factor' : ''),
        'The reactance the coil must supply to resonate THIS whip on ' + band.label + ': ' +
        fmt(-Xb, 0) + ' Ω capacitive at the feed' + (pf ? ', × ' + fmt(factor, 1) + ' because a ' +
        'coil higher up needs more inductance (' + pf.note + ')' : '') + '. The whip is the ' +
        'owner\'s stepped 20 → 6 mm whip in both NEC tables; NEC-2\'s stepped-radius error leaves ' +
        'X uncertain by about ' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % (NEC-2 against ' +
        'NEC-2, not a measurement), so expect to tune.',
        { inputs: pf ? [m.necX, lift(pf, '×' + fmt(factor, 1), '')] : [m.necX],
          precision: 'about ' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % (NEC-2 ' +
                     'stepped-radius error); you tune the coil to resonance in the field' });
      m.coilL = q(Luh, fmt(Luh, 1), 'µH', 'DERIVED', 'L = X_L / 2πf',
        'Inductance that resonates this whip. The selected coil, ' + coil.label + ', covers ' +
        rangeQ.txt + ' µH.', { inputs: [m.coilXL, rangeQ] });
      if (customWhy) {
        m.coilRefused = true;
        m.coilRefusedWhy = 'your Custom coil entry is not usable: ' + customWhy;
        m.rCoil = q(null, 'refused', 'Ω', 'NODATA', rangeQ.src,
          'REFUSED: ' + m.coilRefusedWhy + '. Nothing was clamped; correct the entry.',
          { inputs: [rangeQ, m.coilQ] });
      } else if (Luh < range[0] || Luh > range[1]) {
        m.coilRefused = true;
        m.coilRefusedWhy = 'the coil cannot resonate this whip (' + m.coilL.txt + ' µH needed; ' +
          'the ' + coil.label + ' covers ' + rangeQ.txt + ' µH)';
        m.rCoil = q(null, 'refused', 'Ω', 'NODATA', rangeQ.src,
          'REFUSED: this whip needs ' + fmt(Luh, 1) + ' µH on ' + band.label + ', outside the ' +
          coil.label + '\'s ' + rangeQ.txt + ' µH (' + rangeQ.tag + '). That coil cannot ' +
          'resonate it, so nothing downstream would be meaningful. Choose another coil, or a ' +
          'Custom one with your coil\'s range.',
          { inputs: [m.coilL, rangeQ] });
      } else {
        Rc = XL / qv;
        m.rCoil = q(Rc, fmt(Rc, Rc < 10 ? 2 : 1), 'Ω', 'DERIVED', 'R = X_L / Q',
          'X_L ' + fmt(XL, 0) + ' Ω over Q ' + fmt(qv, 0) + ' (' + coil.label + ': ' +
          m.coilQ.note + ')', { inputs: [m.coilXL, m.coilQ] });
      }
    } else {
      m.coilXL = q(0, '—', '', 'MATH', 'no coil in circuit', 'No coil.');
      m.coilL = q(0, '—', '', 'MATH', 'no coil in circuit', 'Nothing to wind.');
      m.rCoil = q(0, '0.00', 'Ω', 'MATH', 'no coil in circuit', m.tophat && m.loadingAllowed
        ? 'A top hat loads capacitively: no coil, no coil loss.' : 'No loading selected.');
    }

    /* ---- the antenna at the feedpoint -------------------------------- */
    var R = Rb + Rc, X = (m.hasCoil && !m.coilRefused) ? 0 : Xb;
    var swrAnt = swrOf(R, X);
    var z0 = 50;
    var den = (R + z0) * (R + z0) + X * X;
    var gRe = (R * R - z0 * z0 + X * X) / den, gIm = (2 * z0 * X) / den;
    var tagZ = impSrc === 'grid' ? 'MODELLED' : 'ASSUMED';
    m.smith = {
      R: q(R, fmt(R, 1), 'Ω', tagZ, impSrc === 'grid' ? D.necgrid.available.src : 'lumped estimate',
        impSrc === 'grid'
          ? 'Feed-point R over your soil from the NEC-2 grid' + (Rc ? ', plus the coil\'s ' +
            fmt(Rc, 1) + ' Ω' : '') + '. ' + D.necgrid.validation_scope
          : 'R_rad + R_ground + R_coil, a lumped estimate (the grid refused: ' + gi.why + ').',
        { inputs: [m.impSourceRow, m.rCoil] }),
      X: q(X, sgn(X, 0), 'Ω', tagZ, impSrc === 'grid' ? D.necgrid.available.src : necMeta.src,
        (m.hasCoil && !m.coilRefused ? 'Zero: the coil is tuned to resonance. ' : '') +
        'MODELLED, NOT VALIDATED: this X is used, with R, for the SWR beside it. It is NEC-2\'s ' +
        'reactance of the owner\'s stepped whip' + (impSrc === 'grid' ? ' over your radials' : '') +
        ', uncertain by about ' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % numerically ' +
        'and not validated against a measurement (' + (impSrc === 'grid'
          ? D.necgrid.available.precision : necMeta.x_precision) + '). Read the SWR as an estimate.',
        { precision: 'modelled; not validated against a measurement', inputs: [m.impSourceRow] }),
      gRe: gRe, gIm: gIm,
      swr: q(isFinite(swrAnt) ? swrAnt : null, isFinite(swrAnt) ? fmt(swrAnt, 2) + ':1' : '—', '',
        tagZ, '|Γ| = |(Z − 50)/(Z + 50)|',
        'At the feedpoint, from the Z beside it. X is MODELLED and not validated against a ' +
        'measurement (about ±' + fmt(100 * D.antenna.nec.x_uncertainty.v, 0) + ' % numerically), ' +
        'so read the SWR as an estimate.', { inputs: [] }),
      caveat: D.copy.smith
    };
    m.smith.swr.inputs = [m.smith.R, m.smith.X];

    /* ---- feedline, SWR at the radio, the station's match -------------- */
    var cab = cableById(D, c.cable);
    var db100 = cab.db100[c.band];
    var ml = db100.v * c.feedFt / 100;
    m.db100 = lift(db100, fmt(db100.v, 2), 'dB/100 ft');
    m.cable = cab;
    var srad = isFinite(swrAnt) ? swrAtRadio(swrAnt, ml) : Infinity;
    m.swrAtRadio = q(isFinite(srad) ? srad : null, isFinite(srad) ? fmt(srad, 2) + ':1' : '—', '',
      tagZ, '|Γ_in| = |Γ_load| · 10^(−ML/10)',
      'A lossy line attenuates the reflected wave twice, so the SWR you read at the radio is ' +
      'always BETTER than at the antenna. A flat reading is not a good antenna.',
      { inputs: [m.smith.swr, m.db100] });
    var directMax = REF.direct_swr.v, atuMax = REF.atu_range.v, extMax = REF.external_range.v;
    var fpMax = REF.feedpoint_loss_max_db.v;
    var extra = isFinite(swrAnt) ? totalLineLoss(ml, swrAnt) - ml : null;
    var atu = 0, atuLo = 0, atuHi = 0, matchClass, fpLoss = null;
    /* THREE TIERS (round 4, diagnosis S4/RC-3, owner decision 3). Up to 3:1 at the
     * radio its own tuner matches (ASSUMED); up to 10:1 an external tuner or a
     * feedpoint match does (ASSUMED), charged the SAME L-network loss and labelled;
     * only beyond that is the needle refused. Before, a hard cliff at 3:1 meant a
     * better coil (lower R) removed the reading and lossier coax brought it back. */
    if (!isFinite(srad) || srad > extMax) {
      matchClass = 'beyond';
      /* ROUND 5 (round-4 review B1): beyond 10:1 AT THE RADIO a tuner there is out of
       * range (ASSUMED), but an L-network AT THE FEEDPOINT sees the antenna's own
       * impedance and is not bound by that limit. For a RESONATED (resistive) load it
       * is scored: its loss is lnetLoss at the feedpoint, and the line is then matched
       * (no extra line loss). Refused only where no network can be computed, or where
       * its loss exceeds the stated limit (ASSUMED). A whip that is not resonated is
       * still refused: it needs loading, not a network this page does not model. */
      if (isFinite(swrAnt) && Math.abs(X) < 1 && R > 0) {
        fpLoss = lnetLoss(R, X, REF.atu_qu.v, z0);
        if (fpLoss !== null && fpLoss <= fpMax) {
          matchClass = 'feedpoint'; atu = fpLoss; atuLo = fpLoss; atuHi = fpLoss; extra = 0;
        }
      }
    } else if (srad <= directMax) {
      matchClass = 'direct';
    } else {
      matchClass = srad <= atuMax ? 'atu' : 'external';
      /* The impedance the tuner sees depends on the line's electrical length,
       * which this page does not know (no velocity factor per cable). So the
       * tuner loss is averaged over the FULL Γ circle at |Γ| at the radio, with
       * the range shown. (Round 2, re-review NF-7: the first version stepped θ
       * over [0, π) only -- the inductive half -- and read about half the loss.) */
      var gm = (srad - 1) / (srad + 1), n = 48, sum = 0, okN = 0;
      atuLo = Infinity; atuHi = 0;
      for (var k = 0; k < n; k++) {
        var th = 2 * Math.PI * k / n;
        var gR = gm * Math.cos(th), gI = gm * Math.sin(th);
        var zz = cmul(C(50 * (1 + gR), 50 * gI), cinv(C(1 - gR, -gI)));
        var L = lnetLoss(zz.re, zz.im, REF.atu_qu.v, 50);
        if (L !== null) { sum += L; okN++; atuLo = Math.min(atuLo, L); atuHi = Math.max(atuHi, L); }
      }
      atu = okN ? sum / okN : null;
      if (atu === null) matchClass = 'beyond';
    }
    m.matchClass = matchClass;
    m.swrExtra = q(extra === null ? null : 0 - extra, extra === null ? '—' : sgn(0 - extra, 2), 'dB',
      'MATH', '10·log₁₀[(a² − ρ²)/(a(1 − ρ²))] − ML, a = 10^(ML/10) (Maxwell, Reflections III)',
      matchClass === 'feedpoint' ? 'None: with the L-network AT THE FEEDPOINT the line sees 50 Ω ' +
        'and is matched, so no extra line loss is charged.'
        : 'Extra line loss because loss and standing waves compound.', { inputs: [m.smith.swr, m.db100] });
    m.externalMatch = matchClass === 'external';
    m.feedpointMatch = matchClass === 'feedpoint';
    m.feedpointLoss = fpLoss;
    m.matchNote = m.externalMatch
      ? 'needs an external tuner or a feedpoint match: ' + fmt(srad, 1) + ':1 at the radio is ' +
        'beyond the radio\'s own tuner (' + fmt(atuMax, 0) + ':1 assumed) but within an external ' +
        'tuner\'s or a feedpoint L-network\'s (' + fmt(extMax, 0) + ':1 assumed); the reading ' +
        'charges that network\'s loss'
      : m.feedpointMatch
        ? 'needs an L-network AT THE FEEDPOINT: ' + fmt(srad, 1) + ':1 at the radio is beyond the ' +
          fmt(extMax, 0) + ':1 assumed for a tuner at the radio, but the antenna is resonated ' +
          '(R = ' + fmt(R, 1) + ' Ω, X = 0), and an L-network at the feedpoint matches it for ' +
          fmt(fpLoss, 2) + ' dB (inductor Q ' + fmt(REF.atu_qu.v, 0) + ', a lower bound); the line ' +
          'is then matched, and the reading charges that network\'s loss'
        : '';
    m.atuLoss = matchClass === 'feedpoint'
      ? q(-atu, sgn(-atu, 2), 'dB', 'DERIVED', REF.atu_qu.src,
          'L-NETWORK AT THE FEEDPOINT (beyond the ' + fmt(extMax, 0) + ':1 assumed for a tuner at ' +
          'the radio). Its loss matching the resonated antenna, R = ' + fmt(R, 1) + ' Ω, to 50 Ω ' +
          'with an inductor of Q ' + fmt(REF.atu_qu.v, 0) + ' (ASSUMED) and a lossless capacitor: a ' +
          'LOWER bound. The page refuses a network that would lose more than ' + fmt(fpMax, 1) +
          ' dB (ASSUMED).',
          { inputs: [lift(REF.atu_qu, fmt(REF.atu_qu.v, 0), ''),
                     lift(REF.external_range, fmt(extMax, 0) + ':1', ''),
                     lift(REF.feedpoint_loss_max_db, fmt(fpMax, 1), 'dB')] })
      : (matchClass === 'atu' || matchClass === 'external')
      ? q(-atu, sgn(-atu, 2), 'dB', 'DERIVED', REF.atu_qu.src,
          (matchClass === 'external' ? 'EXTERNAL TUNER OR FEEDPOINT MATCH (beyond the radio\'s ' +
            fmt(atuMax, 0) + ':1, within the assumed ' + fmt(extMax, 0) + ':1). ' : '') +
          'Tuner loss: an L-network with an inductor of Q ' + fmt(REF.atu_qu.v, 0) + ' (ASSUMED, as ' +
          'the sweep engine) matching what arrives at the radio, averaged over every line length ' +
          '(range ' + fmt(atuLo, 2) + '–' + fmt(atuHi, 2) + ' dB). A LOWER bound: a T-network can ' +
          'lose far more.' + (matchClass === 'external' ? ' A network AT THE FEEDPOINT would also ' +
          'remove the extra line loss under SWR; the reading charges the tuner at the radio, the ' +
          'more pessimistic of the two.' : ''),
          { inputs: [lift(REF.atu_qu, fmt(REF.atu_qu.v, 0), ''),
                     lift(matchClass === 'external' ? REF.external_range : REF.atu_range,
                          fmt(matchClass === 'external' ? extMax : atuMax, 0) + ':1', '')] })
      : q(0, '0.00', 'dB', 'MATH', 'no tuner in line',
          matchClass === 'direct' ? 'At or below ' + fmt(directMax, 1) + ':1 at the radio the ' +
          'transmitter runs without its tuner.' : 'Not matched.', {});

    /* ---- is the needle meaningful? ------------------------------------ */
    /* Round 2: the LENGTH reason comes first (re-review NF-6), and a coil-
     * resonated load whose R is simply too low is not called "not resonated"
     * (NF-11). */
    var refuse = null;
    m.tooLong = whipFrac > 1.10;
    if (m.tooLong) {
      refuse = 'the whip is too long: ' + fmt(whipFrac, 2) + ' × λ/4, more than 10% past a ' +
               'quarter wave, where the ground-loss transfer and the reference comparison do not ' +
               'apply. Collapse it to 246/f = ' + fmt(qw, 1) + ' ft';
    } else if (m.groundRefused) {
      refuse = 'no on-ground data: no on-ground radial measurement over ' + c.soil +
               ' was found in this package\'s sources';
    } else if (m.coilRefused) {
      refuse = m.coilRefusedWhy;
    } else if (matchClass === 'beyond') {
      var atRadio = (isFinite(srad) ? fmt(srad, 1) + ':1' : 'an infinite SWR') +
                    ' at the radio is beyond the ' + fmt(extMax, 0) + ':1 assumed for a tuner at ' +
                    'the radio';
      /* Round 5 (B1): never "too low to match". A resonated load reaches here only when
       * no feedpoint L-network could be computed, or when its loss exceeds the limit. */
      refuse = Math.abs(X) < 1
        ? 'resonated, but R = ' + fmt(R, 1) + ' Ω: ' + atRadio + ', and ' + (fpLoss === null
          ? 'no L-network at the feedpoint could be computed for it'
          : 'an L-network at the feedpoint would lose ' + fmt(fpLoss, 2) + ' dB (inductor Q ' +
            fmt(REF.atu_qu.v, 0) + ', a lower bound), more than the ' + fmt(fpMax, 1) +
            ' dB this page accepts (ASSUMED)')
        : 'not resonated: ' + atRadio + '; this page scores a feedpoint L-network only for a ' +
          'resonated load' + (m.loadingAllowed && !m.hasCoil ? ' — this whip needs loading' : '');
    } else if (m.transferRefused) {
      refuse = 'the ground row contradicts the assumed reference loss';
    }
    m.refused = refuse;
    m.resonated = !m.coilRefused && matchClass !== 'beyond';

    /* ---- efficiencies --------------------------------------------------- */
    var rgUse = rgSel === null ? rg0 : rgSel;
    var etaRef = Rref / (Rref + rg0);
    var etaNc = Rr / (Rr + rgUse);
    var eta = Rr / (Rr + rgUse + Rc);
    var absA = absoluteAnchor(D,
      { band: c.band, soil: c.soil, count: c.radials, lenL: relec, hL: hLam, whipF: whipFrac },
      { band: c.band, soil: c.soil, count: 4, lenL: 0.25, hL: D.ground.measured_height_in.v / 12 /
        REF_LAM_72, whipF: 1.0 });
    m.absolute = absA;
    if (absA) {
      /* the anchor is the BARE whip's radiated fraction: turn it into ohms of
       * loss and put the coil on top (NF-5) */
      etaNc = absA.sel.v; etaRef = absA.ref.v;
      var rLossA = Rr * (1 / etaNc - 1);
      eta = Rr / (Rr + rLossA + Rc);
    }
    m.eta = eta;
    /* THE BRACKET (round 2 on the ground; round 3 ONE SHARED RULE for both
     * placements, per the review of round 2 §3.2.1). For a short whip (< 0.9 ×
     * λ/4) the ohms transfer is only an UPPER bound on the loss; moving the ground
     * row's dB unchanged is the LOWER bound. N6LF's measured λ/8 (3.4 dB) and
     * mobile whip (~5.7 dB) for stake → 64 radials fall between them (QEX May/Jun
     * 2009 Pt 4, Figs 2–3), the λ/8 near the dB-unchanged end. Both placements
     * use the same rule, and the needle sits at the PESSIMISTIC (ohms-moved) end
     * on both. The middle was tried and rejected: on 80 m it let 32 or 64 λ/4
     * radials ON THE GROUND out-read the same count elevated by ~0.12 dB, because
     * the lossy on-ground feed R matches better (the review of round 2's own
     * table shows it: 32 radials, ground −8.30 against elevated −8.41). The arc
     * on the dial and a visible line give both ends. */
    m.bracket = null;
    var etaLoB = null, etaNcLoB = null;
    if (whipFrac < 0.9 && !absA && !m.transferRefused) {
      etaNcLoB = Rr / (Rr + rg0); etaLoB = Rr / (Rr + rg0 + Rc);
    }

    /* ---- THE CHAIN ------------------------------------------------------ */
    var pRef = REF.power_w.v;
    var rows = [];
    var powerQ = q(db(c.powerW / pRef), sgn(db(c.powerW / pRef), 2), 'dB', 'MATH',
      '10·log₁₀(P / ' + fmt(pRef, 0) + ' W)',
      'Your transmitter power against the reference station\'s ' + fmt(pRef, 0) + ' W. Ten times ' +
      'the power is exactly 10 dB.', { inputs: [lift(REF.power_w, fmt(pRef, 0), 'W')] });
    rows.push({ key: 'power', label: 'Transmitter power', q: powerQ,
                ref: 'vs ' + fmt(pRef, 0) + ' W' });
    rows.push({ key: 'ground', label: 'Ground system', q: GT.q, ref: GT.ref });
    var radV = m.transferRefused ? null : db(etaNc / etaRef) - GT.q.v;
    var radLo = etaNcLoB === null ? null : db(etaNcLoB / etaRef);      /* "dB unchanged" */
    var coilHi = (m.hasCoil && !m.coilRefused) ? db(eta / etaNc) : 0;
    var coilLo = (etaNcLoB !== null && m.hasCoil && !m.coilRefused) ? db(etaLoB / etaNcLoB) : coilHi;
    var radHi = radV;
    if (radLo !== null) {
      m.bracket = { width: radLo + coilLo - (radV + coilHi) };       /* filled after the total */
    }
    var radQ = radV === null
      ? q(null, '—', 'dB', 'NODATA', rgOpt.src, 'Refused with the ground transfer.', {})
      : q(radV, sgn(radV, 2), 'dB', 'DERIVED',
          '10·log₁₀(η_whip / η_ref) − ground row, η = R_rad / (R_rad + R_ground)',
          'What it costs to put YOUR whip (R_rad ' + fmt(Rr, Rr < 10 ? 2 : 1) + ' Ω) on this ground ' +
          'instead of a full-size λ/4 (' + fmt(Rref, 1) + ' Ω): η ' + fmt(100 * etaNc, 1) + '% ' +
          'against the reference\'s ' + fmt(100 * etaRef, 1) + '%, less the ground row already ' +
          'counted. Zero for a full-size whip; large for a short one, because the same ohms of ' +
          'ground loss are a far bigger share of a small R_rad. Rests on the ASSUMED reference ' +
          'loss of ' + fmt(rg0, 0) + ' Ω.' + (radLo !== null ? ' WITH A SHORT WHIP THIS IS A ' +
          'BRACKET: the loss moved in ohms gives ' + sgn(radHi, 2) + ' dB (the pessimistic end), ' +
          'the ground dB moved unchanged gives ' + sgn(radLo, 2) + ' dB (the optimistic end); the ' +
          'value carried into the total and the needle is the PESSIMISTIC end, by one rule for ' +
          'both placements. N6LF\'s measured short antennas fall between the ends, his ' +
          'base-loaded λ/8 near the optimistic one (QEX May/Jun 2009 Pt 4, Figs 2–3).' : ''),
          { inputs: [rrad, m.rgAssumed, m.rgSel] });
    if (radLo !== null) {
      radQ.txt = sgn(radHi, 2) + ' to ' + sgn(radLo, 2);
    }
    rows.push({ key: 'radiator', label: 'Radiator (your whip on this ground)', q: radQ,
                ref: 'vs a resonant λ/4 whip on the same ground' });
    var coilV = coilHi;                              /* the pessimistic end, as the radiator */
    var coilQrow = (m.hasCoil && !m.coilRefused)
      ? q(coilV, coilLo !== coilHi ? sgn(coilHi, 2) + ' to ' + sgn(coilLo, 2) : sgn(coilV, 2),
          'dB', 'DERIVED', '10·log₁₀[(R_rad + R_ground) / (R_rad + R_ground + R_coil)]',
          'The coil\'s ' + fmt(Rc, 1) + ' Ω in series with this whip and this ground. Evaluated ' +
          'after the ground row, so the two add exactly (a chained step).',
          { inputs: [rrad, m.rgSel, m.rCoil] })
      : q(0, '0.00', 'dB', 'MATH', 'no coil in circuit',
          m.coilRefused ? 'The coil is refused (out of range).' : 'No coil, no coil loss.');
    rows.push({ key: 'coil', label: 'Loading coil', q: coilQrow, ref: m.hasCoil
      ? coil.label + ', Q ' + fmt(qv, 0) + ', X_L from the whip' : '' });

    var ck = D.ground.choke.penalty_4_elevated;
    var chokeQ;
    if (c.choke) {
      chokeQ = q(0, '0.00', 'dB', 'MATH', ck.src, 'Choke fitted: no common-mode penalty charged. ' +
        'Fitting it is also the only feedline decision that fixes receive noise.', {});
    } else if (eff.placement === 'elevated' && c.radials === 4) {
      chokeQ = lift(ck, sgn(ck.v, 2), 'dB');
      if (whipFrac < 0.9) {
        chokeQ.note = ck.note + ' TRANSFER: modelled on a full-size four-radial fan; on a short ' +
          'loaded whip the common-mode share may differ, and no figure for one was found.';
        chokeQ.transfer = 'full-size fan to a short loaded whip: unquantified';
      }
    } else {
      chokeQ = q(ck.v, sgn(ck.v, 2), 'dB', 'NODATA', ck.src,
        'The modelled penalty is for a FOUR-radial ELEVATED system over lossy soil (N6LF, NEC). ' +
        'For ' + c.radials + ' ' + eff.placement + ' radials there is no figure; the 4-radial ' +
        'anchor is shown unchanged.',
        { anchor: 'four elevated radials, no choke', engine: ck.engine, transfer: ck.transfer,
          inputs: [lift(ck, sgn(ck.v, 2), 'dB')] });
    }
    rows.push({ key: 'choke', label: 'Feedpoint choke', q: chokeQ, ref: '' });
    var feedQ = q(-ml, sgn(-ml, 2), 'dB', 'MATH', 'dB per 100 ft × ft / 100',
      'Matched loss: linear in length. The per-100-ft attenuation it multiplies is published.',
      { inputs: [m.db100] });
    m.feedRow = feedQ;
    rows.push({ key: 'feed', label: 'Feedline (matched)', q: feedQ,
                ref: fmt(c.feedFt, 0) + ' ft of ' + cab.label });
    var mmV = (matchClass === 'beyond' || extra === null) ? null : -(extra + atu);
    var mmQ = mmV === null
      ? q(null, 'not matched', 'dB', 'NODATA', REF.atu_range.src,
          'Beyond the ' + fmt(extMax, 0) + ':1 assumed for a tuner at the radio, and not a ' +
          'resonated load that this page matches at the feedpoint: not counted.', {})
      /* Round 5 (B4, #13): MATH only where no ASSUMED range or Q enters; every tuner tier
       * rests on ASSUMED figures, so it is DERIVED with them in its inputs. */
      : q(mmV, sgn(mmV, 2), 'dB', matchClass === 'direct' ? 'MATH' : 'DERIVED',
          'extra line loss under SWR + tuner loss',
          'Mismatch is not lost at the radio when a tuner recovers it; what it costs is the extra ' +
          'line loss under SWR (' + sgn(-extra, 2) + ' dB, Maxwell) plus the tuner\'s own loss (' +
          sgn(-atu, 2) + ' dB, a lower bound). Class: ' + (matchClass === 'direct'
            ? 'no tuner needed (≤ ' + fmt(directMax, 1) + ':1 at the radio)'
            : matchClass === 'atu' ? 'radio\'s tuner (≤ ' + fmt(atuMax, 0) + ':1)'
            : matchClass === 'feedpoint' ? 'NEEDS AN L-NETWORK AT THE FEEDPOINT (beyond ' +
              fmt(extMax, 0) + ':1 at the radio; the antenna is resonated, so the network sees R = ' +
              fmt(R, 1) + ' Ω and the line is then matched; the ' + fmt(extMax, 0) + ':1, the ' +
              'inductor Q and the ' + fmt(fpMax, 1) + ' dB limit are ASSUMED)'
            : 'NEEDS AN EXTERNAL TUNER OR A FEEDPOINT MATCH (' + fmt(atuMax, 0) + '–' +
              fmt(extMax, 0) + ':1 at the radio, both ranges ASSUMED)') + '.',
          { inputs: [m.swrExtra, m.atuLoss, m.swrAtRadio] });
    rows.push({ key: 'match', label: 'Mismatch and tuner', q: mmQ,
                ref: 'SWR ' + (isFinite(srad) ? fmt(srad, 2) + ':1' : '—') + ' at the radio' +
                     (m.externalMatch ? ' — needs an external tuner or a feedpoint match' : '') +
                     (m.feedpointMatch ? ' without a network — needs an L-network at the feedpoint' : '') });

    m.rows = rows;
    var total = 0, worst = 'STANDARD';
    rows.forEach(function (r) {
      total += (r.q.v || 0);
      var w = weakest(r.q);
      if (SEVERITY[w] > SEVERITY[worst]) worst = w;
    });
    var dbS = D.smeter.db_per_s.v;
    if (refuse) {
      m.total = q(null, 'no reading', '', 'NODATA', 'the needle\'s declared chain',
        'NO READING: ' + refuse + '.', {});
      m.totalS = q(null, '—', 'S-units', 'NODATA', D.smeter.db_per_s.src, 'No reading.', {});
    } else {
      m.total = q(total, sgn(total, 2), 'dB', worst,
        'the needle\'s declared chain: the sum of the rows above',
        'Your signal at a distant station against the REFERENCE STATION (100 W into a resonant ' +
        'λ/4 whip over four flat elevated λ/4 radials at 0.029 λ -- N6LF\'s 48 in at 7.2 MHz --, ' +
        'choke fitted, lossless matched feedline, reference ground loss assumed ' + fmt(rg0, 0) +
        ' Ω), which reads S9. Same band, same soil, so far-field reflection cancels. The rows ' +
        'are chained steps, so they add.' + (m.bracket ? ' With a short whip this is the ' +
        'PESSIMISTIC end of a bracket; the arc on the dial shows how far the other end reads.' : ''),
        { inputs: rows.map(function (r) { return r.q; }) });
      m.totalS = q(total / dbS, sgn(total / dbS, 2), 'S-units', 'MATH', D.smeter.db_per_s.src,
        'dB ÷ 6. One S-unit is 6 dB by definition.',
        { inputs: [m.total, lift(D.smeter.db_per_s, '6', 'dB')] });
    }
    m.sReading = refuse ? null : REF.s_units.v + total / dbS;
    if (m.bracket) {
      var wdt = m.bracket.width;
      /* zero width (e.g. elevated at the reference height, ground row 0): no bracket */
      m.bracket = (refuse || Math.abs(wdt) < 0.01) ? null : { lo: total, hi: total + wdt, width: wdt,
                                    sLo: REF.s_units.v + total / dbS,
                                    sHi: REF.s_units.v + (total + wdt) / dbS };
    }

    /* ---- efficiency panel ---------------------------------------------- */
    var bandEta = D.ground.rg_assumptions.map(function (r) {
      var rs = (Rref + r.v) * Math.pow(10, -GT.q.v / 10) - Rref;
      return rs >= 0 ? Rr / (Rr + rs + Rc) : null;
    }).filter(function (x) { return x !== null; });
    var etaLo = Math.min.apply(null, bandEta), etaHi = Math.max.apply(null, bandEta);
    m.effPct = m.transferRefused ? q(null, '—', '%', 'NODATA', rgOpt.src, 'Refused.', {})
      : q(100 * eta, fmt(100 * eta, eta < 0.1 ? 1 : 0), '%', 'DERIVED',
          absA ? absA.sel.src : 'R_rad / (R_rad + R_ground + R_coil)',
          absA ? 'From the AGT-corrected absolute anchor.'
               : 'ILLUSTRATIVE, NOT MEASURED. The ground system enters only as a RELATIVE dB; this ' +
                 'absolute figure rests on the ASSUMED reference loss of ' + fmt(rg0, 0) + ' Ω. ' +
                 'Across the assumptions offered (' + D.ground.rg_assumptions.map(function (r) {
                   return fmt(r.v, 0); }).join(', ') + ' Ω) it spans ' + fmt(100 * etaLo, 1) + '–' +
                 fmt(100 * etaHi, 1) + '%. An absolute number needs an AGT-corrected NEC average ' +
                 'gain or a measurement (recurring mistake #2).',
          { inputs: [rrad, m.rgSel, m.rCoil] });
    m.effBand = m.transferRefused ? null : q(100 * etaLo, fmt(100 * etaLo, 0) + '–' +
      fmt(100 * etaHi, 0), '%', 'DERIVED', 'the same expression at each assumed reference loss',
      'The spread of the efficiency across the reference-loss assumptions offered. This is the ' +
      'honest width of the absolute figure.', { inputs: [m.effPct] });
    m.effRel = q(db(eta / etaRef), sgn(db(eta / etaRef), 2), 'dB', 'DERIVED',
      '10·log₁₀(η / η_ref) = ground + radiator + coil rows',
      'Your antenna against the reference antenna, RELATIVE. This is what reaches the needle.',
      { inputs: [GT.q, radQ, coilQrow] });
    if (m.bracket) {
      m.effRel.txt = sgn(m.effRel.v, 2) + ' to ' + sgn(m.effRel.v + m.bracket.width, 2);
    }
    /* Configuration B: the absolute η is shown ONLY as its span until an
     * AGT-corrected anchor arrives (owner's decision on the re-review §5.4); the
     * needle, which is relative, stays. */
    m.configB = band.config === 'B' && !absA;
    if (m.configB && !m.transferRefused) {
      m.effPct = q(null, 'span only', '', 'ASSUMED', m.effPct.src,
        'Configuration B: an absolute efficiency here rests on the ASSUMED reference loss AND on ' +
        'the ohms transfer, which N6LF\'s measurements show overstates short-whip ground loss. ' +
        'Only the span is shown until an AGT-corrected average gain is available. ' + m.effPct.note,
        { inputs: [rrad, m.rgSel, m.rCoil] });
    }
    /* A whip more than 10% past a quarter wave: no efficiency, no comparison, no
     * R_rad figure presented as meaningful (re-review NF-6), length reason first. */
    if (m.tooLong) {
      var tl = 'REFUSED: ' + refuse + '.';
      m.effPct = q(null, '—', '%', 'NODATA', necMeta.src, tl, {});
      m.effBand = null;
      m.effRel = q(null, '—', 'dB', 'NODATA', necMeta.src, tl, {});
      m.rrad = q(null, 'too long', '', 'NODATA', necMeta.src, tl +
        ' NEC-2 over perfect ground gives ' + fmt(rradBase.v, 0) + ' Ω here, which is not a ' +
        'radiation resistance to design with.', {});
    }

    /* ---- where the power goes ------------------------------------------- */
    var refl = D.reflection, soilKey = refl.by_soil[c.soil] ? c.soil : refl.default_soil.v;
    var reflDb = refl.by_soil[soilKey].v[c.band];
    m.wattsRefused = !!(refuse || m.transferRefused || m.configB);
    if (m.wattsRefused) {
      var why = (refuse || m.transferRefused)
        ? 'NOT COMPUTED: ' + (refuse || 'refused') + '. Power into an antenna the station ' +
          'cannot match is not a meaningful number.'
        : 'NOT COMPUTED on Configuration B: absolute watts would rest on the ASSUMED reference ' +
          'loss and the ohms transfer at once. They wait for an AGT-corrected anchor; the needle ' +
          '(relative) is unaffected.';
      ['powerRadiated', 'powerHeat', 'powerOut', 'powerRefl', 'powerCoax', 'powerAnt']
        .forEach(function (k) { m[k] = q(null, '—', 'W', 'NODATA', REF.atu_range.src, why, {}); });
    } else {
      var P = c.powerW;
      var pAfterAtu = P * Math.pow(10, -atu / 10);
      var pAnt = pAfterAtu * Math.pow(10, -(ml + extra) / 10);
      var pRad = pAnt * eta, pHeatAnt = pAnt - pRad, pCoax = pAfterAtu - pAnt, pTuner = P - pAfterAtu;
      var pOut = pRad * Math.pow(10, reflDb / 10), pRefl = pRad - pOut;
      var w1 = function (x) { return fmt(x, x < 10 ? 1 : 0); };
      var ill = ' Illustrative: rests on the ASSUMED reference ground loss of ' + fmt(rg0, 0) + ' Ω.';
      m.powerAnt = q(pAnt, w1(pAnt), 'W', 'DERIVED', 'P after tuner and line loss',
        'What reaches the feedpoint.', { inputs: [m.feedRow, m.swrExtra, m.atuLoss] });
      m.powerRadiated = q(pRad, w1(pRad), 'W', 'DERIVED', 'P at the feed × η',
        'Of the ' + fmt(P, 0) + ' W you put in, this leaves the antenna as radio.' + ill,
        { inputs: [m.powerAnt, m.effPct] });
      m.powerCoax = q(pCoax + pTuner, w1(pCoax + pTuner), 'W', 'DERIVED',
        'line loss (matched + extra under SWR) + tuner loss',
        'Heat in the coax' + (pTuner > 0 ? ' and the tuner' : '') + '.',
        { inputs: [m.feedRow, m.swrExtra, m.atuLoss] });
      m.powerHeatAnt = q(pHeatAnt, w1(pHeatAnt), 'W', 'DERIVED', 'P at the feed × (1 − η)',
        'Heat in the ground system and the coil.' + ill, { inputs: [m.powerAnt, m.effPct] });
      var heat = pHeatAnt + pCoax + pTuner;
      m.powerHeat = q(heat, w1(heat), 'W', 'DERIVED', 'P − radiated',
        'All the heat: ground system and coil (' + w1(pHeatAnt) + ' W) plus coax and tuner (' +
        w1(pCoax + pTuner) + ' W).' + ill, { inputs: [m.powerHeatAnt, m.powerCoax] });
      m.powerOut = q(pOut, w1(pOut), 'W', 'DERIVED', refl.by_soil[soilKey].src,
        'What reaches the ionosphere: radiated power less the far-field reflection loss of ' +
        sgn(reflDb, 2) + ' dB over ' + soilKey + ' ground.' + ill,
        { inputs: [m.powerRadiated, lift(refl.by_soil[soilKey], sgn(reflDb, 2), 'dB')] });
      m.powerRefl = q(pRefl, w1(pRefl), 'W', 'DERIVED', refl.by_soil[soilKey].src,
        'Radiated, then lost reflecting off the soil. No radial system changes this. ' +
        refl.explain.note, { inputs: [lift(refl.by_soil[soilKey], sgn(reflDb, 2), 'dB')] });
    }

    /* ---- what the measured alternatives cost ---------------------------- */
    var RDX = D.radials;
    m.alternatives = [];
    if (RDX.stakes && eff.placement === 'ground') {
      var st = RDX.stakes['1'];
      m.alternatives.push({ key: 'stakes', label: 'One ground stake instead of radials',
        q: lift(st, sgn(st.v, 2), 'dB'),
        note: 'ONE ground stake and NO radials measured ' + sgn(st.v, 2) + ' dB against four ' +
              '33 ft on-ground radials — it beat them. Three stakes came within 0.37 dB of four ' +
              '21 ft radials. On N6LF\'s soil, which he rates good to very good; stakes do far ' +
              'less on dry ground, and he says so.' });
    }
    var bandKey = { '40m': '7.2', '20m': '14.2', '15m': '21.2', '10m': '28.5' }[c.band];
    var sec = bandKey && RDX.sector_180 ? RDX.sector_180[bandKey] : null;
    if (sec) {
      m.alternatives.push({ key: 'sector', label: 'If you can only lay half a fan',
        q: lift(sec, sgn(sec.v, 2), 'dB'),
        note: 'A 180° sector costs ' + sgn(sec.v, 2) + ' dB measured in the worst direction on ' +
              band.label + ', and only ' + sgn(sec.toward, 2) + ' dB toward the station you are ' +
              'working. A 90° gap costs just −0.44 dB, and the cure is radials INTO the gap ' +
              '(−0.34 dB), not more on the side that has them (−1.39 dB).' });
    }

    /* ---- radial tip voltage --------------------------------------------- */
    var tv = D.safety.tip_volts[String(c.radials)];
    if (tv) {
      var vv = tv.v[String(c.powerW)] !== undefined ? tv.v[String(c.powerW)]
             : D.safety.anchor.v * (4 / c.radials) * Math.sqrt(c.powerW / 1500);
      var offBand = c.band !== '80m';
      m.tipVolts = q(vv, fmt(vv, 0), 'V RMS', offBand ? 'NODATA' : tv.tag, tv.src,
        tv.note + ' It does not depend on band, whip or height here.' +
        (offBand ? ' AND this is not 80 m: Figure 3.27 is 3.5 MHz, 8 ft high, 69.7 ft radials; ' +
          'no figure for ' + band.label + ' was found, so the 80 m anchor is shown unchanged.' : ''),
        { anchor: offBand ? '80 m, 8 ft, 69.7 ft radials' : null,
          applies_to: tv.applies_to, measured_on: tv.measured_on, engine: tv.engine,
          transfer: tv.transfer, precision: 'an UPPER bound (accuracy audit open question 1)',
          inputs: [lift(D.safety.anchor, fmt(D.safety.anchor.v, 0), 'V RMS')] });
    } else {
      m.tipVolts = q(null, '—', 'V RMS', 'NODATA', D.safety.anchor.src,
        'No row for ' + c.radials + ' radials.', {});
    }

    /* ---- warnings, drawing ---------------------------------------------- */
    m.warnings = buildWarnings(c, D, m, band, elec, lam, qw);
    m.drawing = {
      whipFt: c.whipFt, radialFt: c.radialFt, radials: c.radials,
      heightIn: eff.placement === 'elevated' ? c.radialHeightIn : 0,
      slope: eff.placement === 'elevated' ? c.slope : 'flat',
      coilAt: (m.hasCoil && !m.coilRefused) ? (pos.id === 'base' ? 0 : pos.id === 'centre' ? 0.5
                         : pos.id === 'threequarter' ? 0.75 : 0) : null,
      tophat: m.tophat && m.loadingAllowed, riserFt: 0, quarterWaveFt: qw
    };
    return m;
  }

  /* ============================================================ WARNINGS */
  function buildWarnings(c, D, m, band, elec, lam, qw) {
    var w = [];
    function add(level, title, body, cite) {
      w.push({ level: level, title: title, body: body, cite: cite || '' });
    }
    /* computed HERE, before anything reads it. The old code read a hoisted
     * `var relec` declared 94 lines further down, so this was always undefined
     * and the retune warning could never fire (review D-13). */
    var relec = c.radialFt / lam;
    var REF = D.smeter.reference;

    if (m.refused) {
      add('stop', 'No S-meter reading: ' + m.refused.split(':')[0],
        'The needle is greyed because ' + m.refused + '. A reading here would describe an ' +
        'antenna your station cannot actually drive. Every other panel still shows what it can.',
        REF.atu_range.src);
    }
    if (m.placementNote) {
      add('note', 'Scored as lying on the ground', 'Your radials are ' + m.placementNote + '.',
          D.necgrid.validated_h_min_lambda.src);
    }
    if (m.impSource === 'lumped') {
      add('nodata', 'The NEC grid refused this configuration',
        'Reason: ' + m.gridWhy + '. The SWR and the Smith point are a LUMPED ESTIMATE resting on ' +
        'an assumption, labelled ◇ where they appear. Nothing was snapped to a neighbouring grid ' +
        'point.', D.necgrid.available.src);
    } else if (m.gridNearest.length) {
      add('nodata', 'How the impedance was reached from the NEC grid',
        m.gridNearest.join('; ') + '. Discrete axes (radial count, radial length, soil) use the ' +
        'nearest modelled point; whip length and height are corrected or interpolated as stated. ' +
        'This is impedance only: ground-loss figures are never interpolated.',
        D.necgrid.available.src);
    }

    if (D.radials.retune_span_in && m.effPlacement === 'ground' && relec > 0.20 &&
        c.radials >= 8) {
      add('note', 'Re-check resonance after changing this ground system',
        'Your radials are ' + fmt(relec, 3) + ' λ — long enough to couple to the vertical. N6LF ' +
        'measured the vertical\'s resonant height moving ' +
        fmt(D.radials.retune_span_in.v, 0) + ' inches between four and thirty-two on-ground ' +
        'radials of that length; with short radials the same change moved it one inch. Add wire ' +
        'in the field and the antenna will need retuning.', D.radials.retune_span_in.src);
    }

    if (c.slope !== 'flat' && c.placement === 'elevated') {
      add('nodata', m.n6lfSlope ? 'N6LF\'s sloped row: the base on the ground'
                                 : 'Sloped or drooping radials are scored flat at their lower end',
        (m.n6lfSlope
          ? 'Your fan matches N6LF\'s one measured slope: base at ground level, tips at or above ' +
            '48 in (in wavelengths). His −0.47 dB is what putting the BASE on the ground costs, ' +
            'against a flat fan at 48 in.'
          : 'No measurement of this shape was found in this package\'s sources. N6LF\'s −0.47 dB ' +
            'row is for a different thing -- the BASE on the ground with the tips at 48 in -- so it ' +
            'is not applied. The fan is scored as flat at its lower end, which raising wire can ' +
            'never make worse.') +
        ' The impedance uses the NEC grid\'s FLAT-radial cell at the base height, labelled.',
        D.ground.geometry['elevated|slope7|48'].src);
    }

    /* the notch -- reachable now that a 33 ft set is offered on 20 m (D-14) */
    if (Math.abs(relec - 0.47) <= 0.05) {
      add('stop', 'Your radials are close to half a wavelength',
        fmt(c.radialFt, 1) + ' ft is ' + fmt(relec, 3) + ' λ on ' + band.label + ', in the notch of ' +
        'Severns\' Figure 12. His "as much as −7 dB" is an absolute average gain; against each ' +
        'curve\'s own peak the dip is about 0.65 dB with 16 radials, 2.2 dB with 8, 4.2–4.7 dB with ' +
        '4 (two readings of the plotted curve: 4.2 dB in this package\'s reading, about 4.6–4.7 dB ' +
        'in accuracy audit F15\'s; each point reads to about ±0.2 dB) and 5.6 dB with 2. A half-wave radial presents a high impedance at the feedpoint, so ' +
        'current cannot get into it. Cut them shorter: going short is cheap, going long is what ' +
        'costs you.', D.radials.notch.src + '; docs/audit/2026-10-03-accuracy-audit.md F15');
    }
    if (relec > 0.45 && relec < 0.58) {
      add('stop', 'Your radials are a half wave on this band',
        fmt(c.radialFt, 1) + ' ft is ' + fmt(relec, 3) + ' λ on ' + band.label + '. This is the ' +
        'trap in every kit that ships 40 m radials: 33 ft is a quarter wave on 40 m and a half wave ' +
        'on 20 m. N6LF measured it (Part 6): eight 33 ft elevated radials on 14.2 MHz read 4.0 dB ' +
        'below four quarter-wave ones. Carry a set per band, or one short set.',
        'N6LF, QEX Nov/Dec 2009 Part 6; QST Mar 2010');
    }

    if (m.countIsFloor) {
      add('stop', 'The ground row is a floor, not an estimate',
        'No measured or modelled figure for ' + fmt(c.radials, 0) + ' ' + m.effPlacement +
        ' radial' + (c.radials === 1 ? '' : 's') + ' was found in this package\'s sources, and ' +
        'there is no anchor below your count, so the row shows the lowest one. Your system is ' +
        'worse by an unmeasured amount. Do not race it against another placement at low counts.',
        m.groundRow.src);
    }
    if (c.radials === 1 && m.effPlacement === 'elevated') {
      var sk = D.ground.count.elevated['1'];
      add('note', 'One radial skews the pattern',
        'N6LF\'s NEC (Pt 3 Table 3) puts a single elevated radial ' + fmt(Math.abs(sk.range_db[0]), 2) +
        ' dB down toward the radial and ' + fmt(Math.abs(sk.range_db[1]), 2) + ' dB down away from ' +
        'it, while the average gain moves far less. That is pattern, not loss, and it is not in ' +
        'the chain.', sk.src);
    }

    if (c.loading !== 'none' && !m.loadingAllowed) {
      add('stop', 'Do not reach for a coil here',
        'This whip is ' + fmt(elec, 3) + ' λ on ' + band.label + ' — its base reactance is already ' +
        m.necX.txt + ' or it is too long to load. A loading coil moves you further from resonance. ' +
        'Over elevated radials set the whip to 246/f = ' + fmt(qw, 1) + ' ft instead' +
        (qw > 25 ? ' (beyond this slider: on this band you need loading, on a shorter whip)' : '') +
        '. Loading has been switched off.', 'reference §3.1; tools/nec_model.py');
    }
    if (m.coilRefused) {
      add('stop', 'The selected coil cannot resonate this whip',
        m.coilRefusedWhy.charAt(0).toUpperCase() + m.coilRefusedWhy.slice(1) + '. Change the ' +
        'whip length, choose a coil whose range covers it, or enter your own coil as Custom.',
        m.coilRange.src);
    }
    if (elec > 0.4) {
      add('stop', elec > 0.55 ? 'Longer than a half wave' : 'Near a half wave',
        'At ' + fmt(elec, 3) + ' λ, NEC-2 over perfect ground gives R ≈ ' + fmt(m.necR.v, 0) +
        ' Ω: a very high feedpoint impedance. A bigger number here is not a better antenna. ' +
        'Collapse it to 246/f = ' + fmt(qw, 1) + ' ft over elevated radials.',
        'reference §3.1; tools/nec_model.py');
    }

    if (m.groundRow.tag === 'NODATA' || (m.groundRow.inputs || []).some(function (x) {
      return x.tag === 'NODATA'; })) {
      var measured = m.effPlacement === 'ground' ? D.ground.measured_counts.ground.v
                   : D.ground.measured_counts.elevated.v;
      add('nodata', 'Part of the ground row is the nearest published anchor',
        'The ' + m.effPlacement + ' radial counts measured in this package\'s sources are ' +
        measured.join(', ') + (m.effPlacement === 'elevated' ? ' (33 ft radials, N6LF Part 6), ' +
        'with 1, 2, 4, 8 and 16 in Severns\' NEC-4 Figure 12' : ' at 33 and 21 ft') + '. Where ' +
        'your count, length or height is not one of them, the anchor at or below is shown, ' +
        'tagged △, and named in its tooltip. Nothing is interpolated.', m.groundRow.src);
    }

    if (m.effPlacement === 'elevated' && c.radialHeightIn > 0 && c.radialHeightIn < 72 &&
        m.tipVolts.v !== null) {
      add('safety', 'Radial tips are below head height',
        'At ' + fmt(c.powerW, 0) + ' W the figure this scales from puts the tip of an elevated ' +
        'radial near ' + fmt(m.tipVolts.v, 0) + ' V RMS. That figure is an UPPER bound — ' +
        'independent estimates are 2–3× lower — but the tip is still the dangerous end. At ' +
        fmt(c.radialHeightIn, 0) + ' in it is at face height for a child. Flag the tips.',
        m.tipVolts.src + '; docs/audit/2026-10-03-accuracy-audit.md open question 1');
    }

    /* common mode, with ARRL's condition (accuracy audit F19) */
    var halves = band.cm_half_waves_ft.v, nearest = null, margin = 1e9;
    halves.forEach(function (hv) {
      var mg = Math.abs(c.feedFt - hv) / hv * 100;
      if (mg < margin) { margin = mg; nearest = hv; }
    });
    if (nearest !== null && margin < D.coax.cm_margin_pct.v) {
      add('warn', 'Feedline is ' + fmt(margin, 1) + '% from a common-mode λ/2 multiple',
        fmt(c.feedFt, 0) + ' ft sits near ' + fmt(nearest, 1) + ' ft, a half-wave multiple on ' +
        band.label + '. ARRL\'s condition is a path TO GROUND: with an earthed radio that length ' +
        'is low-impedance and the coax becomes an extra radial. A portable radio that is not ' +
        'earthed leaves the far end roughly open, which moves the low-impedance lengths to odd ' +
        'multiples of λ/4 instead. Free-space wavelength, no velocity factor. With an effective ' +
        fmt(D.ground.choke.target_ohms.v, 0) + ' Ω choke this is a third-order effect.',
        'doc-46: portable-vertical-reference.md §4.6; ARRL Antenna Book Vol 3; K9YC');
    }

    if (m.matchClass === 'atu') {
      add('warn', 'The radio\'s tuner is doing work',
        fmt(m.swrAtRadio.v, 2) + ':1 at the radio (' + m.smith.swr.txt + ' at the antenna). The ' +
        'chain charges the extra line loss and an L-network\'s loss as a lower bound. §5.5 ' +
        'records ten tunings of one load spanning ' + fmt(D.coax.tuner_spread_db.v, 1) + ' dB ' +
        'with every setting reading 1:1.', D.coax.tuner_spread_db.src + '; reference §3.4, §5.5');
    }

    if (m.hasCoil && (m.loadingPos.id === 'centre' || m.loadingPos.id === 'threequarter')) {
      var cn = D.antenna.coil_height_nec;
      add('note', 'A coil higher up: smaller gains on this antenna than ARRL\'s table',
        'Raising the coil raises R_rad, and needs more inductance. ARRL\'s 0.31 / 2.44 dB are for ' +
        'an 8 ft MOBILE whip with the coil at the true centre. NEC for a coil 3 ft up a 17 ft ' +
        'whip on 40 m gives +' + fmt(cn[0].v[0], 1) + ' to +' + fmt(cn[0].v[1], 1) + ' dB with no ' +
        'ground loss, +' + fmt(cn[1].v[0], 1) + ' dB over 10 Ω and +' + fmt(cn[2].v[0], 1) +
        ' dB over 25 Ω. The coil loss shown here uses Sevick\'s turns ratio, a lower bound.',
        cn[0].src + '; accuracy audit F23');
    }

    if (m.effPlacement === 'ground') {
      add('warn', 'These radials are lying on the ground',
        'The fallback case. Getting four λ/4 radials off the ground measured ' +
        fmt(Math.abs(D.ground.geometry['ground|long|0'].v), 2) + ' dB, and costs nothing.',
        D.ground.geometry['ground|long|0'].src);
    }

    if (band.config === 'B') {
      add('note', band.label + ' is Configuration B, and the ground data needs a transfer',
        'The ground figures were obtained on a full-size vertical. Elevated, this page moves them ' +
        'to your whip in OHMS, which is an UPPER estimate of the loss: N6LF measured the same ground ' +
        'change as 31 Ω on a λ/4 but about 20 Ω on a base-loaded λ/8, and for stake → 64 radials the ' +
        'ohms transfer overstates his λ/8 vertical\'s measured ' + fmt(D.ground.zero_to_64[1].v, 1) +
        ' dB by about 3.3 dB. On the ground the page shows a bracket between moving the ohms and ' +
        'moving the dB unchanged; his measured short antennas fall inside it.',
        'N6LF, QEX May/Jun 2009 Part 4, Figs 2–3; ' + D.ground.zero_to_64[0].src + '; reference §6.3');
    }
    return w;
  }

  /* ============================================================ compare */
  function compare(now, pinned) {
    if (!pinned) return null;
    var crossBoundary = !!(now.scale && pinned.scale && now.scale !== pinned.scale);
    var pinnedByKey = {};
    pinned.rows.forEach(function (p) { pinnedByKey[p.key] = p; });
    var rows = now.rows.map(function (r, i) {
      var p = pinnedByKey[r.key] || pinned.rows[i];
      if (crossBoundary || !p) {
        return { key: r.key, label: r.label, now: r.q,
                 was: p ? p.q : q(null, '—', 'dB', 'NODATA', 'different scale', 'Not comparable across boundary.', {}),
                 delta: null, changed: false };
      }
      var ok = r.q.v !== null && p.q.v !== null;
      var d = ok ? r.q.v - p.q.v : null;
      return { key: r.key, label: r.label, now: r.q, was: p.q, delta: d,
               changed: d !== null && Math.abs(d) > 0.004 };
    });
    var ok = !crossBoundary && now.total.v !== null && pinned.total.v !== null;
    var dt = ok ? now.total.v - pinned.total.v : null;
    var whyCross = 'NOT COMPARABLE ACROSS BOUNDARY (mandate §3): one configuration is on the ' +
      'rev-4 NEC-2 absolute dBi scale and the other is on the published N6LF relative scale.';
    return {
      crossBoundary: crossBoundary,
      rows: rows,
      pinnedTotal: pinned.total,
      pinnedTotalS: pinned.totalS,
      total: ok
        ? q(dt, sgn(dt, 2), 'dB', weakest(now.total),
            'difference between the pinned configuration and this one',
            'Both sides are on the same scale (' + (now.scale === 'absolute_dbi' ? 'absolute DX dBi' : 'same-soil relative') +
            '), so this is the real change in signal.',
            { inputs: [now.total, pinned.total] })
        : q(null, crossBoundary ? 'not comparable' : '—', crossBoundary ? '' : 'dB', 'NODATA',
            'difference', crossBoundary ? whyCross : 'One side has no reading.', {}),
      totalS: ok
        ? q(dt / 6, sgn(dt / 6, 2), 'S-units', weakest(now.total),
            'dB ÷ 6 (IARU Region 1 Recommendation R.1)', 'One S-unit is 6 dB.', { inputs: [] })
        : q(null, '—', 'S-units', 'NODATA', 'difference',
            crossBoundary ? whyCross : 'One side has no reading.', {})
    };
  }

  var API = { computeModel: computeModel, compare: compare, defaults: defaults,
              normalise: normalise, weakest: weakest, fmt: fmt, sgn: sgn, q: q, lift: lift,
              SEVERITY: SEVERITY, bandById: bandById, cableById: cableById,
              necAt: necAt, lnetLoss: lnetLoss, totalLineLoss: totalLineLoss,
              swrAtRadio: swrAtRadio, absoluteKey: absoluteKey,
              gridSoil: gridSoil, soilOptionLabel: soilOptionLabel, coilById: coilById,
              bandDefault: bandDefault };
  root.DesignerModel = API;
  if (typeof module !== 'undefined') module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
