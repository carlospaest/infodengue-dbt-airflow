{#- níveis de alerta do InfoDengue: 1 verde, 2 amarelo, 3 laranja, 4 vermelho -#}
{% macro alert_level_name(col) -%}
    CASE {{ col }} WHEN 1 THEN 'GREEN' WHEN 2 THEN 'YELLOW' WHEN 3 THEN 'ORANGE' WHEN 4 THEN 'RED' END
{%- endmacro %}
