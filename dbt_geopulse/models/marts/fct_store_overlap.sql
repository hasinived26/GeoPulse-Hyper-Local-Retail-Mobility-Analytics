-- Cannibalization: % of an existing store's morning devices that also pass the candidate store
with morning as (
    select distinct store_id, device_id
    from {{ ref('stg_ping_store_hits') }}
    where hour(ping_ts) between 6 and 8
),
base as (
    select store_id, count(*) as morning_devices from morning group by 1
)
select
    c.store_id as candidate_store_id,
    e.store_id as existing_store_id,
    b.morning_devices as existing_morning_devices,
    count(distinct mc.device_id) as shared_devices,
    round(100 * count(distinct mc.device_id) / b.morning_devices, 1) as pct_intercepted
from {{ ref('stg_stores') }} c
cross join {{ ref('stg_stores') }} e
join base b on b.store_id = e.store_id
join morning me on me.store_id = e.store_id
left join morning mc on mc.store_id = c.store_id and mc.device_id = me.device_id
where c.status = 'candidate' and e.status = 'existing'
group by 1, 2, 3
