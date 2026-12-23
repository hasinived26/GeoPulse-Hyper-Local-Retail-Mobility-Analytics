import React, { useEffect, useMemo, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { layerConfigChange, setFilter } from '@kepler.gl/actions';
import { HEX_COLORS, PALETTE } from './theme.js';
import { KEPLER_ID, STORE_LAYER_ID } from './mapConfig.js';

const pad = (n) => String(n).padStart(2, '0');

// The four ways to look at the data. "period" is the value the map filters on.
const MODES = [
  { key: 'morning', label: 'Morning', hint: '07:00 to 10:00', period: 'morning' },
  { key: 'evening', label: 'Evening', hint: '17:00 to 20:00', period: 'evening' },
  { key: 'all', label: 'All day', hint: 'every hour', period: 'all' },
  { key: 'hour', label: 'One hour', hint: 'use the slider', period: null },
];

const WINDOW_LABEL = { morning: 'Morning', evening: 'Evening', all: 'All day' };

const S = {
  panel: {
    position: 'absolute', zIndex: 20, top: 16, left: 16, width: 330, maxHeight: 'calc(100% - 32px)',
    overflowY: 'auto', boxSizing: 'border-box', padding: 18, borderRadius: 14,
    background: PALETTE.card, color: PALETTE.text, border: `1px solid ${PALETTE.border}`,
    boxShadow: '0 8px 24px rgba(58, 63, 38, 0.15)',
    font: '14px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
  },
  h1: { margin: '0 0 4px', fontSize: 20, fontWeight: 650, color: PALETTE.oliveDark },
  lead: { margin: '0 0 14px', color: PALETTE.muted, fontSize: 13 },
  label: { margin: '16px 0 8px', fontSize: 12, letterSpacing: 0.6, textTransform: 'uppercase', color: PALETTE.muted, fontWeight: 600 },
  chips: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 },
  note: { margin: '10px 0 0', fontSize: 13, color: PALETTE.text },
  legendBar: { height: 10, borderRadius: 5, background: `linear-gradient(to right, ${HEX_COLORS.join(', ')})`, border: `1px solid ${PALETTE.border}` },
  legendRow: { display: 'flex', justifyContent: 'space-between', fontSize: 12, color: PALETTE.muted, marginTop: 4 },
  banner: { margin: '12px 0 0', padding: '8px 10px', borderRadius: 8, background: PALETTE.orangeSoft, fontSize: 13 },
};

function chipStyle(selected) {
  return {
    padding: '8px 10px', textAlign: 'left', cursor: 'pointer', borderRadius: 10, font: 'inherit', color: PALETTE.text,
    background: selected ? PALETTE.orangeSoft : '#fff',
    border: `1.5px solid ${selected ? PALETTE.orange : PALETTE.border}`,
  };
}

function Chip({ selected, title, hint, onClick }) {
  return (
    <button type="button" aria-pressed={selected} onClick={onClick} style={chipStyle(selected)}>
      <div style={{ fontWeight: 600 }}>{title}</div>
      <div style={{ fontSize: 12, color: PALETTE.muted }}>{hint}</div>
    </button>
  );
}

