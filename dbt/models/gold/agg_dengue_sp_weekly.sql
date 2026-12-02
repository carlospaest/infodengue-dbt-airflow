-- incidência calculada pelos totais, não pela média das incidências
WITH weekly AS (
SELECT
    f.disease,
    f.epi_week,
    f.epi_year,
    f.epi_week_number,
    f.week_start_date,
    COUNT(*) AS municipalities,
    SUM(f.cases_notified) AS cases_notified,
    SUM(f.cases_estimated) AS cases_estimated,
    SUM(f.population) AS population,
    ROUND(SUM(f.cases_estimated) / NULLIF(SUM(f.population), 0) * 100000, 2) AS incidence_100k,
    SUM(CASE WHEN f.alert_level >= 3 THEN 1 ELSE 0 END) AS municipalities_orange_or_red,
    SUM(f.is_growing) AS municipalities_growing
FROM {{ ref('fct_dengue_weekly') }} f
GROUP BY f.disease, f.epi_week, f.epi_year, f.epi_week_number, f.week_start_date
)

SELECT
    w.*,
    LAG(w.cases_estimated) OVER (PARTITION BY w.disease ORDER BY w.epi_week) AS cases_estimated_prev_week,
    ROUND(100 * (w.cases_estimated / NULLIF(LAG(w.cases_estimated) OVER (PARTITION BY w.disease ORDER BY w.epi_week), 0) - 1), 1)
        AS pct_change_vs_prev_week
FROM weekly w
