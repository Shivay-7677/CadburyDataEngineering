"""
load_service.py  -  PHASE 6: DATA LOADING (MySQL)
-------------------------------------------------
1. Creates the database (if it does not exist)
2. Creates the 12 tables by running sql/create_tables.sql
3. Loads the DataFrames into the tables with SQLAlchemy + pandas.to_sql()

How do we avoid duplicate VALID records when the pipeline runs many times?
    Every run first DELETES the old rows of the valid / consolidated tables
    and then inserts the fresh ones. Both steps run inside ONE transaction
    (engine.begin()), so if anything fails, MySQL rolls everything back and
    the old data stays untouched. The PRIMARY KEYs also block duplicates.

Rejected tables and etl_execution_summary are NOT cleared: each run is
APPENDED with its own batch_id, so you keep a history of every ETL run.
"""

import logging

from sqlalchemy import inspect, text

from config.database import DB_NAME, get_engine, get_server_engine

logger = logging.getLogger(__name__)

# Order matters because of FOREIGN KEYS:
#   insert parents (products, retailers) before children (sales, inventory)
#   delete children before parents
VALID_TABLES_INSERT_ORDER = [
    "products", "retailers", "sales", "inventory",
    "consolidated_sales", "consolidated_inventory",
]
HISTORY_TABLES = [
    "rejected_products", "rejected_retailers", "rejected_sales",
    "rejected_inventory", "consolidated_rejected_records", "etl_execution_summary",
]


def create_database():
    """CREATE DATABASE IF NOT EXISTS cadbury_data_engineering_db"""
    engine = get_server_engine()
    with engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))
    logger.info(f"Database ready: {DB_NAME}")


def create_tables(engine, sql_file):
    """Run every statement of create_tables.sql (statements end with ';')."""
    with open(sql_file, encoding="utf-8") as file:
        sql_script = file.read()

    with engine.begin() as conn:
        for statement in sql_script.split(";"):
            # remove comment lines, then skip empty pieces
            lines = [line for line in statement.splitlines()
                     if not line.strip().startswith("--")]
            statement = "\n".join(lines).strip()
            if statement:
                conn.execute(text(statement))
    logger.info("All 12 tables are ready")


def insert_dataframe(conn, df, table_name):
    """Insert a DataFrame, keeping only the columns that exist in the MySQL table."""
    table_columns = [column["name"] for column in inspect(conn).get_columns(table_name)]
    df = df[[column for column in df.columns if column in table_columns]]
    df.to_sql(table_name, conn, if_exists="append", index=False)
    logger.info(f"Inserted {len(df)} records into {table_name}")


def load_all(tables, sql_file):
    """
    tables : dictionary  {table_name: DataFrame}  with all 12 tables
    """
    logger.info("Phase 6 - MySQL Data Loading Started")

    create_database()
    engine = get_engine()
    logger.info("MySQL connection successful")

    create_tables(engine, sql_file)

    with engine.begin() as conn:   # one transaction for the whole load
        # 1. clear old valid data (children first)
        for table_name in reversed(VALID_TABLES_INSERT_ORDER):
            conn.execute(text(f"DELETE FROM {table_name}"))

        # 2. insert fresh valid data (parents first)
        for table_name in VALID_TABLES_INSERT_ORDER:
            insert_dataframe(conn, tables[table_name], table_name)

        # 3. append rejected records and the run summary
        for table_name in HISTORY_TABLES:
            insert_dataframe(conn, tables[table_name], table_name)

    logger.info("MySQL Data Loading Completed")
