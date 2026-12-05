#!/usr/bin/env node
/* Designer model & view audit (D2 λ/4, D3 5/8 λ, D4 EFHW, and preserved N6LF on-ground fallback).
 *
 * Pure Node test over build/designer-data.js, build/sweep-bundle.js, designer/lookup.js,
 * designer/model.js, designer/sweep_engine.js, and designer/view.js.
 *
 * RUN   node tools/test_designer_dom.js
 */
'use strict';
const path = require('path');
const ROOT = path.dirname(__dirname);

const D = require(path.join(ROOT, 'build', 'designer-data.js'));
const B64 = require(path.join(ROOT, 'build', 'sweep-bundle.js'));
const L = require(path.join(ROOT, 'designer', 'lookup.js'));
globalThis.SweepLookup = L;
const M = require(path.join(ROOT, 'designer', 'model.js'));
globalThis.DesignerModel = M;
const SE = require(path.join(ROOT, 'designer', 'sweep_engine.js'));
globalThis.SweepEngine = SE;
const V = require(path.join(ROOT, 'designer', 'view.js'));
const T = L.decodeBundleSync(B64);
globalThis.SWEEP_TABLES = T;

let fails = 0;
const fail = msg => { fails++; console.log('      FAIL  ' + msg); };
const near = (a, b, tol) => a !== null && b !== null && isFinite(a) && isFinite(b) && Math.abs(a - b) <= tol;

function walkTree(node, fn) {
  if (!node || typeof node !== 'object') return;
  fn(node);
  (node.c || []).forEach(ch => walkTree(ch, fn));
}

function checkTree(cfg, pinnedModel) {
  const m = M.computeModel(cfg, D, T);
  const cmp = pinnedModel ? M.compare(m, pinnedModel) : null;
  const tree = V.buildView(m, cmp, D, pinnedModel);
  const untag = V.untaggedNumbers(tree);
  if (untag.length) fail(`untagged number in ${cfg.radiator || 'quarter'}/${cfg.band || '20m'}: ${JSON.stringify(untag[0])}`);
  const uncit = V.uncitedProse(tree);
  if (uncit.length) fail(`uncited prose in ${cfg.radiator || 'quarter'}/${cfg.band || '20m'}: ${JSON.stringify(uncit[0])}`);
  let tagged = 0;
  walkTree(tree, n => {
    if (n.a && n.a['data-tag']) {
      tagged++;
      if (!D.tags[n.a['data-tag']]) fail(`unknown data-tag: ${n.a['data-tag']}`);
    }
    if (n.t === 'svg') {
      const vb = (n.a.viewBox || '').split(/\s+/).map(Number);
      walkTree(n, sn => {
        ['x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r'].forEach(k => {
          if (sn.a && sn.a[k] !== undefined) {
            const v = Number(sn.a[k]);
            if (!isFinite(v)) fail(`non-finite SVG ${k}=${sn.a[k]}`);
            if (vb.length === 4 && (k === 'x1' || k === 'x2' || k === 'cx') && (v < -20 || v > vb[2] + 20))
              fail(`SVG ${k}=${v} outside viewBox width ${vb[2]}`);
          }
        });
      });
    }
  });
  return { m, cmp, tree, tagged };
}

console.log('\nDESIGNER MODEL AND VIEW AUDIT (D2 / D3 / D4 + N6LF fallback)\n');

// 1. Broad coverage across all 10 bands, all 3 radiators, soils, loadings, and fallback
console.log('  1 COVERAGE      all 10 bands, all 3 radiators, soils, EFHW shapes, and on-ground fallback');
let configs = [];
// D2: all 10 quarter-wave bands (elevated rev-4 sweep)
D.bands.forEach(b => {
  ['poor', 'average', 'mid', 'good'].forEach(soil => {
    configs.push({ radiator: 'quarter', band: b.id, soil, placement: 'elevated', radials: 4,
                   radialHeightIn: 60, radialFt: b.loaded_band ? 32 : Math.round(b.quarter_wave_ft.v * 10) / 10,
                   loading: b.loaded_band ? 'mo3' : 'none', smith: true });
  });
});
// D2: loaded base + pair90 + slope + trim
['80m', '60m', '40m'].forEach(band => {
  configs.push({ radiator: 'quarter', band, soil: 'average', placement: 'elevated', radials: 2, layout: 'pair90',
                 radialHeightIn: 60, tipHeightIn: 24, slopeRadials: true, radialFt: 32, loading: 'base', coilQ: 100 });
});
configs.push({ radiator: 'quarter', band: '20m', soil: 'average', placement: 'elevated', radials: 2, layout: 'pair90',
               radialHeightIn: 48, radialFt: 17.4, whipTrimPct: 2.5, smith: true });
