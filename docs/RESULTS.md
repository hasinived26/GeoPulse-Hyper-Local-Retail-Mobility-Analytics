# GeoPulse: Results Summary (simulated data)

Data: 3,000 mock devices, 474,408 pings, 5 weekdays, 4 stores (A, C, D existing; B candidate).
These numbers demonstrate the method. They are not a real-world finding.

## Catchment hits in Snowflake (500 m)
| Store | Pings |
|---|---|
| A | 47,669 |
| B | 27,286 |
| C | 10,868 |
| D | 6,360 |

## Cannibalization: share of an existing store's visitors who also pass Store B
| Existing store | Morning (6-9 am) | Evening (4-7 pm) |
|---|---|---|
| A | 49.0% | 49.6% |
| C | 76.8% | 77.0% |
| D | 12.3% | 13.8% |

## Sensitivity to the catchment radius (morning)
| Existing store | 300 m | 500 m | 1 km |
|---|---|---|---|
| A | 34.7% | 49.0% | 70.8% |
| C | 50.1% | 76.8% | 96.1% |
| D | 4.4% | 12.3% | 41.8% |

The ranking is stable at every radius: Store B overlaps most with C, then A, then D.

## Footfall
Store B peaks at about 455 visitors per hour at 8 am and 450 at 5 pm, against about 275 at midday.

## Limitations
- Simulated data, fixed 500 m radius, presence near a store is not a purchase.
- The spatial join ran in Snowflake. Sedona (`spark/sedona_catchment_join.py`) is provided for larger scale but was not run.
