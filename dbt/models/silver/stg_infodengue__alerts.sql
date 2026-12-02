{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key=['geocode', 'disease', 'epi_week'],
        on_schema_change='append_new_columns'
    )
}}

-- uma linha por cidade/doença/semana; o InfoDengue reenvia as últimas semanas e a carga mais recente vence

WITH bronze_rows AS (
    SELECT r.geocode, r.disease, r.ingested_at, r.batch_id, j.*
    FROM {{ source('bronze', 'infodengue_alertcity_raw') }} r,
        JSON_TABLE(r.payload, '$' COLUMNS (
            epi_week            NUMBER(6)      PATH '$.SE',
            week_start_epoch_ms NUMBER         PATH '$.data_iniSE',
            cases_notified      NUMBER         PATH '$.casos',
            cases_estimated     NUMBER         PATH '$.casos_est',
            cases_estimated_min NUMBER         PATH '$.casos_est_min',
            cases_estimated_max NUMBER         PATH '$.casos_est_max',
            incidence_100k      NUMBER         PATH '$.p_inc100k',
            rt                  NUMBER         PATH '$.Rt',
            prob_rt_above_1     NUMBER         PATH '$.p_rt1',
            alert_level         NUMBER(1)      PATH '$.nivel',
            population          NUMBER         PATH '$.pop',
            temp_min            NUMBER         PATH '$.tempmin',
            temp_mean           NUMBER         PATH '$.tempmed',
            temp_max            NUMBER         PATH '$.tempmax',
            humidity_mean       NUMBER         PATH '$.umidmed',
            notified_year_to_date NUMBER       PATH '$.notif_accum_year',
            model_version       VARCHAR2(20)   PATH '$.versao_modelo'
        )) j
    {% if is_incremental() %}
    WHERE r.ingested_at > (SELECT MAX(ingested_at) FROM {{ this }})
    {% endif %}
),

latest AS (
    SELECT
        bronze_rows.*,
        ROW_NUMBER() OVER (PARTITION BY geocode, disease, epi_week ORDER BY ingested_at DESC, batch_id DESC) AS rn
    FROM bronze_rows
)

SELECT
    geocode,
    disease,
    epi_week,
    TRUNC(epi_week / 100) AS epi_year,
    MOD(epi_week, 100) AS epi_week_number,
    DATE '1970-01-01' + NUMTODSINTERVAL(week_start_epoch_ms / 1000, 'SECOND') AS week_start_date,
    cases_notified,
    cases_estimated,
    cases_estimated_min,
    cases_estimated_max,
    ROUND(incidence_100k, 4) AS incidence_100k,
    ROUND(rt, 4) AS rt,
    prob_rt_above_1,
    alert_level,
    population,
    ROUND(temp_min, 2) AS temp_min,
    ROUND(temp_mean, 2) AS temp_mean,
    ROUND(temp_max, 2) AS temp_max,
    ROUND(humidity_mean, 2) AS humidity_mean,
    notified_year_to_date,
    model_version,
    batch_id,
    ingested_at
FROM latest
WHERE rn = 1
