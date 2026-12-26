# Data decisions

## 1. Dataset choice

- **Dataset:** GeoLife GPS Trajectories 1.3 (Microsoft Research Asia)
- **Why real data instead of a generated simulator:** it contains real movement
  and millions of points, which is good for the "does it handle millions of
  points" test later.
- **Trade-off I accept:** no known "right answer" planted in the data, and only
  about 180 people. I verify instead by computing the same numbers two
  different ways (pandas, then Snowflake) and checking they agree.

## 2. Time zone

- Raw timestamps are **GMT** (confirmed).
- Beijing is GMT+8 and has no daylight saving, so `ts_local = raw + 8 hours`.
- The cleaning script uses `--tz-offset 8` (default).
- **Sanity check result:** quietest hours of the day after conversion were **03:00 to 06:00**
  (expected about 2 to 5 am), and rush-hour peaks appeared around **09:00** and **18:00**.

## 3. Cleaning rules

| Rule | Reason | Rows affected |
|---|---|---|
| Skip first 6 lines of each `.plt` file | Header text, not data | n/a |
| Drop altitude | Not needed, contains junk values | n/a |
| Drop rows with missing lat/lon/time | Unusable | 0 |
| Keep only inside the Beijing box | Some users travelled abroad | 6,020,958 |
| Drop duplicates (same device and time) | Would inflate counts | 644,578 |
| `device_id` kept as text | Preserve leading zeros (`000`) | n/a |

- **Beijing box used:** latitude ___ to ___, longitude ___ to ___
- **How I chose it:** looked at `docs/scatter.png` and ___
- **Not done yet (planned for dbt):** removing GPS "teleport" jumps.

## 4. Users processed

- Debug run: first 20 users
- Final run: **179** users
- Dots kept: **18,211,442**

## 5. Store locations

Chosen by `ingestion/pick_stores.py` from the busiest ~100 m squares
(counting distinct people, not dots).

| Store | Latitude | Longitude | Distinct people nearby | Why |
|---|---|---|---|---|
| A | 39.975 | 116.331 | 157 | busiest square
| B | 39.982 | 116.327 | 109 | busiest square 600 to 900 m from A |

- Distance between A and B: **850** m

## 6. Answer key (local, pandas)

Output of `ingestion/crosscheck_local.py`. Date run: ___ Users: ___

| Store | Window | Dots | Distinct people |
|---|---|---|---|
| A | all | 1,097,415 | 171 |
| A | morning | 199,713 | 113 |
| B | all | 590,343 | 145 |
| B | morning | 102,330 | 83 |

- People at both A and B (all hours): **142** = **83.0 %** of A's people
- People at both A and B (morning): **75** = **66.4 %** of A's people

## 7. Snowflake verification

Run `ingestion/verify_snowflake.sql` and compare with the local numbers.

| Check | Laptop | Snowflake | Match? |
|---|---|---|---|
| Total dots | 18,211,442 | 18,211,442 | yes |
| Distinct people | 179 | 179 | yes |
| Hour-of-day shape | see Section 2 | same query in Snowflake | yes |
| Dots within 500 m of Store A | 1,097,415 | 1,097,415 | yes (within 1%) |
| People within 500 m of Store A | 171 | 171 | yes |

- Small differences in the 500 m counts are expected (the two tools use slightly
  different Earth models). Large differences mean a bug, most often swapped
  latitude and longitude.

## 9. Limitations

- About 180 people only, so results describe them, not the whole city.
- Data from 2007 to 2012, with a dot every few seconds.
- Stores placed using the data's busiest spots, not a real store list.
- Snowflake trial lasts 30 days. Scripts are written so everything can be rebuilt.