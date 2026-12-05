/* Rev-4 NEC-2 Sweep Engine for the Portable HF Antenna Interactive Designer.
 *
 * Covers Deliverables D2 (quarter-wave vertical, full-size & loaded), D3 (5/8-wave vertical,
 * 0.25 ft fine grid), and D4 (End-Fed Half Wave across all 10 bands) on ONE unified absolute
 * DX (5-20 deg) horizon-gain scale: S9 = 100 W into 0 dBi averaged DX horizon gain.
 *
 * PURE. No DOM. Every numeric output is a DesignerModel Q object ({v, txt, unit, tag, src, note, inputs})
 * so the renderer cannot emit an untagged number.
 *
 * Loads after designer/lookup.js and designer/model.js.
 */
(function (root) {
  'use strict';
  var M = root.DesignerModel;
  var L = root.SweepLookup;
  if (!M || !L) throw new Error('designer/lookup.js and designer/model.js must load before designer/sweep_engine.js');

  var q = M.q, lift = M.lift, fmt = M.fmt, sgn = M.sgn, weakest = M.weakest, SEVERITY = M.SEVERITY;
  var db = function (x) { return 10 * Math.log10(x); };

  var SWEEP_SOILS = {
    poor:      { sigma: 0.001,   er: 5,    label: 'poor (0.001 S/m, εr 5)' },
    average:   { sigma: 0.005,   er: 13,   label: 'average (0.005 S/m, εr 13)' },
    avg:       { sigma: 0.005,   er: 13,   label: 'average (0.005 S/m, εr 13)' },
    mid:       { sigma: 0.01225, er: 16.1, label: 'good-average (0.01225 S/m, εr 16.1)' },
    good:      { sigma: 0.030,   er: 20,   label: 'good (0.030 S/m, εr 20)' }
  };

  /* Soil conductivity (S/m) for sweep lookup, or null if outside rev-4 poor..good span. */
  function soilSigma(c) {
    if (c.soil && SWEEP_SOILS[c.soil]) return SWEEP_SOILS[c.soil].sigma;
    if (c.soil === 'very poor') return 0.001;    // maps to poor node
    if (c.soil === 'very good') return 0.015;    // inside [0.001, 0.030] S/m
    return null;                                 // e.g. salt water -> outside sweep span
  }

  function soilLabel(c) {
    if (c.soil && SWEEP_SOILS[c.soil]) return SWEEP_SOILS[c.soil].label;
    var sig = soilSigma(c);
    return sig ? (c.soil + ' (' + sig + ' S/m)') : c.soil;
  }

  function ftInStr(ft) {
    if (ft === null || ft === undefined || !isFinite(ft)) return '—';
    var totalIn = Math.round(ft * 12 * 10) / 10;
    var wholeFt = Math.floor(totalIn / 12);
    var remIn = totalIn - wholeFt * 12;
    if (remIn >= 11.95) { wholeFt += 1; remIn = 0; }
    return wholeFt + ' ft ' + remIn.toFixed(1) + ' in (' + (ft * 12).toFixed(1) + ' in)';
  }

  function swrFromRX(R, X) {
    var d = (R + 50) * (R + 50) + X * X;
    if (!(d > 0) || !(R > 0)) return Infinity;
    var g = Math.sqrt(((R - 50) * (R - 50) + X * X) / d);
    return g >= 1 ? Infinity : (1 + g) / (1 - g);
  }

  function gammaFromRX(R, X) {
    var d = (R + 50) * (R + 50) + X * X;
    if (!(d > 0)) return { re: 1, im: 0 };
    return {
      re: ((R - 50) * (R + 50) + X * X) / d,
      im: (X * (R + 50) - (R - 50) * X) / d
    };
  }

  /* Match tier & feedline + ATU losses shared across all three sweep radiators. */
  function computeStationMatch(D, band, cable, feedFt, R, X, resonated) {
    var REF = D.smeter.reference;
    var db100 = lift(cable.db100[band.id], fmt(cable.db100[band.id].v, 2), 'dB/100 ft');
    var ml = db100.v * feedFt / 100;
    var swrFeed = swrFromRX(R, X);
    var swrRad = M.swrAtRadio(swrFeed, ml);
    var directMax = REF.direct_swr.v;
    var atuMax = REF.atu_range.v;
    var extMax = REF.external_range.v;
    var fpMax = REF.feedpoint_loss_max_db.v;
    var qu = REF.atu_qu.v;

    var matchClass, extra, atu, matchNote = '', refuse = null;
    if (!isFinite(swrFeed) || !(R > 0)) {
      matchClass = 'beyond'; extra = null; atu = null;
      refuse = 'invalid feed impedance';
    } else if (swrRad <= directMax) {
      matchClass = 'direct';
      extra = M.totalLineLoss(ml, swrFeed) - ml;
      atu = 0;
    } else if (swrRad <= atuMax) {
      matchClass = 'atu';
      extra = M.totalLineLoss(ml, swrFeed) - ml;
      atu = M.lnetLoss(R, X, qu);
      if (atu === null) { matchClass = 'beyond'; refuse = 'no L-network match at the radio'; }
    } else if (swrRad <= extMax) {
      matchClass = 'external';
      extra = M.totalLineLoss(ml, swrFeed) - ml;
      atu = M.lnetLoss(R, X, qu);
      if (atu === null) { matchClass = 'beyond'; refuse = 'no L-network match'; }
      else matchNote = 'needs an external tuner or feedpoint match (' + fmt(swrRad, 1) + ':1 at the radio)';
    } else if (resonated) {
      var fp = M.lnetLoss(R, X, qu);
      if (fp !== null && fp <= fpMax) {
        matchClass = 'feedpoint';
        extra = 0;
        atu = fp;
        matchNote = 'needs a feedpoint L-network (' + fmt(swrRad, 1) + ':1 without one; ' + fmt(fp, 2) + ' dB network loss)';
      } else {
        matchClass = 'beyond'; extra = null; atu = null;
        refuse = 'SWR ' + fmt(swrRad, 1) + ':1 exceeds ' + fmt(extMax, 0) + ':1 and feedpoint L-network loss exceeds ' + fmt(fpMax, 1) + ' dB';
      }
    } else {
      matchClass = 'beyond'; extra = null; atu = null;
      refuse = 'SWR ' + fmt(swrRad, 1) + ':1 at the radio exceeds the ' + fmt(extMax, 0) + ':1 tuner limit';
    }

    var g = gammaFromRX(R, X);
    return {
      db100: db100, ml: ml, swrFeed: swrFeed, swrRad: swrRad,
      matchClass: matchClass, extra: extra, atu: atu,
      matchNote: matchNote, refuse: refuse,
      externalMatch: matchClass === 'external',
      feedpointMatch: matchClass === 'feedpoint',
      gRe: g.re, gIm: g.im,
      directMax: directMax, atuMax: atuMax, extMax: extMax, fpMax: fpMax
    };
  }

  /* Build the unified absolute-dBi budget & S-meter fields shared by all 3 sweep radiators. */
  function finishSweepModel(c, D, band, cable, st, core) {
    var REF = D.smeter.reference;
    var dbS = D.smeter.db_per_s.v;
    var pDb = db(c.powerW / REF.power_w.v);
    var pQ = q(pDb, sgn(pDb, 2), 'dB', 'MATH', '10·log₁₀(P / 100 W)',
      'Transmitter power relative to the 100 W reference.', {});

    var feedQ = q(-st.ml, sgn(-st.ml, 2), 'dB', 'MATH', 'dB per 100 ft × ft / 100',
      'Matched feedline loss for ' + fmt(core.feedFt, 0) + ' ft of ' + cable.label + '.',
      { inputs: [st.db100] });

    var swrExtraQ = st.extra === null
      ? q(null, '—', 'dB', 'NODATA', D.coax.swr_extra_form.src, 'Not matched.', {})
      : q(st.extra, fmt(st.extra, 2), 'dB', 'MATH', D.coax.swr_extra_form.src,
          'Extra coax loss under SWR (Maxwell Eq 6-1).', { inputs: [st.db100] });
    var atuLossQ = st.atu === null
      ? q(null, '—', 'dB', 'NODATA', REF.atu_qu.src, 'No L-network solution.', {})
      : q(st.atu, fmt(st.atu, 2), 'dB', st.matchClass === 'direct' ? 'MATH' : 'DERIVED',
          REF.atu_qu.src, 'L-network tuner loss at Qu = ' + fmt(REF.atu_qu.v, 0) + '.', {});
    var swrAtRadioQ = isFinite(st.swrRad)
      ? q(st.swrRad, fmt(st.swrRad, 2) + ':1', '', 'DERIVED', D.coax.swr_at_radio_form.src,
          'SWR seen at the radio after two-way line attenuation.', { inputs: [core.swrFeedQ, st.db100] })
      : q(null, '—', '', 'NODATA', D.coax.swr_at_radio_form.src, 'No valid SWR.', {});

    var mmV = (st.matchClass === 'beyond' || st.extra === null) ? null : -(st.extra + st.atu);
    var mmQ = mmV === null
      ? q(null, 'not matched', 'dB', 'NODATA', REF.atu_range.src,
          'Beyond tuner range (' + (st.refuse || 'unmatched') + ').', {})
      : q(mmV, sgn(mmV, 2), 'dB', st.matchClass === 'direct' ? 'MATH' : 'DERIVED',
          'extra line loss under SWR + tuner loss',
          'Extra line loss (' + sgn(-st.extra, 2) + ' dB) plus tuner loss (' + sgn(-st.atu, 2) + ' dB). ' +
          (st.matchNote || 'Matched.'), { inputs: [swrExtraQ, atuLossQ, swrAtRadioQ] });

    var rows = [
      { key: 'power',   label: 'Transmitter power', q: pQ, ref: fmt(c.powerW, 0) + ' W vs 100 W' },
      { key: 'antenna', label: core.antRowLabel,    q: core.dxQ, ref: core.antRowRef },
      { key: 'loss2',   label: core.loss2Label,     q: core.loss2Q, ref: core.loss2Ref },
      { key: 'feed',    label: 'Feedline (matched)', q: feedQ, ref: fmt(core.feedFt, 0) + ' ft of ' + cable.label },
      { key: 'match',   label: 'Mismatch and tuner', q: mmQ,
        ref: 'SWR ' + (isFinite(st.swrRad) ? fmt(st.swrRad, 2) + ':1' : '—') + ' at the radio' +
             (st.matchNote ? ' — ' + st.matchNote : '') }
    ];

    var refuse = core.refuse || st.refuse || null;
    var total = 0, worst = 'STANDARD';
    rows.forEach(function (r) {
      if (r.q.v === null) { if (!refuse) refuse = r.label + ' has no valid figure'; }
      else total += r.q.v;
      var w = weakest(r.q);
      if (SEVERITY[w] > SEVERITY[worst]) worst = w;
    });

    var totalQ, totalSQ, sReading;
    if (refuse) {
      totalQ = q(null, 'no reading', '', 'NODATA', D.sweep_meta.source.src,
        'NO READING: ' + refuse + '.', {});
      totalSQ = q(null, '—', 'S-units', 'NODATA', D.smeter.db_per_s.src, 'No reading.', {});
      sReading = null;
    } else {
      totalQ = q(total, sgn(total, 2), 'dB', worst,
        'absolute DX horizon EIRP relative to 100 W into 0 dBi',
        'DX (5–20° elevation, azimuth mean) signal delivered to the horizon relative to 100 W ' +
        'into a 0 dBi reference (S9). Comparable across all three radiators, all 10 bands, and all soils.',
        { inputs: rows.map(function (r) { return r.q; }) });
      totalSQ = q(total / dbS, sgn(total / dbS, 2), 'S-units', 'MATH', D.smeter.db_per_s.src,
        'dB ÷ 6 (one S-unit = 6 dB).', { inputs: [totalQ, lift(D.smeter.db_per_s, '6', 'dB')] });
      sReading = REF.s_units.v + total / dbS;
    }

    /* Power bar from NEC sky radiation efficiency (eff dB) + feedline/ATU/coil/xfmr losses */
    var pOut, pRefl, pHeat, pHeatAnt, pCoax, pAnt;
    if (refuse || core.effDb === null || core.effDb === undefined || !isFinite(core.effDb)) {
      var why = 'NOT COMPUTED: ' + (refuse || 'sky radiation efficiency unavailable') + '.';
      pOut = pRefl = pHeat = pHeatAnt = pCoax = pAnt = q(null, '—', 'W', 'NODATA', D.sweep_meta.source.src, why, {});
    } else {
      var P = c.powerW;
      var pAfterAtu = P * Math.pow(10, -st.atu / 10);
      var pFeed = pAfterAtu * Math.pow(10, -(st.ml + st.extra) / 10);
      var pAfterLoss2 = pFeed * Math.pow(10, Math.min(0, core.loss2PowerDb || 0) / 10);
      var skyFrac = Math.min(1, Math.max(0, Math.pow(10, core.effDb / 10)));
      var pSky = pAfterLoss2 * skyFrac;
      var pAntHeat = pFeed - pSky;
      var pLineHeat = P - pFeed;
      var w1 = function (x) { return fmt(x, x < 10 ? 1 : 0); };
      pAnt = q(pFeed, w1(pFeed), 'W', 'DERIVED', 'P after tuner and coax loss', 'Power reaching the feedpoint.', {});
      pOut = q(pSky, w1(pSky), 'W', 'MODELLED', D.sweep_meta.source.src,
        'Power radiated to the upper hemisphere (sky), AGT-corrected NEC-2 over ' + soilLabel(c) + '.',
        { engine: D.sweep_meta.source.engine, ground: D.sweep_meta.source.ground });
      pRefl = q(0, '0', 'W', 'MODELLED', D.sweep_meta.source.src,
        'In NEC-2 real-ground integration, near-field and soil absorption are combined in the heat bar; sky power is above.', {});
      pHeatAnt = q(pAntHeat, w1(pAntHeat), 'W', 'MODELLED', D.sweep_meta.source.src,
        'Power absorbed by soil, conductor loss, choke, coil, or transformer.', {});
      pCoax = q(pLineHeat, w1(pLineHeat), 'W', 'DERIVED', 'coax + tuner loss',
        'Heat in the feedline and tuner.', {});
      pHeat = q(pAntHeat + pLineHeat, w1(pAntHeat + pLineHeat), 'W', 'DERIVED', 'P − sky radiated',
        'Total dissipated power (ground/antenna/coil/transformer + coax/tuner).', { inputs: [pHeatAnt, pCoax] });
    }

    return {
      controls: c,
      band: band,
      cable: cable,
      radiator: core.radiator,
      scale: 'absolute_dbi',
      scaleLabel: 'Rev-4 NEC-2 sweep · Absolute DX horizon gain (0 dBi = S9)',
      validationBadge: D.sweep_meta.validation[core.radiator],
      sweepFlags: core.flags || [],
      rows: rows,
      total: totalQ,
      totalS: totalSQ,
      sReading: sReading,
      refused: refuse,
      externalMatch: st.externalMatch,
      feedpointMatch: st.feedpointMatch,
      matchNote: st.matchNote,
      matchClass: st.matchClass,
      bracket: null,
      groundParts: [],
      db100: st.db100,
      feedRow: feedQ,
      swrExtra: swrExtraQ,
      atuLoss: atuLossQ,
      swrAtRadio: swrAtRadioQ,
      smith: {
        R: core.rFeedQ,
        X: core.xFeedQ,
        swr: core.swrFeedQ,
        gRe: st.gRe,
        gIm: st.gIm,
        caveat: core.smithCaveat
      },
      impSource: 'rev4_sweep',
      impSourceRow: core.impSourceRow,
      gridNearest: [],
      powerAnt: pAnt,
      powerRadiated: pOut,
      powerOut: pOut,
      powerRefl: pRefl,
      powerHeatAnt: pHeatAnt,
      powerCoax: pCoax,
      powerHeat: pHeat,
      alternatives: [],
      sweepDetails: core.details,
      efhwImp: core.efhwImp || null,
      warnings: core.warnings || [],
      drawing: core.drawing,
      // Compatibility fields expected by controls/marks in app.js & view.js
      quarterWave: lift(band.quarter_wave_ft, fmt(band.quarter_wave_ft.v, 1), 'ft'),
      necResonant: q(core.resWhipFt || null, core.resWhipFt ? fmt(core.resWhipFt, 1) : '—', 'ft',
        'MODELLED', D.sweep_meta.source.src, 'Modelled resonant whip length at X = 0 for this geometry and soil.', {}),
      elec: q(core.elecLam || 0, fmt(core.elecLam || 0, 3), 'λ', 'MATH', 'length ÷ (984/f)', 'Electrical length.', {}),
      loadingAllowed: core.loadingAllowed !== undefined ? core.loadingAllowed : false,
      hasCoil: !!core.hasCoil,
      coil: core.coilObj || M.coilById(D, c.coil),
      effPlacement: core.effPlacement || 'elevated',
      placementNote: ''
    };
  }

  /* ============================================================ D2 & D3: VERTICALS (λ/4 & 5/8 λ) */
  function evaluateVertical(c, D, tables, isFive8) {
    var band = M.bandById(D, c.band);
    var cable = M.cableById(D, c.cable);
    var sig = soilSigma(c);
    var src = D.sweep_meta.source.src;
    var eng = D.sweep_meta.source.engine;
    var gnd = D.sweep_meta.source.ground;
    var freqs = band.sweep_f_mhz || [band.f_mhz.v];
    var fMhz = freqs[Math.min(Math.max(0, c.subband || 0), freqs.length - 1)];

    var kind = isFive8 ? 'five8' : (band.loaded_band ? 'loaded' : 'quarter');
    var T = tables[kind];
    var loadingMode = isFive8 ? '5/8' : (band.loaded_band ? (c.loading === 'mo3' ? 'mo3' : 'base') : null);
    var nRad = Math.min(4, Math.max(1, Math.round(c.radials)));
    var layout = (nRad === 2 && c.layout === 'pair90') ? 'pair90' : 'even';
    var feedFt = c.radialHeightIn / 12;
    var tipFt = c.slopeRadials ? (c.tipHeightIn / 12) : null;
    if (tipFt !== null && Math.abs(tipFt - feedFt) < 0.05) tipFt = null;

    var query = {
      band: band.sweep_band, f_mhz: fMhz, n: nRad, layout: layout, eps_r: 3.5,
      feed_ft: feedFt, tip_ft: tipFt, radial_ft: c.radialFt, soil: sig
    };
    if (loadingMode) query.loading = loadingMode;

    var res = L.lookup(T, query);
    var bounds = L.verticalBounds(T, query);
    var warnings = [];
    function warn(level, title, body, cite) {
      warnings.push({ level: level, title: title, body: body, cite: cite || src });
    }

    var noData = !res || res.flags.indexOf('NO_DATA') >= 0 || res.dx_mean === null || res.R === null;
    if (noData) {
      var why = 'This geometry sits outside the modelled rev-4 sweep grid';
      if (bounds) {
        var rMin = bounds.radial_ft[0], rMax = bounds.radial_ft[bounds.radial_ft.length - 1];
        if (c.radialFt < rMin || c.radialFt > rMax) {
          why = 'radial length ' + fmt(c.radialFt, 1) + ' ft is outside the modelled ' +
                fmt(rMin, 1) + '–' + fmt(rMax, 1) + ' ft span (mandate §4.1: no extrapolation past last radial node)';
        } else if (tipFt !== null && tipFt > feedFt + 0.05) {
          why = 'radial tips (' + fmt(tipFt, 1) + ' ft) above feed height (' + fmt(feedFt, 1) + ' ft) are not in the sweep grid';
        }
      }
      warn('stop', 'Outside modelled sweep span', why + '.', src);
    }

    // Coil & Q scaling (qrule.py exact formula from Q 47)
    var hasCoil = (kind === 'loaded' || kind === 'five8');
    var coilObj = M.coilById(D, c.coil);
    var qUser = coilObj.custom ? Number(c.customQ) : Number(c.coilQ);
    var lMin = coilObj.custom ? Number(c.customLmin) : coilObj.range_uh.v[0];
    var lMax = coilObj.custom ? Number(c.customLmax) : coilObj.range_uh.v[1];
    var coilRefuse = null;
    if (hasCoil && !noData) {
      if (!(qUser > 0 && isFinite(qUser))) coilRefuse = 'custom coil Q must be positive';
      else if (!(lMax >= lMin && lMin >= 0)) coilRefuse = 'custom coil inductance range is invalid';
      else if (res.coil_uH !== null && (res.coil_uH < lMin - 0.05 || res.coil_uH > lMax + 0.05)) {
        coilRefuse = 'needs ' + fmt(res.coil_uH, 2) + ' µH, outside ' + coilObj.label + ' (' + fmt(lMin, 1) + '–' + fmt(lMax, 1) + ' µH)';
        warn('stop', 'Selected coil cannot resonate this antenna', coilRefuse + '.', coilObj.range_uh.src);
      }
    }

    var deltaQDb = 0, Rfeed = noData ? null : res.R, coilLossQDb = 0;
    if (hasCoil && !noData && !coilRefuse && res.coil_uH !== null) {
      var XL = 2 * Math.PI * fMhz * res.coil_uH;
      if (loadingMode === 'mo3') {
        var ir = (res.coil_ir !== null && res.coil_ir !== undefined && isFinite(res.coil_ir)) ? res.coil_ir : 1.0;
        var k2 = ir * ir;
        var Rp = Math.max(0.5, res.R + k2 * XL * (1 / qUser - 1 / 47.0));
        deltaQDb = db(res.R / Rp);
        Rfeed = Rp;
      } else {
        // base coil or 5/8 wave: res.R is bare antenna R_corr; res.dx_mean already nets coil_dB at Q=47
        var rcQ = XL / qUser;
        coilLossQDb = db((res.R + rcQ) / res.R);
        var c47 = (res.coil_dB !== null && res.coil_dB !== undefined) ? res.coil_dB : db((res.R + XL / 47.0) / res.R);
        deltaQDb = -(coilLossQDb - c47);
        Rfeed = res.R + rcQ;
      }
    }

    // Whip trim offset around modelled resonant whip
    var trimPct = Number(c.whipTrimPct) || 0;
    var resWhipFt = noData ? null : res.whip_ft;
    var actualWhipFt = resWhipFt !== null ? resWhipFt * (1 + trimPct / 100) : c.whipFt;
    var Xfeed = 0;
    if (!noData && Math.abs(trimPct) > 1e-6) {
      // Slope of reactance near resonance: ~2000 ohm per unit fractional length change on λ/4, ~1800 on 5/8 λ
      Xfeed = (isFive8 ? 1800 : 2000) * (trimPct / 100);
    }

    var st = noData
      ? { db100: lift(cable.db100[band.id], fmt(cable.db100[band.id].v, 2), 'dB/100 ft'),
          ml: cable.db100[band.id].v * c.feedFt / 100, swrFeed: Infinity, swrRad: Infinity,
          matchClass: 'beyond', extra: null, atu: null, matchNote: '', refuse: 'outside sweep span',
          externalMatch: false, feedpointMatch: false, gRe: 1, gIm: 0 }
      : computeStationMatch(D, band, cable, c.feedFt, Rfeed, Xfeed, Math.abs(trimPct) < 1e-6);

    // Warnings from flags and RF caveats
    if (!noData) {
      if (res.flags.indexOf('NEAR_RESONANCE') >= 0) {
        warn('warn', 'Radial near anti-resonance (less certain)',
          'With ' + nRad + ' radial(s) at ' + fmt(c.radialFt, 1) + ' ft (' + fmt(c.radialFt / (L.LAMBDA_FT / fMhz), 2) +
          ' λ), the radial is near its high-impedance anti-resonance where feed R varies sharply with soil and height.', src);
      }
      if (res.flags.indexOf('EXTRAPOLATED') >= 0) {
        warn('note', 'Half-step linear extrapolation',
          'At least one continuous input sits up to half a grid step outside the modelled nodes (mandate §4.1).', src);
      }
      if (band.id === '6m' && (nRad === 1 || layout === 'pair90') && !isFive8) {
        warn('warn', '6 m choke impedance is assumed (500 Ω)',
          'K9YC\'s spreadsheet stops at 28 MHz. On 6 m with 1 radial or 2 at 90°, averaged gain varies by ±0.2 dB and weakest direction up to 1 dB with choke impedance.',
          'docs/audit/2026-11-14-builder-revision-4.md §3b');
      }
      if (isFive8) {
        warn('note', '5/8 λ coil caveat (5/8-COND) & fine 0.25 ft impedance',
          'Feed impedance comes from the 0.25 ft fine-segment run (sweep/results_fine.sqlite), correcting the +4 Ω bias of the 0.5 ft grid. Coil behaviour above 10 MHz is unmeasured; whip length is bracket-to-tip.',
          'docs/project-mandate.md §6.4');
      }
      if (feedFt > 4.0) {
        warn('note', 'Feed height above 4 ft (HT-UNCAL)',
          'N6LF\'s published elevated-radial measurements with stated geometry end at 4 ft; higher feed heights are NEC-2 modelled without a direct measured anchor.',
          'docs/audit/2026-10-19-sweep-hygiene.md §3');
      }
      if (feedFt < 6.0 && (tipFt === null || tipFt < 6.0)) {
        warn('safety', 'Elevated radial tips below head height',
          'At ' + fmt(c.powerW, 0) + ' W the radial tips sit at ' + fmt(tipFt === null ? feedFt : tipFt, 1) +
          ' ft — below head/eye height. Flag the tips in the field.', D.safety.anchor.src);
      }
    }

    var dxQ = noData
      ? q(null, 'outside span', 'dBi', 'NODATA', src, 'Outside rev-4 sweep grid.', {})
      : q(res.dx_mean, sgn(res.dx_mean, 2), 'dBi', 'MODELLED', src,
          'DX (5–20° elevation) azimuth-mean gain over ' + soilLabel(c) +
          (hasCoil ? ', net of coil loss at modelled Q = 47' : '') + '.',
          { engine: eng, ground: gnd });

    var loss2Q, loss2Label, loss2Ref;
    if (hasCoil) {
      loss2Label = 'Coil Q adjustment (vs Q 47)';
      loss2Ref = coilObj.label + ', Q = ' + fmt(qUser, 0) + (loadingMode === 'mo3' ? ' (MO-3)' : ' (base)');
      loss2Q = (noData || coilRefuse)
        ? q(null, coilRefuse ? 'refused' : '—', 'dB', 'NODATA', coilObj.range_uh.src, coilRefuse || 'No data.', {})
        : q(deltaQDb, sgn(deltaQDb, 2), 'dB', Math.abs(qUser - 47) < 0.01 ? 'MATH' : (coilObj.custom ? 'USER-ENTERED' : 'DERIVED'),
            'docs/audit/scripts/rerun-proposal/qrule.txt',
            'Adjustment from modelled Q = 47 to selected Q = ' + fmt(qUser, 0) + ' (accurate to ≤ 0.015 dB rms).', {});
    } else {
      loss2Label = 'Loading coil';
      loss2Ref = 'Full-size λ/4 — no coil';
      loss2Q = q(0, '0.00', 'dB', 'MATH', 'no coil in circuit', 'Full-size quarter-wave whip needs no loading coil.', {});
    }

    var rFeedQ = noData ? q(null, '—', 'Ω', 'NODATA', src, 'No data.', {})
      : q(Rfeed, fmt(Rfeed, 1), 'Ω', 'MODELLED', src,
          'AGT-corrected feedpoint resistance at ' + fmt(fMhz, 3) + ' MHz' +
          (hasCoil && loadingMode !== 'mo3' ? ' (includes base coil loss at Q = ' + fmt(qUser, 0) + ')' : '') + '.',
          { engine: eng, ground: gnd });
    var xFeedQ = noData ? q(null, '—', 'Ω', 'NODATA', src, 'No data.', {})
      : q(Xfeed, sgn(Xfeed, 1), 'Ω', Math.abs(trimPct) < 1e-6 ? 'MODELLED' : 'DERIVED', src,
          Math.abs(trimPct) < 1e-6 ? 'Resonated (X = 0) at modelled whip/coil point.'
                                   : 'Estimated reactance from ' + sgn(trimPct, 1) + '% whip trim off resonance.', {});
    var swrFeedQ = (noData || !isFinite(st.swrFeed)) ? q(null, '—', '', 'NODATA', src, 'No data.', {})
      : q(st.swrFeed, fmt(st.swrFeed, 2) + ':1', '', 'MODELLED', src, 'Feedpoint SWR vs 50 Ω.', { inputs: [rFeedQ, xFeedQ] });

    var details = [
      { label: 'Model frequency', q: q(fMhz, fmt(fMhz, 3), 'MHz', 'STANDARD', src, 'Rev-4 sweep frequency.', {}) },
      { label: 'Soil', q: q(sig, soilLabel(c), '', 'STANDARD', src, 'Soil conductivity & permittivity (log-σ interpolated).', {}) },
      { label: 'DX horizon gain (5–20° mean)', q: dxQ },
      { label: 'Regional gain (20–45° mean)', q: noData ? q(null, '—', 'dBi', 'NODATA', src, 'No data.', {})
          : q(res.reg_mean + deltaQDb, sgn(res.reg_mean + deltaQDb, 2), 'dBi', 'MODELLED', src,
              'Regional NVIS/short-skip window (20–45° elevation), azimuth mean.', { engine: eng, ground: gnd }) },
      { label: 'Weakest direction (DX)', q: noData ? q(null, '—', '', 'NODATA', src, 'No data.', {})
          : q(res.dx_weak, res.dx_weak || '—', '', 'MODELLED', src,
              'Depth of weakest azimuth below the DX mean (mandate §4.1 depth class).', {}) },
      { label: 'Weakest direction (Regional)', q: noData ? q(null, '—', '', 'NODATA', src, 'No data.', {})
          : q(res.reg_weak, res.reg_weak || '—', '', 'MODELLED', src,
              'Depth of weakest azimuth below the regional mean.', {}) },
      { label: 'Resonant whip length', q: noData ? q(null, '—', '', 'NODATA', src, 'No data.', {})
          : q(resWhipFt, ftInStr(resWhipFt), '', 'MODELLED', src,
              isFive8 ? '5/8 λ whip length (bracket to tip = 0.625 λ, or shortened at coil minimum).'
                      : 'Resonant whip length (X = 0) for this ground system and soil.', {}) }
    ];
    if (Math.abs(trimPct) > 1e-6 && !noData) {
      details.push({ label: 'Trimmed whip (' + sgn(trimPct, 1) + '%)',
        q: q(actualWhipFt, ftInStr(actualWhipFt), '', 'MATH', 'resonant whip × (1 + trim %)', 'User trim offset.', {}) });
    }
    if (hasCoil) {
      details.push({ label: 'Loading coil inductance', q: noData ? q(null, '—', 'µH', 'NODATA', src, 'No data.', {})
          : q(res.coil_uH, fmt(res.coil_uH, 2), 'µH', 'MODELLED', src,
              'Coil inductance at resonance (' + (loadingMode === 'mo3' ? 'Hustler MO-3 + JPC-350' : 'base JPC-350') + ').', {}) });
    }
    details.push(
      { label: 'Sky radiation efficiency', q: (noData || res.eff === null) ? q(null, '—', '%', 'NODATA', src, 'No data.', {})
          : q(100 * Math.pow(10, (res.eff + (loadingMode !== 'mo3' ? -coilLossQDb : deltaQDb)) / 10),
              fmt(100 * Math.pow(10, (res.eff + (loadingMode !== 'mo3' ? -coilLossQDb : deltaQDb)) / 10), 1), '%',
              'MODELLED', src, 'AGT-corrected share of feedpoint power radiated into the upper hemisphere.', {}) },
      { label: 'Feedpoint R', q: rFeedQ },
      { label: 'Feedpoint X', q: xFeedQ },
      { label: 'SWR at antenna', q: swrFeedQ },
      { label: 'SWR at radio', q: q(st.swrRad, isFinite(st.swrRad) ? fmt(st.swrRad, 2) + ':1' : '—', '',
          isFinite(st.swrRad) ? 'DERIVED' : 'NODATA', D.coax.swr_at_radio_form.src, 'SWR seen at the transceiver.', {}) },
      { label: 'Choke (modelled)', q: q(band.id === '80m' ? 16 : 13,
          band.id === '80m' ? '16 T RG-400 on #31 (8.1 kΩ)' : '13 T RG-400 on #31 (K9YC)', '', 'STANDARD',
          'docs/project-mandate.md §6.2', 'K9YC choke included directly in the NEC-2 sweep.', {}) }
    );

    var drawing = {
      kind: isFive8 ? 'five8' : 'quarter',
      whipFt: actualWhipFt || band.quarter_wave_ft.v,
      radialFt: c.radialFt,
      radials: nRad,
      layout: layout,
      heightIn: c.radialHeightIn,
      tipHeightIn: tipFt === null ? c.radialHeightIn : tipFt * 12,
      slope: tipFt === null ? 'flat' : (tipFt < feedFt ? 'droop' : 'raised'),
      coilAt: hasCoil ? (loadingMode === 'mo3' ? 0.22 : 0.03) : null,
      tophat: false, riserFt: 0,
      quarterWaveFt: band.quarter_wave_ft.v
    };

    var effNetDb = (!noData && res.eff !== null)
      ? res.eff + (loadingMode === 'mo3' ? deltaQDb : -coilLossQDb) : null;

    return finishSweepModel(c, D, band, cable, st, {
      radiator: isFive8 ? 'five8' : 'quarter',
      feedFt: c.feedFt,
      antRowLabel: (isFive8 ? '5/8 λ vertical' : (band.loaded_band ? 'Loaded λ/4 vertical' : 'Full-size λ/4 vertical')) +
                   ' + ground + soil (DX 5–20°)',
      antRowRef: nRad + ' × ' + fmt(c.radialFt, 1) + ' ft' + (layout === 'pair90' ? ' at 90°' : '') +
                 ', feed ' + fmt(feedFt, 1) + ' ft' + (tipFt !== null ? ', tips ' + fmt(tipFt, 1) + ' ft' : ' flat') +
                 ', ' + soilLabel(c),
      dxQ: dxQ,
      loss2Label: loss2Label,
      loss2Ref: loss2Ref,
      loss2Q: loss2Q,
      loss2PowerDb: 0,    // already included in effNetDb
      effDb: effNetDb,
      rFeedQ: rFeedQ,
      xFeedQ: xFeedQ,
      swrFeedQ: swrFeedQ,
      impSourceRow: q(isFive8 ? 'rev-4 fine 0.25 ft NEC-2' : 'rev-4 NEC-2 sweep',
        isFive8 ? 'rev-4 fine 0.25 ft NEC-2' : 'rev-4 NEC-2 sweep', '', 'MODELLED', src,
        'AGT-corrected feedpoint impedance from the rev-4 sweep table.', { engine: eng, ground: gnd }),
      smithCaveat: 'Rev-4 PyNEC / NEC-2 over Sommerfeld-Norton real ground (AGT-corrected R' +
                   (isFive8 ? ', 0.25 ft fine grid' : '') + '). Unvalidated on owner\'s stepped whip.',
      refuse: noData ? 'geometry outside rev-4 sweep grid' : coilRefuse,
      flags: res ? res.flags : ['NO_DATA'],
      details: details,
      warnings: warnings,
      drawing: drawing,
      resWhipFt: resWhipFt,
      elecLam: (actualWhipFt || 0) / (L.LAMBDA_FT / fMhz),
      loadingAllowed: band.loaded_band && !isFive8,
      hasCoil: hasCoil,
      coilObj: coilObj,
      effPlacement: 'elevated'
    });
  }

  /* ============================================================ D4: EFHW */
  function evaluateEfhw(c, D, tables) {
    var band = M.bandById(D, c.band);
    var cable = M.cableById(D, c.cable);
    var T = tables.efhw;
    var sig = soilSigma(c) || 0.005;
    var src = D.sweep_meta.source.src;
    var eng = D.sweep_meta.source.engine;
    var gnd = D.sweep_meta.source.ground;

    var opts = L.efhwOptions(T, band.sweep_band);
    var geom = c.efhwGeom;
    if (!opts.geometries.some(function (g) { return g.geometry === geom; })) {
      // Prefer sloper feed-low if present, else first geometry
      var pref = opts.geometries.filter(function (g) { return g.geometry.indexOf('sloper feed-low') >= 0; });
      geom = (pref[0] || opts.geometries[0]).geometry;
    }
    var ret = c.efhwRet;
    if (opts.rets.indexOf(ret) < 0) ret = opts.rets[0];
    var variants = L.efhwReturnVariants(T, band.sweep_band, geom, ret);
    var vPick = variants[0];
    // Prefer K9YC choke, 13 ft ground counterpoise by default when variant not explicitly chosen
    if (c.efhwVariant) {
      variants.forEach(function (v) { if (v.label === c.efhwVariant) vPick = v; });
    } else {
      var k9 = variants.filter(function (v) { return v.choke_rs === 'k9yc' && (v.cp_ft === 13 || v.cp_ft === null) && (v.cp_route === 'ground' || v.cp_route === null); });
      if (k9.length) vPick = k9[0];
      else {
        var k9any = variants.filter(function (v) { return v.choke_rs === 'k9yc'; });
        if (k9any.length) vPick = k9any[0];
      }
    }
    var coaxFt = Number(c.efhwCoaxFt) || 25;
    if (opts.coax_ft.indexOf(coaxFt) < 0) coaxFt = opts.coax_ft.indexOf(25) >= 0 ? 25 : opts.coax_ft[0];
    var ratio = Number(c.efhwRatio) || 49;
    var xfmrDb = isFinite(Number(c.efhwXfmrDb)) ? Math.max(0, Math.min(3, Number(c.efhwXfmrDb))) : D.sweep_meta.efhw_xfmr_loss_db.v;

    var res = L.lookupEfhw(T, {
      band: band.sweep_band, geometry: geom, ret: ret,
      cp_ft: vPick ? vPick.cp_ft : null, cp_route: vPick ? vPick.cp_route : null,
      choke_rs: vPick ? vPick.choke_rs : null, choke_at_ft: vPick ? vPick.choke_at_ft : null,
      coax_ft: coaxFt, soil: sig
    });

    var warnings = [];
    function warn(level, title, body, cite) {
      warnings.push({ level: level, title: title, body: body, cite: cite || src });
    }

    var noData = !res || res.flags.indexOf('NO_DATA') >= 0 || res.flags.indexOf('OUT_OF_SOIL_SPAN') >= 0;
    var nq = !noData && res.dx_mean === null;
    if (noData) {
      warn('stop', 'EFHW configuration not in rev-4 matrix',
        'No modelled row exists for this combination (for example, 6 m vertical on a 32.8 ft mast cannot use 25 ft coax).', src);
    } else if (nq) {
      warn('stop', 'Gain is n/q (not quotable) for this EFHW setup',
        'This setup failed NEC-2 AGT, flux-twin energy budget, or 0.50 dB segment convergence (gain_rule: ' +
        res.gain_rule + (res.row_flags.length ? '; flags: ' + res.row_flags.join(', ') : '') +
        '). Per mandate §4.1, unreliable gains are never displayed.', src);
    }
    if (!noData && res.row_flags.indexOf('RR') >= 0) {
      warn('warn', 'Resonant return path (RR)',
        'The coax shield or counterpoise is near a half-wave resonance on this band, drawing high return current and shifting impedance/pattern.', src);
    }
    if (!noData && (ret === 'R3' || ret === 'R4')) {
      warn('note', 'No common-mode choke fitted (' + ret + ')',
        'Without a choke, the outside of the coax shield carries ' + (res.sh_share !== null ? fmt(100 * res.sh_share, 0) + '%' : 'a large share') +
        ' of the return current back toward the radio, raising RF-in-shack and receive-noise risk.', src);
    }

    // Coax-side impedance after N^2 unun (49:1, 56:1, 64:1)
    var Rant = noData ? null : (res.R_corr || res.R);
    var Xant = noData ? null : res.X;
    var Rcoax = Rant !== null ? Rant / ratio : null;
    var Xcoax = Xant !== null ? Xant / ratio : null;

    var st = (noData || Rcoax === null)
      ? { db100: lift(cable.db100[band.id], fmt(cable.db100[band.id].v, 2), 'dB/100 ft'),
          ml: cable.db100[band.id].v * coaxFt / 100, swrFeed: Infinity, swrRad: Infinity,
          matchClass: 'beyond', extra: null, atu: null, matchNote: '', refuse: 'no impedance data',
          externalMatch: false, feedpointMatch: false, gRe: 1, gIm: 0 }
      : computeStationMatch(D, band, cable, coaxFt, Rcoax, Xcoax, false);

    // Process efhw_imp in-band sweep & wire-trim SWR at the selected unun ratio
    var efhwImpOut = null;
    if (!noData && res.imp) {
      var swSwrs = res.imp.sweep_R.map(function (rVal, idx) {
        var xVal = res.imp.sweep_X[idx];
        return (rVal === null || xVal === null) ? null : swrFromRX(rVal / ratio, xVal / ratio);
      });
      var validSwrs = swSwrs.filter(function (v) { return v !== null && isFinite(v); });
      var ofSwrs = res.imp.offset_R.map(function (rVal, idx) {
        var xVal = res.imp.offset_X[idx];
        return (rVal === null || xVal === null) ? null : swrFromRX(rVal / ratio, xVal / ratio);
      });
      var bestIdx = -1, bestVal = Infinity;
      ofSwrs.forEach(function (v, idx) { if (v !== null && v < bestVal) { bestVal = v; bestIdx = idx; } });
      efhwImpOut = {
        soil: res.imp.soil,
        f_mhz: res.imp.f_mhz,
        swr: swSwrs,
        minSwr: validSwrs.length ? Math.min.apply(null, validSwrs) : null,
        maxSwr: validSwrs.length ? Math.max.apply(null, validSwrs) : null,
        offset_pct: res.imp.offset_pct,
        offset_swr: ofSwrs,
        bestTrimPct: bestIdx >= 0 ? res.imp.offset_pct[bestIdx] : null,
        bestTrimSwr: bestIdx >= 0 ? bestVal : null
      };
    }

    var dxQ = (noData || nq)
      ? q(null, nq ? 'n/q' : 'no data', 'dBi', 'NODATA', src,
          nq ? 'Gain not quotable (' + res.gain_rule + ').' : 'Not modelled.', {})
      : q(res.dx_mean, sgn(res.dx_mean, 2), 'dBi', 'MODELLED', src,
          'EFHW DX (5–20°) azimuth-mean gain over ' + soilLabel(c) + ' (before transformer loss).',
          { engine: eng, ground: gnd });

    var xfmrQ = q(-xfmrDb, sgn(-xfmrDb, 2), 'dB', 'ASSUMED', D.sweep_meta.efhw_xfmr_loss_db.src,
      'Impedance transformer (' + ratio + ':1) insertion loss. Selectable; typical FT240-43 autotransformer is 0.5–0.8 dB.', {});

    var rFeedQ = Rcoax === null ? q(null, '—', 'Ω', 'NODATA', src, 'No data.', {})
      : q(Rcoax, fmt(Rcoax, 1), 'Ω', 'DERIVED', src,
          'Coax-side R = antenna R (' + fmt(Rant, 0) + ' Ω) ÷ ' + ratio + '.', { engine: eng, ground: gnd });
    var xFeedQ = Xcoax === null ? q(null, '—', 'Ω', 'NODATA', src, 'No data.', {})
      : q(Xcoax, sgn(Xcoax, 1), 'Ω', 'DERIVED', src,
          'Coax-side X = antenna X (' + sgn(Xant, 0) + ' Ω) ÷ ' + ratio + '.', {});
    var swrFeedQ = (noData || !isFinite(st.swrFeed)) ? q(null, '—', '', 'NODATA', src, 'No data.', {})
      : q(st.swrFeed, fmt(st.swrFeed, 2) + ':1', '', 'DERIVED', src,
          'SWR at coax side of ' + ratio + ':1 unun.', { inputs: [rFeedQ, xFeedQ] });

    var details = [
      { label: 'Wire length', q: noData ? q(null, '—', '', 'NODATA', src, 'No data.', {})
          : q(res.wire_ft, ftInStr(res.wire_ft), '', 'MODELLED', src, 'Radiating wire length in rev-4 EFHW matrix.', {}) },
      { label: 'Geometry', q: q(geom, geom, '', 'STANDARD', src, 'Selected EFHW field shape.', {}) },
      { label: 'Return path', q: q(ret, ret + ' — ' + (vPick ? vPick.label : ''), '', 'STANDARD', src, 'Return path & choke.', {}) },
      { label: 'Soil', q: q(sig, soilLabel(c), '', 'STANDARD', src, 'Soil conductivity (log-σ interpolated across 4 soils).', {}) },
      { label: 'DX horizon gain (5–20° mean)', q: dxQ },
      { label: 'Regional gain (20–45° mean)', q: (noData || nq) ? q(null, nq ? 'n/q' : '—', 'dBi', 'NODATA', src, 'Not quotable.', {})
          : q(res.reg_mean, sgn(res.reg_mean, 2), 'dBi', 'MODELLED', src, 'Regional 20–45° azimuth-mean gain (before transformer loss).', { engine: eng, ground: gnd }) },
      { label: 'Weakest direction (DX)', q: (noData || nq) ? q(null, nq ? 'n/q' : '—', '', 'NODATA', src, 'Not quotable.', {})
          : q(res.dx_weak, res.dx_weak || '—', '', 'MODELLED', src, 'Depth of weakest DX azimuth below mean.', {}) },
      { label: 'Return current on counterpoise', q: (noData || res.cp_share === null) ? q(null, '—', '%', 'NODATA', src, 'No counterpoise or unmeasured.', {})
          : q(100 * res.cp_share, fmt(100 * res.cp_share, 1), '%', 'MODELLED', src,
              'Share of return current flowing on the counterpoise wire (can exceed 100% when out of phase with shield).', {}) },
      { label: 'Return current on coax shield', q: (noData || res.sh_share === null) ? q(null, '—', '%', 'NODATA', src, 'No data.', {})
          : q(100 * res.sh_share, fmt(100 * res.sh_share, 1), '%', 'MODELLED', src,
              'Share of return current flowing on the outside of the coax shield.', {}) },
      { label: 'Antenna-side Z (before unun)', q: noData ? q(null, '—', 'Ω', 'NODATA', src, 'No data.', {})
          : q(Rant, fmt(Rant, 0) + (Xant >= 0 ? ' + j' : ' − j') + fmt(Math.abs(Xant), 0), 'Ω', 'MODELLED', src,
              'Feed impedance at the high-Z end of the wire before the ' + ratio + ':1 transformer.', {}) },
      { label: 'Coax-side Z (after ' + ratio + ':1)', q: rFeedQ },
      { label: 'SWR at transformer', q: swrFeedQ },
      { label: 'SWR at radio', q: q(st.swrRad, isFinite(st.swrRad) ? fmt(st.swrRad, 2) + ':1' : '—', '',
          isFinite(st.swrRad) ? 'DERIVED' : 'NODATA', D.coax.swr_at_radio_form.src, 'SWR seen at the transceiver.', {}) }
    ];
    if (efhwImpOut && efhwImpOut.minSwr !== null) {
      details.push({
        label: 'In-band SWR span (' + efhwImpOut.soil + ' soil)',
        q: q(efhwImpOut.minSwr, fmt(efhwImpOut.minSwr, 2) + ' – ' + fmt(efhwImpOut.maxSwr, 2) + ':1', '',
          'MODELLED', 'tools/efhw_imp_table.py',
          'Across ' + fmt(efhwImpOut.f_mhz[0], 3) + '–' + fmt(efhwImpOut.f_mhz[efhwImpOut.f_mhz.length - 1], 3) +
          ' MHz at ' + ratio + ':1 unun (raw NEC antenna-side Z).', {})
      });
      if (efhwImpOut.bestTrimPct !== null) {
        details.push({
          label: 'Best wire trim (in sweep)',
          q: q(efhwImpOut.bestTrimPct, sgn(efhwImpOut.bestTrimPct, 1) + '% → ' + fmt(efhwImpOut.bestTrimSwr, 2) + ':1', '',
            'MODELLED', 'tools/efhw_imp_table.py',
            'Wire length trim offset giving lowest centre-frequency SWR at ' + ratio + ':1.', {})
        });
      }
    }

    var drawing = {
      kind: 'efhw',
      geometry: geom,
      wireFt: noData ? 63 : res.wire_ft,
      ret: ret,
      cpFt: vPick ? vPick.cp_ft : null,
      cpRoute: vPick ? vPick.cp_route : null,
      chokeAtFt: vPick ? vPick.choke_at_ft : null,
      hasChoke: ret === 'R1' || ret === 'R2' || ret === 'R5' || ret === 'R6',
      coaxFt: coaxFt,
      whipFt: 29, radialFt: 20, radials: 1, heightIn: 60, slope: 'flat', riserFt: 0, quarterWaveFt: band.quarter_wave_ft.v
    };

    return finishSweepModel(c, D, band, cable, st, {
      radiator: 'efhw',
      feedFt: coaxFt,
      antRowLabel: 'EFHW + soil (DX 5–20°, before unun)',
      antRowRef: geom + ' · ' + ret + ', ' + coaxFt + ' ft coax, ' + soilLabel(c),
      dxQ: dxQ,
      loss2Label: 'Unun transformer (' + ratio + ':1)',
      loss2Ref: 'Selectable assumption (' + fmt(xfmrDb, 2) + ' dB)',
      loss2Q: xfmrQ,
      loss2PowerDb: -xfmrDb,
      effDb: (!noData && !nq) ? res.eff : null,
      rFeedQ: rFeedQ,
      xFeedQ: xFeedQ,
      swrFeedQ: swrFeedQ,
      impSourceRow: q('rev-4 EFHW NEC-2', 'rev-4 EFHW NEC-2', '', 'MODELLED', src,
        'NEC-2 EFHW feed impedance scaled by 1/' + ratio + '.', { engine: eng, ground: gnd }),
      smithCaveat: 'Rev-4 PyNEC / NEC-2 EFHW impedance divided by ' + ratio + ':1 unun ratio. Unvalidated on owner\'s EFHW-4010.',
      refuse: noData ? 'EFHW setup not modelled' : (nq ? 'EFHW gain not quotable (' + res.gain_rule + ')' : null),
      flags: res ? res.flags : ['NO_DATA'],
      details: details,
      efhwImp: efhwImpOut,
      warnings: warnings,
      drawing: drawing,
      resWhipFt: null,
      elecLam: (noData ? 0 : res.wire_ft) / (L.LAMBDA_FT / band.f_mhz.v),
      loadingAllowed: false,
      hasCoil: false,
      effPlacement: 'elevated'
    });
  }

  /* Decide whether a vertical quarter-wave configuration is inside the rev-4 sweep domain. */
  function inQuarterSweep(c) {
    if (c.placement !== 'elevated') return false;
    if (c.radials < 1 || c.radials > 4) return false;
    if (c.radialHeightIn < 12 || c.radialHeightIn > 144) return false;
    if (soilSigma(c) === null) return false;
    return true;
  }

  var API = {
    evaluateVertical: evaluateVertical,
    evaluateEfhw: evaluateEfhw,
    inQuarterSweep: inQuarterSweep,
    soilSigma: soilSigma,
    SWEEP_SOILS: SWEEP_SOILS,
    ftInStr: ftInStr
  };
  root.SweepEngine = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