// D3: 5/8 wave on 12, 10, 6 m
['12m', '10m', '6m'].forEach(band => {
  ['poor', 'average', 'good'].forEach(soil => {
    const qw = M.bandById(D, band).quarter_wave_ft.v;
    configs.push({ radiator: 'five8', band, soil, placement: 'elevated', radials: 3, radialHeightIn: 60,
                   radialFt: Math.round(qw * 10) / 10, coilQ: 47, smith: true });
  });
});
// D4: EFHW across all 10 bands & return paths R1..R6
D.bands.forEach(b => {
  const opts = L.efhwOptions(T.efhw, b.sweep_band);
  opts.geometries.slice(0, 3).forEach(g => {
    ['R1', 'R3', 'R4', 'R6'].forEach(ret => {
      if (opts.rets.indexOf(ret) >= 0) {
        configs.push({ radiator: 'efhw', band: b.id, efhwGeom: g.geometry, efhwRet: ret,
                       efhwCoaxFt: 25, efhwRatio: 49, soil: 'average', smith: true });
      }
    });
  });
});
// Out-of-sweep N6LF on-ground fallback
['40m', '20m', '15m', '10m'].forEach(band => {
  [4, 8, 16].forEach(n => {
    configs.push({ radiator: 'quarter', band, placement: 'ground', radials: n, radialFt: 33, soil: 'very good' });
  });
});

let totalTagged = 0;
configs.forEach(c => { totalTagged += checkTree(c, null).tagged; });
// Header check too
const hdr = V.buildHeader(D);
if (V.untaggedNumbers(hdr).length) fail('untagged number in header');
console.log(`      ${configs.length} configurations audited, ${totalTagged} tagged cells, header clean`);

// 2. CHAIN invariant: TOTAL = sum(rows), sReading = 9 + TOTAL/6, totalS = TOTAL/6
console.log('  2 CHAIN         TOTAL = sum(rows), S = 9 + TOTAL/6, totalS = TOTAL/6');
[
  { radiator: 'quarter', band: '20m', soil: 'average', radials: 4, radialHeightIn: 60, radialFt: 17.4 },
  { radiator: 'quarter', band: '40m', soil: 'good', radials: 4, radialHeightIn: 60, radialFt: 32, loading: 'mo3' },
  { radiator: 'five8',   band: '10m', soil: 'average', radials: 4, radialHeightIn: 60, radialFt: 8.7 },
  { radiator: 'efhw',    band: '20m', soil: 'average', efhwRet: 'R1', efhwCoaxFt: 25, efhwRatio: 49 },
  { radiator: 'quarter', band: '40m', placement: 'ground', loading: 'base', whipFt: 17, radials: 8, radialFt: 33, soil: 'very good' }
].forEach(c => {
  const m = M.computeModel(c, D, T);
  if (m.total.v === null) { fail(`expected readable model for ${c.radiator}/${c.band}`); return; }
  const sum = m.rows.reduce((a, r) => a + r.q.v, 0);
  if (!near(m.total.v, sum, 1e-6)) fail(`TOTAL ${m.total.v} != sum(rows) ${sum}`);
  if (!near(m.totalS.v, m.total.v / 6, 1e-6)) fail(`totalS ${m.totalS.v} != TOTAL/6`);
  if (!near(m.sReading, 9 + m.total.v / 6, 1e-6)) fail(`sReading ${m.sReading} != 9 + TOTAL/6`);
});
console.log('      all 3 rev-4 radiators + fallback satisfy exact chain arithmetic');

