# GeoPulse map

A simple map of where people go. Beige and olive, with orange for whatever you select.
The map reads CSV files exported from Snowflake (a web page cannot safely hold Snowflake
credentials, so there is no live connection).

## Run it

Needs Node 20 or newer.

```bash
cd frontend
npm install --legacy-peer-deps
npm run dev            # open the address it prints
```

No map token is needed: the base map is CARTO Voyager.

## Data files (put them in `public/data/`)

| File | Comes from |
|---|---|
| `hex_hourly.csv` | query 1 in `spatial/phase3_exports.sql` (needs the table `fct_hex_period_footfall`) |
| `stores.csv` | query 2 in `spatial/phase3_exports.sql` |
| `overlap.csv` | query 3 in `spatial/phase3_exports.sql` |

Snowflake writes UPPERCASE column names. That is fine: the app lowercases them.

## How to use the map

1. **Pick a time**: Morning, Evening, All day, or One hour (then use the slider).
   "Play the day" steps through the 24 hours.
2. **Store circles**: tick the box to show or hide the 500 m circle around each store.
3. **Do the stores share customers?**: the bars show, for each time window, the share of
   people at one store who also pass the other. The bar for the time you picked turns orange.

## Where to change things

| To change | Edit |
|---|---|
| Colours | `src/theme.js` (one `PALETTE` and the hexagon colour list) |
| Layers, 3D height, circle size, tooltip, base map | `src/mapConfig.js` |
| Wording, buttons, layout | `src/Panel.jsx` |

## Tests

`npm test` runs a headless check that the map config loads, and that clicking the buttons
really changes what the map shows. (It does not open a browser.)

`npm run build` makes a production copy in `dist/`. It needs plenty of memory; the script
already raises Node's limit.
