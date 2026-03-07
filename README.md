
# ESUS Notifica ETL Pipeline

## Overview
This project provides a robust ETL (Extract, Transform, Load) pipeline for the **ESUS Notifica API** (Brazilian Ministry of Health), designed to collect, process, and store COVID-19 notification data into a PostgreSQL database.

The pipeline is built to handle:
- **Massive datasets**: billions of records (2020-present).
- **Network instability**: resilience against timeouts and connection drops.
- **Incremental updates**: efficient fetching of only new data.
- **Aggregated Tables**: pre-aggregated physical tables incrementally updated for high-performance dashboards.

## Features
- **Chunked Processing**: Splits large date ranges into manageable chunks (e.g., 7 or 30 days) to avoid API timeouts.
- **Resilient Pagination**: Uses Elasticsearch Scroll API with retries.
- **Incremental Loading**: Smartly detects the last processed date to fetch only new records.
- **Upsert Logic**: Updates existing records if they change, preventing duplicates.
- **Incremental Aggregations**: Automatically maintains physical aggregated tables (National, State, Municipality) by deleting and inserting data ranges dynamically for blazing fast analytics.
- **Timezone Awareness**: Properly handles UTC-3 (America/Sao_Paulo) timestamps.

## Dashboard Access
A comprehensive dashboard is available to visualize the progression of notifications at the national, state, and municipal levels.

**Access here:** [SG Dashboard](https://biohub.solutions/sg_dashboard/)

An **interactive panel** built on top of this data is also publicly available, allowing deeper exploration through dynamic filters and visualizations:

**🔗 [Interactive Dashboard — BioHub Solutions](https://biohub.solutions/interactive-dashboards/)**

## Technology Stack
- **Language**: Python 3.9+
- **Database**: PostgreSQL 12+ (Azure PostgreSQL supported)
- **Key Libraries**:
    - `pandas` for data transformation
    - `psycopg2` for database interaction
    - `requests` for API communication

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repo-url>
   cd <repo-name>
   ```

2. **Create a virtual environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configuration**:
   Create a `.env` file in the root directory (based on `.env.example` if available) with your credentials:
   ```env
   # API Credentials
   API_USER=your_user
   API_KEY=your_key

   # Database Credentials
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=data_sus
   DB_USER=postgres
   DB_PASSWORD=secret
   
   # Defaults
   CHUNK_DAYS=30
   ```

## Usage

### 1. Initial Population (Backfill)
For optimal performance, populate data year by year. Use a smaller chunk size (e.g., 7 days) for high-volume years like 2021.

⚠️ **First Run Only**: Use `--drop-table` to initialize the correct schema.

```bash
# 2025-2026 (Recent data)
python3 main.py --populate --drop-table --start-date 2025-01-01 --end-date 2026-01-22 --chunk-days 30

# 2021 (High volume - 7 day chunks)
python3 main.py --populate --start-date 2021-01-01 --end-date 2021-12-31 --chunk-days 7
```

### 2. Incremental Updates
To fetch only new data since the last run:

```bash
# Will automatically detect the last date in DB and fetch up to today
python3 main.py --update
```

### 3. Command Line Arguments
| Argument | Description |
|----------|-------------|
| `--populate` | Run full population mode (default). |
| `--update` | Run incremental update mode. Incremental table aggregation is invoked over the fetch chunks. |
| `--drop-table` | Drops the `esus_notifica` table before running. **Use with caution.** |
| `--start-date` | Start date (YYYY-MM-DD). Overrides `.env`. |
| `--end-date` | End date (YYYY-MM-DD). Overrides `.env`. |
| `--chunk-days` | Number of days per request chunk. Smaller is safer. |
| `--no-table-update` | Skip updating the physical aggregated tables. |

## Database Structure

### 1. Main Table: `esus_notifica`
Stores the granular notification data. Key columns include:
- **`id`** (`VARCHAR`, PK): Unique notification ID from API.
- **Dates** (`TIMESTAMPTZ`): `data_notificacao`, `data_inicio_sintomas`, `data_encerramento`.
- **Location**: `estado`, `municipio`, `estado_ibge`, `municipio_ibge`.
- **Demographics**: `sexo`, `idade`, `raca_cor`.
- **Clinical**: `classificacao_final`, `evolucao_caso`, `sintomas`, `condicoes`.
- **Vaccination**: Dates for doses 1, 2, constant for dose 3+.
- **Tests**: `tipo_teste`, `resultado_teste`, `data_coleta_teste`.

### 2. Indexes
Optimized for filtering and aggregation:
- **`idx_esus_estado_data`**: Composite (`estado`, `data_notificacao`) - *Critical for state dashboards*.
- **`idx_esus_municipio_data`**: Composite (`municipio`, `data_notificacao`) - *Critical for city dashboards*.
- **`idx_esus_classificacao`**: For filtering confirmed cases.
- **`idx_esus_evolucao`**: For filtering deaths/recoveries.
- **`idx_data_notificacao`**: For incremental update checks.

### 3. Aggregated Physical Tables
Pre-aggregated physical tables used to power the dashboards with sub-second response times, efficiently updated via `DELETE` and `INSERT` on smaller date batches rather than recreating entirely.

**`agg_esus_br`** (National Level)
- Aggregates by: `data`
- Metrics: Total cases, confirmed covid, deaths, recovered, vacccinated, tests.
- Index: `idx_agg_esus_br_data` (Unique on data).

**`agg_esus_state`** (State Level)
- Aggregates by: `estado`, `data`
- Metrics: Same as above.
- Index: `idx_agg_esus_state_data_est` (Unique on estado, data).

**`agg_esus_city`** (Municipal Level)
- Aggregates by: `municipio`, `estado`, `data`
- Metrics: Same as above.
- Index: `idx_agg_esus_city_data_mun` (Unique on municipio, estado, data).

*These tables are updated incrementally over date bounds within every ETL data load block.*

## Logs
- `esus_etl.log`: General info and progress.
- `etl_failures.log`: Specific record of failed chunks for easy retry.

## Author
Ronald Moura
