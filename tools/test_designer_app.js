#!/usr/bin/env node
/* Smoke-test the wiring in designer/app.js against a minimal DOM shim with the real
 * rev-4 sweep tables loaded (D2 λ/4, D3 5/8 λ, D4 EFHW, and on-ground N6LF fallback).
 *
 * RUN   node tools/test_designer_app.js
 */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.dirname(__dirname);
const L = require(path.join(ROOT, 'designer', 'lookup.js'));
const BUNDLE = require(path.join(ROOT, 'build', 'sweep-bundle.js'));
const TABLES = L.decodeBundleSync(BUNDLE);

let fails = 0;
const fail = m => { fails++; console.log('  FAIL  ' + m); };

class El {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.attrs = {}; this.childNodes = []; this.parentNode = null;
    this.listeners = {}; this.value = ''; this.checked = false;
    this.disabled = false; this.hidden = false; this._text = '';
    this.classList = {
      _s: new Set(),
      add: c => this.classList._s.add(c),
      remove: c => this.classList._s.delete(c),
      toggle: (c, on) => on ? this.classList._s.add(c) : this.classList._s.delete(c),
      contains: c => this.classList._s.has(c)
    };
  }
  get firstChild() { return this.childNodes[0] || null; }
  get options() { return this.childNodes.filter(c => c.tagName === 'OPTION'); }
  appendChild(n) {
    n.parentNode = this; this.childNodes.push(n);
    if (this.tagName === 'SELECT' && n.tagName === 'OPTION') {
      if (n.selected || this.childNodes.length === 1) this.value = n.value;
    }
    return n;
  }
  removeChild(n) {
    const i = this.childNodes.indexOf(n);
    if (i >= 0) this.childNodes.splice(i, 1);
    return n;
  }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k]; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  dispatch(t) { (this.listeners[t] || []).forEach(fn => fn({ target: this })); }
  closest() { return null; }
  set textContent(v) { this._text = String(v); this.childNodes = []; }
  get textContent() {
    return this._text + this.childNodes.map(c => c.textContent || c.data || '').join('');
  }
  countTagged() {
    let n = this.attrs && this.attrs['data-tag'] ? 1 : 0;
    this.childNodes.forEach(c => { if (c.countTagged) n += c.countTagged(); });
    return n;
  }
}
class TextNode {
  constructor(d) { this.data = String(d); this.childNodes = []; }
  get textContent() { return this.data; }
}

const HTML = fs.readFileSync(path.join(ROOT, 'designer', 'designer.html'), 'utf8');
function makeDom() {
  const byId = new Map();
  const re = /<(\w+)([^>]*\bid="([^"]+)"[^>]*)>/g;
  let m2;
  while ((m2 = re.exec(HTML))) {
    const el = new El(m2[1]);
    if (/type="checkbox"/.test(m2[2])) el.isCheck = true;
    if (/type="range"/.test(m2[2])) {
      el.isRange = true;
      const mn = Number((/\bmin="([^"]+)"/.exec(m2[2]) || [])[1] || 0);
      const mx = Number((/\bmax="([^"]+)"/.exec(m2[2]) || [])[1] || 100);
      el.min = String(mn); el.max = String(mx);
      el.value = String((mn + mx) / 2);
    }
    byId.set(m2[3], el);
  }
  const missing = [];
  const doc = {
    readyState: 'complete',
    getElementById: id => {
      if (!byId.has(id)) { missing.push(id); return null; }
      return byId.get(id);
    },
    createElement: t => new El(t),
    createElementNS: (ns, t) => new El(t),
    createTextNode: d => new TextNode(d),
    addEventListener: () => {}
  };
  return { byId, missing, doc };
}

function boot(lsObj) {
  const { byId, missing, doc } = makeDom();
  const ctx = vm.createContext({
    document: doc, localStorage: lsObj, console, JSON, Math, Object, Array,
    Promise, isFinite, parseFloat, parseInt, String, Number, Boolean
  });
  ctx.window = ctx; ctx.globalThis = ctx;
  ctx.SWEEP_TABLES = TABLES;
  ctx.SweepLookup = L;
  ['build/designer-data.js', 'designer/model.js', 'designer/sweep_engine.js',
   'designer/view.js', 'designer/app.js'].forEach(p => {
    vm.runInContext(fs.readFileSync(path.join(ROOT, p), 'utf8'), ctx, p);
  });
  return { ctx, byId, missing };
}

