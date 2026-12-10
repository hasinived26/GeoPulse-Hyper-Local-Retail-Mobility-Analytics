-- Singular dbt test: returns rows (= fails) if any cannibalization percentage is outside 0-100.
select *
from {{ ref('fct_store_overlap') }}
where pct_intercepted < 0 or pct_intercepted > 100
