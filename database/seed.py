import sqlite3
import random
from datetime import date, timedelta
from pathlib import Path
BASE = Path(__file__).parent
DB_PATH = BASE / "intentguard.db"
SCHEMA_PATH = BASE / "schema.sql"
random.seed(42)  # same fake data every time
first_names = ["Ayesha", "Ali", "Fatima", "Hassan", "Sana", "Usman", "Zainab",
               "Bilal", "Hira", "Omar", "Maryam", "Hamza", "Noor", "Daniyal",
               "Iqra", "Saad", "Laiba", "Farhan", "Areeba", "Talha",
               "Mahnoor", "Waqas", "Sidra", "Junaid", "Anum"]
last_names = ["Khan", "Ahmed", "Malik", "Shah", "Iqbal", "Raza", "Butt",
              "Qureshi", "Siddiqui", "Chaudhry"]
cities = ["Islamabad", "Lahore", "Karachi", "Peshawar", "Haripur",
          "Rawalpindi", "Multan"]
# (name, category, price, stock)
products = [
    ("Custom Logo T-Shirt", "T-Shirts", 1800, 45),
    ("Printed Hoodie", "Hoodies", 4200, 8),
    ("Embroidered Cap", "Accessories", 1200, 30),
    ("Tote Bag", "Accessories", 900, 5),
    ("Polo Shirt", "T-Shirts", 2200, 25),
    ("Zip Jacket", "Jackets", 5500, 3),
    ("Custom Mug", "Gifts", 750, 60),
    ("Sticker Pack", "Gifts", 300, 120),
    ("Sweatshirt", "Hoodies", 3600, 9),
    ("Denim Jacket", "Jackets", 6500, 14),
    ("Phone Case", "Accessories", 800, 7),
    ("Graphic Tee", "T-Shirts", 1600, 40),
]
def main():
    if DB_PATH.exists():
        DB_PATH.unlink()  # start fresh each time
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text())
    # Customers
    used = set()
    customers = []
    while len(customers) < 25:
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        if name in used:
            continue
        used.add(name)
        email = name.lower().replace(" ", ".") + "@example.com"
        customers.append((name, email, random.choice(cities)))
    conn.executemany(
        "INSERT INTO customers (name, email, city) VALUES (?, ?, ?)",
        customers,
    )
    # Products
    conn.executemany(
        "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
        products,
    )
    # Orders and order items
    price_of = {i + 1: p[2] for i, p in enumerate(products)}
    today = date.today()
    for _ in range(70):
        customer_id = random.randint(1, 25)
        order_date = (today - timedelta(days=random.randint(0, 90))).isoformat()
        roll = random.random()
        if roll < 0.20:
            status, payment = "pending", "unpaid"
        elif roll < 0.30:
            status, payment = "pending", "paid"
        elif roll < 0.50:
            status, payment = "shipped", "paid"
        elif roll < 0.95:
            status, payment = "delivered", "paid"
        else:
            status, payment = "delivered", "unpaid"
        cur = conn.execute(
            "INSERT INTO orders (customer_id, order_date, status, payment_status) "
            "VALUES (?, ?, ?, ?)",
            (customer_id, order_date, status, payment),
        )
        order_id = cur.lastrowid
        for product_id in random.sample(range(1, 13), random.randint(1, 3)):
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                (order_id, product_id, random.randint(1, 5), price_of[product_id]),
            )
    conn.commit()
    for table in ["customers", "products", "orders", "order_items"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} rows")

    conn.close()
if __name__ == "__main__":
    main()