# GeoPulse: Hyper-Local Retail Mobility Analytics

## The question this project answers

> If a coffee chain opens **Store B** at a new spot, how many of the people who
> already walk past **Store A** in the morning would also walk past Store B?

A high overlap means Store B would mostly share customers with Store A
(cannibalization). A low overlap means Store B reaches new people.

## How it works, in plain words

1. Take location dots (GPS pings) from many devices.
2. Draw a 500 m circle around each store.
3. For every dot, find out which circle (if any) it falls in.
4. Count **distinct people** per store per hour (not dots, because one person
   produces thousands of dots).
5. Compare the people at Store A with the people at Store B to get the overlap.
6. Show it on an animated map.
7. Rerun everything automatically.

## Pipeline

```
GeoLife GPS files -> clean (Python) -> Snowflake raw.pings
   -> spatial join (Sedona/PySpark, local) -> upload matches to Snowflake
   -> dbt models (hourly visitors, overlap) -> Kepler.gl map -> scheduled runs
```

All Snowflake steps are done in the browser (Snowsight). No keys or passwords are
used from this laptop. The Sedona job only reads and writes local files.

## Status

| Phase | What | State |
|---|---|---|
| 1 | Get data, clean it, load into Snowflake, verify | Done |
| 2 | Spatial join (Sedona) + dbt hourly visitor tables | In progress |
| 3 | Overlap (cannibalization) logic + map | Not started |
| 4 | Scheduling + polish | Not started |

## Data

- **Dataset:** GeoLife GPS Trajectories 1.3, Microsoft Research Asia
  (about 180 users, mostly in Beijing). See the User Guide inside the download
  for the citation requests.
- **Not stored in this repo.** Download it and place it under `data/raw/`.
- **Time zone:** raw timestamps are GMT. The pipeline adds 8 hours to get
  Beijing time (`ts_local`).
- Data decisions: [docs/data_decisions.md](docs/data_decisions.md)
- Definitions (visit, catchment, cannibalization): [docs/definitions.md](docs/definitions.md)

## Setup

Two Python environments, because Spark and the rest fight over library versions.

```bash
# main environment: cleaning, checks, local answer key
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

# Spark environment: Sedona spatial join (needs Java 11 and Python 3.10 or 3.11)
py -3.11 -m venv .venv-spark
.venv-spark\Scripts\activate
pip install -r requirements-spark.txt
python spatial/spark_session.py    # should print "Sedona is working."
```

## Run order

Run everything from the repo root.

**Phase 1 (done), main environment**
```bash
python ingestion/clean_and_export.py --users 182     # clean raw files (offset +8 is the default)
python ingestion/check_data.py                       # row counts, hour-of-day, scatter plot
python ingestion/pick_stores.py --save               # choose Store A and B -> data/stores.csv
python ingestion/crosscheck_local.py                 # local answer key (pandas)
```
In Snowsight: run `ingestion/snowflake_setup.sql`, upload `data/processed/*.csv.gz`
into `pings_load` with the Load data wizard, build `raw.pings`, then run
`ingestion/verify_snowflake.sql` and compare with the local numbers.

**Phase 2**
1. Snowsight: run `spatial/snowsight_phase2_setup.sql` (creates `stores` and an empty `ping_store_matches`).
2. Snowsight: run `spatial/sql_baseline.sql` (the same join in plain SQL, as a cross-check).
3. Spark environment: `python spatial/spatial_join.py` -> `data/matches/matches.csv.gz`.
4. Snowsight: upload `data/matches/matches.csv.gz` into `raw.ping_store_matches` (skip the header line).
5. Snowsight Workspaces: create a dbt project from `dbt_geopulse/`, then Build (models + tests).

## Repo layout

```
data/
  raw/            original GeoLife download (git-ignored)
  processed/      cleaned per-user files (git-ignored, recreated by the script)
  matches/        Sedona output (git-ignored)
  samples/        tiny example CSV
  stores.csv      the two stores used in the analysis
docs/             definitions, data decisions, notes
ingestion/        Phase 1 scripts and Snowflake SQL
spatial/          Sedona job, SQL baseline, Snowsight setup SQL
dbt_geopulse/     dbt project (staging + marts + tests)
archive/          earlier attempts (Python login to Snowflake), not used
```

## Results so far (fill in as you go)

- Users processed: ___
- Dots kept after cleaning: ___
- Store A: ___ people within 500 m (morning: ___)
- Store B: ___ people within 500 m (morning: ___)
- Morning overlap (people at both A and B / people at A): ___ %
- Sedona vs SQL baseline vs pandas agree: yes / no (details in docs/data_decisions.md)

## Limitations

- The data covers only about 180 people, so results describe **them**, not the whole city.
- GeoLife is from 2007 to 2012 and is dense (a dot every few seconds), unlike typical phone-app location data.
- Store locations were chosen from the busiest places in the data, not from a real store list.
