# Definitions

Every number in this project depends on these definitions. If one changes,
the results change, so write the change down here.

## Basic terms

| Term | Meaning in this project |
|---|---|
| **Ping (dot)** | One GPS reading: device, latitude, longitude, time |
| **Device** | One person in the data (GeoLife user folder name, e.g. `000`) |
| **Local time** | Raw GMT timestamp + 8 hours (Beijing, no daylight saving) |
| **Store** | A point on the map from `data/stores.csv` |

## Catchment

The area around a store where a person could realistically be "at the store":
a circle of **500 metres** radius around the store point.
Distance is measured on the Earth's surface (metres), not by subtracting
latitude and longitude numbers.

## Visit

A device **visits** a store in a given hour if it has **at least one ping**
inside that store's catchment during that hour.

(Simple first version. A stricter version could require two or more pings,
or a minimum time inside the circle, to exclude people just passing by.)

## Unique visitors

For a store and a time window, the number of **different devices** that visited.
Always count distinct devices, never pings: one person sitting in an office
can produce thousands of pings.

## Time windows

| Name | Local hours |
|---|---|
| Morning | 07:00 up to (not including) 10:00 |
| Evening | 17:00 up to (not including) 20:00 |

(Adjust after looking at the hour-of-day chart if the real rush hours differ.)

## Cannibalization (the key number)

```
A_morning  = devices that visited Store A during the morning window
B_morning  = devices that visited Store B during the morning window

Cannibalization % = 100 * |A_morning ∩ B_morning| / |A_morning|
```

In words: of the people who pass Store A in the morning, what percentage also
pass Store B in the morning?

- The number is **not symmetric**: the percentage of B's people who also visit
  A can be different.
- 0% means the stores serve completely different people.
  100% means everyone at A also passes B.

## Known simplifications

- Pings are treated as presence; we do not know if a person actually entered a shop.
- Only about 180 people are in the dataset, so percentages are rough.
- Straight-line distance is used, not walking distance along streets.