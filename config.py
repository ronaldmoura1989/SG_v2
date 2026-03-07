"""
Configuration loader for ESUS Notifica ETL
Loads settings from environment variables
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration settings"""
    
    # Database settings
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 5432))
    DB_NAME = os.getenv('DB_NAME', 'esus_notifica')
    DB_USER = os.getenv('DB_USER', 'postgres')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    # ETL settings
    CHUNK_DAYS = int(os.getenv('CHUNK_DAYS', 30))
    START_DATE = os.getenv('START_DATE', '2019-01-01')
    END_DATE = os.getenv('END_DATE', '2025-12-26')
    
    # API settings
    API_USER = os.getenv('API_USER')
    API_KEY = os.getenv('API_KEY')
    
    @classmethod
    def get_db_config(cls):
        """Get database configuration as dict with keepalives for Azure"""
        return {
            'host': cls.DB_HOST,
            'port': cls.DB_PORT,
            'database': cls.DB_NAME,
            'user': cls.DB_USER,
            'password': cls.DB_PASSWORD,
            'keepalives': 1,
            'keepalives_idle': 60,
            'keepalives_interval': 10,
            'keepalives_count': 5
        }
