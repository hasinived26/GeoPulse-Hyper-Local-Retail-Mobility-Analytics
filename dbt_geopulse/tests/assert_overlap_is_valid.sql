-- Passes when it returns zero rows.
-- The shared people can never exceed the people at A, and a percentage must be 0-100.
select *
from {{ ref('fct_store_overlap') }}
where people_both > people_at_a
   or overlap_pct_of_a < 0
   or overlap_pct_of_a > 100
