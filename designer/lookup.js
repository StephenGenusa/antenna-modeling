/* The designer's reading of the sweep tables (docs/project-mandate.md D1-D5; rule:
 * docs/audit/2026-11-16-data-to-designer.md §5, independent RF review 2026-11-16).
 *
 * Vertical tables: tools/sweep_table.json (quarter), tools/sweep_table_loaded.json (loaded),
 * tools/sweep_table_58.json (five8): column lists, one row per modelled antenna at X = 0.
 * EFHW table: tools/efhw_table.json (discrete setups x coax x 4 soils, interpolated in log sigma)
 * plus tools/efhw_imp_table.json (in-band frequency & wire-length impedance sweeps).
 *
 * Vertical interpolation rule:
 *  - Continuous axes are interpolated one at a time (feed height, then tip height, then radial length, then soil in
 *    log conductivity), each through the four nearest modelled nodes, two each side where they exist (a cubic; three
 *    nodes give a quadratic, two a straight line). A query on a node takes the node.
 *  - The coil branch and the whip branch (coil at its 0.6 uH floor, whip shortened) are separate curves: the branch is
 *    chosen first by extrapolating the coil from the coil branch, and only that branch's nodes are used.
 *  - Feed R on loaded tables is interpolated as 1/R. SWR is never interpolated: the signed reflection coefficient
 *    (Rin - 50) / (Rin + 50) is, and folded back.
 *  - No extrapolation past the first or last node beyond half a step (mandate §4.1); past that, null.
 *  - Flags: NEAR_RESONANCE (one or two radials longer than 0.29 wavelength, or an R node above 150 ohm in the stencil):
 *    the radial is near its anti-resonance and the figure is less certain; EXTRAPOLATED; INTERPOLATED.
 *  - The weakest direction is reported as a depth class below the azimuth mean, not as a number:
 *    'within 3 dB', '3-6 dB', 'null deeper than 6 dB'.
 */