// 3. POWER scaling: 10x power = exact +10 dB; 5 -> 1000 W = exact +23.01 dB; needle moves right; coax loss <= 0
console.log('  3 POWER/COAX    10x power = +10 dB, needle swings right, longer coax lowers signal');
['quarter', 'five8', 'efhw'].forEach(rad => {
  const band = rad === 'five8' ? '10m' : '20m';
  const rft = rad === 'five8' ? 8.7 : 17.4;
  const m5 = M.computeModel({ radiator: rad, band, powerW: 5, soil: 'average', radialHeightIn: 60, radialFt: rft }, D, T);
  const m50 = M.computeModel({ radiator: rad, band, powerW: 50, soil: 'average', radialHeightIn: 60, radialFt: rft }, D, T);
  const m1000 = M.computeModel({ radiator: rad, band, powerW: 1000, soil: 'average', radialHeightIn: 60, radialFt: rft }, D, T);
  if (!near(m50.total.v - m5.total.v, 10.0, 1e-4)) fail(`${rad}: 5->50 W moved ${m50.total.v - m5.total.v} dB`);
  if (!near(m1000.total.v - m5.total.v, 10 * Math.log10(200), 1e-4)) fail(`${rad}: 5->1000 W wrong`);
  // Needle SVG geometry: 1000 W needle tip x2 must sit to the RIGHT of 5 W needle tip x2 (catches M01)
  const getLiveX2 = mod => {
    let x2 = null;
    walkTree(V.buildView(mod, null, D, null), n => {
      if (n.t === 'line' && n.a && n.a.class && n.a.class.indexOf('needle live') >= 0) x2 = Number(n.a.x2);
    });
    return x2;
  };
  const x5 = getLiveX2(m5), x1000 = getLiveX2(m1000);
  if (!(x1000 > x5 + 50)) fail(`${rad}: S-meter needle did not swing right (5W x2=${x5}, 1000W x2=${x1000})`);
  if (m50.feedRow.v > 0) fail(`${rad}: feedline loss is positive (${m50.feedRow.v} dB)`);
});
// Longer coax must strictly lower signal (catches M04)
{
  const mShort = M.computeModel({ radiator: 'quarter', band: '20m', feedFt: 10, cable: 'RG-174', radialHeightIn: 60, radialFt: 17.4 }, D, T);
  const mLong = M.computeModel({ radiator: 'quarter', band: '20m', feedFt: 100, cable: 'RG-174', radialHeightIn: 60, radialFt: 17.4 }, D, T);
  if (!(mLong.total.v < mShort.total.v - 1.5)) fail(`100 ft RG-174 did not cost >1.5 dB vs 10 ft (${mShort.total.v} -> ${mLong.total.v})`);
}
console.log('      exact +10.00 dB / decade, needle swings right, and coax loss subtracts across all radiators');

// 4. SOIL responds meaningfully across poor/average/mid/good on all 3 radiators
console.log('  4 SOIL          soil directly moves DX gain and S-meter across poor / avg / mid / good');
[['quarter', '20m', 17.4, true], ['five8', '10m', 8.7, false], ['efhw', '20m', 17.4, true]].forEach(([rad, band, rft, rising]) => {
  const vals = ['poor', 'average', 'mid', 'good'].map(soil =>
    M.computeModel({ radiator: rad, band, soil, radials: 4, radialHeightIn: 60, radialFt: rft }, D, T).total.v
  );
  const spread = Math.max(...vals) - Math.min(...vals);
  const mono = rising
    ? (vals[0] < vals[1] && vals[1] < vals[2] && vals[2] < vals[3])
    : ((vals[0] < vals[1] && vals[1] < vals[2] && vals[2] < vals[3]) ||
       (vals[0] > vals[1] && vals[1] > vals[2] && vals[2] > vals[3]));
  if (!mono || spread < 0.8) {
    fail(`${rad} ${band} soil did not move smoothly/meaningfully: ${vals.map(v => v.toFixed(2)).join(', ')}`);
  } else {
    console.log(`      ${rad.padEnd(7)} ${band}: ${vals.map(v => v.toFixed(2)).join(', ')} dB (span ${spread.toFixed(2)} dB)`);
  }
});

