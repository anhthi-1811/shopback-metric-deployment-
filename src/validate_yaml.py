import yaml
import duckdb
import logging
import sys
from pathlib import Path

# 1. Configure professional logging instead of standard print()
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

# 2. Define standard paths using pathlib
METRICS_DIR = Path("metrics")
DATA_DIR = Path("data")
REQUIRED_FIELDS = ["metric_name", "description", "owner", "schedule", "sql"]

def setup_duckdb_for_validation() -> duckdb.DuckDBPyConnection: 
    """
    Creates a temporary in-memory DuckDB connection.
    Maps the CSV files to views so we can validate SQL syntax and column references 
    without duplicating data or executing heavy queries.
    """
    conn = duckdb.connect(':memory:')
    try:
        # Create views pointing to the raw CSVs
        conn.execute(f"CREATE VIEW customers AS SELECT * FROM read_csv_auto('{DATA_DIR}/customers.csv')")
        conn.execute(f"CREATE VIEW orders AS SELECT * FROM read_csv_auto('{DATA_DIR}/orders.csv')")
        conn.execute(f"CREATE VIEW order_items AS SELECT * FROM read_csv_auto('{DATA_DIR}/order_items.csv')")
    except Exception as e:
        logging.warning(f"Could not load data views for SQL validation. Ensure CSVs are in {DATA_DIR}. Error: {e}")
    return conn

def validate_yaml_file(file_path: Path, db_conn: duckdb.DuckDBPyConnection) -> bool:
    """
    Validates a single YAML file for schema completeness and SQL accuracy.
    """
    logging.info(f"Validating {file_path.name}...")
    
    # Check 1: Valid YAML Format
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            metric_def = yaml.safe_load(f)
    except yaml.YAMLError as e:
        logging.error(f"[{file_path.name}] Invalid YAML format:\n{e}")
        return False

    # Check 2: Dictionary Structure
    if not isinstance(metric_def, dict):
        logging.error(f"[{file_path.name}] YAML must contain a key-value dictionary structure.")
        return False

    # Check 3: Completeness (Missing Fields)
    missing_fields = [field for field in REQUIRED_FIELDS if field not in metric_def]
    if missing_fields:
        logging.error(f"[{file_path.name}] Missing required fields: {', '.join(missing_fields)}")
        return False

    # Check 4: SQL Field is not empty
    sql_query = metric_def['sql']
    if not sql_query or not str(sql_query).strip():
        logging.error(f"[{file_path.name}] The 'sql' field is empty.")
        return False

    # Check 5: SQL Accuracy & Efficiency 
    try:
        # Using EXPLAIN parses the SQL, checks references, and generates a query plan
        # It ensures the query is valid DuckDB SQL without running a full table scan.
        db_conn.execute(f"EXPLAIN {sql_query}")
        logging.info(f"[{file_path.name}] SQL syntax and table references are valid.")
    except Exception as e:
        logging.error(f"[{file_path.name}] SQL Validation Failed:\n{e}")
        return False

    logging.info(f"[{file_path.name}] Validation PASSED.\n")
    return True

def main():
    if not METRICS_DIR.exists() or not METRICS_DIR.is_dir():
        logging.error(f"Metrics directory '{METRICS_DIR}' not found. Please run from the root directory.")
        sys.exit(1)

    # Find all .yaml and .yml files
    yaml_files = list(METRICS_DIR.glob("*.yaml")) + list(METRICS_DIR.glob("*.yml"))
    if not yaml_files:
        logging.warning(f"No YAML files found in {METRICS_DIR}.")
        sys.exit(0)

    # Initialize the validator DB
    db_conn = setup_duckdb_for_validation()
    
    success_count = 0
    for file_path in yaml_files:
        if validate_yaml_file(file_path, db_conn):
            success_count += 1

    total_files = len(yaml_files)
    logging.info(f"--- Validation Summary: {success_count}/{total_files} passed ---")
    
    # CI/CD Ready: If any file fails, the script exits with an error code
    if success_count < total_files:
        sys.exit(1)
    else:
        sys.exit(0) 

if __name__ == "__main__":
    main()  