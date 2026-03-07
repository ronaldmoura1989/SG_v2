"""
Run ESUS Notifica ETL in chunks for large date ranges
Splits the date range into monthly or weekly chunks to avoid timeouts
"""

from esus_notifica_etl import ESUSNotificaETL
from datetime import datetime, timedelta
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('esus_etl.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def generate_date_chunks(start_date: str, end_date: str, chunk_days: int = 30):
    """
    Generate date range chunks
    
    Args:
        start_date: Start date 'YYYY-MM-DD'
        end_date: End date 'YYYY-MM-DD'
        chunk_days: Number of days per chunk (default 30 for monthly)
        
    Yields:
        Tuples of (chunk_start, chunk_end) as strings
    """
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    
    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=chunk_days), end)
        yield (
            current.strftime('%Y-%m-%d'),
            chunk_end.strftime('%Y-%m-%d')
        )
        current = chunk_end + timedelta(days=1)


def run_chunked_etl(db_config: dict, start_date: str, end_date: str, chunk_days: int = 30, is_incremental: bool = False, drop_table: bool = False, update_views: bool = True):
    """
    Run ETL in chunks
    
    Args:
        db_config: Database configuration
        start_date: Start date 'YYYY-MM-DD'
        end_date: End date 'YYYY-MM-DD'
        chunk_days: Number of days per chunk
        is_incremental: If True, use incremental load with conditional update logic
        drop_table: If True, drop table before starting
    """
    etl = ESUSNotificaETL(db_config)
    
    if drop_table:
        logger.warning("Dropping existing table as requested...")
        etl.drop_table()
    
    # Create table once before starting
    logger.info("Ensuring database table exists...")
    etl.create_table()
    
    # Create/Ensure aggregated tables exist
    if update_views:
        logger.info("Ensuring aggregated tables exist...")
        etl.create_aggregated_tables()
    else:
        logger.info("Skipping aggregated table creation check as requested.")
    
    chunks = list(generate_date_chunks(start_date, end_date, chunk_days))
    total_chunks = len(chunks)
    
    logger.info(f"Will process {total_chunks} chunks of {chunk_days} days each")
    logger.info(f"Will process {total_chunks} chunks of {chunk_days} days each")
    logger.info(f"Date range: {start_date} to {end_date}")
    logger.info(f"Mode: {'Incremental Update' if is_incremental else 'Full Population'}")
    
    successful_chunks = 0
    failed_chunks = []
    
    for idx, (chunk_start, chunk_end) in enumerate(chunks, 1):
        logger.info("=" * 80)
        logger.info(f"Processing chunk {idx}/{total_chunks}: {chunk_start} to {chunk_end}")
        logger.info("=" * 80)
        
        try:
            # Extract
            records = etl.extract_data(chunk_start, chunk_end)
            
            if records:
                # Transform
                df = etl.transform_data(records)
                
                # Load
                if is_incremental:
                    etl.load_incremental_data(df)
                else:
                    etl.load_data(df)
                
                # Incrementally update the aggregated tables for this chunk
                if update_views:
                    logger.info("Updating aggregated tables for this chunk...")
                    etl.update_aggregated_tables(chunk_start, chunk_end)

                successful_chunks += 1
                logger.info(f"✓ Chunk {idx} completed: {len(records)} records processed")
            else:
                logger.info(f"⚠ Chunk {idx}: No records found")
                successful_chunks += 1
                
        except Exception as e:
            logger.error(f"✗ Chunk {idx} failed: {e}")
            failed_chunks.append((chunk_start, chunk_end, str(e)))
            
            # Persist failure to separate log file immediately
            with open('etl_failures.log', 'a') as f:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"[{timestamp}] Failed chunk: {chunk_start} to {chunk_end} | Error: {str(e)}\n")
            
            # Continue with next chunk instead of stopping
            continue
    
    # Summary
    logger.info("=" * 80)
    logger.info("ETL SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Total chunks: {total_chunks}")
    logger.info(f"Successful: {successful_chunks}")
    logger.info(f"Failed: {len(failed_chunks)}")
    
    if failed_chunks:
        logger.error("Failed chunks:")
        for start, end, error in failed_chunks:
            logger.error(f"  {start} to {end}: {error}")
    else:
        logger.info("All chunks processed successfully! 🎉")
        
    return successful_chunks, failed_chunks


def run_incremental_etl(db_config: dict, end_date: str = None, chunk_days: int = 30, update_views: bool = True):
    """
    Run incremental ETL starting from the last updated date in DB
    """
    etl = ESUSNotificaETL(db_config)
    
    # 1. Get last updated date
    last_updated = etl.get_last_updated_at()
    
    if not last_updated:
        logger.warning("No existing data found in database. Switching to full population mode.")
        logger.warning("Please verify if this is intended or use --populate instead.")
        # Optional: could auto-trigger full load, but safer to warn user
        return 0, []
        
    start_date = last_updated
    
    # If no end_date provided, use current date
    if not end_date:
        end_date = datetime.now().strftime('%Y-%m-%d')
        
    logger.info(f"Starting Incremental Update from {start_date} to {end_date}")
    
    # Reuse chunked runner with incremental flag
    return run_chunked_etl(
        db_config=db_config,
        start_date=start_date,
        end_date=end_date,
        chunk_days=chunk_days,
        is_incremental=True,
        update_views=update_views
    )


if __name__ == "__main__":
    # Database configuration
    db_config = {
        'host': 'localhost',
        'database': 'your_database',
        'user': 'your_user',
        'password': 'your_password',
        'port': 5432
    }
    
    # Date range
    start_date = "2019-01-01"
    end_date = "2025-12-26"
    
    # Run ETL in 30-day chunks (monthly)
    # For very large volumes, use smaller chunks (7 or 14 days)
    run_chunked_etl(
        db_config=db_config,
        start_date=start_date,
        end_date=end_date,
        chunk_days=30
    )