console.log('\nDESIGNER APP SMOKE TEST\n');
const store = {};
const ls = {
  getItem: k => (k in store ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: k => { delete store[k]; }
};
const { ctx, byId, missing } = boot(ls);
console.log(`  1 MARKUP        ${byId.size} ids declared in designer/designer.html`);

console.log('  2 IDS           every getElementById resolves');
if (missing.length) fail('app.js asked for undeclared ids: ' + [...new Set(missing)].join(', '));
else console.log('      all resolved');

console.log('  3 CONTROLS      every select is populated');
['c-radiator', 'c-band', 'c-subband', 'c-soil', 'c-power', 'c-loading', 'c-coil', 'c-coilq',
 'c-radials', 'c-layout', 'c-placement', 'c-radiallen', 'c-cable', 'c-rg',
 'c-efhw-geom', 'c-efhw-ret', 'c-efhw-var', 'c-efhw-coax', 'c-efhw-ratio'].forEach(id => {
  const el = byId.get(id);
  if (!el) fail(`${id} missing from markup`);
  else if (!el.childNodes.length) fail(`${id} has no options`);
});
if (!fails) console.log('      all 19 selects populated from designer-data.js and sweep tables');

function syncDiffs() {
  const st = ctx.window.DesignerApp.state(), bad = [];
  ctx.window.DesignerApp.bind().forEach(([id, key]) => {
    const el = byId.get(id);
    if (!el) { bad.push(id + ' missing'); return; }
    const a = String(el.value), b = String(st[key]);
    if (a !== b && !(Number(a) === Number(b) && a !== '' && b !== '')) bad.push(`${id}=${a} vs ${key}=${b}`);
  });
  if (byId.get('c-choke').checked !== !!st.choke) bad.push('c-choke');
  if (byId.get('c-smith').checked !== !!st.smith) bad.push('c-smith');
  if (byId.get('c-slope').checked !== !!st.slopeRadials) bad.push('c-slope');
  return bad;
}

console.log('  3b SYNC         every control equals state after load and radiator switches');
{
  let d = syncDiffs();
  if (d.length) fail('after load: ' + d.join(', '));
  // Switch to 5/8 λ
  byId.get('c-radiator').value = 'five8'; byId.get('c-radiator').dispatch('change');
  d = syncDiffs();
  if (d.length) fail('after five8: ' + d.join(', '));
  if (ctx.window.DesignerApp.state().band !== '10m') fail('five8 did not switch band to 10m');
  // Switch to EFHW
  byId.get('c-radiator').value = 'efhw'; byId.get('c-radiator').dispatch('change');
  d = syncDiffs();
  if (d.length) fail('after efhw: ' + d.join(', '));
  if (byId.get('fs-efhw').hidden) fail('EFHW fieldset stayed hidden in EFHW mode');
  if (!byId.get('fs-ground').hidden) fail('vertical ground fieldset stayed visible in EFHW mode');
  // Back to quarter-wave
  byId.get('b-reset').dispatch('click');
  d = syncDiffs();
  if (d.length) fail('after reset: ' + d.join(', '));
  if (!fails) console.log('      all ' + ctx.window.DesignerApp.bind().length + ' bound controls agree across quarter / five8 / efhw / reset');
}

console.log('  4 RENDER        output mounted and re-renders across all 3 radiators + fallback');
const out = byId.get('out');
const n0 = out.countTagged();
if (!n0) fail('nothing rendered into #out');
else console.log(`      first render (20 m λ/4 rev-4 sweep): ${n0} tagged cells`);

byId.get('c-placement').value = 'ground';
byId.get('c-radials').value = '16';
byId.get('c-radials').dispatch('change');
const n1 = out.countTagged();
if (!n1) fail('on-ground fallback produced nothing');
else console.log(`      on-ground fallback (16 radials): ${n1} tagged cells`);

console.log('  5 PIN           pin adds compare column, re-pin updates, clear removes');
byId.get('b-reset').dispatch('click');
{
  const before = JSON.stringify(ctx.window.DesignerApp.state());
  byId.get('b-pin').dispatch('click');
  const after = JSON.stringify(ctx.window.DesignerApp.state());
  if (before !== after) fail('Pin altered state');
  if (JSON.stringify(ctx.window.DesignerApp.pinnedState()) !== after) fail('pinned state mismatch');
  const pinnedCells = out.countTagged();
  if (pinnedCells <= n0) fail(`pinning did not add cells (${n0} -> ${pinnedCells})`);
  if (byId.get('b-pin').textContent !== 'Re-pin this') fail('pin button label did not update');
  if (byId.get('b-unpin').hidden) fail('clear-pin button stayed hidden');
  // Re-pin on EFHW (catches stale-pin mutant R-M7)
  byId.get('c-radiator').value = 'efhw'; byId.get('c-radiator').dispatch('change');
  byId.get('b-pin').dispatch('click');
  if (ctx.window.DesignerApp.pinnedState().radiator !== 'efhw') fail('Re-pin kept old pinned radiator');
  byId.get('b-unpin').dispatch('click');
  if (!byId.get('b-unpin').hidden) fail('clear-pin button did not hide');
  console.log(`      pinned & re-pinned across radiators cleanly (${n0} -> ${pinnedCells} cells)`);
}

console.log('  6 RESET         returns to defaults and every control follows');
byId.get('c-radiator').value = 'efhw'; byId.get('c-radiator').dispatch('change');
byId.get('c-soil').value = 'poor'; byId.get('c-soil').dispatch('change');
byId.get('b-reset').dispatch('click');
{
  const d = syncDiffs();
  if (d.length) fail('control/state mismatch after Reset: ' + d.join(', '));
  const st = ctx.window.DesignerApp.state();
  if (st.radiator !== 'quarter' || st.band !== '20m' || st.radials !== 4 || st.soil !== 'average') {
    fail(`Reset did not restore defaults: ${st.radiator} ${st.band} n=${st.radials} ${st.soil}`);
  } else {
    console.log('      restored quarter-wave 20 m, 4 radials, average soil');
  }
}

console.log('  7 STORAGE       localStorage write is wrapped and survives being blocked');
if (!Object.keys(store).length) fail('nothing persisted');
else console.log(`      persisted under "${Object.keys(store)[0]}"`);
try {
  boot({ getItem() { throw new Error('blocked'); }, setItem() { throw new Error('blocked'); } });
  console.log('      runs with localStorage throwing on every call');
} catch (e) {
  fail('blocked localStorage broke the tool: ' + e.message);
}

console.log('  8 CORRUPT STORE garbage saved state falls back to defaults');
{
  const garbage = { s: { radiator: 'dish', band: '99m', whipFt: 300, radialHeightIn: 'abc', soil: 'lava',
                         radials: 7, powerW: 3, cable: 'RG-999', coilQ: 12, placement: 'moon', feedFt: null } };
  const s2 = { 'portvert-designer-v3': JSON.stringify(garbage) };
  const r2 = boot({ getItem: k => (k in s2 ? s2[k] : null), setItem: (k, v) => { s2[k] = v; } });
  const st = r2.ctx.window.DesignerApp.state(), def = r2.ctx.window.DesignerModel.defaults(r2.ctx.window.DESIGNER_DATA);
  ['radiator', 'band', 'soil', 'radials', 'powerW', 'cable', 'coilQ', 'placement', 'radialHeightIn', 'feedFt']
    .forEach(k => { if (String(st[k]) !== String(def[k])) fail(`corrupt store: ${k}=${st[k]} vs default ${def[k]}`); });
  if (Number(st.whipFt) !== 25) fail(`corrupt store: whip 300 not clamped to 25 (got ${st.whipFt})`);
  if (!fails) console.log('      every unreadable value went cleanly to its default');
}

console.log();
if (fails) { console.log(`${fails} FAILURE(S)`); process.exit(1); }
console.log('Designer app smoke test clean.');
