import yaml
import duckdb
import logging
import sys
import time
from pathlib import Path

# 1. Configure professional logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

# 2. Define standard paths
METRICS_DIR = Path("metrics")
DATA_DIR = Path("data")
DB_PATH = "metrics.duckdb"

def setup_database(conn: duckdb.DuckDBPyConnection):
    """
    Initializes the database. Loads fresh data from CSVs into base tables 
    and prepares the metadata tracking table.
    """
    logging.info("--- Step 1: Initializing Database & Loading Base Tables ---")
    
    # Verify data files exist before proceeding
    for csv_file in ["customers.csv", "orders.csv", "order_items.csv"]:
        if not (DATA_DIR / csv_file).exists():
            logging.error(f"Missing required data file: {DATA_DIR}/{csv_file}")
            sys.exit(1)

    try:
        # Load CSVs directly into physical tables
        conn.execute(f"CREATE OR REPLACE TABLE customers AS SELECT * FROM read_csv_auto('{DATA_DIR}/customers.csv')")
        conn.execute(f"CREATE OR REPLACE TABLE orders AS SELECT * FROM read_csv_auto('{DATA_DIR}/orders.csv')")
        conn.execute(f"CREATE OR REPLACE TABLE order_items AS SELECT * FROM read_csv_auto('{DATA_DIR}/order_items.csv')")
        logging.info("Base tables (customers, orders, order_items) loaded successfully.")

        # Create the metadata table for future orchestrators (like Airflow)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS metric_metadata (
                metric_name VARCHAR PRIMARY KEY,
                description VARCHAR,
                owner VARCHAR,
                schedule VARCHAR,
                last_updated TIMESTAMP
            )
        """)
        logging.info("System metadata table verified.\n")
    except Exception as e:
        logging.error(f"Failed to initialize database: {e}")
        sys.exit(1)

def execute_metrics(conn: duckdb.DuckDBPyConnection):
    """
    Reads all YAML files and materializes them as tables in DuckDB.
    """
    logging.info("--- Step 2: Executing Metric Pipelines ---")
    
    yaml_files = list(METRICS_DIR.glob("*.yaml")) + list(METRICS_DIR.glob("*.yml"))
    if not yaml_files:
        logging.warning(f"No YAML metrics found in {METRICS_DIR}.")
        return

    success_count = 0
    for file_path in yaml_files:
        with open(file_path, 'r', encoding='utf-8') as f:
            metric_def = yaml.safe_load(f)

        metric_name = metric_def['metric_name']
        sql_query = metric_def['sql']
        description = metric_def.get('description', '')
        owner = metric_def.get('owner', 'unknown')
        schedule = metric_def.get('schedule', 'None')

        logging.info(f"Building metric table: {metric_name}...")
        start_time = time.perf_counter()

        try:
            # 1. Materialize the metric as a new table
            conn.execute(f"CREATE OR REPLACE TABLE {metric_name} AS \n{sql_query}")
            
            # 2. Upsert metadata (Delete old record, insert new one)
            conn.execute("DELETE FROM metric_metadata WHERE metric_name = ?", (metric_name,))
            conn.execute("""
                INSERT INTO metric_metadata (metric_name, description, owner, schedule, last_updated)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (metric_name, description, owner, schedule))

            execution_time = time.perf_counter() - start_time
            logging.info(f"[{metric_name}] Success! Table created in {execution_time:.3f} seconds.")
            success_count += 1

        except Exception as e:
            logging.error(f"[{metric_name}] Execution Failed: {e}")

    logging.info(f"\n--- Execution Summary: {success_count}/{len(yaml_files)} metrics successfully deployed ---")

def main():
    if not METRICS_DIR.exists() or not DATA_DIR.exists():
        logging.error("Required directories ('metrics' or 'data') not found.")
        sys.exit(1)

    # Connect to persistent DuckDB file
    conn = duckdb.connect(DB_PATH)
    
    try:
        setup_database(conn)
        execute_metrics(conn)
        
        # Optional: Print metadata to terminal to prove it works
        logging.info("Current Metric Metadata Tracker:")
        print(conn.execute("SELECT metric_name, schedule, last_updated FROM metric_metadata").df())
    finally:
        # Always close the connection safely
        conn.close()

if __name__ == "__main__":
    main()  