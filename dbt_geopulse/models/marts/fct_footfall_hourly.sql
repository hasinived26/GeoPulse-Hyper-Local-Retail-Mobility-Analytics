-- Unique visitors per store per hour
select
    store_id,
    hour_ts,
    hour(hour_ts) as hour_of_day,
    case when hour(hour_ts) between 6 and 9   then 'morning_commute'
         when hour(hour_ts) between 10 and 15 then 'midday'
         when hour(hour_ts) between 16 and 19 then 'evening_commute'
         else 'off_peak' end as day_period,
    count(distinct device_id) as unique_visitors
from {{ ref('stg_ping_store_hits') }}
group by 1, 2, 3, 4
