{% test unique_combination(model, columns) %}
-- mesma ideia do dbt_utils.unique_combination_of_columns, sem adicionar pacote
SELECT {{ columns | join(', ') }}, COUNT(*) AS n
FROM {{ model }}
GROUP BY {{ columns | join(', ') }}
HAVING COUNT(*) > 1
{% endtest %}
