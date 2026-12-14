# GeoPulse: Demo Script (about 5 minutes)

## Before you start
- Terminal open in the project folder; Snowflake worksheet open; browser tab ready at http://localhost:5173/ (run `npm run dev` in `dashboard`).
- Backup: screenshots in `docs/` and `output_mock/summary.md`.

## 1. Data and local pipeline (1.5 min)
```
python data_gen\generate_pings.py --devices 3000 --days 5 --out data_mock
python -c "from local_pipeline.local_pipeline import main; main('data_mock','output_mock')"
python plot_footfall.py output_mock
```
Say: 3,000 devices, 474,408 pings; 500 m catchment; footfall chart shows commuter peaks.

## 2. Tests (30 sec)
```
python -m pytest tests -q
```

## 3. Snowflake (1 min)
Run `SELECT * FROM GEOPULSE.RAW.STORE_OVERLAP ORDER BY existing;` and explain 49.0 / 76.8 / 12.3 percent.

## 4. dbt (30 sec)
```
cd dbt_geopulse
dbt run
dbt test
```

## 5. Map (1 min)
Open the dashboard, press play on the time slider, point out the morning and evening peaks.

## 6. Close (30 sec)
Results are from simulated data. Next: validate on a larger real dataset, run Sedona at scale, schedule with Airflow.

## If something fails
Show the saved results (`output_mock/summary.md`, map screenshots) and say they come from the earlier run.
