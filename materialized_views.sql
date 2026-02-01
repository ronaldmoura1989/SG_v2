-- Aggregates data by day for the entire country. Extremely fast for the default dashboard view.
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_esus_br AS
SELECT
    DATE(data_notificacao) as data,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE classificacao_final ILIKE 'Confirmado%') as covid,
    COUNT(*) FILTER (WHERE sexo ILIKE 'Feminino') as female,
    COUNT(*) FILTER (WHERE evolucao_caso ILIKE 'Óbito') as deaths,
    COUNT(*) FILTER (WHERE tipo_teste IS NOT NULL) as tested,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IS NOT NULL) as vaccinated,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '1') as dose_1,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '2') as dose_2,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IN ('3','4','5','6','7','8','9')) as dose_3,
    AVG(idade) as avg_age,
    STDDEV(idade) as std_age
FROM esus_notifica
WHERE data_notificacao IS NOT NULL
GROUP BY 1;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_esus_br_data ON mv_esus_br(data);

-- Aggregates data by day and state. Used when filtering by "Estado".
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_esus_state AS
SELECT
    DATE(data_notificacao) as data,
    estado,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE classificacao_final ILIKE 'Confirmado%') as covid,
    COUNT(*) FILTER (WHERE sexo ILIKE 'Feminino') as female,
    COUNT(*) FILTER (WHERE evolucao_caso ILIKE 'Óbito') as deaths,
    COUNT(*) FILTER (WHERE tipo_teste IS NOT NULL) as tested,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IS NOT NULL) as vaccinated,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '1') as dose_1,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '2') as dose_2,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IN ('3','4','5','6','7','8','9')) as dose_3,
    AVG(idade) as avg_age,
    STDDEV(idade) as std_age
FROM esus_notifica
WHERE data_notificacao IS NOT NULL AND estado IS NOT NULL
GROUP BY 1, 2;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_esus_state_data_est ON mv_esus_state(estado, data);

-- Aggregates data by day and municipality. This view will be larger but much faster than raw data.
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_esus_city AS
SELECT
    DATE(data_notificacao) as data,
    municipio,
    estado, -- Keeping state here helps with filtering too
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE classificacao_final ILIKE 'Confirmado%') as covid,
    COUNT(*) FILTER (WHERE sexo ILIKE 'Feminino') as female,
    COUNT(*) FILTER (WHERE evolucao_caso ILIKE 'Óbito') as deaths,
    COUNT(*) FILTER (WHERE tipo_teste IS NOT NULL) as tested,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IS NOT NULL) as vaccinated,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '1') as dose_1,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina = '2') as dose_2,
    COUNT(*) FILTER (WHERE codigo_recebeu_vacina IN ('3','4','5','6','7','8','9')) as dose_3,
    AVG(idade) as avg_age,
    STDDEV(idade) as std_age
FROM esus_notifica
WHERE data_notificacao IS NOT NULL AND municipio IS NOT NULL
GROUP BY 1, 2, 3;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_esus_city_data_mun ON mv_esus_city(municipio, estado, data);

-- Refresh materialized views
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_esus_br;
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_esus_state;
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_esus_city;