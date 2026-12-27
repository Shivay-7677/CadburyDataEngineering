
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "cadbury_data_engineering_db")


def build_url(database=None):


    return URL.create(
        drivername="mysql+mysqlconnector",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=database,
    )


def get_server_engine():
    """Engine connected to the MySQL server only (no database selected).
    Used once to run CREATE DATABASE."""
    return create_engine(build_url())


def get_engine():
    """Engine connected to the cadbury_data_engineering_db database."""
    return create_engine(build_url(DB_NAME))
