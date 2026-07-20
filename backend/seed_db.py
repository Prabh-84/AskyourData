"""
Seeds a SQLite database with a small, realistic e-commerce dataset:
customers, products, orders, order_items.
Run: python seed_db.py
"""
import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "data.db"

random.seed(42)

def create_schema(cur):
    cur.executescript("""
    DROP TABLE IF EXISTS order_items;
    DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS products;
    DROP TABLE IF EXISTS customers;

    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        name TEXT,
        city TEXT,
        signup_date TEXT
    );

    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        name TEXT,
        category TEXT,
        price REAL
    );

    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        order_date TEXT,
        status TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );

    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY,
        order_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        unit_price REAL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    """)

def seed(cur):
    cities = ["Amritsar", "Delhi", "Mumbai", "Bengaluru", "Pune", "Chandigarh", "Hyderabad"]
    names = ["Aarav", "Vivaan", "Diya", "Ananya", "Ishaan", "Kabir", "Myra", "Reyansh",
              "Sara", "Vihaan", "Anika", "Advait", "Kiara", "Arjun", "Riya"]

    customers = []
    for i in range(1, 41):
        signup = datetime(2025, 1, 1) + timedelta(days=random.randint(0, 500))
        customers.append((i, f"{random.choice(names)} {chr(65+i%26)}.", random.choice(cities), signup.strftime("%Y-%m-%d")))
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)

    categories = {
        "Electronics": ["Wireless Earbuds", "Smart Watch", "Bluetooth Speaker", "Power Bank", "Laptop Stand"],
        "Home": ["Desk Lamp", "Ceramic Mug Set", "Storage Basket", "Wall Clock", "Cushion Cover"],
        "Fashion": ["Cotton T-Shirt", "Denim Jacket", "Running Shoes", "Leather Wallet", "Sunglasses"],
        "Books": ["Fiction Novel", "Self-Help Book", "Tech Guide", "Cookbook", "Comic Collection"],
        "Fitness": ["Yoga Mat", "Resistance Bands", "Water Bottle", "Dumbbell Set", "Gym Bag"],
    }
    products = []
    pid = 1
    for cat, items in categories.items():
        for item in items:
            price = round(random.uniform(199, 4999), 2)
            products.append((pid, item, cat, price))
            pid += 1
    cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products)

    statuses = ["completed", "completed", "completed", "completed", "cancelled", "pending"]
    orders = []
    order_items = []
    order_id = 1
    item_id = 1
    start = datetime(2025, 10, 1)
    for day_offset in range(270):  # ~9 months of data through July 2026
        date = start + timedelta(days=day_offset)
        num_orders_today = random.randint(0, 4)
        for _ in range(num_orders_today):
            cust_id = random.randint(1, 40)
            status = random.choice(statuses)
            orders.append((order_id, cust_id, date.strftime("%Y-%m-%d"), status))
            num_items = random.randint(1, 3)
            for _ in range(num_items):
                prod = random.choice(products)
                qty = random.randint(1, 3)
                order_items.append((item_id, order_id, prod[0], qty, prod[3]))
                item_id += 1
            order_id += 1

    cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    cur.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", order_items)

if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    create_schema(cur)
    seed(cur)
    conn.commit()
    conn.close()
    print(f"Seeded {DB_PATH} with customers, products, orders, order_items.")
