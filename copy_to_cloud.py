import psycopg2

LOCAL = dict(host="localhost", database="marketwatch", user="postgres",
             password="YOUR_LOCAL_PASSWORD", port="5432")
CLOUD = dict(host="YOUR_NEON_HOST", database="neondb", user="YOUR_NEON_USER",
             password="YOUR_NEON_PASSWORD", port="5432", sslmode="require")

src = psycopg2.connect(**LOCAL)
dst = psycopg2.connect(**CLOUD)
s, d = src.cursor(), dst.cursor()

d.execute("""CREATE TABLE IF NOT EXISTS price_history (
    id SERIAL PRIMARY KEY, brand TEXT, product_name TEXT, fabric TEXT,
    price FLOAT, original_price FLOAT, discount_percent INTEGER, scraped_at TEXT)""")

s.execute("""SELECT brand, product_name, fabric, price, original_price,
             discount_percent, scraped_at FROM price_history ORDER BY id""")
rows = s.fetchall()
d.executemany("""INSERT INTO price_history
    (brand, product_name, fabric, price, original_price, discount_percent, scraped_at)
    VALUES (%s,%s,%s,%s,%s,%s,%s)""", rows)

dst.commit()
print(f"{len(rows)} rows cloud database mein copy ho gayin!")