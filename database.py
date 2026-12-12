import os
from datetime import datetime
from dotenv import load_dotenv
import psycopg2
from pydantic import BaseModel

load_dotenv()


class Product(BaseModel):
    product_name: str
    fabric: str
    current_price: float
    original_price: float | None = None
    discount_percent: int = 0


def get_connection():
    url = os.getenv("DATABASE_URL")
    if url:
        return psycopg2.connect(url)
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "marketwatch"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT", "5432"),
    )


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id SERIAL PRIMARY KEY,
            brand TEXT,
            product_name TEXT,
            fabric TEXT,
            price FLOAT,
            original_price FLOAT,
            discount_percent INTEGER,
            scraped_at TEXT
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()
    print("PostgreSQL table 'price_history' is ready.")


def save_and_compare(brand: str, product: Product):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT price FROM price_history WHERE brand = %s AND product_name = %s ORDER BY id DESC LIMIT 1",
        (brand, product.product_name),
    )
    row = cursor.fetchone()

    if row and row[0] > 0:
        old_price = row[0]
        change_percent = round(
            ((product.current_price - old_price) / old_price) * 100, 1
        )
    else:
        old_price = product.current_price
        change_percent = 0.0

    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    cursor.execute(
        """
        INSERT INTO price_history 
        (brand, product_name, fabric, price, original_price, discount_percent, scraped_at) 
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            brand,
            product.product_name,
            product.fabric,
            product.current_price,
            product.original_price,
            product.discount_percent,
            current_time,
        ),
    )

    conn.commit()
    cursor.close()
    conn.close()

    return {
        "brand": brand,
        "product_name": product.product_name,
        "fabric": product.fabric,
        "category": getattr(product, "category", "Other"),
        "old_price": old_price,
        "new_price": product.current_price,
        "discount_percent": product.discount_percent,
        "change_percent": change_percent,
    }


def get_tracked_products():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT brand, product_name FROM price_history")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_product_history(brand: str, product_name: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT scraped_at, price 
        FROM price_history 
        WHERE brand = %s AND product_name = %s 
        ORDER BY id ASC
        """,
        (brand, product_name),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def clear_history():
    """Delete all saved price history (manual maintenance only)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("TRUNCATE TABLE price_history RESTART IDENTITY")
    conn.commit()
    cursor.close()
    conn.close()


if __name__ == "__main__":
    init_db()