(function (root) {
  'use strict';
  var LAMBDA_FT = 983.571;
  var COIL_MIN_UH = 0.6;
  var R_POLE_OHM = 150;
  var POLE_LAMBDA = 0.29;
  var POLE_DENSE_FT = 2;
  var Z0 = 50;
  var DISCRETE = { quarter: ['band', 'f_mhz', 'n', 'layout', 'eps_r'],
                   loaded: ['band', 'f_mhz', 'loading', 'n', 'layout', 'eps_r'] };
  var AXES = ['feed_ft', 'tip', 'radial_ft', 'soil'];

  // Standard 4-soil conductivity map (S/m) shared across vertical and EFHW tables
  var SOIL_SIGMA = { poor: 0.001, pa1: 0.00171, pa2: 0.00292, avg: 0.005, mid: 0.01225, good: 0.03 };

  function rowsOf(t) {
    var c = t.columns, n = t.meta.rows, out = new Array(n), keys = Object.keys(c);
    for (var i = 0; i < n; i++) {
      var r = {};
      for (var k = 0; k < keys.length; k++) r[keys[k]] = c[keys[k]][i];
      out[i] = r;
    }
    return out;
  }

  /* kind: 'quarter' (full-size), 'loaded' (MO-3 / base) or 'five8' (5/8 wave, base coil). */
  function makeTable(t, kind) {
    var soils = t.meta.soils, disc = DISCRETE[kind === 'quarter' ? 'quarter' : 'loaded'];
    var groups = {}, rows = rowsOf(t);
    rows.forEach(function (r) {
      r.sigma = soils[r.soil][0];
      r.lnsig = Math.log(r.sigma);
      r.branch = branchOf(r, kind);
      var k = disc.map(function (a) { return r[a]; }).join('|');
      (groups[k] = groups[k] || []).push(r);
    });
    return { kind: kind, disc: disc, groups: groups, meta: t.meta, rows: rows };
  }

  function branchOf(r, kind) {
    if (kind === 'loaded') return r.whip_ft < 24.99 ? 'whip' : 'coil';
    if (kind === 'five8') return r.whip_ft < 0.625 * LAMBDA_FT / r.f_mhz - 0.01 ? 'whip' : 'coil';
    return 'one';
  }

  function coordOf(r, axis) {
    if (axis === 'feed_ft') return r.feed_ft;
    if (axis === 'tip') return r.tip_ft === null ? r.feed_ft : r.tip_ft;
    if (axis === 'radial_ft') return r.radial_ft;
    return r.lnsig;
  }

  function queryCoord(q, axis, feedNode) {
    if (axis === 'feed_ft') return q.feed_ft;
    if (axis === 'tip') return q.tip_ft === null || q.tip_ft === undefined ? feedNode : q.tip_ft;
    if (axis === 'radial_ft') return q.radial_ft;
    return Math.log(q.soil);
  }

  /* Values interpolated per quantity: transformed in, transformed back out. */
  function forward(T, r, qty) {
    if (qty === 'R') return T.kind === 'quarter' ? r.R : 1 / r.R;
    if (qty === 'gamma') return gammaOf(T, r);
    if (qty === 'depth_dx') return r.dx_mean - r.dx_worst;
    if (qty === 'depth_reg') return r.reg_mean - r.reg_worst;
    return r[qty];
  }
  function back(T, v, qty) {
    if (qty === 'R') return T.kind === 'quarter' ? v : 1 / v;
    return v;
  }
  function gammaOf(T, r) {
    var mag = (r.swr - 1) / (r.swr + 1);
    // Rin at the feed: R plus, for a coil at the feed (base loading, 5/8 wave), its loss resistance at Q 47
    var rin = r.R;
    if (T.kind !== 'quarter' && r.loading !== 'mo3') rin += 2 * Math.PI * r.f_mhz * r.coil_uH / (T.meta.coil_Q || 47);
    return rin >= Z0 ? mag : -mag;
  }

  /* Lagrange through the points (x, y), at x0. */
  function lagrange(xs, ys, x0) {
    var s = 0;
    for (var i = 0; i < xs.length; i++) {
      var p = ys[i];
      for (var j = 0; j < xs.length; j++) if (j !== i) p *= (x0 - xs[j]) / (xs[i] - xs[j]);
      s += p;
    }
    return s;
  }

  /* Up to four nodes around x: two each side where they exist. */
  function stencil(nodes, x) {
    var lo = nodes.filter(function (v) { return v <= x; }), hi = nodes.filter(function (v) { return v > x; });
    var pick = lo.slice(-2).concat(hi.slice(0, 2));
    if (pick.length < 4) {                          // near an end: take the nearest remaining nodes
      var rest = nodes.filter(function (v) { return pick.indexOf(v) < 0; })
        .sort(function (a, b) { return Math.abs(a - x) - Math.abs(b - x); });
      pick = pick.concat(rest.slice(0, 4 - pick.length));
    }
    return pick.sort(function (a, b) { return a - b; });
  }

  function uniq(a) {
    var s = {}, o = [];
    a.forEach(function (v) { if (!s[v]) { s[v] = 1; o.push(v); } });
    return o.sort(function (x, y) { return x - y; });
  }

  /* Recursive interpolation over AXES[i..] within rows. Returns {v, nodes: [rows used], ext: bool} or null.
   * opts.exclude = {axis, value}: that node of that axis is withheld (the held-out test). */
  function interp(T, rows, q, qty, i, feedNode, opts) {
    if (i === AXES.length) {
      if (rows.length !== 1) return null;
      var v = forward(T, rows[0], qty);
      return v === null || v === undefined || !isFinite(v) ? null : { v: v, nodes: rows, ext: false };
    }
    var axis = AXES[i];
    var x = queryCoord(q, axis, feedNode);
    if (x === null || x === undefined || !isFinite(x)) return null;
    var nodes = uniq(rows.map(function (r) { return coordOf(r, axis); }));
    if (opts && opts.exclude && opts.exclude.axis === axis)
      nodes = nodes.filter(function (v) { return Math.abs(v - opts.exclude.value) > 1e-9; });
    if (!nodes.length) return null;
    var exact = nodes.filter(function (v) { return Math.abs(v - x) < 1e-9; });
    var use = exact.length ? exact : stencil(nodes, x);
    var xs = [], ys = [], used = [], ext = false;
    use.forEach(function (nv) {
      var sub = rows.filter(function (r) { return Math.abs(coordOf(r, axis) - nv) < 1e-9; });
      var res = interp(T, sub, q, qty, i + 1, axis === 'feed_ft' ? nv : feedNode, opts);
      if (res) { xs.push(nv); ys.push(res.v); used = used.concat(res.nodes); ext = ext || res.ext; }
    });
    if (!xs.length) return null;
    if (exact.length) return { v: ys[0], nodes: used, ext: ext };
    if (xs.length < 2) return null;
    var lo = xs[0], hi = xs[xs.length - 1];
    if (x < lo || x > hi) {                         // extrapolation: half a step at most, a straight line
      // Mandate §4.1: never extrapolate past the last radial-length node
      if (axis === 'radial_ft' && x > hi) return null;
      var step = x < lo ? xs[1] - xs[0] : xs[xs.length - 1] - xs[xs.length - 2];
      if (Math.abs(x - (x < lo ? lo : hi)) > 0.5 * step + 1e-9) return null;
      var a = x < lo ? 0 : xs.length - 2;
      return { v: ys[a] + (ys[a + 1] - ys[a]) * (x - xs[a]) / (xs[a + 1] - xs[a]), nodes: used, ext: true };
    }
    if (xs.filter(function (v) { return v < x; }).length < 1 || xs.filter(function (v) { return v > x; }).length < 1)
      return null;
    return { v: lagrange(xs, ys, x), nodes: used, ext: ext };
  }

  function candidates(T, q) {
    var k = T.disc.map(function (a) { return q[a]; }).join('|');
    return T.groups[k] || [];
  }

  function chooseBranch(T, rows, q, opts) {
    if (T.kind === 'quarter') return 'one';
    var coil = rows.filter(function (r) { return r.branch === 'coil'; });
    var whip = rows.filter(function (r) { return r.branch === 'whip'; });
    if (!whip.length) return 'coil';
    if (!coil.length) return 'whip';
    var c = interp(T, coil, q, 'coil_uH', 0, null, opts) || interpLoose(T, coil, q, opts);
    return c && c.v > COIL_MIN_UH + 1e-6 ? 'coil' : 'whip';
  }

  /* The coil, extrapolated freely along radial length from the coil branch (for the branch choice only). */
  function interpLoose(T, rows, q, opts) {
    var radials = uniq(rows.map(function (r) { return r.radial_ft; }));
    var xs = [], ys = [];
    radials.forEach(function (L) {
      var res = interp(T, rows, Object.assign({}, q, { radial_ft: L }), 'coil_uH', 0, null, opts);
      if (res) { xs.push(L); ys.push(res.v); }
    });
    if (xs.length < 2) return null;
    var n = xs.length;
    return { v: ys[n - 2] + (ys[n - 1] - ys[n - 2]) * (q.radial_ft - xs[n - 2]) / (xs[n - 1] - xs[n - 2]) };
  }

  /* Spacing of the radial-length nodes that bracket the query (0 on a node; Infinity outside them). */
  function radialGap(rows, q, opts) {
    var nodes = uniq(rows.map(function (r) { return r.radial_ft; }));
    if (opts && opts.exclude && opts.exclude.axis === 'radial_ft')
      nodes = nodes.filter(function (v) { return Math.abs(v - opts.exclude.value) > 1e-9; });
    if (nodes.some(function (v) { return Math.abs(v - q.radial_ft) < 1e-9; })) {
      var i = nodes.findIndex(function (v) { return Math.abs(v - q.radial_ft) < 1e-9; });
      var gaps = [];
      if (i > 0) gaps.push(nodes[i] - nodes[i - 1]);
      if (i < nodes.length - 1) gaps.push(nodes[i + 1] - nodes[i]);
      return gaps.length ? Math.max.apply(null, gaps) : Infinity;
    }
    var lo = nodes.filter(function (v) { return v < q.radial_ft; }), hi = nodes.filter(function (v) { return v > q.radial_ft; });
    return lo.length && hi.length ? hi[0] - lo[lo.length - 1] : Infinity;
  }

  var QTYS = ['whip_ft', 'coil_uH', 'coil_dB', 'coil_ir', 'R', 'gamma', 'dx_mean', 'reg_mean', 'depth_dx', 'depth_reg', 'eff'];

  function depthClass(d) {
    if (d === null || d === undefined || !isFinite(d)) return null;
    return d < 3 ? 'within 3 dB' : d < 6 ? '3-6 dB' : 'null deeper than 6 dB';
  }

  /* The designer's answer for one vertical antenna: {whip_ft, coil_uH, coil_dB, coil_ir, R, swr, dx_mean, reg_mean,
   * dx_weak, reg_weak, eff, flags: [...]}; a quantity the tables cannot give is null. */
  function lookup(T, q, opts) {
    var rows = candidates(T, q);
    var out = { flags: [] };
    if (!rows.length) { out.flags.push('NO_DATA'); return out; }
    var br = chooseBranch(T, rows, q, opts);
    rows = rows.filter(function (r) { return r.branch === br; });
    var pole = false, ext = false, onNode = true;
    QTYS.forEach(function (qty) {
      if ((qty === 'coil_uH' || qty === 'coil_dB' || qty === 'coil_ir') && T.kind === 'quarter') return;
      if (qty === 'coil_ir' && (T.kind !== 'loaded' || q.loading !== 'mo3')) return;
      var res = interp(T, rows, q, qty, 0, null, opts);
      if (!res) { out[qty] = null; return; }
      out[qty] = back(T, res.v, qty);
      ext = ext || res.ext;
      if (res.nodes.length > 1) onNode = false;
      if (qty === 'R' && res.nodes.some(function (r) { return r.R > R_POLE_OHM; })) pole = true;
    });
    if (out.gamma !== null && out.gamma !== undefined) {
      var g = Math.min(Math.abs(out.gamma), 0.999);
      out.swr = (1 + g) / (1 - g);
    } else out.swr = null;
    delete out.gamma;
    out.dx_weak = depthClass(out.depth_dx === undefined ? null : out.depth_dx);
    out.reg_weak = depthClass(out.depth_reg === undefined ? null : out.depth_reg);
    if (q.n <= 2 && q.radial_ft / (LAMBDA_FT / q.f_mhz) > POLE_LAMBDA) pole = true;
    if (pole && T.kind === 'loaded' && radialGap(rows, q, opts) <= POLE_DENSE_FT + 1e-6) pole = false;
    if (pole) out.flags.push('NEAR_RESONANCE');
    if (ext) out.flags.push('EXTRAPOLATED');
    if (!onNode) out.flags.push('INTERPOLATED');
    out.branch = br;
    return out;
  }

  /* Available radial lengths and feed heights for a vertical discrete group (for UI controls). */
  function verticalBounds(T, q) {
    var rows = candidates(T, q);
    if (!rows.length) return null;
    return {
      feed_ft: uniq(rows.map(function (r) { return r.feed_ft; })),
      radial_ft: uniq(rows.map(function (r) { return r.radial_ft; })),
      tip_ft: uniq(rows.filter(function (r) { return r.tip_ft !== null; }).map(function (r) { return r.tip_ft; })),
      soils: uniq(rows.map(function (r) { return r.sigma; }))
    };
  }

  /* ============================================================ EFHW table (D4) */
  function efhwKey(r) {
    return [r.band, r.geometry, r.ret, r.cp_ft === null ? '' : r.cp_ft,
            r.cp_route || '', r.choke_rs || '', r.choke_at_ft === null ? '' : r.choke_at_ft,
            r.coax_ft].join('|');
  }

  function efhwRetDesc(r) {
    var p = r.ret;
    if (r.ret === 'R1') {
      return 'R1 cp ' + r.cp_ft + ' ft ' + r.cp_route + ' choke ' + r.choke_rs;
    }
    if (r.ret === 'R2') {
      return 'R2 cp ' + r.cp_ft + ' ft ' + r.cp_route + ' choke ' + r.choke_rs + ' at ' + r.choke_at_ft + ' ft';
    }
    if (r.ret === 'R3') {
      return 'R3 cp ' + r.cp_ft + ' ft ' + r.cp_route;
    }
    if (r.ret === 'R4') return 'R4';
    if (r.ret === 'R5') return 'R5 choke ' + r.choke_rs;
    if (r.ret === 'R6') return 'R6 choke ' + r.choke_rs + ' at ' + r.choke_at_ft + ' ft';
    return p;
  }

  function makeEfhwTable(t, imp) {
    var rows = rowsOf(t);
    var groups = {}, byBand = {};
    rows.forEach(function (r) {
      r.sigma = SOIL_SIGMA[r.soil];
      r.lnsig = Math.log(r.sigma);
      var k = efhwKey(r);
      (groups[k] = groups[k] || []).push(r);
      (byBand[r.band] = byBand[r.band] || []).push(r);
    });
    return { kind: 'efhw', groups: groups, byBand: byBand, meta: t.meta, rows: rows, imp: imp || null };
  }

  /* Available discrete choices for an EFHW band. */
  function efhwOptions(T, band) {
    var rows = T.byBand[band] || [];
    var geoms = {}, rets = {}, coaxes = {};
    rows.forEach(function (r) {
      geoms[r.geometry] = r.wire_ft;
      rets[r.ret] = 1;
      coaxes[r.coax_ft] = 1;
    });
    var geomList = Object.keys(geoms).sort().map(function (g) { return { geometry: g, wire_ft: geoms[g] }; });
    return {
      geometries: geomList,
      rets: Object.keys(rets).sort(),
      coax_ft: Object.keys(coaxes).map(Number).sort(function (a, b) { return a - b; })
    };
  }

  /* Available sub-options (cp_ft, cp_route, choke_rs, choke_at_ft) for a given (band, geometry, ret). */
  function efhwReturnVariants(T, band, geometry, ret) {
    var rows = (T.byBand[band] || []).filter(function (r) {
      return r.geometry === geometry && r.ret === ret;
    });
    var seen = {}, out = [];
    rows.forEach(function (r) {
      var k = [r.cp_ft, r.cp_route, r.choke_rs, r.choke_at_ft].join('|');
      if (seen[k]) return;
      seen[k] = 1;
      out.push({ cp_ft: r.cp_ft, cp_route: r.cp_route, choke_rs: r.choke_rs, choke_at_ft: r.choke_at_ft,
                 label: efhwVariantLabel(r) });
    });
    out.sort(function (a, b) { return a.label.localeCompare(b.label); });
    return out;
  }

  function efhwVariantLabel(r) {
    var parts = [];
    if (r.ret === 'R1' || r.ret === 'R2' || r.ret === 'R3') {
      parts.push(r.cp_ft + ' ft ' + r.cp_route + ' cp');
    }
    if (r.ret === 'R1' || r.ret === 'R2' || r.ret === 'R5' || r.ret === 'R6') {
      parts.push((r.choke_rs === 'k9yc' ? 'K9YC' : r.choke_rs === 'ideal' ? 'ideal' : r.choke_rs + ' Ω') + ' choke');
    }
    if (r.ret === 'R2' || r.ret === 'R6') {
      parts.push('at ' + r.choke_at_ft + ' ft');
    }
    if (r.ret === 'R3') parts.push('no choke');
    if (r.ret === 'R4') parts.push('no counterpoise, no choke (vendor setup)');
    return parts.join(', ');
  }

  /* Interpolate one EFHW setup across soil in log(sigma). If any bracketing node has null gain (n/q),
   * gains return null so n/q is never hidden behind interpolation. */
  function lookupEfhw(T, q) {
    var k = efhwKey(q);
    var rows = T.groups[k] || [];
    var out = { flags: [] };
    if (!rows.length) { out.flags.push('NO_DATA'); return out; }
    rows = rows.slice().sort(function (a, b) { return a.lnsig - b.lnsig; });
    var x = Math.log(q.soil);
    var exact = rows.filter(function (r) { return Math.abs(r.lnsig - x) < 1e-6; });
    var use = exact.length ? exact : rows;
    var onNode = !!exact.length;
    if (!onNode && (x < rows[0].lnsig - 1e-6 || x > rows[rows.length - 1].lnsig + 1e-6)) {
      out.flags.push('OUT_OF_SOIL_SPAN');
      return out;
    }

    function interpField(fn) {
      if (onNode) return fn(exact[0]);
      var xs = [], ys = [];
      for (var i = 0; i < use.length; i++) {
        var v = fn(use[i]);
        if (v === null || v === undefined || !isFinite(v)) return null;
        xs.push(use[i].lnsig); ys.push(v);
      }
      return lagrange(xs, ys, x);
    }

    out.wire_ft = rows[0].wire_ft;
    out.f_mhz = rows[0].f_mhz;
    out.R = interpField(function (r) { return r.R; });
    out.X = interpField(function (r) { return r.X; });
    out.R_corr = interpField(function (r) { return r.R_corr; });
    out.dx_mean = interpField(function (r) { return r.dx_mean; });
    out.reg_mean = interpField(function (r) { return r.reg_mean; });
    var ddx = interpField(function (r) { return r.dx_mean !== null && r.dx_worst !== null ? r.dx_mean - r.dx_worst : null; });
    var dreg = interpField(function (r) { return r.reg_mean !== null && r.reg_worst !== null ? r.reg_mean - r.reg_worst : null; });
    out.dx_weak = depthClass(ddx);
    out.reg_weak = depthClass(dreg);
    out.eff = interpField(function (r) { return r.eff; });
    out.cp_share = interpField(function (r) { return r.cp_share; });
    out.sh_share = interpField(function (r) { return r.sh_share; });

    // Collect gain_rule and row flags across used nodes
    var flSet = {}, rules = {};
    use.forEach(function (r) {
      if (r.gain_rule) rules[r.gain_rule] = 1;
      if (r.flags) r.flags.split(/\s+/).forEach(function (f) { if (f) flSet[f] = 1; });
    });
    out.gain_rule = onNode ? exact[0].gain_rule : Object.keys(rules).join('+');
    out.row_flags = Object.keys(flSet).sort();
    if (out.dx_mean === null) out.flags.push('NOT_QUOTABLE');
    if (!onNode) out.flags.push('INTERPOLATED');

    // Look up in-band impedance sweep (nearest modelled soil) if imp table is attached
    if (T.imp && T.imp.models) {
      var nearest = rows[0];
      rows.forEach(function (r) {
        if (Math.abs(r.lnsig - x) < Math.abs(nearest.lnsig - x)) nearest = r;
      });
      var impLabel = 'M | ' + nearest.band + ' | ' + nearest.geometry + ' | ' + efhwRetDesc(nearest) +
                     ' | coax ' + Math.round(nearest.coax_ft) + ' | ' + nearest.soil;
      var rec = T.imp.models[impLabel];
      if (rec) {
        var fam = nearest.geometry.indexOf('single-band') >= 0 ? 'single-band' : 'multiband';
        out.imp = {
          soil: nearest.soil,
          f_mhz: T.imp.meta.sweep_f_mhz[nearest.band],
          sweep_R: rec[1], sweep_X: rec[2],
          offset_pct: T.imp.meta.offset_pct[nearest.band + ' ' + fam],
          offset_R: rec[3], offset_X: rec[4]
        };
      }
    }
    return out;
  }

  /* ============================================================ Bundle loader */
  function buildTablesFromRaw(raw) {
    return {
      quarter: makeTable(raw.quarter, 'quarter'),
      loaded: makeTable(raw.loaded, 'loaded'),
      five8: makeTable(raw.five8, 'five8'),
      efhw: makeEfhwTable(raw.efhw, raw.efhw_imp)
    };
  }

  /* Sync decode under Node; async DecompressionStream('gzip') in browser (100% offline). */
  function decodeBundleSync(b64) {
    var zlib = require('zlib');
    var buf = Buffer.from(b64, 'base64');
    return buildTablesFromRaw(JSON.parse(zlib.gunzipSync(buf).toString('utf8')));
  }

  function decodeBundleAsync(b64) {
    if (typeof Buffer !== 'undefined' && typeof require === 'function') {
      return Promise.resolve(decodeBundleSync(b64));
    }
    var bin = atob(b64);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    var ds = new DecompressionStream('gzip');
    var stream = new Blob([bytes]).stream().pipeThrough(ds);
    return new Response(stream).text().then(function (txt) {
      return buildTablesFromRaw(JSON.parse(txt));
    });
  }

  var api = {
    makeTable: makeTable, lookup: lookup, depthClass: depthClass, rowsOf: rowsOf,
    verticalBounds: verticalBounds,
    makeEfhwTable: makeEfhwTable, lookupEfhw: lookupEfhw, efhwOptions: efhwOptions,
    efhwReturnVariants: efhwReturnVariants,
    buildTablesFromRaw: buildTablesFromRaw,
    decodeBundleSync: decodeBundleSync, decodeBundleAsync: decodeBundleAsync,
    SOIL_SIGMA: SOIL_SIGMA, COIL_MIN_UH: COIL_MIN_UH, LAMBDA_FT: LAMBDA_FT
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SweepLookup = api;
})(typeof window !== 'undefined' ? window : globalThis);
