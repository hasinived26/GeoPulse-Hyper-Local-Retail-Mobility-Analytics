# GeoPulse: Analytics, Snowflake, dbt and Map

Work by Bhoopendra Chauhan (branch `bhoopendra-analytics`). The data-cleaning work on the real GeoLife sample is in `data_generation/` and `docs/` (by the data engineering teammate).

**Question:** if a coffee chain opens a candidate "Store B", how much of an existing store's morning traffic would it share?

## Folder guide

| Folder | What it does |
|---|---|
| `data_gen/` | Generates mock anonymized pings (device_id, lat, lon, ping_ts) and the stores file |
| `local_pipeline/` | Python reference pipeline: 500 m catchment join, hourly footfall, cannibalization, H3 export |
| `local_pipeline/geolife_adapter.py` | Converts the teammate's cleaned GeoLife file into the pipeline input |
| `plot_footfall.py` | Draws the hourly footfall chart |
| `snowflake/setup.sql` | Tables, GEOGRAPHY column, ST_DWITHIN catchment join, footfall and cannibalization SQL |
| `dbt_geopulse/` | dbt models (staging, `fct_footfall_hourly`, `fct_store_overlap`) and 6 data tests |
| `dashboard/` | React + Kepler.gl map of hourly H3 footfall |
| `output_mock/` | Results of the local run (`summary.md`, CSVs, chart) |

## How to run

**1. Local pipeline (no accounts needed)**
```
pip install pandas numpy tabulate h3 matplotlib
python data_gen/generate_pings.py --devices 3000 --days 5 --out data_mock
python -c "from local_pipeline.local_pipeline import main; main('data_mock','output_mock')"
python plot_footfall.py output_mock
```

**2. Snowflake**
Run `snowflake/setup.sql` in a worksheet. Load `data_mock/pings.csv.gz` into `RAW_PINGS_STAGE` using Snowflake's Add Data screen before the `RAW_PINGS` step.

**3. dbt**
Put your connection in `~/.dbt/profiles.yml` (never commit it), then:
```
cd dbt_geopulse
dbt debug
dbt run
dbt test
```

**4. Map**
Copy `output_mock/hex_footfall.csv` and `data_mock/stores.csv` into `dashboard/public/data/`, then:
```
cd dashboard
npm install
npm run dev
```
Open http://localhost:5173/

## Results (simulated data)

- 3,000 devices, 474,408 pings, 4 stores (3 existing, 1 candidate)
- Footfall peaks at the morning and evening commute hours
- Store B shares about 49% of Store A's morning visitors, 77% of C's and 12% of D's (Snowflake run)

These numbers come from generated data. They demonstrate the method, not a real-world finding.

## Not done / future work

Apache Sedona (the spatial join ran in Snowflake instead), Airflow scheduling, validation on a larger real dataset.
