import React, { useEffect, useState } from 'react';
import { useDispatch } from 'react-redux';
import KeplerGl from '@kepler.gl/components';
import { addDataToMap, setMapControlVisibility } from '@kepler.gl/actions';
import { MAP_CONTROLS } from '@kepler.gl/constants';
import { processCsvData } from '@kepler.gl/processors';
import Panel from './Panel.jsx';
import { lowerCaseHeader, parseCsv } from './csv.js';
import { HEX_DATASET, KEPLER_ID, STORE_DATASET, buildConfig } from './mapConfig.js';
import { PALETTE, keplerTheme } from './theme.js';

// The base map (CARTO Voyager) needs no token. A Mapbox token is only needed for Mapbox-hosted styles.
const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN || '';

// Files you export from Snowflake and put in public/data/. A missing file is skipped.
const FILES = [
  { id: HEX_DATASET, label: 'People per hexagon', url: '/data/hex_hourly.csv' },
  { id: STORE_DATASET, label: 'Stores', url: '/data/stores.csv' },
];
const OVERLAP_URL = '/data/overlap.csv';

async function fetchText(url) {
  try {
    const res = await fetch(url);
    if (!res.ok) return null;
    const text = await res.text();
    // The dev server answers unknown paths with index.html; ignore that.
    return text.trimStart().startsWith('<') ? null : text;
  } catch {
    return null;
  }
}

export default function App() {
  const dispatch = useDispatch();
  const [size, setSize] = useState({ width: window.innerWidth, height: window.innerHeight });
  const [overlapRows, setOverlapRows] = useState([]);
  const [hasPeriod, setHasPeriod] = useState(true);
  const [missing, setMissing] = useState([]);

  useEffect(() => {
    const onResize = () => setSize({ width: window.innerWidth, height: window.innerHeight });
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  useEffect(() => {
    (async () => {
      const datasets = [];
      const notFound = [];
      let period = true;
      let center;
      for (const f of FILES) {
        const raw = await fetchText(f.url);
        if (!raw) { notFound.push(f.url); continue; }
        const text = lowerCaseHeader(raw);
        if (f.id === HEX_DATASET) period = text.split(/\r?\n/, 1)[0].split(',').includes('period');
        if (f.id === STORE_DATASET) {
          const rows = parseCsv(text).filter((r) => r.lat && r.lon);
          if (rows.length) {
            center = [
              rows.reduce((s, r) => s + Number(r.lat), 0) / rows.length,
              rows.reduce((s, r) => s + Number(r.lon), 0) / rows.length,
            ];
          }
        }
        datasets.push({ info: { id: f.id, label: f.label }, data: processCsvData(text) });
      }
      const overlapText = await fetchText(OVERLAP_URL);
      if (overlapText) setOverlapRows(parseCsv(overlapText));
      else notFound.push(OVERLAP_URL);

      setHasPeriod(period);
      setMissing(notFound);
      if (datasets.length) {
        dispatch(addDataToMap({
          datasets,
          options: { centerMap: false, readOnly: true },
          config: buildConfig({ center, withPeriodFilter: period }),
        }));
        // Hide Kepler's own round buttons (legend, 3D, split map ...): our panel replaces them.
        Object.values(MAP_CONTROLS).forEach((id) => dispatch(setMapControlVisibility(id, false)));
      }
    })();
  }, [dispatch]);

  return (
    <div style={{ position: 'absolute', inset: 0, background: PALETTE.page }}>
      <KeplerGl
        id={KEPLER_ID}
        theme={keplerTheme}
        mapboxApiAccessToken={MAPBOX_TOKEN}
        width={size.width}
        height={size.height}
        readOnly
      />
      <Panel overlapRows={overlapRows} hasPeriod={hasPeriod} missing={missing} />
    </div>
  );
}
