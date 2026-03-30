"""
generate_data.py
----------------
Two functions:
  - build_dim_tables()  : creates and seeds customers, products, stores
  - build_fact_table()  : inserts new sales transactions
"""

import os
import random
import logging
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import execute_values
from faker import Faker

fake = Faker()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

DB = {
    "host":     os.getenv("POSTGRES_HOST",     "postgres"),
    "port":     int(os.getenv("POSTGRES_PORT", "5432")),
    "dbname":   os.getenv("POSTGRES_DB",       "sales_db"),
    "user":     os.getenv("POSTGRES_USER",     "sales_user"),
    "password": os.getenv("POSTGRES_PASSWORD", "sales_pass"),
}

SCHEMA = """
CREATE SCHEMA IF NOT EXISTS sales;

CREATE TABLE IF NOT EXISTS sales.dim_customers (
    customer_id   SERIAL PRIMARY KEY,
    name          VARCHAR(200) NOT NULL,
    email         VARCHAR(200) UNIQUE NOT NULL,
    city          VARCHAR(100),
    segment       VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS sales.dim_products (
    product_id   SERIAL PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category     VARCHAR(100),
    unit_price   NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS sales.dim_stores (
    store_id   SERIAL PRIMARY KEY,
    store_name VARCHAR(200) NOT NULL,
    region     VARCHAR(100),
    store_type VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS sales.fact_sales (
    transaction_id   SERIAL PRIMARY KEY,
    order_id         VARCHAR(50) UNIQUE NOT NULL,
    transaction_date TIMESTAMP NOT NULL,
    customer_id      INT REFERENCES sales.dim_customers(customer_id),
    product_id       INT REFERENCES sales.dim_products(product_id),
    store_id         INT REFERENCES sales.dim_stores(store_id),
    quantity         INT NOT NULL,
    unit_price       NUMERIC(10,2) NOT NULL,
    discount_pct     NUMERIC(5,2) DEFAULT 0,
    net_amount       NUMERIC(12,2) NOT NULL,
    payment_method   VARCHAR(50),
    status           VARCHAR(50),
    created_at       TIMESTAMP DEFAULT NOW()
);
"""

CATEGORIES = {
    "Electronics": (50, 2000),
    "Clothing":    (10, 300),
    "Food":        (2,  80),
    "Home":        (20, 1500),
    "Sports":      (15, 500),
}
SEGMENTS  = ["Consumer", "Corporate", "Home Office"]
REGIONS   = ["North", "South", "East", "West"]
PAYMENTS  = ["Credit Card", "Debit Card", "Cash", "Digital Wallet"]
STATUSES  = ["Completed", "Completed", "Completed", "Pending", "Cancelled"]


# ── FUNCTION 1 ──────────────────────────────────────────────────────────────
def build_dim_tables(n_customers=100, n_products=50, n_stores=10):
    """Create schema and upsert dimension tables."""
    conn = psycopg2.connect(**DB)
    cur  = conn.cursor()
    cur.execute(SCHEMA)
    conn.commit()

    # customers
    rows = []
    for _ in range(n_customers):
        try:
            rows.append((fake.unique.name(), fake.unique.email(),
                         fake.city(), random.choice(SEGMENTS)))
        except Exception:
            pass
    execute_values(cur, """
        INSERT INTO sales.dim_customers (name, email, city, segment)
        VALUES %s ON CONFLICT (email) DO NOTHING
    """, rows)

    # products
    prod_rows = []
    for _ in range(n_products):
        cat       = random.choice(list(CATEGORIES.keys()))
        lo, hi    = CATEGORIES[cat]
        prod_rows.append((
            f"{fake.word().capitalize()} {cat} Item",
            cat,
            round(random.uniform(lo, hi), 2),
        ))
    execute_values(cur, """
        INSERT INTO sales.dim_products (product_name, category, unit_price)
        VALUES %s
    """, prod_rows)

    # stores
    store_rows = [(
        f"{random.choice(REGIONS)} Store #{i+1}",
        random.choice(REGIONS),
        random.choice(["Online", "Physical"]),
    ) for i in range(n_stores)]
    execute_values(cur, """
        INSERT INTO sales.dim_stores (store_name, region, store_type)
        VALUES %s
    """, store_rows)

    conn.commit()
    cur.close()
    conn.close()
    log.info("Dim tables seeded: %d customers, %d products, %d stores.",
             n_customers, n_products, n_stores)


# ── FUNCTION 2 ──────────────────────────────────────────────────────────────
def build_fact_table(n_transactions=50):
    """Insert n new sales transactions into fact_sales."""
    conn = psycopg2.connect(**DB)
    cur  = conn.cursor()

    cur.execute("SELECT customer_id FROM sales.dim_customers")
    cust_ids = [r[0] for r in cur.fetchall()]

    cur.execute("SELECT product_id, unit_price FROM sales.dim_products")
    products = cur.fetchall()

    cur.execute("SELECT store_id FROM sales.dim_stores")
    store_ids = [r[0] for r in cur.fetchall()]

    if not cust_ids or not products or not store_ids:
        log.warning("Dimension tables are empty — run build_dim_tables first.")
        cur.close(); conn.close(); return 0

    rows = []
    now  = datetime.utcnow()
    for _ in range(n_transactions):
        prod_id, price = random.choice(products)
        qty            = random.randint(1, 20)
        disc           = random.choice([0, 0, 5, 10, 15, 20])
        net            = round(price * qty * (1 - disc / 100), 2)
        tx_time        = now - timedelta(minutes=random.randint(0, 180))
        rows.append((
            f"ORD-{fake.unique.uuid4()[:10].upper()}",
            tx_time,
            random.choice(cust_ids),
            prod_id,
            random.choice(store_ids),
            qty,
            price,
            disc,
            net,
            random.choice(PAYMENTS),
            random.choice(STATUSES),
        ))

    execute_values(cur, """
        INSERT INTO sales.fact_sales
            (order_id, transaction_date, customer_id, product_id, store_id,
             quantity, unit_price, discount_pct, net_amount, payment_method, status)
        VALUES %s ON CONFLICT (order_id) DO NOTHING
    """, rows)

    inserted = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    log.info("Inserted %d transactions.", inserted)
    return inserted


if __name__ == "__main__":
    build_dim_tables()
    build_fact_table()
