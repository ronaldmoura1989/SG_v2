"""
Main script to run ESUS Notifica ETL Pipeline
Uses configuration from .env file
"""

from run_chunked_etl import run_chunked_etl, run_incremental_etl
from config import Config
import logging
import argparse
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('esus_etl.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='ESUS Notifica ETL Pipeline')
    
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--populate', action='store_true', help='Run full population (default)')
    group.add_argument('--update', action='store_true', help='Run incremental update')
    
    parser.add_argument('--drop-table', action='store_true', help='Drop table before populating (use with caution)')
    parser.add_argument('--start-date', type=str, help='Start date (YYYY-MM-DD) - overrides .env')
    parser.add_argument('--end-date', type=str, help='End date (YYYY-MM-DD) - overrides .env')
    parser.add_argument('--chunk-days', type=int, help='Number of days per chunk (default in config: 30)')
    parser.add_argument('--no-table-update', action='store_true', help='Skip updating aggregated physical tables')
    
    return parser.parse_args()

def main():
    """Main ETL execution"""
    args = parse_arguments()
    
    logger.info("Starting ESUS Notifica ETL Pipeline")
    logger.info(f"Configuration:")
    logger.info(f"  Database: {Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}")
    
    # Get database configuration
    db_config = Config.get_db_config()
    db_config['api_user'] = Config.API_USER
    db_config['api_key'] = Config.API_KEY
    
    if args.update:
        logger.info("Running in INCREMENTAL UPDATE mode (--update)")
        chunk_days = args.chunk_days if args.chunk_days else Config.CHUNK_DAYS
        successful, failed = run_incremental_etl(
            db_config=db_config,
            chunk_days=chunk_days,
            update_views=not args.no_table_update
            # end_date defaults to today in run_incremental_etl
        )
    else:
        # Determine date range (CLI args > Config > Defaults)
        start_date = args.start_date if args.start_date else Config.START_DATE
        end_date = args.end_date if args.end_date else Config.END_DATE
        chunk_days = args.chunk_days if args.chunk_days else Config.CHUNK_DAYS
        
        logger.info("Running in FULL POPULATION mode (--populate)")
        logger.info(f"  Date range: {start_date} to {end_date}")
        logger.info(f"  Chunk size: {chunk_days} days")
        
        successful, failed = run_chunked_etl(
            db_config=db_config,
            start_date=start_date,
            end_date=end_date,
            chunk_days=chunk_days,
            is_incremental=False,
            drop_table=args.drop_table,
            update_views=not args.no_table_update
        )
    
    if failed:
        logger.warning(f"ETL completed with {len(failed)} failed chunks")
        return 1
    else:
        logger.info("ETL completed successfully!")
        return 0


if __name__ == "__main__":
    exit(main())
