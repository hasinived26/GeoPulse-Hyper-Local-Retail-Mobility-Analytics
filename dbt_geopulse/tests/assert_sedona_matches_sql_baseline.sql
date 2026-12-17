-- Sedona and plain Snowflake SQL should find (almost) the same pings per store.
-- Tolerance is 1%: the circles differ by a couple of metres at the edge.
-- Returns rows (= test fails) only where the two disagree by more than that.
with sedona as (
    select store_id, count(*) as n from {{ source('raw', 'ping_store_matches') }} group by 1
),
baseline as (
    select store_id, count(*) as n from {{ source('raw', 'ping_store_matches_sql') }} group by 1
)
select
    coalesce(sedona.store_id, baseline.store_id) as store_id,
    sedona.n   as sedona_pings,
    baseline.n as sql_pings
from sedona
full outer join baseline on sedona.store_id = baseline.store_id
where abs(coalesce(sedona.n, 0) - coalesce(baseline.n, 0))
      > 0.01 * greatest(coalesce(baseline.n, 0), 1)
