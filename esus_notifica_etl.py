"""
ETL Pipeline for ESUS Notifica API to PostgreSQL
Extracts COVID-19 surveillance data from Brazilian Ministry of Health API
"""

import requests
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from datetime import datetime, timedelta
import json
import time
from typing import List, Dict, Any
import logging
try:
    from zoneinfo import ZoneInfo
except ImportError:
    # Fallback for older python, though 3.13 is used
    from dateutil.tz import gettz as ZoneInfo
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ESUSNotificaETL:
    """ETL Pipeline for ESUS Notifica data"""
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize ETL pipeline
        
        Args:
            db_config: PostgreSQL connection parameters
                {host, database, user, password, port}
        """
        self.api_url = "https://notifica-prd-es.saude.gov.br/desc-esus-notifica-estado-*/_search"
        # Make a copy to avoid modifying the passed dictionary likely used elsewhere
        self.db_config = db_config.copy()
        
        # Extract API credentials and remove them from db_config so psycopg2 doesn't complain
        self.api_user = self.db_config.pop('api_user', None)
        self.api_key = self.db_config.pop('api_key', None)
        
        self.batch_size = 10000  # Elasticsearch default max
        self.scroll_timeout = "5m"
        
    def build_query(self, start_date: str, end_date: str, scroll_id: str = None) -> Dict:
        """
        Build Elasticsearch query with date range filter
        
        Args:
            start_date: Start date in format 'YYYY-MM-DD'
            end_date: End date in format 'YYYY-MM-DD'
            scroll_id: Scroll ID for pagination
            
        Returns:
            Elasticsearch query dict
        """
        if scroll_id:
            # For subsequent pages using scroll API
            return {
                "scroll": self.scroll_timeout,
                "scroll_id": scroll_id
            }
        
        # Initial query with date range
        query = {
            "size": self.batch_size,
            "query": {
                "bool": {
                    "must": [
                        {
                            "range": {
                                "dataNotificacao": {
                                    "gte": start_date,
                                    "lte": end_date,
                                    "format": "yyyy-MM-dd"
                                }
                            }
                        }
                    ]
                }
            },
            "sort": [
                {"dataNotificacao": {"order": "asc"}},
                {"_id": {"order": "asc"}}
            ]
        }
        
        return query
    
    def extract_data(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Extract data from ESUS Notifica API with pagination
        
        Args:
            start_date: Start date in format 'YYYY-MM-DD'
            end_date: End date in format 'YYYY-MM-DD'
            
        Returns:
            List of notification records
        """
        all_records = []
        scroll_id = None
        page = 1
        
        logger.info(f"Starting data extraction from {start_date} to {end_date}")
        
        try:
            while True:
                query = self.build_query(start_date, end_date, scroll_id)
                
                # Prepare auth
                auth = None
                if self.api_user and self.api_key:
                    auth = (self.api_user, self.api_key)

                # Use scroll API for pagination or regular search
                if scroll_id:
                    url = "https://notifica-prd-es.saude.gov.br/_search/scroll"
                    response = requests.post(url, json=query, auth=auth, timeout=60)
                else:
                    response = requests.post(
                        self.api_url, 
                        json=query,
                        params={"scroll": self.scroll_timeout},
                        auth=auth,
                        timeout=60
                    )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract hits
                hits = data.get('hits', {}).get('hits', [])
                
                if not hits:
                    logger.info("No more records to fetch")
                    break
                
                # Extract source data from each hit
                records = [hit['_source'] for hit in hits]
                all_records.extend(records)
                
                logger.info(f"Page {page}: Fetched {len(records)} records. Total: {len(all_records)}")
                
                # Get scroll_id for next page
                scroll_id = data.get('_scroll_id')
                
                if not scroll_id or len(hits) < self.batch_size:
                    break
                
                page += 1
                time.sleep(0.5)  # Rate limiting
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching data: {e}")
            raise
        
        logger.info(f"Extraction complete. Total records: {len(all_records)}")
        return all_records
    
    def transform_data(self, records: List[Dict]) -> pd.DataFrame:
        """
        Transform raw data into structured format
        
        Args:
            records: List of raw notification records
            
        Returns:
            Transformed pandas DataFrame
        """
        logger.info("Starting data transformation")
        
        transformed_records = []
        
        for record in records:
            # Extract main notification data
            transformed = {
                'id': self._to_str(record.get('id')),
                'data_notificacao': self._parse_date(record.get('dataNotificacao')),
                'data_inicio_sintomas': self._parse_date(record.get('dataInicioSintomas')),
                'data_encerramento': self._parse_date(record.get('dataEncerramento')),
                
                # Patient demographics
                'sexo': record.get('sexo'),
                'idade': self._parse_age(record.get('idade')),
                'raca_cor': record.get('racaCor'),
                
                # Location data
                'estado': record.get('estado'),
                'municipio': record.get('municipio'),
                'estado_ibge': self._to_str(record.get('estadoIBGE')),
                'municipio_ibge': self._to_str(record.get('municipioIBGE')),
                'estado_notificacao': record.get('estadoNotificacao'),
                'municipio_notificacao': record.get('municipioNotificacao'),
                
                # Clinical data
                'sintomas': record.get('sintomas'),
                'outros_sintomas': record.get('outrosSintomas'),
                'condicoes': record.get('condicoes'),
                'outras_condicoes': record.get('outrasCondicoes'),
                'classificacao_final': record.get('classificacaoFinal'),
                'evolucao_caso': record.get('evolucaoCaso'),
                
                # Vaccination data
                'data_primeira_dose': self._parse_date(record.get('dataPrimeiraDose')),
                'data_segunda_dose': self._parse_date(record.get('dataSegundaDose')),
                'data_reforco_dose': self._parse_date(record.get('dataReforcoDose')),
                'codigo_recebeu_vacina': self._to_str(record.get('codigoRecebeuVacina')),
                
                # Professional data
                'profissional_saude': record.get('profissionalSaude'),
                'profissional_seguranca': record.get('profissionalSeguranca'),
                'cbo': self._to_str(record.get('cbo')),
                
                # Other
                'estrangeiro': record.get('estrangeiro'),
                'registro_atual': record.get('registroAtual'),
                
                # Store testes array as JSON
                'testes': json.dumps(record.get('testes', [])),
            }
            
            # Extract first test result if available
            testes = record.get('testes', [])
            if testes:
                first_test = testes[0]
                transformed['tipo_teste'] = first_test.get('tipoTeste')
                transformed['resultado_teste'] = first_test.get('resultadoTeste')
                transformed['data_coleta_teste'] = self._parse_date(
                    (first_test.get('dataColetaTeste') or {}).get('iso')
                )
                transformed['fabricante_teste'] = first_test.get('fabricanteTeste')
            else:
                transformed['tipo_teste'] = None
                transformed['resultado_teste'] = None
                transformed['data_coleta_teste'] = None
                transformed['fabricante_teste'] = None
            
            transformed_records.append(transformed)
        
        df = pd.DataFrame(transformed_records)
        logger.info(f"Transformation complete. Shape: {df.shape}")
        
        return df
    
    def _parse_date(self, date_str: Any) -> datetime:
        """Parse date string to datetime object with UTC-3"""
        if not date_str:
            return None
        
        br_tz = ZoneInfo("America/Sao_Paulo")
        
        try:
            if isinstance(date_str, str):
                # Handle ISO format with timezone
                if 'T' in date_str:
                    dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                    return dt.astimezone(br_tz)
                else:
                    dt = datetime.strptime(date_str, '%Y-%m-%d')
                    return dt.replace(tzinfo=br_tz)
            return None
        except (ValueError, AttributeError):
            return None

    def _to_str(self, val: Any) -> Any:
        if val is None:
            return None
        return str(val)

    def _parse_age(self, age: Any) -> Any:
        """Parse and validate age to prevent DB errors"""
        if age is None:
            return None
        try:
            # Handle string '45.0' or float 45.0
            age_float = float(age)
            age_int = int(age_float)
            
            # Filter out unrealistic ages which might cause overflow if HUGE
            if 0 <= age_int <= 150:
                return age_int
            else:
                if age_int < -1 or age_int > 200:
                    logger.warning(f"Sanitized invalid age: {age}")
                return None
        except (ValueError, TypeError):
            return None
    
    def drop_table(self):
        """Drop the table if it exists"""
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn.cursor() as cur:
                cur.execute("DROP TABLE IF EXISTS esus_notifica CASCADE;")
            conn.commit()
            logger.info("Table dropped successfully")
        except Exception as e:
            conn.rollback()
            logger.error(f"Error dropping table: {e}")
            raise
        finally:
            conn.close()

    def create_aggregated_tables(self):
        """Create aggregated physical tables from SQL file"""
        try:
            with open('aggregated_tables.sql', 'r') as f:
                sql_content = f.read()
            
            conn = psycopg2.connect(**self.db_config)
            with conn.cursor() as cur:
                cur.execute(sql_content)
            conn.commit()
            logger.info("Aggregated tables created successfully")
        except FileNotFoundError:
            logger.warning("aggregated_tables.sql file not found. Skipping table creation.")
        except Exception as e:
            conn.rollback()
            logger.error(f"Error creating aggregated tables: {e}")
            # Don't raise here to avoid stopping the whole process if views fail?
            # Actually, user requested it, maybe we should log error but proceed if desired.

    def update_aggregated_tables(self, start_date: str, end_date: str):
        """Update aggregated tables incrementally for a specific date range"""
        update_br_sql = f"""
        DELETE FROM agg_esus_br WHERE data BETWEEN '{start_date}' AND '{end_date}';
        INSERT INTO agg_esus_br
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
        WHERE data_notificacao IS NOT NULL AND data_notificacao >= '{start_date}' AND data_notificacao <= '{end_date}'
        GROUP BY 1;
        """
        
        update_state_sql = f"""
        DELETE FROM agg_esus_state WHERE data BETWEEN '{start_date}' AND '{end_date}';
        INSERT INTO agg_esus_state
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
        WHERE data_notificacao IS NOT NULL AND estado IS NOT NULL AND data_notificacao >= '{start_date}' AND data_notificacao <= '{end_date}'
        GROUP BY 1, 2;
        """
        
        update_city_sql = f"""
        DELETE FROM agg_esus_city WHERE data BETWEEN '{start_date}' AND '{end_date}';
        INSERT INTO agg_esus_city
        SELECT
            DATE(data_notificacao) as data,
            municipio,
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
        WHERE data_notificacao IS NOT NULL AND municipio IS NOT NULL AND data_notificacao >= '{start_date}' AND data_notificacao <= '{end_date}'
        GROUP BY 1, 2, 3;
        """
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn.cursor() as cur:
                cur.execute(update_br_sql)
                cur.execute(update_state_sql)
                cur.execute(update_city_sql)
            conn.commit()
            logger.info(f"Aggregated tables incrementally updated for {start_date} to {end_date}")
        except Exception as e:
            conn.rollback()
            logger.error(f"Error updating aggregated tables: {e}")
            raise
        finally:
            conn.close()

    def create_table(self):
        """Create PostgreSQL table if not exists"""
        # Note: We use standard CREATE INDEX instead of CONCURRENTLY because
        # this method runs in a transaction block.
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS esus_notifica (
            id VARCHAR(50) PRIMARY KEY,
            data_notificacao TIMESTAMPTZ,
            data_inicio_sintomas TIMESTAMPTZ,
            data_encerramento TIMESTAMPTZ,
            
            -- Demographics
            sexo TEXT,
            idade BIGINT,
            raca_cor TEXT,
            
            -- Location
            estado TEXT,
            municipio TEXT,
            estado_ibge TEXT,
            municipio_ibge TEXT,
            estado_notificacao TEXT,
            municipio_notificacao TEXT,
            
            -- Clinical
            sintomas TEXT,
            outros_sintomas TEXT,
            condicoes TEXT,
            outras_condicoes TEXT,
            classificacao_final TEXT,
            evolucao_caso TEXT,
            
            -- Vaccination
            data_primeira_dose TIMESTAMPTZ,
            data_segunda_dose TIMESTAMPTZ,
            data_reforco_dose TIMESTAMPTZ,
            codigo_recebeu_vacina TEXT,
            
            -- Professional
            profissional_saude TEXT,
            profissional_seguranca TEXT,
            cbo TEXT,
            
            -- Test data
            tipo_teste TEXT,
            resultado_teste TEXT,
            data_coleta_teste TIMESTAMPTZ,
            fabricante_teste TEXT,
            testes JSONB,
            
            -- Other
            estrangeiro TEXT,
            registro_atual BOOLEAN,
            
            -- Metadata
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Basic Indexes
        CREATE INDEX IF NOT EXISTS idx_data_notificacao ON esus_notifica(data_notificacao);
        CREATE INDEX IF NOT EXISTS idx_estado_ibge ON esus_notifica(estado_ibge);
        CREATE INDEX IF NOT EXISTS idx_municipio_ibge ON esus_notifica(municipio_ibge);
        
        -- Composite indexes for filtered queries (most impactful)
        CREATE INDEX IF NOT EXISTS idx_esus_estado_data
        ON esus_notifica (estado, data_notificacao);

        CREATE INDEX IF NOT EXISTS idx_esus_municipio_data
        ON esus_notifica (municipio, data_notificacao);

        -- Indexes for aggregation fields
        CREATE INDEX IF NOT EXISTS idx_esus_classificacao
        ON esus_notifica (classificacao_final);

        CREATE INDEX IF NOT EXISTS idx_esus_evolucao
        ON esus_notifica (evolucao_caso);
        
        -- Optional: text_pattern_ops for prefix searches (istartswith)
        -- Note: varchar_pattern_ops requires the column to be castable or handled correctly.
        -- We will add it IF NOT EXISTS.
        CREATE INDEX IF NOT EXISTS idx_esus_classificacao_pattern
        ON esus_notifica (classificacao_final varchar_pattern_ops);
        """
        
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn.cursor() as cur:
                cur.execute(create_table_sql)
            conn.commit()
            logger.info("Table and indexes created successfully")
        except Exception as e:
            conn.rollback()
            logger.error(f"Error creating table: {e}")
            raise
        finally:
            conn.close()
    
    def load_data(self, df: pd.DataFrame, batch_size: int = 1000):
        """
        Load data into PostgreSQL using UPSERT
        
        Args:
            df: DataFrame with transformed data
            batch_size: Number of rows to insert per batch
        """
        logger.info(f"Starting data load. Total rows: {len(df)}")
        
        # Replace NaN with None for SQL compatibility
        df = df.replace({pd.NaT: None})
        df = df.astype(object).where(pd.notnull(df), None)
        
        conn = psycopg2.connect(**self.db_config)
        
        try:
            with conn.cursor() as cur:
                # Prepare column names and placeholders
                columns = df.columns.tolist()
                
                # UPSERT query
                insert_query = f"""
                    INSERT INTO esus_notifica ({', '.join(columns)})
                    VALUES %s
                    ON CONFLICT (id) 
                    DO UPDATE SET
                        {', '.join([f"{col} = EXCLUDED.{col}" for col in columns if col != 'id'])},
                        updated_at = CURRENT_TIMESTAMP
                """
                
                # Batch insert
                total_batches = (len(df) + batch_size - 1) // batch_size
                
                for i in range(0, len(df), batch_size):
                    batch = df.iloc[i:i + batch_size]
                    values = [tuple(row) for row in batch.values]
                    
                    execute_values(cur, insert_query, values)
                    conn.commit()
                    
                    batch_num = (i // batch_size) + 1
                    logger.info(f"Loaded batch {batch_num}/{total_batches}")
            
            logger.info("Data load complete")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error loading data: {e}")
            raise
        finally:
            conn.close()

    def get_last_updated_at(self) -> str:
        """
        Get the last updated timestamp from the database.
        Returns the max updated_at date or None if table is empty.
        We return as string YYYY-MM-DD for API compatibility.
        """
        conn = psycopg2.connect(**self.db_config)
        try:
            with conn.cursor() as cur:
                # Check if table exists
                cur.execute("SELECT to_regclass('public.esus_notifica');")
                if not cur.fetchone()[0]:
                    return None
                
                # Get max data_notificacao (business date) instead of updated_at (system date)
                cur.execute("SELECT MAX(data_notificacao) FROM esus_notifica")
                result = cur.fetchone()[0]
                
                if result:
                    # Convert to YYYY-MM-DD
                    return result.strftime('%Y-%m-%d')
                return None
        except Exception as e:
            logger.error(f"Error getting last update: {e}")
            return None
        finally:
            conn.close()

    def load_incremental_data(self, df: pd.DataFrame, batch_size: int = 1000):
        """
        Load data with conditional update based on data_encerramento
        
        Args:
            df: DataFrame with transformed data
            batch_size: Number of rows to insert per batch
        """
        logger.info(f"Starting incremental data load. Total rows: {len(df)}")
        
        # Replace NaN with None for SQL compatibility
        df = df.replace({pd.NaT: None})
        df = df.astype(object).where(pd.notnull(df), None)
        
        conn = psycopg2.connect(**self.db_config)
        
        try:
            with conn.cursor() as cur:
                # Prepare column names and placeholders
                columns = df.columns.tolist()
                
                # Conditional UPSERT query
                # Only update if new data_encerramento is more recent than existing
                insert_query = f"""
                    INSERT INTO esus_notifica ({', '.join(columns)})
                    VALUES %s
                    ON CONFLICT (id) 
                    DO UPDATE SET
                        {', '.join([f"{col} = EXCLUDED.{col}" for col in columns if col != 'id'])},
                        updated_at = CURRENT_TIMESTAMP
                    WHERE 
                        (esus_notifica.data_encerramento IS NULL AND EXCLUDED.data_encerramento IS NOT NULL) OR
                        (EXCLUDED.data_encerramento > esus_notifica.data_encerramento)
                """
                
                # Batch insert
                total_batches = (len(df) + batch_size - 1) // batch_size
                
                for i in range(0, len(df), batch_size):
                    batch = df.iloc[i:i + batch_size]
                    values = [tuple(row) for row in batch.values]
                    
                    try:
                        execute_values(cur, insert_query, values)
                        conn.commit()
                    except psycopg2.Error as e:
                        conn.rollback()
                        logger.error(f"Batch failed: {e}. Investigating row by row.")
                        # Find the failing row
                        for r_idx, v_tuple in enumerate(values):
                            try:
                                execute_values(cur, insert_query, [v_tuple])
                                conn.commit()
                            except psycopg2.Error as e2:
                                conn.rollback()
                                logger.error(f"Failing row index {r_idx}: {v_tuple}")
                                logger.error(f"Error: {e2}")
                                raise
                    
                    batch_num = (i // batch_size) + 1
                    logger.info(f"Loaded incremental batch {batch_num}/{total_batches}")
            
            logger.info("Incremental data load complete")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error loading incremental data: {e}")
            raise
        finally:
            conn.close()
    
    def run_etl(self, start_date: str, end_date: str):
        """
        Run complete ETL pipeline
        
        Args:
            start_date: Start date in format 'YYYY-MM-DD'
            end_date: End date in format 'YYYY-MM-DD'
        """
        logger.info("=" * 80)
        logger.info("ESUS Notifica ETL Pipeline Started")
        logger.info(f"Date range: {start_date} to {end_date}")
        logger.info("=" * 80)
        
        try:
            # Extract
            records = self.extract_data(start_date, end_date)
            
            if not records:
                logger.warning("No records extracted. Exiting.")
                return
            
            # Transform
            df = self.transform_data(records)
            
            # Create table
            self.create_table()
            
            # Load
            self.load_data(df)
            
            logger.info("=" * 80)
            logger.info("ETL Pipeline Completed Successfully")
            logger.info(f"Total records processed: {len(df)}")
            logger.info("=" * 80)
            
        except Exception as e:
            logger.error(f"ETL Pipeline failed: {e}")
            raise


# Example usage
if __name__ == "__main__":
    # PostgreSQL configuration
    db_config = {
        'host': 'localhost',
        'database': 'your_database',
        'user': 'your_user',
        'password': 'your_password',
        'port': 5432
    }
    
    # Initialize ETL
    etl = ESUSNotificaETL(db_config)
    
    # Run ETL for date range
    # Note: Large date ranges should be split into smaller chunks
    start_date = "2019-01-01"
    end_date = "2025-12-26"
    
    etl.run_etl(start_date, end_date)
