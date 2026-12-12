"""Copy the local price_history table to a cloud PostgreSQL database (e.g. Neon).

Credentials are read from environment variables (.env), never hardcoded:
  Local:  DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_PORT
  Cloud:  CLOUD_DATABASE_URL
"""
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()

LOCAL = dict(
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "marketwatch"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD"),
    port=os.getenv("DB_PORT", "5432"),
)
CLOUD_URL = os.getenv("CLOUD_DATABASE_URL")

if not CLOUD_URL:
    raise SystemExit("Set CLOUD_DATABASE_URL in your .env file first.")

src = psycopg2.connect(**LOCAL)
dst = psycopg2.connect(CLOUD_URL)
s, d = src.cursor(), dst.cursor()

d.execute(
    """CREATE TABLE IF NOT EXISTS price_history (
    id SERIAL PRIMARY KEY, brand TEXT, product_name TEXT, fabric TEXT,
    price FLOAT, original_price FLOAT, discount_percent INTEGER, scraped_at TEXT)"""
)

s.execute(
    """SELECT brand, product_name, fabric, price, original_price,
              discount_percent, scraped_at FROM price_history ORDER BY id"""
)
rows = s.fetchall()
d.executemany(
    """INSERT INTO price_history
    (brand, product_name, fabric, price, original_price, discount_percent, scraped_at)
    VALUES (%s,%s,%s,%s,%s,%s,%s)""",
    rows,
)

dst.commit()
print(f"Copied {len(rows)} rows to the cloud database.")
