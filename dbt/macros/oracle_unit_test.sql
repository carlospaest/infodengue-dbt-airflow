{#- o dbt-core gera o unit test com CTEs que começam com "_" (_dbt_internal_unit_test_actual)
    e o Oracle recusa (ORA-00911). Mesmo SQL, com nomes válidos. As fixtures usam SELECT sem FROM DUAL (23ai). -#}
{% macro oracle__get_unit_test_sql(main_sql, expected_fixture_sql, expected_column_names) -%}
with dbt_internal_unit_test_actual as (
  select
    {% for c in expected_column_names %}{{ c }}{% if not loop.last %}, {% endif %}{% endfor %}, {{ dbt.string_literal("actual") }} as {{ adapter.quote("actual_or_expected") }}
  from ( {{ main_sql }} ) ut_actual
),
dbt_internal_unit_test_expected as (
  select
    {% for c in expected_column_names %}{{ c }}{% if not loop.last %}, {% endif %}{% endfor %}, {{ dbt.string_literal("expected") }} as {{ adapter.quote("actual_or_expected") }}
  from ( {{ expected_fixture_sql }} ) ut_expected
)
select * from dbt_internal_unit_test_actual
union all
select * from dbt_internal_unit_test_expected
{%- endmacro %}