// 5. COIL Q scaling & range refusal on loaded λ/4 and 5/8 λ
console.log('  5 COIL Q/RANGE  higher Q raises gain; JPC-7/12 refused on 80 m');
[
  { radiator: 'quarter', band: '40m', loading: 'mo3', radialFt: 32, radialHeightIn: 60 },
  { radiator: 'quarter', band: '40m', loading: 'base', radialFt: 32, radialHeightIn: 60 },
  { radiator: 'five8',   band: '10m', radialFt: 8.7, radialHeightIn: 60 }
].forEach(base => {
  const g25 = M.computeModel(Object.assign({}, base, { coilQ: 25 }), D, T).total.v;
  const g47 = M.computeModel(Object.assign({}, base, { coilQ: 47 }), D, T).total.v;
  const g100 = M.computeModel(Object.assign({}, base, { coilQ: 100 }), D, T).total.v;
  if (!(g25 < g47 && g47 < g100)) fail(`coil Q not monotonic on ${base.radiator}/${base.band}/${base.loading}: ${g25}, ${g47}, ${g100}`);
});
const m80_jpc7 = M.computeModel({ radiator: 'quarter', band: '80m', loading: 'mo3', coil: 'jpc712', radialFt: 32, radialHeightIn: 60 }, D, T);
const m80_jpc350 = M.computeModel({ radiator: 'quarter', band: '80m', loading: 'mo3', coil: 'jpc350', radialFt: 32, radialHeightIn: 60 }, D, T);
if (m80_jpc7.sReading !== null) fail('JPC-7/12 should be refused on 80 m (> 22 uH needed)');
if (m80_jpc350.sReading === null) fail('JPC-350 should read on 80 m');
console.log('      MO-3, base, and 5/8 λ Q monotonic; 80 m JPC-7/12 refused, JPC-350 reads');

// 6. 5/8 λ fine 0.25 ft feed R and whip length in inches (D3)
console.log('  6 FIVE-EIGHTHS  0.25 ft fine-grid R and whip length in inches');
{
  const m58 = M.computeModel({ radiator: 'five8', band: '10m', radials: 3, radialHeightIn: 144, radialFt: 8.7, soil: 'average' }, D, T);
  // 0.25 ft fine bare R (~70.3 ohm) + Q=47 base coil series loss (~5.0 ohm) = ~75.3 ohm (coarse 0.5 ft was ~79+ ohm)
  if (!(m58.smith.R.v > 70 && m58.smith.R.v < 78)) fail(`10 m 5/8 λ fine R_in out of expected 70-78 ohm range: ${m58.smith.R.v}`);
  const wRow = m58.sweepDetails.find(d => d.label === 'Resonant whip length');
  if (!wRow || wRow.q.txt.indexOf(' in)') < 0) fail('5/8 λ whip length not shown in inches');
  if (m58.impSourceRow.txt.indexOf('0.25 ft') < 0) fail('5/8 λ source does not state 0.25 ft fine grid');
  console.log(`      10 m 5/8 λ fine R = ${m58.smith.R.txt} Ω, whip = ${wRow.q.txt}`);
}

// 7. EFHW n/q honesty, unun ratio scaling, and in-band impedance sweep (D4)
console.log('  7 EFHW          n/q setups refuse gain; unun ratio scales R; in-band SWR present');
{
  // Find a real unquotable row in T.efhw
  const nqRow = T.efhw.rows.find(r => r.dx_mean === null);
  if (!nqRow) fail('expected at least one n/q row in efhw_table.json to test');
  else {
    const bandId = nqRow.band.replace(' ', '');
    const vars = L.efhwReturnVariants(T.efhw, nqRow.band, nqRow.geometry, nqRow.ret);
    const mv = vars.find(v => v.cp_ft === nqRow.cp_ft && v.cp_route === nqRow.cp_route &&
                              v.choke_rs === nqRow.choke_rs && v.choke_at_ft === nqRow.choke_at_ft);
    const mnq = M.computeModel({
      radiator: 'efhw', band: bandId, efhwGeom: nqRow.geometry, efhwRet: nqRow.ret,
      efhwVariant: mv ? mv.label : '', efhwCoaxFt: nqRow.coax_ft, soil: nqRow.soil === 'avg' ? 'average' : nqRow.soil
    }, D, T);
    if (mnq.sReading !== null || mnq.rows[1].q.v !== null || mnq.rows[1].q.txt !== 'n/q') {
      fail(`n/q EFHW row was not refused honestly: sReading=${mnq.sReading}, dx=${mnq.rows[1].q.txt}`);
    }
  }
  const e49 = M.computeModel({ radiator: 'efhw', band: '20m', efhwRet: 'R1', efhwCoaxFt: 25, efhwRatio: 49, soil: 'average' }, D, T);
  const e64 = M.computeModel({ radiator: 'efhw', band: '20m', efhwRet: 'R1', efhwCoaxFt: 25, efhwRatio: 64, soil: 'average' }, D, T);
  if (!near(e49.smith.R.v * 49, e64.smith.R.v * 64, 0.5)) fail('EFHW unun ratio did not scale coax-side R inversely');
  if (!e49.efhwImp || e49.efhwImp.f_mhz.length !== 11) fail('EFHW k9yc setup missing 11-point in-band SWR sweep');
  console.log(`      n/q refused honestly; 49:1 R=${e49.smith.R.txt} Ω vs 64:1 R=${e64.smith.R.txt} Ω; 11-pt sweep present`);
}

