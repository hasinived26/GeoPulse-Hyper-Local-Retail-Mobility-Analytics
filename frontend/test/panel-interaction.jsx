// Headless test of the control panel: does clicking really change what the map shows?
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<!doctype html><div id="root"></div>', { url: 'http://localhost/' });
globalThis.window = dom.window;
globalThis.document = dom.window.document;
Object.defineProperty(globalThis, 'navigator', { value: dom.window.navigator, configurable: true });
globalThis.HTMLInputElement = dom.window.HTMLInputElement;
globalThis.IS_REACT_ACT_ENVIRONMENT = true;
globalThis.fetch = async () => ({ ok: true, status: 200, json: async () => ({ version: 8, sources: {}, layers: [] }), text: async () => '{}' });
process.on('unhandledRejection', (e) => console.log('unhandled:', String(e).slice(0, 120)));

const React = (await import('react')).default;
const { act } = await import('react');
const { createRoot } = await import('react-dom/client');
const { Provider } = await import('react-redux');
const reduxMod = await import('redux');
const redux = { ...(reduxMod.default || {}), ...reduxMod };
const reducersMod = await import('@kepler.gl/reducers');
const R = { ...(reducersMod.default || {}), ...reducersMod };
const keplerGlReducer = (reducersMod.default && reducersMod.default.default) || reducersMod.default;
const actionsMod = await import('@kepler.gl/actions');
const { addDataToMap, registerEntry } = { ...(actionsMod.default || {}), ...actionsMod };
const procMod = await import('@kepler.gl/processors');
const { processCsvData } = { ...(procMod.default || {}), ...procMod };
const h3 = (await import('h3-js')).default;
const { buildConfig, KEPLER_ID } = await import('../src/mapConfig.js');
const { default: Panel } = await import('../src/Panel.jsx');

const store = redux.createStore(
  redux.combineReducers({ keplerGl: keplerGlReducer }), {},
  redux.compose(redux.applyMiddleware(...R.enhanceReduxMiddleware([])))
);
store.dispatch(registerEntry({ id: KEPLER_ID }));
const cells = (h3.kRing || h3.gridDisk)((h3.geoToH3 || h3.latLngToCell)(39.975, 116.331, 9), 1).map((c) => c.toLowerCase());
let hexCsv = 'hex_id,period,hour_of_day,unique_visitors,pings\n';
cells.forEach((c, i) => ['h08', 'h12', 'h13', 'morning', 'evening', 'all'].forEach((p) => { hexCsv += `${c},${p},,${3 + i},9\n`; }));
store.dispatch(addDataToMap({
  datasets: [
    { info: { id: 'hex_hourly', label: 'x' }, data: processCsvData(hexCsv) },
    { info: { id: 'stores', label: 's' }, data: processCsvData('store_id,name,lat,lon\nA,Store A,39.975,116.331\nB,Store B,39.982,116.327\n') },
  ],
  options: { centerMap: false, readOnly: true },
  config: buildConfig({}),
}));
await new Promise((r) => setTimeout(r, 400));

const overlapRows = [
  { store_a: 'A', store_b: 'B', time_window: 'morning', people_at_a: '40', people_both: '13', overlap_pct_of_a: '32.5' },
  { store_a: 'A', store_b: 'B', time_window: 'evening', people_at_a: '30', people_both: '5', overlap_pct_of_a: '16.7' },
  { store_a: 'A', store_b: 'B', time_window: 'all', people_at_a: '90', people_both: '20', overlap_pct_of_a: '22.2' },
];
const container = document.getElementById('root');
const root = createRoot(container);
await act(async () => { root.render(React.createElement(Provider, { store }, React.createElement(Panel, { overlapRows }))); });

const filterValue = () => JSON.stringify(store.getState().keplerGl[KEPLER_ID].visState.filters[0].value);
const visibleRows = () => store.getState().keplerGl[KEPLER_ID].visState.datasets.hex_hourly.filteredIndex.length;
const click = async (el) => { await act(async () => { el.dispatchEvent(new window.MouseEvent('click', { bubbles: true })); }); };
const byText = (tag, text) => [...container.querySelectorAll(tag)].find((e) => e.textContent.trim().startsWith(text));
let failures = 0;
const check = (name, ok, extra = '') => { if (!ok) failures++; console.log(ok ? 'PASS' : 'FAIL', name, extra); };

check('title shown', container.textContent.includes('Where do people go?'));
check('starts on morning filter', filterValue() === '["morning"]', filterValue());
check('overlap sentence uses the data', container.textContent.includes('32.5%') && container.textContent.includes('13 of 40 people'));

await click(byText('button', 'Evening'));
check('Evening click -> filter evening', filterValue() === '["evening"]', filterValue() + ' rows=' + visibleRows());

await click(byText('button', 'One hour'));
const slider = container.querySelector('input[type=range]');
check('slider appears for One hour', !!slider);
const TestUtils = (await import('react-dom/test-utils')).default || (await import('react-dom/test-utils'));
await act(async () => { TestUtils.Simulate.change(slider, { target: { value: '12' } }); });
console.log('label after slider change =', container.querySelector('strong').textContent);
check('slider to 12 -> filter h12', filterValue() === '["h12"]', filterValue() + ' rows=' + visibleRows());

await click(byText('button', 'Play the day'));
await act(async () => { await new Promise((r) => setTimeout(r, 1200)); });
check('play advances to 13:00', filterValue() === '["h13"]', filterValue());
await click(byText('button', 'Pause'));

await click(byText('button', 'All day'));
check('All day click -> filter all', filterValue() === '["all"]', filterValue());

const box = container.querySelector('input[type=checkbox]');
await click(box);
const vis = store.getState().keplerGl[KEPLER_ID].visState.layers.find((l) => l.id === 'store-layer').config.isVisible;
check('checkbox hides the store circles', vis === false);
console.log(failures ? `${failures} FAILED` : 'ALL PASSED');
root.unmount();
process.exit(failures ? 1 : 0);
