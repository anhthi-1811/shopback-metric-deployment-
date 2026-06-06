# AI Usage Documentation

Here are the key ways I utilized AI to assist in completing this assignment:

| Task | Prompt or Question Used | Outcome / What You Learned |
| :--- | :--- | :--- |
| **YAML Configuration Design** | "What is the standard YAML structure for defining data pipeline metrics, and how do I format multi-line SQL queries?" | Learned how to structure key-value pairs cleanly and use the `\|` operator to maintain SQL formatting within YAML. |
| **Build Validation & Execution Scripts** | "Write Python scripts using `pyyaml` to validate required keys in YAML files. Then, connect to `metrics.duckdb` to loop through valid files and dynamically execute: `CREATE OR REPLACE TABLE {metric_name} AS {sql}`, utilizing try-except blocks for error handling." | Solidified my understanding of dynamic SQL execution in Python and implementing safe error handling in automated data pipelines. |
| **SQL Logic & Data Quality Review** | "Please review my SQL logic for the 'avg_order_revenue' metric. I used a CTE to sum the order total first before calculating the average per customer. Does this approach avoid potential data duplication when joining `orders` and `order_items`?" | Confirmed that using a CTE prevents aggregation errors (like Cartesian explosion) and ensures the metric reflects accurate business logic. |