// 8. CROSS-RADIATOR & CROSS-BOUNDARY Pin-and-Compare (mandate §3)
console.log('  8 COMPARE       cross-radiator exact delta; cross-boundary refused');
{
  const mq = M.computeModel({ radiator: 'quarter', band: '20m', soil: 'average', radials: 4, radialHeightIn: 60, radialFt: 17.4 }, D, T);
  const me = M.computeModel({ radiator: 'efhw', band: '20m', soil: 'average', efhwRet: 'R1', efhwCoaxFt: 25 }, D, T);
  const mg = M.computeModel({ radiator: 'quarter', band: '20m', placement: 'ground', radials: 4, radialFt: 17.4, soil: 'very good' }, D, T);
  const cSame = M.compare(me, mq);
  if (cSame.crossBoundary || !near(cSame.total.v, me.total.v - mq.total.v, 1e-6)) {
    fail(`cross-radiator compare wrong: cross=${cSame.crossBoundary}, dt=${cSame.total.v}`);
  }
  const cCross = M.compare(mg, mq);
  if (!cCross.crossBoundary || cCross.total.v !== null || cCross.total.txt !== 'not comparable') {
    fail(`cross-boundary compare was not refused: cross=${cCross.crossBoundary}, txt=${cCross.total.txt}`);
  }
  const chk = checkTree({ radiator: 'quarter', band: '20m', placement: 'ground', radials: 4, radialFt: 17.4, soil: 'very good' }, mq);
  console.log(`      20 m λ/4 vs EFHW Δ = ${cSame.total.txt} dB; elevated sweep vs on-ground N6LF refused cleanly`);
}

// 9. ON-GROUND NEC-2 BOUNDARY & DIMINISHING RETURNS
console.log('  9 ON-GROUND     uses N6LF published path, never NEC-2; diminishing returns 4->8->16');
{
  const g4 = M.computeModel({ radiator: 'quarter', band: '40m', placement: 'ground', loading: 'base', whipFt: 17, radials: 4, radialFt: 33, soil: 'very good' }, D, T);
  const g8 = M.computeModel({ radiator: 'quarter', band: '40m', placement: 'ground', loading: 'base', whipFt: 17, radials: 8, radialFt: 33, soil: 'very good' }, D, T);
  const g16 = M.computeModel({ radiator: 'quarter', band: '40m', placement: 'ground', loading: 'base', whipFt: 17, radials: 16, radialFt: 33, soil: 'very good' }, D, T);
  if (g4.scale !== 'relative_published') fail('on-ground radial did not route to published N6LF path');
  const d48 = g8.total.v - g4.total.v, d816 = g16.total.v - g8.total.v;
  if (!(d48 > 0 && d816 > 0 && d816 < d48)) fail(`on-ground diminishing returns broken: 4->8=${d48}, 8->16=${d816}`);
  console.log(`      on-ground 4->8 = +${d48.toFixed(2)} dB, 8->16 = +${d816.toFixed(2)} dB (published N6LF)`);
}

// 10. VALIDATION BADGE (mandate §7 D6) & ROBUSTNESS
console.log(' 10 VALIDATION    every radiator carries MODELLED (unvalidated) badge; garbage inputs survive');
['quarter', 'five8', 'efhw'].forEach(rad => {
  const m = M.computeModel({ radiator: rad, band: rad === 'five8' ? '10m' : '20m', soil: 'average' }, D, T);
  if (!m.validationBadge || m.validationBadge.indexOf('unvalidated') < 0) fail(`${rad} missing unvalidated badge`);
});
[null, {}, { radiator: 'bad', band: '99m', powerW: -5, radials: 'x', soil: 'mars' }].forEach(bad => {
  checkTree(bad || {}, null);
});
console.log('      all 3 radiators carry explicit unvalidated badge; malformed inputs clean');

console.log();
if (fails) { console.log(`${fails} FAILURE(S)`); process.exit(1); }
console.log('Designer model and view audit clean.');
