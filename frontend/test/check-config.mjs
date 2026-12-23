// Headless check: does Kepler accept our config and does the period filter really filter?
// The sandbox has no internet: pretend the base-map style download works.
globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({ version: 8, sources: {}, layers: [] }), text: async () => '{}' });
process.on('unhandledRejection', (e) => console.log('unhandled:', String(e).slice(0, 120)));
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { applyMiddleware, combineReducers, compose, createStore } = require('redux');
const reducersMod = require('@kepler.gl/reducers');
const keplerGlReducer = reducersMod.default || reducersMod;
const { addDataToMap, registerEntry, setFilter, layerConfigChange, setMapControlVisibility } = require('@kepler.gl/actions');
const { processCsvData } = require('@kepler.gl/processors');
const { MAP_CONTROLS } = require('@kepler.gl/constants');
const h3 = require('h3-js');
import { buildConfig, KEPLER_ID } from '../src/mapConfig.js';

const store = createStore(
  combineReducers({ keplerGl: keplerGlReducer }), {},
  compose(applyMiddleware(...reducersMod.enhanceReduxMiddleware([])))
);
store.dispatch(registerEntry({ id: KEPLER_ID }));

// fake data shaped exactly like the Snowflake exports
const toCell = h3.latLngToCell || h3.geoToH3;
const disk = h3.gridDisk || h3.kRing;
const centre = toCell(39.975, 116.331, 9);
const cells = disk(centre, 2).map((c) => c.toLowerCase());
const periods = ['h07', 'h08', 'morning', 'evening', 'all'];
let hexCsv = 'hex_id,period,hour_of_day,unique_visitors,pings\n';
let expectedMorning = 0;
cells.forEach((c, i) => periods.forEach((p, j) => {
  hexCsv += `${c},${p},${p.startsWith('h') ? Number(p.slice(1)) : ''},${2 + ((i * 3 + j) % 7)},10\n`;
  if (p === 'morning') expectedMorning++;
}));
const storesCsv = 'store_id,name,lat,lon,radius_m\nA,Store A,39.975,116.331,500\nB,Store B,39.982,116.327,500\n';

store.dispatch(addDataToMap({
  datasets: [
    { info: { id: 'hex_hourly', label: 'Footfall' }, data: processCsvData(hexCsv) },
    { info: { id: 'stores', label: 'Stores' }, data: processCsvData(storesCsv) },
  ],
  options: { centerMap: false, readOnly: true },
  config: buildConfig({ center: [39.9785, 116.329] }),
}));
await new Promise((r) => setTimeout(r, 500));
Object.values(MAP_CONTROLS).forEach((id) => store.dispatch(setMapControlVisibility(id, false)));

const vis = () => store.getState().keplerGl[KEPLER_ID].visState;
console.log('layers:', vis().layers.map((l) => `${l.id}:${l.type} columnsOK=${l.hasAllColumns()}`).join(' | '));
const hexL = vis().layers.find((l) => l.id === 'hex-layer');
console.log('hex colorField:', hexL.config.colorField && hexL.config.colorField.name,
            '| sizeField:', hexL.config.sizeField && hexL.config.sizeField.name,
            '| 3D:', hexL.config.visConfig.enable3d,
            '| colors:', hexL.config.visConfig.colorRange.colors.length);
console.log('filters:', vis().filters.map((f) => `${f.type} ${JSON.stringify(f.name)} value=${JSON.stringify(f.value)}`).join(' | '));
const count = () => vis().datasets.hex_hourly.filteredIndex.length;
console.log('rows total:', vis().datasets.hex_hourly.length, '| visible with morning filter:', count(), '(expected', expectedMorning + ')');
store.dispatch(setFilter(0, 'value', ['h08']));
console.log('after setFilter h08 -> visible rows:', count(), '(expected', cells.length + ')');
store.dispatch(setFilter(0, 'value', ['all']));
console.log('after setFilter all -> visible rows:', count());
const storeL = vis().layers.find((l) => l.id === 'store-layer');
store.dispatch(layerConfigChange(storeL, { isVisible: false }));
console.log('store layer visible after toggle:', vis().layers.find((l) => l.id === 'store-layer').config.isVisible);
console.log('map style:', store.getState().keplerGl[KEPLER_ID].mapStyle.styleType,
            '| mapState pitch:', store.getState().keplerGl[KEPLER_ID].mapState.pitch);
console.log('MAP_CONTROLS ids:', Object.values(MAP_CONTROLS).join(', '));
console.log('notifications:', JSON.stringify((store.getState().keplerGl[KEPLER_ID].uiState.notifications || []).map((n) => n.message)));
