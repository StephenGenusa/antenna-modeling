#!/usr/bin/env node
/* D5 (docs/project-mandate.md §4.1): the designer's lookup (designer/lookup.js, the file the page runs) against
 * modelled antennas it is not given.
 *
 * Left-out node: along each continuous axis, a modelled antenna is predicted with its own node of that axis withheld,
 * so the lookup interpolates over TWICE the spacing it uses in practice. An upper bound on the error in use. A
 * deterministic sample of at most --per nodes per table and axis (every k-th interior node).
 *
 * Practical buildable-antenna tolerances (mandate Revision 2, §4.1):
 *   whip_ft   1.5 %
 *   coil_uH   3.0 % or 0.15 uH (whichever is larger)
 *   R         5 ohm
 *   swr       0.25
 *   dx_mean   0.50 dB
 *   reg_mean  0.50 dB
 * The weakest direction is a depth class and is scored as class agreement. Points the lookup flags NEAR_RESONANCE are
 * counted apart: the designer shows them as less certain.
 *
 * Pass criterion in tools/check_all.sh: --strict 0.99, every quantity within tolerance on at least 99 % of unflagged
 * points, for each table and axis; the worst error is printed beside each share.
 *
 *   node tools/test_lookup.js [--per 1500] [--strict SHARE]    # --strict 0.99: exit 1 if an unflagged share is below
 */
'use strict';
var fs = require('fs'), path = require('path');
var L = require(path.join(__dirname, '..', 'designer', 'lookup.js'));
var args = process.argv.slice(2);
function arg(name, def) { var i = args.indexOf(name); return i >= 0 ? args[i + 1] : def; }
var PER = +arg('--per', 1500), STRICT = arg('--strict', null);

var TABLES = [['quarter', 'sweep_table.json'], ['loaded', 'sweep_table_loaded.json'], ['five8', 'sweep_table_58.json']];
// [tol, unit, absFloor]: if unit === '%', point passes when |pctErr| <= tol OR (absFloor && |absErr| <= absFloor)
var TOL = {
  whip_ft:  [1.5,  '%',   0],
  coil_uH:  [3.0,  '%',   0.15],
  R:        [5.0,  'ohm', 0],
  swr:      [0.25, '',    0],
  dx_mean:  [0.50, 'dB',  0],
  reg_mean: [0.50, 'dB',  0]
};
var AXES = [['feed_ft', 'feed height'], ['tip', 'tip height'], ['radial_ft', 'radial length'], ['soil', 'soil']];
var KEYS = ['band', 'f_mhz', 'loading', 'n', 'layout', 'eps_r', 'feed_ft', 'tip_ft', 'radial_ft', 'soil'];

function coord(r, axis) {
  if (axis === 'tip') return r.tip_ft === null ? r.feed_ft : r.tip_ft;
  if (axis === 'soil') return r.lnsig;
  return r[axis];
}

var failed = [];
TABLES.forEach(function (tb) {
  var file = path.join(__dirname, tb[1]);
  if (!fs.existsSync(file)) { console.log('missing ' + tb[1]); failed.push(tb[1]); return; }
  var T = L.makeTable(JSON.parse(fs.readFileSync(file, 'utf8')), tb[0]);
  console.log('\n=== ' + tb[1] + ' (' + T.rows.length + ' antennas)');
  AXES.forEach(function (ax) {
    var axis = ax[0];
    // interior nodes: rows whose series along this axis (other axes equal, same branch) has nodes either side
    var series = {};
    T.rows.forEach(function (r) {
      var k = KEYS.filter(function (x) { return !(axis === 'tip' ? x === 'tip_ft' : axis === 'soil' ? x === 'soil' : x === axis); })
        .map(function (x) { return r[x]; }).join('|') + '|' + r.branch;
      (series[k] = series[k] || []).push(r);
    });
    var interior = [];
    Object.keys(series).forEach(function (k) {
      var v = series[k].slice().sort(function (a, b) { return coord(a, axis) - coord(b, axis); });
      for (var i = 1; i < v.length - 1; i++) interior.push(v[i]);
    });
    var step = Math.max(1, Math.floor(interior.length / PER));
    var stat = {}, flagged = 0, n = 0, weakAgree = 0, weakN = 0, nulls = 0;
    Object.keys(TOL).forEach(function (q) { stat[q] = { n: 0, ok: 0, worst: 0 }; });
    for (var i = 0; i < interior.length; i += step) {
      var r = interior[i];
      var q = { band: r.band, f_mhz: r.f_mhz, loading: r.loading, n: r.n, layout: r.layout, eps_r: r.eps_r,
                feed_ft: r.feed_ft, tip_ft: r.tip_ft, radial_ft: r.radial_ft, soil: r.sigma };
      var res = L.lookup(T, q, { exclude: { axis: axis, value: coord(r, axis) } });
      n++;
      if (res.flags.indexOf('NEAR_RESONANCE') >= 0) { flagged++; continue; }
      Object.keys(TOL).forEach(function (qq) {
        if (qq === 'coil_uH' && tb[0] === 'quarter') return;
        if (res[qq] === null || res[qq] === undefined) { nulls++; return; }
        var diff = Math.abs(res[qq] - r[qq]);
        var pct = r[qq] !== 0 ? 100 * diff / Math.abs(r[qq]) : diff;
        var e = TOL[qq][1] === '%' ? pct : diff;
        var pass = e <= TOL[qq][0] || (TOL[qq][2] > 0 && diff <= TOL[qq][2]);
        var s = stat[qq]; s.n++; if (pass) s.ok++; s.worst = Math.max(s.worst, e);
      });
      [['dx_weak', r.dx_mean - r.dx_worst], ['reg_weak', r.reg_mean - r.reg_worst]].forEach(function (w) {
        if (res[w[0]]) { weakN++; if (res[w[0]] === L.depthClass(w[1])) weakAgree++; }
      });
    }
    console.log(ax[1] + ': ' + n + ' left-out nodes (every ' + step + ' of ' + interior.length + '), ' + flagged +
                ' flagged near resonance, ' + nulls + ' quantities with no answer');
    Object.keys(TOL).forEach(function (qq) {
      var s = stat[qq];
      if (!s.n) return;
      var share = s.ok / s.n;
      var fl = TOL[qq][2] ? ' (or ' + TOL[qq][2] + ')' : '';
      console.log('    ' + (qq + '        ').slice(0, 9) + ' tol ' + TOL[qq][0] + ' ' + TOL[qq][1] + fl + ': ' +
                  (100 * share).toFixed(1) + ' % within, worst ' + s.worst.toFixed(2));
      if (STRICT !== null && share < +STRICT) failed.push(tb[1] + ' / ' + ax[1] + ' / ' + qq);
    });
    if (weakN) console.log('    weakest direction, depth class agrees: ' + (100 * weakAgree / weakN).toFixed(1) + ' %');
  });
});
if (failed.length) { console.log('\nBELOW ' + STRICT + ': ' + failed.join('; ')); process.exit(1); }
