{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key='alert_key'
    )
}}

-- grão: município + doença + semana epidemiológica

SELECT
    a.geocode || '-' || a.disease || '-' || a.epi_week AS alert_key,
    a.geocode AS municipality_id,
    a.disease,
    a.epi_week,
    a.epi_year,
    a.epi_week_number,
    a.week_start_date,
    a.cases_notified,
    a.cases_estimated,
    a.cases_estimated_min,
    a.cases_estimated_max,
    a.incidence_100k,
    a.rt,
    CASE WHEN a.rt > 1 THEN 1 ELSE 0 END AS is_growing,
    a.alert_level,
    {{ alert_level_name('a.alert_level') }} AS alert_level_name,
    a.population,
    a.temp_mean,
    a.humidity_mean,
    a.ingested_at
FROM {{ ref('stg_infodengue__alerts') }} a
{% if is_incremental() %}
WHERE a.ingested_at > (SELECT MAX(ingested_at) FROM {{ this }})
{% endif %}
