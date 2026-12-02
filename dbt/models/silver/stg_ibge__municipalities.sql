-- versão mais recente de cada município, a partir do JSON aninhado do IBGE
WITH parsed AS (
    SELECT
        r.municipality_id,
        r.ingested_at,
        j.municipality_name,
        j.microregion_name,
        j.intermediate_region_name,
        j.state_code,
        j.state_name,
        j.region_name,
        ROW_NUMBER() OVER (PARTITION BY r.municipality_id ORDER BY r.ingested_at DESC) AS rn
    FROM {{ source('bronze', 'ibge_municipality_raw') }} r,
        JSON_TABLE(r.payload, '$' COLUMNS (
            municipality_name        VARCHAR2(100) PATH '$.nome',
            microregion_name         VARCHAR2(100) PATH '$.microrregiao.nome',
            intermediate_region_name VARCHAR2(100) PATH '$."regiao-imediata"."regiao-intermediaria".nome',
            state_code               VARCHAR2(2)   PATH '$.microrregiao.mesorregiao.UF.sigla',
            state_name               VARCHAR2(50)  PATH '$.microrregiao.mesorregiao.UF.nome',
            region_name              VARCHAR2(30)  PATH '$.microrregiao.mesorregiao.UF.regiao.nome'
        )) j
)

SELECT municipality_id, municipality_name, microregion_name, intermediate_region_name,
    state_code, state_name, region_name, ingested_at
FROM parsed
WHERE rn = 1
