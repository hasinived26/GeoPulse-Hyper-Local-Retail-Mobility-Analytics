# Architecture

```mermaid
flowchart LR
    A[GeoLife GPS files] --> B["clean_and_export.py<br/>time zone, Beijing box, duplicates"]
    B --> C[(data/processed)]
    C --> D["Sedona + PySpark<br/>spatial join"]
    D --> F[matches.csv.gz]
    C -. browser upload .-> E[(Snowflake raw.pings<br/>GEOGRAPHY)]
    F -. browser upload .-> G[(raw.ping_store_matches)]
    E --> H["SQL spatial join<br/>(cross-check)"]
    G --> I["dbt models + tests"]
    H --> I
    E --> I
    I --> J["fct_store_overlap<br/>fct_hex_period_footfall"]
    J -. CSV export .-> K["Kepler.gl map<br/>3D H3 hexagons"]

    subgraph L ["Laptop: Airflow DAG or run_pipeline.py"]
        B
        C
        D
        F
    end
    subgraph S ["Snowflake: Tasks + dbt"]
        E
        G
        H
        I
        J
    end
```

Dotted arrows are the three hand-offs done in the browser: uploading the cleaned pings,
uploading the Sedona result, and downloading the CSVs for the map. They are manual on purpose,
because no Snowflake password or key is stored on the laptop.

## What runs where

| Part | Tool | Scheduled by |
|---|---|---|
| Clean, validate, Sedona spatial join, validate, hand-off file | Python, PySpark, Sedona | Airflow DAG (`dags/geopulse_daily.py`) or `python -m pipeline.run_pipeline` |
| SQL spatial join, dbt build and tests, health log | Snowflake SQL, dbt | Snowflake Tasks (`snowflake/schedule_daily.sql`) |
| Map | Kepler.gl in React | Rebuilt from exported CSV files |

## Why the checks matter

The same numbers are computed three ways (pandas, Snowflake SQL, Sedona) and must agree.
`validate_matches` checks Sedona against pandas on the laptop. The dbt test
`assert_sedona_matches_sql_baseline` checks Sedona against SQL inside Snowflake. If the uploaded
Sedona file ever goes stale, that test fails the nightly run.

## Design decisions

- **Orchestrate where the data lives.** Heavy local work is run by Airflow or a plain runner;
  warehouse work is run by Snowflake itself.
- **Idempotent steps.** Every step can be run again and gives the same result (the clean step
  removes old files first).
- **Fail loudly.** Every step raises an error with a plain message and the runner exits with
  code 1, so any scheduler can alert on it.
