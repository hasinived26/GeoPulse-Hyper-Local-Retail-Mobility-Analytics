-- A test passes when it returns ZERO rows.
-- You cannot have more different people than pings. If this returns rows, the counting is wrong.
select *
from {{ ref('fct_hourly_store_visitors') }}
where unique_visitors > pings
