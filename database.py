from datetime import datetime

import psycopg2
from pydantic import BaseModel

from config import get_secret


class Product(BaseModel):
    product_name: str
    fabric: str
    current_price: float
    original_price: float | None = None
    discount_percent: int = 0


def get_connection():
    return psycopg2.connect(
        host=get_secret("DB_HOST", "localhost"),
        database=get_secret("DB_NAME", "marketwatch"),
        user=get_secret("DB_USER", "postgres"),
        password=get_secret("DB_PASSWORD"),
        port=get_secret("DB_PORT", "5432"),
        sslmode=get_secret("DB_SSLMODE", "prefer"),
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
    print("PostgreSQL table 'price_history' ready hai!")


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
        "old_price": old_price,
        "new_price": product.current_price,
        "discount_percent": product.discount_percent,
        "change_percent": change_percent,
    }


# Dropdown ke liye saare unique products nikalna
def get_tracked_products():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT brand, product_name FROM price_history")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


# Line chart ke liye kisi aik product ki history nikalna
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


# Optional Helper: Hackathon demo mein purani dates ka data dalne ke liye
def seed_demo_history():
    conn = get_connection()
    cursor = conn.cursor()
    demo_records = [
        (
            "Khaadi",
            "Embroidered Lawn Suit",
            "Lawn",
            6000.0,
            6000.0,
            0,
            "2026-11-28 10:00",
        ),
        (
            "Khaadi",
            "Embroidered Lawn Suit",
            "Lawn",
            5400.0,
            6000.0,
            10,
            "2026-12-05 10:00",
        ),
        (
            "Khaadi",
            "Embroidered Lawn Suit",
            "Lawn",
            4800.0,
            6000.0,
            20,
            "2026-12-12 10:00",
        ),
    ]
    cursor.executemany(
        """
        INSERT INTO price_history 
        (brand, product_name, fabric, price, original_price, discount_percent, scraped_at) 
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        demo_records,
    )
    conn.commit()
    cursor.close()
    conn.close()
    print("Demo historical records insert ho gaye!")


if __name__ == "__main__":
    init_db()
    # Agar demo chart test karna ho to neeche wali line uncomment kar ke ek baar run karein:
    # seed_demo_history()
