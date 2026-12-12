import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).parent.parent / "database" / "intentguard.db"
conn = sqlite3.connect(DB_PATH)
print("--- Low stock products (stock < 10) ---")
for row in conn.execute("SELECT name, stock FROM products WHERE stock < 10"):
    print(row)
print("\n--- Pending orders (count) ---")
print(conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'").fetchone()[0])
print("\n--- Unpaid orders (count) ---")
print(conn.execute("SELECT COUNT(*) FROM orders WHERE payment_status = 'unpaid'").fetchone()[0])
print("\n--- First 3 customers ---")
for row in conn.execute("SELECT * FROM customers LIMIT 3"):
    print(row)
conn.close()