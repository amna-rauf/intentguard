import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.query_registry import _connect, run_query

checks = [
    ("low_stock_products", {}),
    ("best_selling_products", {"limit": 3}),
    ("unpaid_orders", {}),
    ("sales_summary", {"time_period": "this_month"}),
    ("customer_history", {"customer_name": "Khan"}),
]

for query_id, params in checks:
    result = run_query(query_id, params)
    print(f"\n{query_id}: {len(result['rows'])} rows")
    print("  columns:", result["columns"])
    for row in result["rows"][:3]:
        print("  ", row)

print("\n--- Safety tests ---")

try:
    run_query("delete_everything")
    print("FAIL: unknown query ran")
except ValueError as error:
    print("PASS blocked unknown query:", error)

try:
    run_query("low_stock_products", {"threshold": "5; DROP TABLE products"})
    print("FAIL: bad parameter accepted")
except ValueError as error:
    print("PASS blocked bad parameter:", error)

try:
    conn = _connect()
    conn.execute("DELETE FROM customers")
    print("FAIL: database allowed a delete")
except sqlite3.OperationalError as error:
    print("PASS database is read-only:", error)