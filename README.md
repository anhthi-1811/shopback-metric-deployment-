# ShopBack Metric Deployment Prototype

This project is a lightweight, automated metric deployment system built with Python, YAML, and DuckDB. It empowers Data Analysts to define customer metrics using SQL within YAML configurations, allowing the system to automatically validate and materialize the data pipelines without requiring a Data Engineer.

## 1. Setup Instructions

Follow these steps to set up the environment and run the pipeline locally.

**Prerequisites:**
Ensure you have Python 64-bit (version 3.9 or higher is recommended) installed on your system.

**Step 1: Install Dependencies**
Open your terminal at the root of the project directory and run the following command to install the required libraries:
```bash
pip install duckdb pyyaml
```

## 2. Run the Validation Script
This script reads all YAML files in the `/metrics` folder, checks for required schema fields, and safely validates the SQL syntax and table references using an in-memory database.

```bash
python src/validate_yaml.py
```

## 3. Execute the Metrics
This script initializes the DuckDB database, loads the base CSV data from the `/data` folder, and executes the valid SQL queries to build the final metric tables.

```bash
python src/run_metrics.py
```
Once complete, a `metrics.duckdb` file will be generated in your project root containing the resulting tables, alongside a `metric_metadata` table for orchestration tracking.

# How to Add a New Metric
For Data Analysts wanting to define a new metric, follow these step-by-step instructions:
1. Create a YAML file: Navigate to the `/metrics` folder and create a new file (e.g., `daily_active_users.yaml`). 
2. Define the Schema: Ensure your file includes the following mandatory fields: `metric_name`, `description`, `owner`, `schedule`, and `sql`. 
3. Write the SQL: Under the `sql:` key, use the `|` character to write multi-line SQL cleanly. You can query the base tables (customers, orders, order_items) directly as if they were already in the database.  
4. Validate: Run `python src/validate_yaml.py`. The system will instantly check if your YAML is properly formatted and if your SQL syntax is valid without needing to scan the full dataset. 
5. Deploy: Run `python src/run_metrics.py`. Your metric will be automatically processed and materialized as a new table in the DuckDB database. 