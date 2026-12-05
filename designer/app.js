/* Portable HF Antenna Designer -- controls, state and wiring (D2/D3/D4).
 *
 * The only file that owns mutable state. It decodes the compact gzipped rev-4
 * sweep tables offline on startup (DecompressionStream('gzip') in browser,
 * or preloaded window.SWEEP_TABLES in Node), syncs controls <-> state, calls
 * DesignerModel.computeModel(), and mounts DesignerView.buildView().
 *
 * STATE AND CONTROLS ARE ONE THING SHOWN TWICE (review D-02): every control
 * is set FROM state on load, on Reset, and after band/radiator switches, and
 * state is read FROM controls only on user input.
 */
(function () {
  'use strict';
  var D = window.DESIGNER_DATA;
  var M = window.DesignerModel, V = window.DesignerView, L = window.SweepLookup;
  var state = M.defaults(D);
  var pinned = null, pinnedControls = null;
  var tables = window.SWEEP_TABLES || null;

  var KEY = 'portvert-designer-v3';
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify({ s: state, p: pinnedControls })); }
    catch (e) { /* private window or blocked storage */ }
  }
  function restore() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return;
      var o = JSON.parse(raw);
      if (o && o.s) Object.keys(state).forEach(function (k) {
        if (o.s[k] !== undefined) state[k] = o.s[k];
      });
      if (o && o.p) pinnedControls = o.p;
    } catch (e) { /* corrupt store: fall back to defaults */ }
  }

  /* --------------------------------------------------- helpers */
  function opt(v, label, sel) {
    var o = document.createElement('option');
    o.value = String(v); o.textContent = label;
    if (sel) o.selected = true;
    return o;
  }
  function fill(id, items, cur, def) {
    var el = document.getElementById(id);
    if (!el || !items.length) return el;
    while (el.firstChild) el.removeChild(el.firstChild);
    var has = function (v) { return items.some(function (it) { return String(it[0]) === String(v); }); };
    var pick = has(cur) ? cur : (def !== undefined && has(def) ? def : items[0][0]);
    items.forEach(function (it) { el.appendChild(opt(it[0], it[1], String(it[0]) === String(pick))); });
    el.value = String(pick);
    return el;
  }
  function setHidden(id, hide) {
    var el = document.getElementById(id);
    if (el) el.hidden = !!hide;
  }
  function setDisabled(id, off) {
    var el = document.getElementById(id);
    if (!el) return;
    el.disabled = !!off;
    var f = el.closest('.field');
    if (f) f.classList.toggle('off', !!off);
  }
  function bandOf(id) { return M.bandById(D, id || state.band); }
  function nearestOffered(opts, want) {
    var best = opts[0][0];
    opts.forEach(function (o) { if (Math.abs(o[0] - want) < Math.abs(best - want)) best = o[0]; });
    return best;
  }

  function isSweepVertical() {
    if (!tables || !window.SweepEngine) return false;
    if (state.radiator === 'five8') return true;
    if (state.radiator === 'quarter') return window.SweepEngine.inQuarterSweep(M.normalise(state, D));
    return false;
  }

  /* Radial length choices: exact modelled sweep span in sweep mode; electrical marks + 33 ft fallback outside. */
  var SET33 = 33.0;
  function radialLengthOptions(bandId) {
    var b = bandOf(bandId || state.band);
    var lam = b.wavelength_ft.v;
    if (isSweepVertical() && tables && L) {
      var kind = state.radiator === 'five8' ? 'five8' : (b.loaded_band ? 'loaded' : 'quarter');
      var T = tables[kind];
      var freqs = b.sweep_f_mhz || [b.f_mhz.v];
      var fMhz = freqs[Math.min(Math.max(0, state.subband || 0), freqs.length - 1)];
      var q = {
        band: b.sweep_band, f_mhz: fMhz, n: Math.min(4, Math.max(1, Math.round(state.radials))),
        layout: (state.radials === 2 && state.layout === 'pair90') ? 'pair90' : 'even',
        eps_r: 3.5
      };
      if (kind === 'five8') q.loading = '5/8';
      else if (kind === 'loaded') q.loading = (state.loading === 'mo3' ? 'mo3' : 'base');
      var bnd = L.verticalBounds(T, q);
      if (bnd && bnd.radial_ft.length) {
        return bnd.radial_ft.map(function (ft) {
          var rl = ft / lam;
          return [ft, ft.toFixed(1) + ' ft (' + rl.toFixed(2) + ' λ)'];
        }).reverse();
      }
    }
    var peak = D.radials.peak_length_lambda['4'].v;
    var marks = [
      [0.25,  'a quarter wave'],
      [peak,  'best length with four radials (Fig 12)'],
      [0.20,  'comfortably below the notch'],
      [0.153, 'N6LF\'s 21 ft set, electrically'],
      [0.132, 'shortest length he measured'],
      [0.10,  'short — cheap, and it costs little'],
      [0.06,  'very short']
    ];
    var out = [], seen = {};
    marks.forEach(function (mk) {
      var ft = Math.round(mk[0] * lam * 10) / 10;
      if (ft < 1 || seen[ft]) return;
      seen[ft] = 1;
      out.push([ft, ft.toFixed(1) + ' ft — ' + mk[1] + ' (' + mk[0].toFixed(2) + ' λ)']);
    });
    if (SET33 / lam <= 0.6 && !seen[SET33]) {
      out.push([SET33, '33.0 ft — N6LF\'s 33 ft set, a 40 m quarter wave (' +
                (SET33 / lam).toFixed(2) + ' λ here)']);
    }
    out.sort(function (a, b2) { return b2[0] - a[0]; });
    return out;
  }

  function soilOptions() {
    var opts = [
      ['poor',      'Poor (0.001 S/m, εr 5)'],
      ['average',   'Average (0.005 S/m, εr 13)'],
      ['mid',       'Good-avg (0.012 S/m, εr 16)'],
      ['good',      'Good (0.030 S/m, εr 20)']
    ];
    if (state.radiator === 'quarter') {
      opts.push(['very good',  'Very good (0.015 S/m, N6LF)']);
      opts.push(['salt water', 'Salt water (outside sweep)']);
    }
    return opts;
  }

  function fillCoilQ() {
    var k = M.coilById(D, state.coil);
    var items = k.q_options.map(function (o) {
      return [o.v, 'Q = ' + o.v + (o.label ? ' — ' + o.label : '')];
    });
    fill('c-coilq', items, state.coilQ, k.q_default);
    state.coilQ = Number(document.getElementById('c-coilq').value);
  }

  function fillLoading(b) {
    if (isSweepVertical()) {
      if (state.radiator === 'five8') {
        fill('c-loading', [['base', 'Base JPC-350 matching coil (5/8 λ)']], 'base');
        state.loading = 'base';
      } else if (b.loaded_band) {
        var items = [
          ['mo3',  'Hustler MO-3 + JPC-350 coil (25 ft whip)'],
          ['base', 'Base JPC-350 coil (no MO-3)']
        ];
        fill('c-loading', items, state.loading, 'mo3');
        state.loading = document.getElementById('c-loading').value;
      } else {
        fill('c-loading', [['none', 'None (full-size λ/4 whip)']], 'none');
        state.loading = 'none';
      }
      return;
    }
    fill('c-loading', D.antenna.loading_positions.map(function (p) {
      return [p.id, p.label];
    }), state.loading === 'mo3' ? 'base' : state.loading, 'none');
    state.loading = document.getElementById('c-loading').value;
  }

  function fillSubband(b) {
    var freqs = b.sweep_f_mhz || [b.f_mhz.v];
    var items = freqs.map(function (f, i) {
      var tag = freqs.length > 1 ? (i === 0 ? ' (CW/digital)' : ' (SSB)') : '';
      return [i, f.toFixed(3) + ' MHz' + tag];
    });
    fill('c-subband', items, state.subband, 0);
    state.subband = Number(document.getElementById('c-subband').value);
  }

  function fillEfhwControls(b) {
    if (!tables || !tables.efhw || !L) return;
    var opts = L.efhwOptions(tables.efhw, b.sweep_band);
    if (!opts.geometries.length) return;
    var gItems = opts.geometries.map(function (g) {
      return [g.geometry, g.geometry + ' (' + g.wire_ft.toFixed(1) + ' ft)'];
    });
    var prefG = opts.geometries.filter(function (g) { return g.geometry.indexOf('sloper feed-low') >= 0; });
    var defG = (prefG[0] || opts.geometries[0]).geometry;
    fill('c-efhw-geom', gItems, state.efhwGeom, defG);
    state.efhwGeom = document.getElementById('c-efhw-geom').value;

    var retLabels = {
      R1: 'R1 — Counterpoise + choke at feedpoint',
      R2: 'R2 — Counterpoise + choke down coax',
      R3: 'R3 — Counterpoise, NO choke',
      R4: 'R4 — No counterpoise, NO choke (vendor)',
      R5: 'R5 — No counterpoise, choke at feedpoint',
      R6: 'R6 — No counterpoise, choke down coax'
    };
    fill('c-efhw-ret', opts.rets.map(function (r) { return [r, retLabels[r] || r]; }), state.efhwRet, 'R1');
    state.efhwRet = document.getElementById('c-efhw-ret').value;

    var vars = L.efhwReturnVariants(tables.efhw, b.sweep_band, state.efhwGeom, state.efhwRet);
    var k9 = vars.filter(function (v) { return v.choke_rs === 'k9yc' && (v.cp_ft === 13 || v.cp_ft === null) && (v.cp_route === 'ground' || v.cp_route === null); });
    var defV = (k9[0] || vars.filter(function (v) { return v.choke_rs === 'k9yc'; })[0] || vars[0]);
    fill('c-efhw-var', vars.map(function (v) { return [v.label, v.label]; }), state.efhwVariant, defV ? defV.label : '');
    state.efhwVariant = document.getElementById('c-efhw-var').value;

    fill('c-efhw-coax', opts.coax_ft.map(function (ft) { return [ft, ft + ' ft coax']; }), state.efhwCoaxFt, 25);
    state.efhwCoaxFt = Number(document.getElementById('c-efhw-coax').value);

    fill('c-efhw-ratio', D.sweep_meta.efhw_ratios.map(function (r) { return [r.v, r.label]; }), state.efhwRatio, 49);
    state.efhwRatio = Number(document.getElementById('c-efhw-ratio').value);

    document.getElementById('c-efhw-xfmr').value = String(state.efhwXfmrDb);
  }

  var BIND = [
    ['c-radiator', 'radiator', String],
    ['c-band', 'band', String], ['c-subband', 'subband', Number],
    ['c-soil', 'soil', String], ['c-power', 'powerW', Number],
    ['c-trim', 'whipTrimPct', Number], ['c-whip', 'whipFt', Number],
    ['c-loading', 'loading', String], ['c-coil', 'coil', String], ['c-coilq', 'coilQ', Number],
    ['c-lmin', 'customLmin', Number], ['c-lmax', 'customLmax', Number], ['c-cq', 'customQ', Number],
    ['c-placement', 'placement', String], ['c-radials', 'radials', Number],
    ['c-layout', 'layout', String], ['c-radiallen', 'radialFt', Number],
    ['c-height', 'radialHeightIn', Number], ['c-tip', 'tipHeightIn', Number],
    ['c-rg', 'rgAssumed', Number],
    ['c-efhw-geom', 'efhwGeom', String], ['c-efhw-ret', 'efhwRet', String],
    ['c-efhw-var', 'efhwVariant', String], ['c-efhw-coax', 'efhwCoaxFt', Number],
    ['c-efhw-ratio', 'efhwRatio', Number], ['c-efhw-xfmr', 'efhwXfmrDb', Number],
    ['c-cable', 'cable', String], ['c-feed', 'feedFt', Number]
  ];

  function buildControls() {
    var DEF = M.defaults(D);
    state = M.normalise(state, D);
    fill('c-radiator', [
      ['quarter', 'λ/4 vertical (80–6 m)'],
      ['five8',   '5/8 λ vertical (12/10/6 m)'],
      ['efhw',    'End-fed half wave (80–6 m)']
    ], state.radiator, DEF.radiator);
    state.radiator = document.getElementById('c-radiator').value;

    var bandList = D.bands.filter(function (x) {
      return state.radiator !== 'five8' || x.has_five8;
    });
    fill('c-band', bandList.map(function (x) {
      var tag = state.radiator === 'efhw' ? '' : (x.loaded_band ? ' — loaded' : ' — full-size');
      return [x.id, x.label + tag];
    }), state.band, state.radiator === 'five8' ? '10m' : DEF.band);
    state.band = document.getElementById('c-band').value;
    var b = bandOf(state.band);

    fillSubband(b);
    fill('c-soil', soilOptions(), state.soil, DEF.soil);
    state.soil = document.getElementById('c-soil').value;
    fill('c-power', [[5, '5 W (QRP)'], [20, '20 W'], [100, '100 W'], [1000, '1000 W']], state.powerW, DEF.powerW);

    var radCounts = state.radiator === 'five8' ? [1, 2, 3, 4] : D.ground.count_offered;
    fill('c-radials', radCounts.map(function (n) {
      return [n, n + (n === 1 ? ' radial' : ' radials') + (n > 4 ? ' (outside sweep)' : '')];
    }), state.radials, DEF.radials);
    state.radials = Number(document.getElementById('c-radials').value);

    fill('c-placement', state.radiator === 'five8'
      ? [['elevated', 'elevated (1–12 ft)']]
      : [['elevated', 'elevated'], ['ground', 'lying on the ground (N6LF measured)']],
      state.placement, DEF.placement);
    state.placement = document.getElementById('c-placement').value;

    fill('c-layout', [['even', 'evenly spaced'], ['pair90', '2 radials at 90°']], state.layout, 'even');
    state.layout = document.getElementById('c-layout').value;

    fillLoading(b);
    fill('c-coil', D.antenna.coils.map(function (k) { return [k.id, k.label]; }), state.coil, DEF.coil);
    fillCoilQ();
    [['c-lmin', 'customLmin'], ['c-lmax', 'customLmax'], ['c-cq', 'customQ']].forEach(function (x) {
      var v = Number(state[x[1]]);
      if (!isFinite(v)) state[x[1]] = DEF[x[1]];
      document.getElementById(x[0]).value = String(state[x[1]]);
    });

    var lens = radialLengthOptions(b.id);
    if (!lens.some(function (o) { return Math.abs(o[0] - Number(state.radialFt)) < 0.01; })) {
      state.radialFt = nearestOffered(lens, Number(state.radialFt));
    }
    fill('c-radiallen', lens, state.radialFt);
    state.radialFt = Number(document.getElementById('c-radiallen').value);

    fill('c-cable', D.coax.cables.map(function (c) { return [c.id, c.label]; }), state.cable, DEF.cable);
    fill('c-rg', D.ground.rg_assumptions.map(function (r) {
      return [r.v, 'assume ' + r.v + ' Ω for the reference system' +
              (r.v === D.ground.rg_assumptions[0].v ? ' (default)' : '')];
    }), state.rgAssumed, DEF.rgAssumed);

    ['c-whip', 'c-trim', 'c-height', 'c-tip', 'c-feed'].forEach(function (id) {
      var el = document.getElementById(id);
      var key = { 'c-whip': 'whipFt', 'c-trim': 'whipTrimPct', 'c-height': 'radialHeightIn',
                  'c-tip': 'tipHeightIn', 'c-feed': 'feedFt' }[id];
      var lo = Number(el.min), hi = Number(el.max), v = Number(state[key]);
      if (!isFinite(v)) v = DEF[key];
      state[key] = Math.max(lo, Math.min(hi, v));
      el.value = String(state[key]);
    });
    if (!state.slopeRadials) {
      state.tipHeightIn = state.radialHeightIn;
      document.getElementById('c-tip').value = String(state.tipHeightIn);
    }
    document.getElementById('c-slope').checked = !!state.slopeRadials;
    document.getElementById('c-choke').checked = !!state.choke;
    document.getElementById('c-smith').checked = !!state.smith;

    fillEfhwControls(b);

    BIND.forEach(function (bd) {
      var el = document.getElementById(bd[0]);
      if (el && el.tagName === 'SELECT' && el.options.length && String(el.value) !== String(state[bd[1]])) {
        state[bd[1]] = bd[2](el.value);
      }
    });
  }

  function readControls() {
    var prevRad = state.radiator, prevBand = state.band, prevCoil = state.coil;
    var prevPlace = state.placement, prevN = state.radials, prevLoad = state.loading;
    var prevEfGeom = state.efhwGeom, prevEfRet = state.efhwRet;

    BIND.forEach(function (b) {
      var el = document.getElementById(b[0]);
      if (el && (el.tagName !== 'SELECT' || el.options.length)) state[b[1]] = b[2](el.value);
    });
    state.choke = document.getElementById('c-choke').checked;
    state.smith = document.getElementById('c-smith').checked;
    state.slopeRadials = document.getElementById('c-slope').checked;
    if (!state.slopeRadials) {
      state.tipHeightIn = state.radialHeightIn;
      document.getElementById('c-tip').value = String(state.tipHeightIn);
    }

    // Handle cascading option refreshes cleanly
    if (state.radiator !== prevRad) {
      if (state.radiator === 'five8') {
        if (!bandOf(state.band).has_five8) state.band = '10m';
        state.placement = 'elevated';
        if (state.radials > 4) state.radials = 4;
        if (state.radialHeightIn < 12) { state.radialHeightIn = 48; state.tipHeightIn = 48; }
      }
      if (state.radiator === 'efhw' && (state.soil === 'salt water' || state.soil === 'very good')) {
        state.soil = 'average';
      }
      state.efhwGeom = '';
      state.efhwVariant = '';
      buildControls();
      return;
    }
    if (state.coil !== prevCoil) fillCoilQ();
    if (state.band !== prevBand) {
      var oldLam = bandOf(prevBand).wavelength_ft.v;
      var bNew = bandOf(state.band);
      var newLam = bNew.wavelength_ft.v;
      state.subband = 0;
      state.whipTrimPct = 0;
      if (!state.whipByBand || typeof state.whipByBand !== 'object') state.whipByBand = {};
      state.whipByBand[prevBand] = { whipFt: Number(state.whipFt), loading: state.loading };
      var mem = state.whipByBand[state.band] || M.bandDefault(D, state.band);
      state.whipFt = mem.whipFt;
      state.loading = (isSweepVertical() && bNew.loaded_band) ? 'mo3' : mem.loading;
      state.radialFt = state.radialFt / oldLam * newLam;
      state.efhwGeom = '';
      state.efhwVariant = '';
      buildControls();
      return;
    }
    if (state.placement !== prevPlace || state.radials !== prevN || state.loading !== prevLoad) {
      buildControls();
      return;
    }
    if (state.radiator === 'efhw' && (state.efhwGeom !== prevEfGeom || state.efhwRet !== prevEfRet)) {
      state.efhwVariant = '';
      fillEfhwControls(bandOf(state.band));
    }
  }

  /* --------------------------------------------------- render */
  function render() {
    var m = M.computeModel(state, D, tables);
    var cmp = pinned ? M.compare(m, pinned) : null;
    V.mount(document.getElementById('out'), V.buildView(m, cmp, D, pinned));
    V.mount(document.getElementById('summary'), V.summaryView(D, m));

    var isEfhw = state.radiator === 'efhw';
    var inSweep = m.scale === 'absolute_dbi';
    setHidden('fs-whip', isEfhw);
    setHidden('fs-ground', isEfhw);
    setHidden('fs-efhw', !isEfhw);
    setHidden('f-subband', isEfhw || (m.band.sweep_f_mhz || []).length <= 1);
    setHidden('f-trim', !inSweep || isEfhw);
    setHidden('f-whip', inSweep || isEfhw);
    setHidden('f-layout', !inSweep || isEfhw);
    setHidden('f-rg', inSweep || isEfhw);
    setHidden('f-feed', isEfhw);
    setHidden('f-choke', inSweep || isEfhw);

    setDisabled('c-loading', !m.loadingAllowed && !(inSweep && state.radiator === 'quarter' && m.band.loaded_band));
    setDisabled('c-coil', !m.hasCoil);
    setDisabled('c-coilq', !m.hasCoil || !!(m.coil && m.coil.custom));
    document.getElementById('f-custom').hidden = !(m.hasCoil && m.coil && m.coil.custom);
    setDisabled('c-layout', state.radials !== 2);
    setDisabled('c-tip', state.placement !== 'elevated' || !state.slopeRadials);
    setDisabled('c-slope', state.placement !== 'elevated');
    setDisabled('c-height', state.placement !== 'elevated');
    document.getElementById('loading-why').textContent = (m.hasCoil || m.loadingAllowed)
      ? '' : (inSweep ? 'full-size band (no coil needed)' : 'off: whip is at or past λ/4');

    if (!isEfhw) {
      V.mount(document.getElementById('whip-marks'), V.whipMarksView(D, m));
      document.getElementById('r-whip').textContent = Number(state.whipFt).toFixed(1) + ' ft';
      var tp = Number(state.whipTrimPct) || 0;
      document.getElementById('r-trim').textContent = (tp === 0 ? '0.0% (resonant)' : (tp > 0 ? '+' : '−') + Math.abs(tp).toFixed(1) + '%');
      var hTxt = function (inches) {
        var lam = m.band.wavelength_ft.v;
        return inches + ' in (' + (inches / 12).toFixed(1) + ' ft = ' + (inches / 12 / lam).toFixed(4) + ' λ)';
      };
      document.getElementById('r-height').textContent = state.placement === 'elevated'
        ? hTxt(state.radialHeightIn) + (m.effPlacement === 'ground' ? ' — scored as on the ground' : '')
        : 'on the ground';
      document.getElementById('r-tip').textContent = state.placement === 'elevated'
        ? hTxt(state.tipHeightIn) : 'on the ground';
      if (isSweepVertical()) {
        document.getElementById('height-marks').textContent = '';
      } else {
        V.mount(document.getElementById('height-marks'), V.heightMarksView(D, m));
      }
    }
    document.getElementById('r-feed').textContent = state.feedFt + ' ft';
    document.getElementById('r-efhw-xfmr').textContent = Number(state.efhwXfmrDb).toFixed(1) + ' dB';

    document.getElementById('b-pin').textContent = pinned ? 'Re-pin this' : 'Pin this';
    document.getElementById('b-unpin').hidden = !pinned;
    save();
  }

  function onInput() { readControls(); render(); }

  var resolveReady;
  var readyPromise = new Promise(function (res) { resolveReady = res; });

  function wireTheme() {
    var btn = document.querySelector ? document.querySelector('#b-theme') : null;
    if (!btn || !document.documentElement) return;
    var TKEY = 'portvert-designer-theme';
    function apply(t) {
      if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t);
      else document.documentElement.removeAttribute('data-theme');
      btn.textContent = (t === 'dark') ? 'Light theme' : 'Dark theme';
    }
    var cur = null;
    try { cur = localStorage.getItem(TKEY); } catch (e) {}
    if (cur) apply(cur);
    btn.addEventListener('click', function () {
      var isDark = document.documentElement.getAttribute('data-theme') === 'dark' ||
        (!document.documentElement.getAttribute('data-theme') &&
         typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme:dark)').matches);
      var next = isDark ? 'light' : 'dark';
      apply(next);
      try { localStorage.setItem(TKEY, next); } catch (e) {}
    });
  }

  function startApp() {
    restore();
    V.mount(document.getElementById('head'), V.buildHeader(D));
    wireTheme();
    buildControls();
    BIND.forEach(function (b) {
      var el = document.getElementById(b[0]);
      if (el) el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', onInput);
    });
    ['c-choke', 'c-smith', 'c-slope'].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener('change', onInput);
    });
    document.getElementById('b-pin').addEventListener('click', function () {
      pinnedControls = JSON.parse(JSON.stringify(state));
      pinned = M.computeModel(pinnedControls, D, tables);
      render();
    });
    document.getElementById('b-unpin').addEventListener('click', function () {
      pinned = null; pinnedControls = null; render();
    });
    document.getElementById('b-reset').addEventListener('click', function () {
      state = M.defaults(D); pinned = null; pinnedControls = null;
      buildControls(); render();
    });
    if (pinnedControls) { try { pinned = M.computeModel(pinnedControls, D, tables); } catch (e) {} }
    render();
    resolveReady(true);
  }

  function init() {
    if (tables) { startApp(); return; }
    if (window.SWEEP_BUNDLE_GZ_B64 && L && L.decodeBundleAsync) {
      L.decodeBundleAsync(window.SWEEP_BUNDLE_GZ_B64).then(function (t) {
        tables = t;
        window.SWEEP_TABLES = t;
        startApp();
      }).catch(function (err) {
        console.error('Sweep table decode failed; falling back to published data:', err);
        startApp();
      });
    } else {
      startApp();
    }
  }

  window.DesignerApp = {
    state: function () { return JSON.parse(JSON.stringify(state)); },
    pinnedState: function () { return pinnedControls ? JSON.parse(JSON.stringify(pinnedControls)) : null; },
    bind: function () { return BIND.map(function (b) { return [b[0], b[1]]; }); },
    tables: function () { return tables; },
    ready: readyPromise
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else { init(); }
})();
