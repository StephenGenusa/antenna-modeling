/* Portable HF Antenna Designer -- the view layer.
 *
 * buildView(model, compare, DATA) returns a PURE vnode tree:
 *
 *     vnode  = {t: tagName, a: {attrs}, c: [children]}   |   string
 *
 * Every number that reaches the tree does so through qn(), which stamps
 * data-tag / data-src / data-note onto the element that carries it. That is not
 * a convention, it is the mechanism: tools/test_designer_dom.js walks this tree
 * after a scripted set of interactions and fails on any text node containing a
 * digit that has no tagged ancestor. If you add a number without qn(), the
 * build breaks.
 *
 * mount() turns the same tree into real DOM. It is the only function here that
 * touches the browser, so the whole file loads and runs under node.
 */
(function (root) {
  'use strict';
  /* model.js must have run first: it publishes DesignerModel on the same root,
   * which is `window` in the browser and `globalThis` under node. */
  var M = root.DesignerModel;
  if (!M) throw new Error('designer/model.js must load before designer/view.js');

  var SVGNS = 'http://www.w3.org/2000/svg';
  var SVG_TAGS = { svg: 1, g: 1, path: 1, line: 1, circle: 1, rect: 1, text: 1,
                   polyline: 1, polygon: 1, ellipse: 1, tspan: 1, defs: 1,
                   clipPath: 1, linearGradient: 1, stop: 1 };

  function h(t, a, c) {
    return { t: t, a: a || {}, c: (c === undefined || c === null) ? []
                                : (Array.isArray(c) ? c : [c]) };
  }
  function frag(c) { return h('div', { class: 'frag' }, c); }

  /* ------------------------------------------------------------------ pr */
  /* THE ONLY OTHER DOOR. Prose may contain figures -- a warning that says
   * "5.19 dB" in a sentence is the honest voice of the tool, not a table cell.
   * But it must carry its own citation, right there, and the audit enforces
   * that: a data-prose node with no data-cited fails the build. There is no
   * third door: text with a digit that is neither qn() nor pr() fails. */
  function pr(text, cite) {
    return h('span', { class: 'pr', 'data-prose': '1', 'data-cited': cite || '' }, text);
  }

  /* ------------------------------------------------------------------ qn */
  /* THE ONLY DOOR A NUMBER MAY WALK THROUGH. */
  function qn(D, Q, extraClass) {
    if (!Q) return h('span', { class: 'q q-missing', 'data-tag': 'NODATA' }, '—');
    var w = M.weakest(Q);
    var glyph = D.tags[Q.tag].glyph;
    var wglyph = (w !== Q.tag) ? D.tags[w].glyph : null;
    var parts = [];
    var chain = [];
    if (Q.applies_to) chain.push('Applies to: ' + Q.applies_to);
    if (Q.measured_on) chain.push('Measured on: ' + Q.measured_on);
    if (Q.engine) chain.push('Engine: ' + Q.engine);
    if (Q.ground) chain.push('Ground assumption: ' + Q.ground);
    if (Q.precision) chain.push('Precision: ' + Q.precision);
    if (Q.transfer) chain.push('Transfer: ' + Q.transfer);
    if (Q.anchor) chain.push('Anchor shown: ' + Q.anchor);
    if (Q.range_db) chain.push('Published range: ' + Q.range_db.join(' to ') + ' dB');
    var inputs = (Q.inputs || []).map(function (i) {
      return D.tags[i.tag].glyph + ' ' + i.txt + (i.unit ? ' ' + i.unit : '') + ' — ' + i.src;
    });

    parts.push(h('span', { class: 'q-v' }, Q.txt));
    if (Q.unit) parts.push(h('span', { class: 'q-u' }, Q.unit));
    parts.push(h('span', { class: 'q-g', 'aria-hidden': 'true' }, glyph));
    if (wglyph) parts.push(h('span', { class: 'q-g q-g-weak', 'aria-hidden': 'true' }, wglyph));

    var title = D.tags[Q.tag].name + ' ' + glyph + '\n' + Q.src + '\n\n' + Q.note +
      (chain.length ? '\n\n' + chain.join('\n') : '') +
      (inputs.length ? '\n\nComputed from:\n  ' + inputs.join('\n  ') : '') +
      (wglyph ? '\n\nWEAKEST LINK: ' + D.tags[w].name + ' ' + wglyph + ' — ' +
                D.tags[w].meaning : '');

    return h('span', {
      class: 'q tag-' + Q.tag + (wglyph ? ' has-weak' : '') + (extraClass ? ' ' + extraClass : ''),
      tabindex: '0', role: 'button',
      'data-tag': Q.tag, 'data-weak': w, 'data-src': Q.src,
      'data-note': Q.note, 'data-chain': chain.join(' | '),
      'data-inputs': inputs.join(' | '),
      title: title,
      'aria-label': Q.txt + ' ' + (Q.unit || '') + ', ' + D.tags[Q.tag].name + ': ' + Q.src
    }, parts);
  }

  /* ============================================================ sections */

  function headerView(D) {
    return h('header', { class: 'hdr' }, [
      h('div', { class: 'hdr-top' }, [
        h('div', { class: 'hdr-brand' }, [
          h('div', { class: 'hdr-kicker' }, pr('Rev-4 NEC-2 · Three Radiators as Equals', D.sweep_meta.source.src)),
          h('h1', {}, 'Portable HF Antenna — Interactive Designer')
        ]),
        h('button', { type: 'button', id: 'b-theme', class: 'theme-btn',
                      'aria-label': 'Toggle dark or light theme' }, 'Dark / Light')
      ]),
      h('p', { class: 'sub' }, [
        'Compare the ', pr('λ/4 vertical, 5/8 λ vertical, and EFHW', D.sweep_meta.source.src),
        ' across ', pr('80–6 m', D.sweep_meta.source.src),
        ' on one absolute horizon-gain scale. ',
        h('strong', {}, 'Every number carries its provenance on hover or focus.')
      ]),
      h('p', { class: 'creed' }, [
        'One S-unit is ',
        qn(D, M.lift(D.smeter.db_per_s, '6', 'dB')),
        '. Few single changes move the needle a full S-unit — the loading coil ' +
        'and getting radials off the ground are the exceptions — but they stack, and a stack ' +
        'is a power ratio. Careless against considered is up to about ',
        qn(D, M.lift(D.stack.total_db, M.fmt(D.stack.total_db.v, 2), 'dB',
          { inputs: D.stack.parts.map(function (p) {
              return M.lift(p, M.fmt(p.v, 2), 'dB'); }) })),
        ', which is ',
        qn(D, M.lift(D.stack.power_ratio, M.fmt(D.stack.power_ratio.v, 1) + '× the power', '')),
        ': a considered ',
        qn(D, M.q(5, '5', 'W', 'MATH', 'QRP, the case where it matters most',
          'The reference power for the comparison beside it.')),
        ' station performs like a careless ',
        qn(D, M.q(5 * D.stack.power_ratio.v, M.fmt(5 * D.stack.power_ratio.v, 0), 'W',
          'MATH', '5 W × the power ratio beside it',
          'Multiplication on the exported power ratio. Nothing retyped.',
          { inputs: [M.lift(D.stack.power_ratio, M.fmt(D.stack.power_ratio.v, 1) + '×', '')] })),
        ' one.'
      ]),
      h('p', { class: 'legend' }, ['Provenance: '].concat(
        D.tag_order.map(function (k) {
          return h('span', { class: 'lg tag-' + k, title: D.tags[k].meaning,
                             'data-tag': k },
            [h('span', { class: 'q-g' }, D.tags[k].glyph), ' ' + D.tags[k].name]);
        })
      ))
    ]);
  }

  /* ---- headline KPI hero strip ---------------------------------------- */
  function kpiStripView(D, m, cmp) {
    var src = m.scale === 'absolute_dbi' ? D.sweep_meta.source.src : D.radials.n6lf_site.src;
    var S = D.smeter;
    var sQ = m.sReading === null ? m.total
      : M.q(m.sReading, m.sReading > S.s_max
          ? 'S9+' + M.fmt((m.sReading - S.s_max) * S.db_per_s.v, 1) + ' dB'
          : 'S' + M.fmt(m.sReading, 1), '', M.weakest(m.total), m.total.src,
          'S-meter reading from the signal budget TOTAL.', { inputs: [m.total] });

    // Card 2: DX Horizon Gain (sweep) or Relative Antenna Gain (fallback)
    var gainLbl = m.scale === 'absolute_dbi' ? 'DX Horizon Gain (5–20°)' : 'Antenna vs Reference';
    var gainQ = m.scale === 'absolute_dbi' ? (m.rows[1] ? m.rows[1].q : m.total) : (m.effRel || m.total);
    var gainSub = '';
    if (m.scale === 'absolute_dbi' && m.sweepDetails) {
      var regItem = m.sweepDetails.filter(function (x) { return x.label.indexOf('Regional gain') === 0; })[0];
      var wkItem = m.sweepDetails.filter(function (x) { return x.label.indexOf('Weakest direction (DX)') === 0; })[0];
      gainSub = [
        regItem ? [pr('Regional ', src), qn(D, regItem.q)] : '',
        (regItem && wkItem) ? ' · ' : '',
        wkItem ? [pr('Weakest: ', src), qn(D, wkItem.q)] : ''
      ];
    } else {
      gainSub = pr('Same-soil relative chain (N6LF published)', src);
    }

    // Card 3: Build Dimension (whip / coil / EFHW wire)
    var buildLbl = m.radiator === 'efhw' ? 'EFHW Radiating Wire'
                 : (m.radiator === 'five8' ? '5/8 λ Resonant Whip' : 'Resonant Whip');
    var buildQ, buildSub;
    if (m.scale === 'absolute_dbi' && m.sweepDetails) {
      var wItem = m.sweepDetails.filter(function (x) {
        return x.label === 'Resonant whip length' || x.label === 'Wire length';
      })[0];
      var cItem = m.sweepDetails.filter(function (x) { return x.label === 'Loading coil inductance'; })[0];
      buildQ = wItem ? wItem.q : m.quarterWave;
      buildSub = cItem
        ? [pr('Coil needed: ', src), qn(D, cItem.q)]
        : (m.radiator === 'efhw'
            ? pr(m.drawing.geometry + ' · ' + m.drawing.ret, src)
            : pr('Full-size λ/4 — no loading coil', src));
    } else {
      buildQ = M.q(m.controls.whipFt, M.fmt(m.controls.whipFt, 1), 'ft', 'MATH', 'whip slider', 'Selected whip length.');
      buildSub = m.hasCoil && m.coilL ? [pr('Coil: ', m.coilL.src), qn(D, m.coilL)] : pr('No loading coil', src);
    }

    // Card 4: Feedpoint Match & SWR
    var swrQ = m.smith ? m.smith.swr : M.q(null, '—', '', 'NODATA', src, 'No SWR.');
    var swrSub = [
      pr('Feed R ', src), qn(D, m.smith ? m.smith.R : null),
      pr(' · At radio ', src), qn(D, m.swrAtRadio)
    ];

    var sSub = cmp && !cmp.crossBoundary && cmp.total && cmp.total.v !== null
      ? [pr('vs pinned: ', src), qn(D, cmp.total), ' (', qn(D, cmp.totalS), ')']
      : [pr('Budget total ', src), qn(D, m.total)];

    return h('div', { class: 'kpigrid' }, [
      h('div', { class: 'kpi kpi-accent' }, [
        h('div', { class: 'kpi-lbl' }, 'Signal on S-Meter'),
        h('div', { class: 'kpi-val' }, qn(D, sQ)),
        h('div', { class: 'kpi-sub' }, sSub)
      ]),
      h('div', { class: 'kpi kpi-cool' }, [
        h('div', { class: 'kpi-lbl' }, pr(gainLbl, src)),
        h('div', { class: 'kpi-val' }, qn(D, gainQ)),
        h('div', { class: 'kpi-sub' }, gainSub)
      ]),
      h('div', { class: 'kpi kpi-good' }, [
        h('div', { class: 'kpi-lbl' }, pr(buildLbl, src)),
        h('div', { class: 'kpi-val' }, qn(D, buildQ)),
        h('div', { class: 'kpi-sub' }, buildSub)
      ]),
      h('div', { class: 'kpi kpi-warn' }, [
        h('div', { class: 'kpi-lbl' }, 'Feedpoint SWR'),
        h('div', { class: 'kpi-val' }, qn(D, swrQ)),
        h('div', { class: 'kpi-sub' }, swrSub)
      ])
    ]);
  }

  /* ---- mode & validation banner (mandate §3, §7 D6) -------------------- */
  function bannerView(D, m) {
    var src = m.scale === 'absolute_dbi' ? D.sweep_meta.source.src : D.radials.n6lf_site.src;
    var items = [
      h('span', { class: 'mb-scale' }, pr(m.scaleLabel || 'Portable HF Antenna', src)),
      h('span', { class: 'mb-badge' }, pr(m.validationBadge || 'MODELLED (unvalidated)', src))
    ];
    (m.sweepFlags || []).forEach(function (fl) {
      var warn = fl === 'NEAR_RESONANCE' || fl === 'NOT_QUOTABLE' || fl === 'OUTSIDE_SWEEP' || fl === 'NO_DATA';
      items.push(h('span', { class: 'mb-flag' + (warn ? ' flag-warn' : '') }, pr(fl.replace(/_/g, ' '), src)));
    });
    return h('div', { class: 'mode-banner' + (m.scale === 'relative_published' ? ' is-fallback' : '') }, items);
  }

  /* ---- the scale drawing --------------------------------------------- */
  function efhwDrawingView(D, m, pinned) {
    var W = 520, H = 420, GY = 300;
    var d = m.drawing;
    var src = D.sweep_meta.source.src;
    var soilCls = 'soil ' + (m.controls && m.controls.soil === 'poor' ? 'soil-poor'
      : m.controls && m.controls.soil === 'good' ? 'soil-good'
      : m.controls && m.controls.soil === 'mid' ? 'soil-mid' : 'soil-avg');
    var kids = [
      h('defs', {}, h('linearGradient', { id: 'sky-grad', x1: '0', y1: '0', x2: '0', y2: '1' }, [
        h('stop', { offset: '0%', 'stop-color': 'var(--cool)', 'stop-opacity': '0.10' }),
        h('stop', { offset: '100%', 'stop-color': 'var(--dial)', 'stop-opacity': '0.02' })
      ])),
      h('rect', { x: '0', y: '0', width: String(W), height: String(GY), class: 'sky' }),
      h('rect', { x: '0', y: String(GY), width: String(W), height: String(H - GY), class: soilCls }),
      h('line', { x1: '0', y1: String(GY), x2: String(W), y2: String(GY), class: 'groundline' })
    ];
    var g = (d.geometry || '').toLowerCase();
    var fx = 110, fy = GY - 35;       // default feedpoint (5 ft)
    var wirePts;
    if (g.indexOf('vertical') >= 0) {
      fx = 260; fy = GY - 20;
      wirePts = [[fx, fy], [fx, 50]];
      kids.push(h('line', { x1: String(fx - 4), y1: String(GY), x2: String(fx - 4), y2: '44', class: 'live mast' }));
    } else if (g.indexOf('horizontal') >= 0) {
      var hy = g.indexOf('25 ft') >= 0 ? 110 : 210;
      fx = 100; fy = hy;
      wirePts = [[fx, fy], [420, fy]];
      kids.push(h('line', { x1: String(fx), y1: String(GY), x2: String(fx), y2: String(fy), class: 'live mast' }));
      kids.push(h('line', { x1: '420', y1: String(GY), x2: '420', y2: String(fy), class: 'live mast' }));
    } else if (g.indexOf('inverted-v') >= 0) {
      fx = 90; fy = GY - 35;
      wirePts = [[fx, fy], [260, 70], [430, GY - 25]];
      kids.push(h('line', { x1: '260', y1: String(GY), x2: '260', y2: '66', class: 'live mast' }));
    } else if (g.indexOf('inverted-l') >= 0) {
      fx = 140; fy = GY - 35;
      var endY = g.indexOf('droop') >= 0 ? 185 : 85;
      wirePts = [[fx, fy], [fx, 85], [410, endY]];
      kids.push(h('line', { x1: String(fx), y1: String(GY), x2: String(fx), y2: '80', class: 'live mast' }));
    } else if (g.indexOf('feed-high') >= 0) {
      fx = 140; fy = 85;
      wirePts = [[fx, fy], [420, GY - 35]];
      kids.push(h('line', { x1: String(fx), y1: String(GY), x2: String(fx), y2: '80', class: 'live mast' }));
    } else {
      // sloper feed-low
      fx = 110; fy = GY - 35;
      wirePts = [[fx, fy], [410, 75]];
      kids.push(h('line', { x1: '410', y1: String(GY), x2: '410', y2: '70', class: 'live mast' }));
    }
    var pd = wirePts.map(function (pt, idx) { return (idx ? 'L ' : 'M ') + pt[0] + ' ' + pt[1]; }).join(' ');
    kids.push(h('path', { d: pd, class: 'live efhw-wire' }));
    // Counterpoise wire (R1, R2, R3)
    if (d.ret === 'R1' || d.ret === 'R2' || d.ret === 'R3') {
      var cpPath = d.cpRoute === 'hang'
        ? 'M ' + fx + ' ' + fy + ' L ' + (fx - 12) + ' ' + Math.min(GY - 6, fy + 70)
        : 'M ' + fx + ' ' + fy + ' L ' + (fx - 15) + ' ' + (GY - 3) + ' L ' + Math.max(20, fx - 85) + ' ' + (GY - 3);
      kids.push(h('path', { d: cpPath, class: 'live efhw-cp' }));
    }
    // Coax run toward radio on left/bottom
    var rx = Math.max(30, fx - 70), ry = GY - 6;
    kids.push(h('path', { d: 'M ' + fx + ' ' + fy + ' L ' + fx + ' ' + (GY - 6) + ' L ' + rx + ' ' + ry,
                          class: 'live efhw-coax', fill: 'none' }));
    // Choke marker (R1/R5 at feed; R2/R6 down coax)
    if (d.hasChoke) {
      var cx = (d.ret === 'R2' || d.ret === 'R6') ? Math.round((fx + rx) / 2) : fx;
      var cy = (d.ret === 'R2' || d.ret === 'R6') ? (GY - 6) : Math.min(GY - 12, fy + 16);
      kids.push(h('circle', { cx: String(cx), cy: String(cy), r: '5', class: 'live efhw-choke' }));
    }
    // Transformer box at feedpoint
    kids.push(h('rect', { x: String(fx - 6), y: String(fy - 6), width: '12', height: '12', class: 'live efhw-box' }));

    return h('div', { class: 'panel viz' }, [
      h('h2', {}, 'EFHW layout'),
      h('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'draw',
                 role: 'img', 'aria-label': 'schematic drawing of the EFHW antenna' }, kids),
      h('div', { class: 'drawkey' }, [
        h('div', {}, [pr('Wire: ' + d.geometry + ' (', src),
          qn(D, M.q(d.wireFt, M.fmt(d.wireFt, 1), 'ft', 'MODELLED', src, 'EFHW wire length.')), ')']),
        h('div', {}, [pr('Return: ' + d.ret + (d.hasChoke ? ' (choke shown in amber)' : ' (no choke)') +
          ' · Coax ', src),
          qn(D, M.q(d.coaxFt, M.fmt(d.coaxFt, 0), 'ft', 'MATH', 'selected EFHW coax length', 'Modelled coax length.'))]),
        pinned ? h('div', { class: 'ghostkey' }, 'Pinned configuration active in budget and S-meter') : ''
      ])
    ]);
  }

  function drawingView(D, m, pinned) {
    if (m.drawing && m.drawing.kind === 'efhw') return efhwDrawingView(D, m, pinned);
    /* GY is the HORIZON, not the bottom of the picture: in a three-quarter view
     * the near half of the radial fan sits in front of it, drawn over the soil
     * band, which is what the ground plane receding toward you looks like.
     * Clamping the near radials onto the horizon instead would make an elevated
     * fan read as though it were lying on the ground. */
    var W = 520, H = 420, GY = 300, CX = W / 2;
    var d = m.drawing;
    /* The vertical extent above the ground line is riser + radial height + whip.
     * Leaving heightIn out of the scale while baseY subtracts it let the whip run
     * off the top of the viewBox (whip 20 ft on a 96 in stand clipped the tip), and
     * .draw does not set overflow:visible, so it was cut off rather than spilling. */
    function stackFt(dd) { return dd.riserFt + dd.heightIn / 12 + dd.whipFt; }
    /* The pinned ghost is drawn at the SAME scale, so the scale must fit both:
     * a taller pinned antenna used to run off the top of the viewBox. */
    var pd = pinned ? pinned.drawing : d;
    var maxFt = Math.max(stackFt(d), stackFt(pd), d.radialFt, pd.radialFt, 20) * 1.12;
    var s = (GY - 40) / maxFt;                       /* px per foot, vertical */
    /* radials fan BOTH ways from the mast, so the horizontal scale has to fit
     * the longer radial inside HALF the drawing, not all of it */
    var hs = Math.min(s, (CX - 24) / (Math.max(d.radialFt, pd.radialFt) || 1));

    function ln(x1, y1, x2, y2, cls, extra) {
      var o = { x1: x1.toFixed(1), y1: y1.toFixed(1), x2: x2.toFixed(1), y2: y2.toFixed(1),
                class: cls };
      if (extra) Object.keys(extra).forEach(function (k) { o[k] = extra[k]; });
      return h('line', o);
    }

    function antenna(dd, cls) {
      var g = [];
      var baseY = GY - dd.riserFt * s - (dd.heightIn / 12) * s;
      var topY = baseY - dd.whipFt * s;
      g.push(ln(CX, GY, CX, baseY, cls + ' mast'));
      g.push(ln(CX, baseY, CX, topY, cls + ' whip'));
      if (dd.coilAt !== null && dd.coilAt !== undefined) {
        var cy = baseY - dd.whipFt * s * dd.coilAt;
        for (var k = 0; k < 5; k++) {
          g.push(h('circle', { cx: CX, cy: (cy - k * 5).toFixed(1), r: '5',
                               class: cls + ' coil' }));
        }
      }
      if (dd.tophat) {
        g.push(ln(CX - 26, topY, CX + 26, topY, cls + ' hat'));
        g.push(ln(CX - 20, topY - 6, CX + 20, topY - 6, cls + ' hat'));
      }
      /* Radials, drawn as a fan in three-quarter view rather than edge-on.
       * A flat ground plane seen from the side collapses to a single line, which
       * is exactly the picture that makes people think one radial is much like
       * four. Projecting the azimuth circle with a vertical squash costs nothing
       * and makes the count, and the symmetry, visible. */
      var PROJ = 0.26;                       /* how far the plane is tilted */
      var rise = dd.slope === 'raised' ? dd.radialFt * hs * 0.10
               : dd.slope === 'droop' ? -dd.radialFt * hs * 0.06 : 0;
      var n = Math.min(dd.radials, 24);
      var L = dd.radialFt * hs;
      for (var i = 0; i < n; i++) {
        /* start the fan a little off-axis so no radial hides behind the mast;
         * pair90 puts the two radials 90 degrees apart instead of opposite. */
        var th = (n === 2 && dd.layout === 'pair90')
          ? (Math.PI / 4 + i * Math.PI / 2)
          : ((i / n) * 2 * Math.PI + Math.PI / (n > 2 ? n : 4));
        var ex = CX + Math.cos(th) * L;
        var ey = baseY - Math.sin(th) * L * PROJ - rise;
        if (dd.slope === 'gullwing45') {
          /* steep rise at the base, then flat: two segments, not one */
          var kx = CX + Math.cos(th) * L * 0.12;
          var ky = baseY - Math.sin(th) * L * 0.12 * PROJ - rise;
          g.push(ln(CX, baseY, kx, ky, cls + ' radial'));
          g.push(ln(kx, ky, ex, ey, cls + ' radial'));
        } else {
          g.push(ln(CX, baseY, ex, ey, cls + ' radial'));
        }
        /* a tip dot: the tip is the voltage maximum and the end that bites */
        g.push(h('circle', { cx: ex.toFixed(1), cy: ey.toFixed(1), r: '2.4',
                             class: cls + ' tip' }));
      }
      /* the feedpoint, where the whip meets the radials */
      g.push(h('circle', { cx: String(CX), cy: baseY.toFixed(1), r: '3.6',
                           class: cls + ' feed' }));
      if (dd.riserFt > 0) g.push(ln(CX - 8, GY - dd.riserFt * s, CX + 8,
                                    GY - dd.riserFt * s, cls + ' riser'));
      return g;
    }

    var soilCls = 'soil ' + (m.controls && m.controls.soil === 'poor' ? 'soil-poor'
      : m.controls && m.controls.soil === 'good' ? 'soil-good'
      : m.controls && m.controls.soil === 'mid' ? 'soil-mid' : 'soil-avg');
    var kids = [
      h('defs', {}, h('linearGradient', { id: 'sky-grad', x1: '0', y1: '0', x2: '0', y2: '1' }, [
        h('stop', { offset: '0%', 'stop-color': 'var(--cool)', 'stop-opacity': '0.10' }),
        h('stop', { offset: '100%', 'stop-color': 'var(--dial)', 'stop-opacity': '0.02' })
      ])),
      h('rect', { x: '0', y: '0', width: String(W), height: String(GY), class: 'sky' })
    ];
    /* subtle horizontal elevation reference lines every 10 ft */
    [10, 20, 30].forEach(function (ft) {
      var yy = GY - ft * s;
      if (yy > 18) kids.push(ln(16, yy, W - 16, yy, 'gridline'));
    });
    /* ground */
    kids.push(h('rect', { x: '0', y: String(GY), width: String(W), height: String(H - GY),
                          class: soilCls }));
    kids.push(ln(0, GY, W, GY, 'groundline'));
    /* Quarter-wave marker, measured from the FEEDPOINT and not from the ground
     * line. The whip starts at baseY, which sits riser + radial-height above the
     * soil; measuring the quarter wave from GY put the mark that far low, so in
     * the default view (48 in radials) a whip two inches over a quarter wave was
     * drawn towering about four feet above the mark. */
    var qy = GY - d.riserFt * s - (d.heightIn / 12) * s - d.quarterWaveFt * s;
    if (qy > 8) {
      kids.push(ln(20, qy, W - 20, qy, 'qwmark'));
    }
    var canGhost = pinned && (!pinned.drawing || pinned.drawing.kind !== 'efhw') &&
                   (!pinned.scale || !m.scale || pinned.scale === m.scale);
    if (canGhost) kids = kids.concat(antenna(pinned.drawing, 'ghost'));
    kids = kids.concat(antenna(d, 'live'));

    return h('div', { class: 'panel viz' }, [
      h('h2', {}, 'To scale'),
      h('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'draw',
                 role: 'img', 'aria-label': 'scale drawing of the antenna' }, kids),
      h('div', { class: 'drawkey' }, [
        h('div', {}, ['whip ', qn(D, M.q(d.whipFt, M.fmt(d.whipFt, 1), 'ft', 'MATH',
          'the slider position', 'What you set. Everything else follows from it.')),
          ' = ', qn(D, m.elec)]),
        h('div', {}, [pr('λ/4 ', m.quarterWave.src), qn(D, m.quarterWave),
          pr(' · resonant (NEC) ', m.necResonant.src), qn(D, m.necResonant)]),
        h('div', {}, [
          qn(D, M.q(d.radials, String(d.radials), d.radials === 1 ? 'radial' : 'radials',
            'MATH', 'the count you selected',
            'A choice, not a measurement. Whether anybody MEASURED this count is what the ' +
            'budget\'s ground rows tell you.')), ' ',
          qn(D, M.q(d.radialFt, M.fmt(d.radialFt, 1), 'ft', 'MATH', 'the radial you selected',
            'A physical length. Compare it against 984/f for this band before you deploy.')),
          d.heightIn > 0 ? ' at ' : ' on the ground',
          d.heightIn > 0 ? qn(D, M.q(d.heightIn, M.fmt(d.heightIn, 0), 'in', 'MATH',
            'the height slider', 'What you set. N6LF measured four radials at 0, 6, 12 and 48 in ' +
            'at 7.2 MHz (Fig 17); the page reads that series in wavelengths.')) : '']),
        pinned ? h('div', { class: 'ghostkey' }, 'faint outline = pinned configuration') : ''
      ])
    ]);
  }

  /* ---- markers on the whip slider track (spec 5.2) --------------------- */
  /* The two lengths that matter for the selected band, shown WHERE the slider
   * is, so "collapse it" is a place on the track rather than an instruction in
   * a paragraph. lambda/4 is 246/f, the free-space quarter wave: where the whip
   * lands over flat ELEVATED radials (NEC over real soil, reference doc 3.1 and
   * 6.13). The NEC point is over PERFECT ground -- a car body or dense radial
   * field -- and lands about 4% shorter, near the old 234/f rule.
   *
   * Because they are ~1% apart, on every band they can both reach they land
   * within a few pixels of each other. Two ticks 3 px apart, with one label's
   * leader line ruled through the other's digits, is not a picture of anything.
   * Under MERGE_PCT they become ONE marker carrying both values -- which is
   * also the honest reading: on 20 m these are the same place on the track. */
  var WHIP_MIN = 4, WHIP_MAX = 25, MERGE_PCT = 6;
  function whipMarksView(D, m) {
    function pct(ft) {
      return Math.max(0, Math.min(100,
        (ft - WHIP_MIN) / (WHIP_MAX - WHIP_MIN) * 100));
    }
    var marks = [];
    if (m.quarterWave.v >= WHIP_MIN && m.quarterWave.v <= WHIP_MAX) {
      marks.push({ q: m.quarterWave, cls: 'mk-qw', label: 'λ/4' });
    }
    if (m.necResonant.v !== null &&
        m.necResonant.v >= WHIP_MIN && m.necResonant.v <= WHIP_MAX) {
      marks.push({ q: m.necResonant, cls: 'mk-res', label: 'perfect gnd' });
    }
    if (!marks.length) {
      return h('div', { class: 'marks-in' },
        pr('a quarter wave on ' + m.band.label + ' is ' + M.fmt(m.quarterWave.v, 1) +
           ' ft — off the end of this slider, which is why this band needs loading',
           m.quarterWave.src));
    }
    /* Close enough to collide? Draw one tick and both readings beside it. The
     * class list still carries mk-qw so the DOM audit's "is this band marked"
     * test reads the merged marker exactly as it reads a lone one. */
    if (marks.length === 2 &&
        Math.abs(pct(marks[0].q.v) - pct(marks[1].q.v)) < MERGE_PCT) {
      var mid = (pct(marks[0].q.v) + pct(marks[1].q.v)) / 2;
      /* The tick stays on the track at the shared position; the reading goes on
       * its own full-width line beneath it. An absolutely positioned nowrap
       * label centred at 79% of the track would hang off the right edge at
       * 360 px, and nothing above .marks clips. */
      return h('div', { class: 'marks-in' },
        [h('span', { class: 'mk mk-qw mk-merged',
                     style: 'left:' + mid.toFixed(2) + '%' },
            h('i', { class: 'mk-t', 'aria-hidden': 'true' }, '')),
         h('span', { class: 'mk-both' },
           [pr(marks[0].label + ' ', marks[0].q.src), qn(D, marks[0].q),
            pr(' · ' + marks[1].label + ' ', marks[1].q.src), qn(D, marks[1].q)])]);
    }

    return h('div', { class: 'marks-in' }, marks.map(function (mk) {
      return h('span', { class: 'mk ' + mk.cls,
                         style: 'left:' + pct(mk.q.v).toFixed(2) + '%' },
        [h('i', { class: 'mk-t', 'aria-hidden': 'true' }, ''),
         h('span', { class: 'mk-l' }, [pr(mk.label + ' ', mk.q.src), qn(D, mk.q)])]);
    }));
  }

  /* ---- markers on the radial-height track ------------------------------
   * The advice is an OUTPUT drawn on the control, not a value you can select.
   * Selecting "recommended" would mean the tool ships pre-loaded with its own
   * answer. These update with the band, because 0.004 lambda is 1.05 ft on
   * 80 m and 1.7 INCHES on 10 m.
   *
   * Note the last two disagree with each other on purpose: performance is
   * satisfied by six inches, safety wants eight feet. Showing one and hiding
   * the other would be dishonest either way. */
  /* EACH MARK CARRIES ITS OWN SOURCE AND AN HONEST TAG (review D-29). The old
   * marks rendered G6XN's statement and an unpublished "knee" as MEASURED under
   * N6LF's 2012 citation. Now: the knee and the reference height are N6LF's own
   * measured points (Fig 17 at 6 in, Table 4 at 48 in, both at 7.2 MHz) carried
   * to this band in wavelengths, which is arithmetic on them (DERIVED); G6XN's
   * 4 ft at 14 MHz is his statement, carried the same way; the safety height is
   * ARRL's. */
  function heightMarksView(D, m) {
    var HMAX = 96;                                    /* the slider's range, inches */
    var lamFt = m.band.wavelength_ft.v;
    var lam72 = 984.0 / 7.2, lam14 = 984.0 / 14.0;
    function inches(lam) { return lam * lamFt * 12; }
    var f17 = D.radials.heights_in['6'], t4 = D.ground.measured_height_in, g6 = D.radials.g6xn_height;
    var marks = [
      [inches(6 / 12 / lam72), 'knee', 'N6LF Fig 17: 5.0 of 5.9 dB is bought by here',
       'DERIVED', f17.src],
      [inches(48 / 12 / lam72), 'ref', 'N6LF\'s reference height (48 in at 7.2 MHz)',
       'DERIVED', t4.src],
      [inches(4 / lam14), 'clear', 'G6XN: loss "virtually zero" above 4 ft at 14 MHz',
       'DERIVED', g6.src],
      [96, 'safe', 'ARRL: above head height, for tip voltage', 'STANDARD',
       'ARRL Antenna Book Vol 1, §3.2.4 Elevated Ground Systems: "well above head-height, 8 feet or more"']
    ].filter(function (mk) { return mk[0] >= 1 && mk[0] <= HMAX; });
    if (!marks.length) {
      return h('div', { class: 'marks-in' },
        pr('every published height marker is off the end of this slider on ' +
           m.band.label, f17.src));
    }
    return h('div', { class: 'marks-in' },
      [h('span', { class: 'mk-both' }, marks.reduce(function (acc, mk, i) {
        return acc.concat([
          i ? ' · ' : '',
          pr(mk[2] + ' ', mk[4]),
          qn(D, M.q(mk[0], M.fmt(mk[0], 0), 'in', mk[3], mk[4],
            mk[3] === 'STANDARD' ? mk[2]
              : mk[2] + ', carried to ' + m.band.label + ' as the same height in wavelengths.',
            {}))]);
      }, []))]);
  }

  /* ---- the signal budget: THE CHAIN the needle reads ------------------- */
  function budgetView(D, m, cmp) {
    var head = [h('th', {}, 'Signal budget'), h('th', { class: 'num' }, 'this')];
    if (cmp) { head.push(h('th', { class: 'num' }, 'pinned'));
               head.push(h('th', { class: 'num' }, 'Δ')); }

    function deltaQ(d, a, b, what) {
      if (d === null) {
        return M.q(null, '—', 'dB', 'NODATA', 'difference', 'One side has no reading.', {});
      }
      return M.q(d, M.sgn(d, 2), 'dB',
        M.weakest(a) === 'NODATA' || M.weakest(b) === 'NODATA' ? 'NODATA' : M.weakest(a),
        'difference between the pinned ' + what + ' and this one',
        'A difference between two figures from the same chain. If either side is △, so is this.',
        { inputs: [a, b] });
    }
    var body = m.rows.map(function (r, i) {
      var cells = [
        h('td', { class: 'rl' }, [pr(r.label, r.q.src),
          r.ref ? h('span', { class: 'ref' }, pr(r.ref, r.q.src)) : '']),
        h('td', { class: 'num' }, qn(D, r.q))
      ];
      var changed = false;
      if (cmp) {
        var cr = cmp.rows[i];
        changed = cr.changed;
        cells.push(h('td', { class: 'num was' }, qn(D, cr.was)));
        cells.push(h('td', { class: 'num delta' }, qn(D, deltaQ(cr.delta, cr.now, cr.was, 'row'))));
      }
      /* row-geom on the ground row is an alias kept so the 2026-10-04 review's own
       * repro script (docs/audit/scripts/designer-review/smeter_repro.py) runs
       * unmodified against this build: it is the one ground term that replaced the
       * old geometry, count and length rows. */
      return h('tr', { class: 'row-' + r.key + (r.key === 'ground' ? ' row-geom' : '') +
                              (changed ? ' changed' : '') }, cells);
    });

    var tot = [h('td', { class: 'rl' }, 'TOTAL — the needle'), h('td', { class: 'num' }, qn(D, m.total))];
    if (cmp) {
      tot.push(h('td', { class: 'num was' }, qn(D, cmp.pinnedTotal)));
      tot.push(h('td', { class: 'num delta' }, qn(D, cmp.total)));
    }
    var totS = [h('td', { class: 'rl' }, 'in S-units'),
                h('td', { class: 'num' }, qn(D, m.totalS))];
    if (cmp) { totS.push(h('td', { class: 'num was' }, qn(D, cmp.pinnedTotalS)));
               totS.push(h('td', { class: 'num delta' }, qn(D, cmp.totalS))); }

    var parts = m.groundParts.length > 1
      ? h('ul', { class: 'gparts' }, m.groundParts.map(function (p) {
          return h('li', {}, [pr(p.label + ' ', p.q.src), qn(D, p.q)]);
        }))
      : null;

    return h('div', { class: 'panel budget' }, [
      h('h2', {}, 'Signal budget'),
      (cmp && cmp.crossBoundary)
        ? h('p', { class: 'cross-note' }, pr(
            'Not comparable across the boundary (mandate §3): one configuration uses the rev-4 NEC-2 ' +
            'absolute dBi scale and the other uses the published N6LF relative scale.',
            'docs/project-mandate.md §3'))
        : null,
      h('div', { class: 'tw' }, h('table', { class: 'bt' }, [
        h('thead', {}, h('tr', {}, head)),
        h('tbody', {}, body),
        h('tfoot', {}, [h('tr', { class: 'tot' }, tot), h('tr', { class: 'tots' }, totS)])
      ])),
      parts ? h('div', { class: 'fine' }, [h('strong', {}, 'The ground row, broken down: '), parts])
            : null,
      m.scale === 'absolute_dbi'
        ? h('p', { class: 'fine' }, pr(
            'Absolute DX (5–20° elevation, azimuth mean) horizon gain from rev-4 PyNEC / NEC-2 sweeps, ' +
            'relative to 100 W into 0 dBi (S9). Comparable across all three radiators, all 10 bands, ' +
            'and poor through good soil.', D.sweep_meta.source.src))
        : h('p', { class: 'fine' }, [
            'One declared chain, against a stated reference station; the TOTAL is exactly what the ',
            'needle shows. Each row is a step evaluated after the one above it, so they add. The ',
            h('strong', {}, 'ground'), ' row is RELATIVE, from published measurements and ',
            pr('Severns\' NEC-4 modelling', D.radials.count_elevated_ga['4'].src), '; the ',
            h('strong', {}, 'radiator'), ' and ', h('strong', {}, 'coil'),
            ' rows rest on an ASSUMED reference ground loss, chosen below the ground controls and ',
            'tagged ◇.'
          ])
    ]);
  }

  /* ---- the antenna itself --------------------------------------------- */
  function sweepPhysicsView(D, m) {
    var src = D.sweep_meta.source.src;
    var kvKids = [];
    (m.sweepDetails || []).forEach(function (it) {
      kvKids.push(h('dt', {}, pr(it.label, it.q.src || src)));
      kvKids.push(h('dd', {}, qn(D, it.q)));
    });
    var impEl = null;
    if (m.efhwImp && m.efhwImp.f_mhz && m.efhwImp.f_mhz.length) {
      var imp = m.efhwImp;
      var impSrc = 'tools/efhw_imp_table.py';
      // Show 5 evenly spaced points across the 11-point in-band frequency sweep
      var idxs = [0, 2, 5, 8, imp.f_mhz.length - 1];
      var fRows = idxs.map(function (ix) {
        var f = imp.f_mhz[ix], sw = imp.swr[ix];
        return h('tr', {}, [
          h('td', {}, qn(D, M.q(f, M.fmt(f, 3), 'MHz', 'STANDARD', impSrc, 'In-band sweep frequency.'))),
          h('td', {}, qn(D, sw !== null && isFinite(sw)
            ? M.q(sw, M.fmt(sw, 2) + ':1', '', 'MODELLED', impSrc, 'Predicted SWR at selected unun ratio.')
            : M.q(null, '—', '', 'NODATA', impSrc, 'Unavailable.')))
        ]);
      });
      impEl = h('div', { class: 'imp-wrap' }, [
        h('h2', {}, pr('In-band SWR (' + imp.soil + ' soil)', impSrc)),
        h('div', { class: 'tw' }, h('table', { class: 'imp-tbl' }, [
          h('thead', {}, h('tr', {}, [h('th', {}, 'Frequency'), h('th', {}, 'SWR (after unun)')])),
          h('tbody', {}, fRows)
        ]))
      ]);
    }
    return h('div', { class: 'panel phys' }, [
      h('h2', {}, 'The antenna itself'),
      h('dl', { class: 'kv' }, kvKids),
      impEl,
      h('p', { class: 'fine' }, pr(
        'Every antenna figure above comes from the rev-4 PyNEC / NEC-2 Sommerfeld-Norton sweep ' +
        'tables (no published-anchor transfer). Hover or focus any value to inspect its provenance.',
        src))
    ]);
  }

  function physicsView(D, m) {
    if (m.scale === 'absolute_dbi') return sweepPhysicsView(D, m);
    return h('div', { class: 'panel phys' }, [
      h('h2', {}, 'The antenna itself'),
      h('dl', { class: 'kv' }, [
        h('dt', {}, 'R_rad, over perfect ground'), h('dd', {}, qn(D, m.rrad)),
        h('dt', {}, 'R_rad, reference whip'), h('dd', {}, qn(D, m.rRefRadiator)),
        h('dt', {}, 'R_ground, reference (assumed)'), h('dd', {}, qn(D, m.rgAssumed)),
        h('dt', {}, 'R_ground, this system'), h('dd', {}, qn(D, m.rgSel)),
        h('dt', {}, 'R_coil'), h('dd', {}, qn(D, m.rCoil))
      ].concat(m.hasCoil ? [
        h('dt', {}, 'Coil'), h('dd', {}, [pr(m.coil.label + ': ', m.coilRange.src), qn(D, m.coilRange), ', Q ',
                                          qn(D, m.coilQ)]),
        h('dt', {}, 'Coil needed'), h('dd', {}, [qn(D, m.coilXL), ' ', qn(D, m.coilL)])
      ] : []).concat([
        h('dt', {}, pr('NEC-2 R, perfect ground', m.necR.src)), h('dd', {}, qn(D, m.necR)),
        h('dt', {}, pr('NEC-2 X, perfect ground', m.necX.src)), h('dd', {}, qn(D, m.necX)),
        h('dt', {}, 'Against the reference antenna'), h('dd', {}, qn(D, m.effRel)),
        h('dt', {}, 'Efficiency (illustrative)'),
        h('dd', {}, [qn(D, m.effPct), m.effBand ? ' ' : '', m.effBand ? qn(D, m.effBand) : '']),
        h('dt', {}, 'Radial length'), h('dd', {}, qn(D, m.radialLambda)),
        h('dt', {}, 'Impedance from'), h('dd', {}, qn(D, m.impSourceRow)),
        h('dt', {}, 'SWR at the antenna'), h('dd', {}, qn(D, m.smith.swr)),
        h('dt', {}, 'SWR read at the radio'), h('dd', {}, qn(D, m.swrAtRadio)),
        h('dt', {}, 'Radiated'), h('dd', {}, qn(D, m.powerRadiated)),
        h('dt', {}, 'Radial tip'), h('dd', {}, qn(D, m.tipVolts))
      ])),
      m.gridNearest.length || m.impSource === 'lumped'
        ? h('p', { class: 'nearest' }, pr(m.impSource === 'lumped'
            ? 'NEC grid refused: ' + m.gridWhy + '. SWR is a lumped estimate.'
            : 'Nearest modelled point — ' + m.gridNearest.join('; ') + '.',
            D.necgrid.available.src))
        : null,
      h('p', { class: 'fine' }, [
        pr('Two different models sit in this panel, and they must not be subtracted. R_rad is ' +
           'NEC-2 over PERFECT ground; the feed-point R behind the SWR is NEC-2 over YOUR soil ' +
           'with elevated radials (its R validated against N6LF\'s full-size vertical, not ' +
           'against this whip), or a labelled lumped ' +
           'estimate where that grid does not reach. Their difference is not ground loss ' +
           '(recurring mistake #2). ', 'docs/recurring-mistakes.md #2; ' +
           D.necgrid.available.src),
        'Ground loss here is the measured RELATIVE ground row moved into ohms from an ASSUMED ',
        'reference loss, so the efficiency percentage is illustrative and is shown with the ',
        'span its assumption allows. The two SWR rows differ because a lossy feedline attenuates ',
        'the reflected wave twice: the radio sees a better match than the antenna has.'
      ])
    ]);
  }

  /* ---- measured alternatives ------------------------------------------
   * Things the sources actually measured that the page never showed. Not
   * controls -- context, so a reader learns that one ground stake beat four
   * long radials on good soil, and that a blocked half-fan is survivable. */
  function alternativesView(D, m) {
    if (!m.alternatives || !m.alternatives.length) return null;
    return h('div', { class: 'panel alts' }, [
      h('h2', {}, 'Measured alternatives'),
      h('dl', { class: 'kv' }, m.alternatives.reduce(function (acc, a) {
        return acc.concat([h('dt', {}, a.label), h('dd', {}, qn(D, a.q))]);
      }, [])),
      h('div', {}, m.alternatives.map(function (a) {
        return h('p', { class: 'fine' }, pr(a.note, a.q.src));
      }))
    ]);
  }

  /* ---- where the power goes: one bar, three fates ---------------------
   * Drawn in proportion to actual watts. The heat segment now includes the
   * coax (and the tuner), as its label always said (review D-18). */
  function powerBarView(D, m) {
    if (m.powerHeat.v === null) {
      return h('div', { class: 'panel pbar' }, [h('h2', {}, 'Where the power goes'),
        h('p', { class: 'fine' }, [qn(D, m.powerHeat), ' ',
          pr(m.powerHeat.note, m.powerHeat.src)])]);
    }
    var P = m.powerHeat.v + m.powerRefl.v + m.powerOut.v;
    if (!(P > 0)) return null;
    var seg = m.scale === 'absolute_dbi'
      ? [
          ['out',  m.powerOut,  'radiated to the sky (upper hemisphere, NEC-2)'],
          ['heat', m.powerHeat, 'heat in soil, conductors, choke, coil/unun, coax and tuner']
        ]
      : [
          ['out',  m.powerOut,  'reaches the ionosphere'],
          ['refl', m.powerRefl, 'lost reflecting off the ground — not fixable'],
          ['heat', m.powerHeat, 'heat in the ground system, coil, coax and tuner — fixable']
        ];
    return h('div', { class: 'panel pbar' }, [
      h('h2', {}, 'Where the power goes'),
      h('div', { class: 'bar', role: 'img', 'aria-label': 'proportional power budget' },
        seg.map(function (s2) {
          return h('span', { class: 'seg seg-' + s2[0],
                             style: 'width:' + (100 * s2[1].v / P).toFixed(2) + '%',
                             title: s2[2] });
        })),
      h('dl', { class: 'kv barkey' }, seg.reduce(function (acc, s2) {
        return acc.concat([h('dt', { class: 'k-' + s2[0] }, pr(s2[2], s2[1].src)), h('dd', {}, qn(D, s2[1]))]);
      }, []).concat([
        h('dt', { class: 'k-sub' }, '… of which ground system and coil'),
        h('dd', {}, qn(D, m.powerHeatAnt)),
        h('dt', { class: 'k-sub' }, '… of which coax and tuner'), h('dd', {}, qn(D, m.powerCoax))
      ])),
      h('p', { class: 'fine' }, m.scale === 'absolute_dbi'
        ? pr('From AGT-corrected NEC-2 sky radiation efficiency over your selected soil, after ' +
             'feedline, tuner, and coil/transformer losses.', D.sweep_meta.source.src)
        : ['Radiated power is the top two bars together. ',
           pr('Severns counts only power reaching the ionosphere as radiated; ' +
              'ground-wave power he counts as a loss', D.reflection.explain.src),
           '. The watts in the antenna rest on the ASSUMED reference ground loss; read the ' +
           'movement as real and the absolute split as illustrative.'])
    ]);
  }

  /* ---- S-meter, geometry lifted from diagrams/gen/gen_d16.py ----------
   * THE NEEDLE IS THE CHAIN'S TOTAL, against a reference station that reads
   * S9 (review D-01). The over-S9 arc is reachable (1000 W reads S9+10), the
   * pinned needle is drawn ON TOP, dashed, so a sub-dB difference is visible
   * (D-33), and an antenna the station cannot match greys the needle and parks
   * it, rather than showing a number that means nothing. */
  function smeterView(D, m, pinned) {
    var S = D.smeter, W = 460, H = 250, CX = 230, CY = 205, RO = 160, RI = 112;
    var REFS = S.reference.s_units.v;
    function pt(fr, r) {
      var ang = (S.a0 + (S.a1 - S.a0) * fr) * Math.PI / 180;
      return [CX + r * Math.cos(ang), CY - r * Math.sin(ang)];
    }
    function fracOfS(s) { return (s - S.s_min) / (S.s_max - S.s_min) * S.s9_frac; }
    /* a reading in S-units (9 = S9) to an arc fraction, over-S9 included */
    function fracOfReading(sv) {
      if (sv <= S.s_max) return fracOfS(Math.max(S.s_min, sv));
      var over = (sv - S.s_max) * S.db_per_s.v;
      return S.s9_frac + Math.min(1, over / S.over) * (1 - S.s9_frac);
    }
    var kids = [];
    kids.push(h('rect', { x: '8', y: '8', width: String(W - 16), height: String(H - 16), rx: '12', class: 'bezel' }));
    var a0 = pt(0, RO), a1 = pt(1, RO), b1 = pt(1, RI), b0 = pt(0, RI);
    kids.push(h('path', { class: 'dial',
      d: 'M ' + a0[0].toFixed(1) + ' ' + a0[1].toFixed(1) + ' A ' + RO + ' ' + RO +
         ' 0 0 1 ' + a1[0].toFixed(1) + ' ' + a1[1].toFixed(1) +
         ' L ' + b1[0].toFixed(1) + ' ' + b1[1].toFixed(1) + ' A ' + RI + ' ' + RI +
         ' 0 0 0 ' + b0[0].toFixed(1) + ' ' + b0[1].toFixed(1) + ' Z' }));
    /* subtle S1..S9 and over-S9 color bands inside the dial */
    var rm = (RO + RI) / 2, pStart = pt(0, rm), pS9 = pt(S.s9_frac, rm), pEnd = pt(1, rm);
    kids.push(h('path', { class: 'arc-s',
      d: 'M ' + pStart[0].toFixed(1) + ' ' + pStart[1].toFixed(1) + ' A ' + rm + ' ' + rm +
         ' 0 0 1 ' + pS9[0].toFixed(1) + ' ' + pS9[1].toFixed(1) }));
    kids.push(h('path', { class: 'arc-over',
      d: 'M ' + pS9[0].toFixed(1) + ' ' + pS9[1].toFixed(1) + ' A ' + rm + ' ' + rm +
         ' 0 0 1 ' + pEnd[0].toFixed(1) + ' ' + pEnd[1].toFixed(1) }));
    for (var s = S.s_min; s <= S.s_max; s++) {
      var fr = fracOfS(s), p0 = pt(fr, RI), p1 = pt(fr, RO);
      var major = (s % 2 === 1) || s === S.s_max;
      kids.push(h('line', { x1: p0[0].toFixed(1), y1: p0[1].toFixed(1),
                            x2: p1[0].toFixed(1), y2: p1[1].toFixed(1),
                            class: major ? 'tick maj' : 'tick' }));
      if (major) {
        var tp = pt(fr, RO + 16);
        kids.push(h('text', { x: tp[0].toFixed(1), y: (tp[1] + 5).toFixed(1),
                              class: 'stick', 'text-anchor': 'middle',
                              'data-tag': 'STANDARD', 'data-src': S.db_per_s.src,
                              'data-note': 'S' + s + ' sits ' + ((s - S.s_min) * S.db_per_s.v) +
                                ' dB above S1, and its angle on the arc is computed from that ' +
                                'by the same expression diagrams/gen/gen_d16.py uses.' },
                    String(s)));
      }
    }
    [10, 20, 30, 40].forEach(function (dbo) {
      var fr = S.s9_frac + (dbo / S.over) * (1 - S.s9_frac);
      var p0 = pt(fr, RI), p1 = pt(fr, RO), tp = pt(fr, RO + 16);
      kids.push(h('line', { x1: p0[0].toFixed(1), y1: p0[1].toFixed(1),
                            x2: p1[0].toFixed(1), y2: p1[1].toFixed(1), class: 'tick over' }));
      kids.push(h('text', { x: tp[0].toFixed(1), y: (tp[1] + 5).toFixed(1),
                            class: 'stick over', 'text-anchor': 'middle',
                            'data-tag': 'STANDARD', 'data-src': S.db_per_s.src,
                            'data-note': dbo + ' dB over S9, on the same arc as diagrams/gen/gen_d16.py.' },
                  '+' + dbo));
    });
    function needle(sv, cls, total) {
      var off = sv === null;
      var p = pt(off ? 0 : fracOfReading(sv), RO - 10);
      return h('line', { x1: String(CX), y1: String(CY), x2: p[0].toFixed(1),
                         y2: p[1].toFixed(1), class: 'needle ' + cls + (off ? ' off' : ''),
                         'data-s': off ? 'none' : sv.toFixed(4),
                         'data-total-db': total === null ? 'none' : total.toFixed(4) });
    }
    /* With a short whip (either placement, round 3) the reading is a BRACKET: an arc
     * from the ohms-moved reading to the dB-unchanged one, needle at the pessimistic (ohms-moved) end. */
    if (m.bracket) {
      var f0 = fracOfReading(m.bracket.sLo), f1 = fracOfReading(m.bracket.sHi);
      /* drawn INSIDE the dial, below the tick ring, so it never overlaps a numeral
       * (round 3, NR2-8); end caps make a narrow bracket visible */
      var RB = RI - 10, q0 = pt(f0, RB), q1 = pt(f1, RB);
      kids.push(h('path', { class: 'bracket', 'data-lo': m.bracket.lo.toFixed(4),
        'data-hi': m.bracket.hi.toFixed(4),
        d: 'M ' + q0[0].toFixed(1) + ' ' + q0[1].toFixed(1) + ' A ' + RB + ' ' + RB +
           ' 0 0 1 ' + q1[0].toFixed(1) + ' ' + q1[1].toFixed(1) }));
      [f0, f1].forEach(function (fx) {
        var e0 = pt(fx, RB - 7), e1 = pt(fx, RB + 7);
        kids.push(h('line', { class: 'bracket-cap', x1: e0[0].toFixed(1), y1: e0[1].toFixed(1),
                              x2: e1[0].toFixed(1), y2: e1[1].toFixed(1) }));
      });
    }
    var sameScalePin = pinned && (!pinned.scale || !m.scale || pinned.scale === m.scale);
    /* live first, ghost ON TOP */
    kids.push(needle(m.sReading, 'live', m.total.v));
    if (sameScalePin) kids.push(needle(pinned.sReading, 'ghost', pinned.total.v));
    kids.push(h('circle', { cx: String(CX), cy: String(CY), r: '9', class: 'pivot' }));
    if (m.sReading === null) {
      kids.push(h('text', { x: String(CX), y: String(CY - 40), class: 'noread',
                            'text-anchor': 'middle' }, 'NO READING'));
    }

    var refQ = M.q(REFS, 'S9', '', 'ASSUMED', S.reference.s_units.src,
      'The reference station reads S9 by definition: ' + S.reference.s_units.note);
    var readQ = m.sReading === null ? m.total
      : M.q(m.sReading, m.sReading > S.s_max
          ? 'S9+' + M.fmt((m.sReading - S.s_max) * S.db_per_s.v, 1) + ' dB'
          : 'S' + M.fmt(m.sReading, 1), '', M.weakest(m.total), m.total.src,
          'S9 plus the TOTAL of the signal budget, in S-units of 6 dB.', { inputs: [m.total] });
    return h('div', { class: 'panel meter' }, [
      h('h2', {}, 'On a real meter'),
      h('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'sm', role: 'img',
                 'aria-label': 'simulated S-meter' }, kids),
      h('p', { class: 'reading' }, ['Reads ', qn(D, readQ),
        pinned ? h('span', { class: 'ghostkey' }, [' · pinned (dashed) ',
          qn(D, pinned.sReading === null ? pinned.total
            : M.q(pinned.sReading, 'S' + M.fmt(pinned.sReading, 1), '', M.weakest(pinned.total),
                  pinned.total.src, 'The pinned configuration\'s reading.', {}))]) : '']),
      m.sReading === null ? h('p', { class: 'refusal' }, pr('No reading: ' + m.refused + '.',
        S.reference.atu_range.src)) : null,
      /* round 4: a reading between the radio's tuner and the external range is LABELLED */
      (m.sReading !== null && m.externalMatch) ? h('p', { class: 'matchnote' },
        pr('This reading ' + m.matchNote + ' (both ranges ASSUMED).',
           S.reference.external_range.src)) : null,
      /* round 5 (B1): beyond 10:1 at the radio, a resonated load read through a
       * feedpoint L-network is labelled the same way */
      (m.sReading !== null && m.feedpointMatch) ? h('p', { class: 'matchnote' },
        pr('This reading ' + m.matchNote + ' (the ' + M.fmt(S.reference.external_range.v, 0) +
           ':1, the inductor Q and the ' + M.fmt(S.reference.feedpoint_loss_max_db.v, 1) +
           ' dB limit ASSUMED).', S.reference.feedpoint_loss_max_db.src)) : null,
      m.bracket ? h('p', { class: 'bracketkey' }, [h('strong', {}, 'Short whip: a bracket, ' +
        'not one number. '), 'The needle shows the PESSIMISTIC end, ',
        qn(D, M.q(m.bracket.lo, M.sgn(m.bracket.lo, 2), 'dB', M.weakest(m.total),
          'ground loss moved in ohms (upper loss)', 'The needle\'s end of the bracket.',
          { inputs: [m.total] })), '; moving the ground dB unchanged reads ',
        qn(D, M.q(m.bracket.hi, M.sgn(m.bracket.hi, 2), 'dB', 'DERIVED',
          'ground dB moved unchanged (lower loss)', 'The other end of the bracket.',
          { inputs: [m.total] })), '. ',
        pr('N6LF\'s measured base-loaded λ/8 lay near that other end (QEX May/Jun 2009 Part 4, ' +
           'Figs 2–3: 3.4 dB measured against 2.6 and 6.7 dB at the two ends for stake to 64 radials).',
           'N6LF, QEX May/Jun 2009 Part 4, Figs 2–3'),
        ' The arc on the dial spans the two.']) : null,
      h('p', { class: 'fine' }, m.scale === 'absolute_dbi'
        ? ['A station that reads ', qn(D, refQ), ' from ',
           pr('100 W into a 0 dBi DX (5–20° elevation, azimuth mean) reference', D.sweep_meta.source.src),
           ' reads this from yours. ',
           h('strong', {}, pr('Soil, ground system, band, and radiator (λ/4, 5/8 λ, EFHW) all move the needle on one comparable scale.', D.sweep_meta.source.src))]
        : ['A station that reads ', qn(D, refQ), ' from the reference station — ',
           pr('100 W into a resonant λ/4 whip over four flat elevated λ/4 radials at 0.029 λ ' +
              '(N6LF\'s 48 in at 7.2 MHz), choke fitted, lossless matched feedline, same band and soil',
              S.reference.power_w.src),
           ' — reads this from yours. The needle is the TOTAL of the signal budget: power, the ',
           'ground system, your whip, the coil, the choke, the feedline and the mismatch. ',
           h('strong', { class: 'soilcaveat' }, 'Because the reference station sits on the same ' +
             'soil, the needle cannot rank soils or sites; the radial data were measured or ' +
             'modelled on one soil each and are not rescaled. '),
           pr('Radial length alone moved N6LF\'s four on-ground radials by about 2.8 dB measured ' +
              '(|S21|, 33 ft shortened to about 23 ft); the 3.74 dB often quoted is inferred from ' +
              'feed-point R and overstates it',
              'N6LF, QEX Jan/Feb 2009 Part 2, Fig 1 (measured |S21|) and Table 2; accuracy audit F24'),
           '.'])
    ]);
  }

  /* ---- Smith chart ----------------------------------------------------- */
  function smithView(D, m) {
    var W = 300, R = 130, CX = 150, CY = 150;
    var grid = [];
    [0.2, 0.5, 1, 2, 5].forEach(function (r) {
      var rr = R / (1 + r), cx = CX + R - rr;
      grid.push(h('circle', { cx: cx.toFixed(1), cy: String(CY), r: rr.toFixed(1),
                              class: 'sc-r' }));
    });
    [0.5, 1, 2].forEach(function (x) {
      var rr = R / x;
      grid.push(h('circle', { cx: String(CX + R), cy: (CY - rr).toFixed(1), r: rr.toFixed(1),
                              class: 'sc-x' }));
      grid.push(h('circle', { cx: String(CX + R), cy: (CY + rr).toFixed(1), r: rr.toFixed(1),
                              class: 'sc-x' }));
    });
    var kids = [
      h('defs', {}, h('clipPath', { id: 'sc-clip' },
        h('circle', { cx: String(CX), cy: String(CY), r: String(R) }))),
      h('g', { 'clip-path': 'url(#sc-clip)' }, grid.concat([
        h('line', { x1: String(CX - R), y1: String(CY), x2: String(CX + R),
                    y2: String(CY), class: 'sc-ax' })
      ])),
      h('circle', { cx: String(CX), cy: String(CY), r: String(R), class: 'sc-out' })
    ];
    var gm = Math.min(1, Math.sqrt(m.smith.gRe * m.smith.gRe + m.smith.gIm * m.smith.gIm));
    var sc = gm > 0 ? Math.min(1, 0.985 / Math.max(gm, 1e-9)) : 1;
    var px = CX + m.smith.gRe * R * Math.min(1, sc);
    var py = CY - m.smith.gIm * R * Math.min(1, sc);
    kids.push(h('circle', { cx: px.toFixed(1), cy: py.toFixed(1), r: '6',
                            class: 'sc-pt' + (m.impSource === 'lumped' ? ' lumped' : '') }));

    return h('div', { class: 'panel smith' }, [
      h('h2', {}, 'Impedance'),
      h('p', { class: 'caveat' }, pr(m.smith.caveat,
        'portable-vertical-reference.md §3.1 and Appendix D.3; tools/nec_radial_grid.py')),
      h('svg', { viewBox: '0 0 ' + W + ' ' + W, class: 'sc', role: 'img',
                 'aria-label': 'Smith chart' }, kids),
      h('dl', { class: 'kv' }, [
        h('dt', {}, 'From'), h('dd', {}, qn(D, m.impSourceRow)),
        h('dt', {}, 'R'), h('dd', {}, qn(D, m.smith.R)),
        h('dt', {}, 'X'), h('dd', {}, qn(D, m.smith.X)),
        h('dt', {}, 'SWR at the antenna'), h('dd', {}, qn(D, m.smith.swr)),
        h('dt', {}, 'SWR read at the radio'), h('dd', {}, qn(D, m.swrAtRadio)),
        h('dt', {}, 'Extra line loss from SWR'), h('dd', {}, qn(D, m.swrExtra)),
        h('dt', {}, 'Tuner loss'), h('dd', {}, qn(D, m.atuLoss))
      ]),
      h('p', { class: 'fine' },
        'The SWR at the radio is always better than the SWR at the antenna, because a lossy ' +
        'line attenuates the reflected wave twice. A flat reading is not a good antenna.')
    ]);
  }

  /* ---- warnings -------------------------------------------------------- */
  function warningsView(D, m) {
    if (!m.warnings.length) {
      return h('div', { class: 'panel warn' }, [h('h2', {}, 'Warnings'),
        h('p', { class: 'fine' }, 'Nothing to flag for this configuration.')]);
    }
    return h('div', { class: 'panel warn' }, [
      h('h2', {}, 'Warnings'),
      h('ul', { class: 'wl' }, m.warnings.map(function (x) {
        return h('li', { class: 'w-' + x.level }, [
          h('strong', {}, pr(x.title, x.cite)),
          h('p', {}, pr(x.body, x.cite)),
          h('cite', {}, pr(x.cite, x.cite))
        ]);
      }))
    ]);
  }

  /* ---- data notes ------------------------------------------------------ */
  function nodataView(D, m) {
    if (m.scale === 'absolute_dbi') {
      var src = D.sweep_meta.source.src;
      return h('div', { class: 'panel nod' }, [
        h('h2', {}, 'Model scope, boundary & validation status'),
        h('ul', { class: 'nl' }, [
          h('li', {}, pr('Rev-4 PyNEC / NEC-2 sweeps (fixed Sommerfeld-Norton real ground, AGT- and energy-checked) cover elevated λ/4 verticals (80–6 m, 1–12 ft feed, 1–4 radials, poor–good soil), 5/8 λ verticals (12/10/6 m, 0.25 ft fine grid), and EFHW setups across all 10 bands.', src)),
          h('li', {}, pr('Continuous axes (feed height, radial tip height, radial length, and soil in log conductivity) are interpolated across modelled nodes and tested to practical buildable-antenna tolerances (0.50 dB gain, 1.5 % whip, 3 % or 0.15 µH coil, 5 Ω R, 0.25 SWR; mandate §4.1).', 'docs/project-mandate.md §4.1')),
          h('li', {}, pr('EFHW rows that fail AGT, flux-twin budget closure, or 0.50 dB segment convergence are marked n/q (not quotable) and never displayed as valid gains.', 'docs/project-mandate.md §4.1')),
          h('li', {}, pr('Restated NEC-2 boundary (mandate §3): NEC-2 is hard-blocked for on-ground radials (~21 Ω mean error). Selecting on-ground radials, >4 radials, feed <1 ft, or salt water routes to N6LF\'s published measurements on a separate relative scale (not comparable across the boundary).', 'docs/project-mandate.md §3')),
          h('li', {}, pr('Validation status (D6): all three radiators are marked MODELLED (unvalidated) on the antenna side until measured feed sweeps on owner hardware are recorded.', 'docs/project-mandate.md §7'))
        ])
      ]);
    }
    return h('div', { class: 'panel nod' }, [
      h('h2', {}, 'What is measured, and what is not'),
      h('p', {}, pr(D.copy.nodata, 'portable-vertical-reference.md §6 and Appendix D')),
      h('p', { class: 'soilnote' }, pr(D.reflection.measured_on_soil.note,
        D.reflection.measured_on_soil.src)),
      h('ul', { class: 'nl' }, [
        h('li', {}, ['Elevated radial counts measured in these sources: ',
          qn(D, M.lift(D.ground.measured_counts.elevated,
             D.ground.measured_counts.elevated.v.join(', '), ''))]),
        h('li', {}, ['Elevated radial counts available as a NEC model: ',
          qn(D, M.lift(D.ground.modelled_counts.elevated,
             D.ground.modelled_counts.elevated.v.join(', '), ''))]),
        h('li', {}, ['On-ground radial counts measured: ',
          qn(D, M.lift(D.ground.measured_counts.ground,
             D.ground.measured_counts.ground.v.join(', '), ''))]),
        h('li', {}, [pr('Elevated radial heights measured (N6LF Fig 17, four 33 ft radials at ' +
          '7.2 MHz), in inches: ', D.radials.heights_in['48'].src),
          qn(D, M.q(Object.keys(D.radials.heights_in).map(Number).sort(function (a, b) {
            return a - b; }).join(', '), Object.keys(D.radials.heights_in).map(Number)
            .sort(function (a, b) { return a - b; }).join(', '), 'in', 'MEASURED',
            D.radials.heights_in['48'].src, 'The heights Figure 17 reads; the page uses them ' +
            'in wavelengths.'))]),
        h('li', {}, ['Half-length elevated radials WITH an end inductor (not selectable here): ',
          qn(D, M.lift(D.ground.geometry['elevated|halflength|48'],
             M.sgn(D.ground.geometry['elevated|halflength|48'].v, 2), 'dB'))]),
        h('li', {}, ['Radial-tip-voltage counts plotted: ',
          qn(D, M.lift(D.safety.measured_counts, D.safety.measured_counts.v.join(', '), ''))]),
        h('li', {}, ['The whole measured span across the three radial geometries: ',
          qn(D, M.lift(D.ground.slope_span_db,
             M.fmt(D.ground.slope_span_db.v, 2), 'dB'))])
      ])
    ]);
  }

  /* ============================================================ buildView */
  /* The header mounts into #head, which sits ABOVE the control panel: a reader
   * needs the S-unit framing and the provenance legend before meeting their
   * first glyph. It is still a vnode tree, so the DOM audit covers it exactly
   * as it covers the outputs. */
  function buildHeader(D) { return headerView(D); }

  /* A SHORT summary for screen readers (round 2, re-review NF-10). #out is no
   * longer aria-live, because it is replaced on every slider tick. */
  function summaryView(D, m) {
    return h('span', {}, m.sReading === null
      ? [pr('S-meter: no reading. ' + m.refused.split(':')[0] + '.', D.smeter.reference.atu_range.src)]
      : ['S-meter reads ', qn(D, M.q(m.sReading, 'S' + M.fmt(m.sReading, 1), '', M.weakest(m.total),
          m.total.src, 'S9 plus the total of the signal budget.', {})), ', total ', qn(D, m.total)]
        .concat(m.bracket ? ['; the pessimistic end of a bracket up to ',
          qn(D, M.q(m.bracket.hi, M.sgn(m.bracket.hi, 2), 'dB', 'DERIVED',
            'ground dB moved unchanged', 'The other end of the bracket.', {}))] : []));
  }

  function buildView(m, cmp, D, pinned) {
    return frag([
      bannerView(D, m),
      kpiStripView(D, m, cmp),
      h('div', { class: 'grid' }, [
        /* Left column: the picture, and the meter under it. Both are
         * "what it looks like" rather than "what it costs", so they belong
         * together and away from the budget. */
        h('div', { class: 'col' }, [
          drawingView(D, m, pinned),
          smeterView(D, m, pinned)
        ]),
        h('div', { class: 'col' }, [
          budgetView(D, m, cmp),
          powerBarView(D, m),
          alternativesView(D, m)
        ]),
        h('div', { class: 'col' }, [
          physicsView(D, m),
          m.controls.smith ? smithView(D, m) : h('div', { class: 'panel smith-off' }, [
            h('h2', {}, 'Impedance'),
            h('p', { class: 'fine' }, 'Smith chart hidden. Switch it on to see the point move; ' +
              'it says beside itself whether it comes from the NEC grid or a lumped estimate.')
          ])
        ])
      ]),
      warningsView(D, m),
      nodataView(D, m)
    ]);
  }

  /* ============================================================ mount */
  function mount(el, vnode) {
    while (el.firstChild) el.removeChild(el.firstChild);
    el.appendChild(toDom(vnode));
  }
  function toDom(v) {
    if (v === null || v === undefined || v === false) return document.createTextNode('');
    if (typeof v === 'string' || typeof v === 'number') return document.createTextNode(String(v));
    var n = SVG_TAGS[v.t] ? document.createElementNS(SVGNS, v.t)
                          : document.createElement(v.t);
    Object.keys(v.a || {}).forEach(function (k) { n.setAttribute(k, v.a[k]); });
    (v.c || []).forEach(function (c) { n.appendChild(toDom(c)); });
    return n;
  }

  /* ---- the audit the build depends on --------------------------------- */
  /* Walk a vnode tree; return every text node containing a digit that has no
   * ancestor carrying data-tag. Used by tools/test_designer_dom.js. */
  function untaggedNumbers(vnode) {
    var bad = [];
    (function walk(v, path, ok) {
      if (v === null || v === undefined || v === '') return;
      if (typeof v === 'string' || typeof v === 'number') {
        if (/\d/.test(String(v)) && !ok) bad.push({ path: path, text: String(v) });
        return;
      }
      var t = ok || !!(v.a && (v.a['data-tag'] || v.a['data-prose']));
      (v.c || []).forEach(function (c, i) { walk(c, path + '/' + v.t + '[' + i + ']', t); });
    })(vnode, '', false);
    return bad;
  }

  /* Every prose node that carries a figure must carry a citation with it. */
  function uncitedProse(vnode) {
    var bad = [];
    (function walk(v, path) {
      if (!v || typeof v !== 'object') return;
      if (v.a && v.a['data-prose']) {
        var txt = JSON.stringify(v.c);
        if (/\d/.test(txt) && !(v.a['data-cited'] || '').trim()) {
          bad.push({ path: path, text: txt.slice(0, 120) });
        }
      }
      (v.c || []).forEach(function (c, i) { walk(c, path + '/' + v.t + '[' + i + ']'); });
    })(vnode, '');
    return bad;
  }

  var API = { h: h, qn: qn, pr: pr, buildView: buildView, buildHeader: buildHeader,
              whipMarksView: whipMarksView, heightMarksView: heightMarksView,
              summaryView: summaryView,
              mount: mount, toDom: toDom,
              untaggedNumbers: untaggedNumbers, uncitedProse: uncitedProse };
  root.DesignerView = API;
  if (typeof module !== 'undefined') module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
