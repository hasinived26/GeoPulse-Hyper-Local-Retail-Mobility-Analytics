-- GRAIN: one row per ordered store pair (A, B) per time window.
-- overlap_pct_of_a answers the project question:
--   of the people seen at store A in this window, what % were also seen at store B?
-- Windows (local time): morning 07:00-09:59, evening 17:00-19:59, all = every hour.
with visits as (
    select distinct store_id, device_id, time_window
    from (
        select store_id, device_id,
               case when hour_of_day between 7 and 9   then 'morning'
                    when hour_of_day between 17 and 19 then 'evening'
               end as time_window
        from {{ ref('stg_ping_store_matches') }}
        union all
        select store_id, device_id, 'all' as time_window
        from {{ ref('stg_ping_store_matches') }}
    ) u
    where time_window is not null
),

people_per_store as (
    select store_id, time_window, count(distinct device_id) as people
    from visits
    group by 1, 2
),

shared as (
    select a.store_id as store_a,
           b.store_id as store_b,
           a.time_window,
           count(distinct a.device_id) as people_both
    from visits a
    join visits b
      on a.device_id = b.device_id
     and a.time_window = b.time_window
     and a.store_id <> b.store_id
    group by 1, 2, 3
),

all_pairs as (
    select a.store_id as store_a, b.store_id as store_b, w.time_window
    from {{ ref('stg_stores') }} a
    cross join {{ ref('stg_stores') }} b
    cross join (select 'morning' as time_window
                union all select 'evening'
                union all select 'all') w
    where a.store_id <> b.store_id
)

select
    p.store_a,
    p.store_b,
    p.time_window,
    coalesce(pa.people, 0)      as people_at_a,
    coalesce(pb.people, 0)      as people_at_b,
    coalesce(s.people_both, 0)  as people_both,
    round(100 * coalesce(s.people_both, 0) / nullif(pa.people, 0), 1) as overlap_pct_of_a
from all_pairs p
left join people_per_store pa on pa.store_id = p.store_a and pa.time_window = p.time_window
left join people_per_store pb on pb.store_id = p.store_b and pb.time_window = p.time_window
left join shared s
       on s.store_a = p.store_a and s.store_b = p.store_b and s.time_window = p.time_window