export default function Panel({ overlapRows = [], hasPeriod = true, missing = [] }) {
  const dispatch = useDispatch();
  const [mode, setMode] = useState('morning');
  const [hour, setHour] = useState(8);
  const [playing, setPlaying] = useState(false);
  const [pairKey, setPairKey] = useState('');

  const hasFilter = useSelector((s) => (s.keplerGl[KEPLER_ID]?.visState?.filters || []).length > 0);
  const storeLayer = useSelector((s) => (s.keplerGl[KEPLER_ID]?.visState?.layers || []).find((l) => l.id === STORE_LAYER_ID));
  const showStores = storeLayer ? storeLayer.config.isVisible : true;

  const modeInfo = MODES.find((m) => m.key === mode);
  const period = mode === 'hour' ? `h${pad(hour)}` : modeInfo.period;

  // Tell the map which time slice to show.
  useEffect(() => {
    if (hasFilter) dispatch(setFilter(0, 'value', [period]));
  }, [period, hasFilter, dispatch]);

  // Play button: step through the 24 hours, one per second.
  useEffect(() => {
    if (!playing) return undefined;
    const t = setInterval(() => setHour((h) => (h + 1) % 24), 1000);
    return () => clearInterval(t);
  }, [playing]);

  const pairs = useMemo(() => {
    const seen = new Map();
    overlapRows.forEach((r) => {
      const k = `${r.store_a}>${r.store_b}`;
      if (!seen.has(k)) seen.set(k, { key: k, a: r.store_a, b: r.store_b });
    });
    return [...seen.values()];
  }, [overlapRows]);
  const pair = pairs.find((p) => p.key === pairKey) || pairs[0];
  const pairRows = pair ? overlapRows.filter((r) => r.store_a === pair.a && r.store_b === pair.b) : [];
  const rowFor = (w) => pairRows.find((r) => r.time_window === w);

  const pickMode = (key) => { setPlaying(false); setMode(key); };
  const togglePlay = () => {
    if (!playing) setMode('hour');
    setPlaying(!playing);
  };

  const summary = mode === 'hour'
    ? `Showing ${pad(hour)}:00 to ${pad((hour + 1) % 24)}:00.`
    : `Showing the ${modeInfo.label.toLowerCase()} (${modeInfo.hint}).`;

  return (
    <aside style={S.panel} aria-label="Map controls">
      <h1 style={S.h1}>Where do people go?</h1>
      <p style={S.lead}>
        Each hexagon is about 170 m wide. The taller and darker it is, the more different people passed through it.
      </p>

      <div style={S.label}>1. Pick a time</div>
      <div style={S.chips}>
        {MODES.map((m) => (
          <Chip key={m.key} selected={mode === m.key} title={m.label} hint={m.hint} onClick={() => pickMode(m.key)} />
        ))}
      </div>

      {mode === 'hour' && (
        <div style={{ marginTop: 12 }}>
          <input
            type="range" min={0} max={23} value={hour} aria-label="Hour of day"
            onChange={(e) => { setPlaying(false); setHour(Number(e.target.value)); }}
            style={{ width: '100%', accentColor: PALETTE.orange }}
          />
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <strong style={{ fontSize: 18 }}>{pad(hour)}:00</strong>
            <button type="button" onClick={togglePlay} style={{ ...chipStyle(playing), padding: '6px 14px' }}>
              {playing ? 'Pause' : 'Play the day'}
            </button>
          </div>
        </div>
      )}
      {mode !== 'hour' && (
        <button type="button" onClick={togglePlay} style={{ ...chipStyle(false), marginTop: 10, width: '100%', textAlign: 'center' }}>
          Play the day, hour by hour
        </button>
      )}
      <p style={S.note}>{summary}</p>

      <div style={S.label}>Colour key</div>
      <div style={S.legendBar} />
      <div style={S.legendRow}><span>fewer people</span><span>more people</span></div>
      <p style={{ ...S.note, fontSize: 12, color: PALETTE.muted }}>
        Colours are relative to the busiest hexagon in the time you picked.
      </p>

      <div style={S.label}>2. Store circles</div>
      <label style={{ display: 'flex', gap: 8, alignItems: 'center', cursor: 'pointer' }}>
        <input
          type="checkbox" checked={showStores} disabled={!storeLayer}
          onChange={() => storeLayer && dispatch(layerConfigChange(storeLayer, { isVisible: !showStores }))}
          style={{ accentColor: PALETTE.orange, width: 16, height: 16 }}
        />
        Show the 500 m circle around each store
      </label>

      {pair && (
        <>
          <div style={S.label}>3. Do the stores share customers?</div>
          {pairs.length > 1 && (
            <select
              value={pair.key} onChange={(e) => setPairKey(e.target.value)} aria-label="Store pair"
              style={{ width: '100%', padding: 6, marginBottom: 8, borderRadius: 8, border: `1px solid ${PALETTE.border}`, background: '#fff', color: PALETTE.text }}
            >
              {pairs.map((p) => <option key={p.key} value={p.key}>{p.a} and {p.b}</option>)}
            </select>
          )}
          <p style={{ margin: '0 0 8px', fontSize: 13 }}>
            Of the people who pass <strong>Store {pair.a}</strong>, this share also pass <strong>Store {pair.b}</strong>:
          </p>
          {['morning', 'evening', 'all'].map((w) => {
            const r = rowFor(w);
            const pct = r && r.overlap_pct_of_a !== '' ? Number(r.overlap_pct_of_a) : null;
            const active = mode === w;
            return (
              <div key={w} style={{ marginBottom: 8 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, fontWeight: active ? 650 : 400 }}>
                  <span>{WINDOW_LABEL[w]}</span>
                  <span>{pct === null ? 'no data' : `${pct}%`}{r ? ` (${r.people_both} of ${r.people_at_a} people)` : ''}</span>
                </div>
                <div style={{ height: 8, borderRadius: 4, background: '#EAE2CC', marginTop: 3 }}>
                  <div style={{ width: `${pct ?? 0}%`, height: '100%', borderRadius: 4, background: active ? PALETTE.orange : PALETTE.olive }} />
                </div>
              </div>
            );
          })}
        </>
      )}

      {!hasPeriod && (
        <div style={S.banner}>
          The hexagon file has no "period" column, so time selection is off. Re-export <code>hex_hourly.csv</code> with
          query 1 from <code>spatial/phase3_exports.sql</code>.
        </div>
      )}
      {missing.length > 0 && <div style={S.banner}>Missing data files: {missing.join(', ')}</div>}
    </aside>
  );
}
