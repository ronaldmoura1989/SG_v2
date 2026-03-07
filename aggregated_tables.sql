-- Aggregates data by day for the entire country. Extremely fast for the default dashboard view.
CREATE TABLE IF NOT EXISTS agg_esus_br (
    data DATE,
    total BIGINT,
    covid BIGINT,
    female BIGINT,
    deaths BIGINT,
    tested BIGINT,
    vaccinated BIGINT,
    dose_1 BIGINT,
    dose_2 BIGINT,
    dose_3 BIGINT,
    avg_age DOUBLE PRECISION,
    std_age DOUBLE PRECISION
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_agg_esus_br_data ON agg_esus_br(data);

-- Aggregates data by day and state. Used when filtering by "Estado".
CREATE TABLE IF NOT EXISTS agg_esus_state (
    data DATE,
    estado TEXT,
    total BIGINT,
    covid BIGINT,
    female BIGINT,
    deaths BIGINT,
    tested BIGINT,
    vaccinated BIGINT,
    dose_1 BIGINT,
    dose_2 BIGINT,
    dose_3 BIGINT,
    avg_age DOUBLE PRECISION,
    std_age DOUBLE PRECISION
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_agg_esus_state_data_est ON agg_esus_state(estado, data);

-- Aggregates data by day and municipality. This view will be larger but much faster than raw data.
CREATE TABLE IF NOT EXISTS agg_esus_city (
    data DATE,
    municipio TEXT,
    estado TEXT,
    total BIGINT,
    covid BIGINT,
    female BIGINT,
    deaths BIGINT,
    tested BIGINT,
    vaccinated BIGINT,
    dose_1 BIGINT,
    dose_2 BIGINT,
    dose_3 BIGINT,
    avg_age DOUBLE PRECISION,
    std_age DOUBLE PRECISION
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_agg_esus_city_data_mun ON agg_esus_city(municipio, estado, data);