SELECT
    municipality_id,
    municipality_name,
    microregion_name,
    intermediate_region_name,
    state_code,
    state_name,
    region_name
FROM {{ ref('stg_ibge__municipalities') }}
