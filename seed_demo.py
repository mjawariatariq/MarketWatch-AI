from database import get_connection, init_db


def seed_history():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    # Pichle 3 hafton ka realistic data (taake aaj ke live scrape par price drop dikhe)
    demo_records = [
        # Khaadi — 3-Piece Tailored Set (65.0 -> 55.0 -> aaj ka live price)
        (
            "Khaadi",
            "3-Piece Tailored Set",
            "Light Khaddar",
            65.0,
            65.0,
            0,
            "2026-11-28 10:00",
        ),
        (
            "Khaadi",
            "3-Piece Tailored Set",
            "Light Khaddar",
            55.0,
            65.0,
            15,
            "2026-12-05 10:00",
        ),
        # Khaadi — Lawn 3-Piece Tailored (70.0 -> 50.0 -> aaj ka live price)
        (
            "Khaadi",
            "Lawn 3-Piece Tailored",
            "Lawn",
            70.0,
            70.0,
            0,
            "2026-11-28 10:00",
        ),
        (
            "Khaadi",
            "Lawn 3-Piece Tailored",
            "Lawn",
            50.0,
            70.0,
            28,
            "2026-12-05 10:00",
        ),
        # Sapphire — Embroidered Lawn 3-Piece (48.0 -> 46.0)
        (
            "Sapphire",
            "Embroidered Lawn 3-Piece",
            "Lawn",
            48.0,
            48.0,
            0,
            "2026-11-28 10:00",
        ),
        (
            "Sapphire",
            "Embroidered Lawn 3-Piece",
            "Lawn",
            46.0,
            48.0,
            4,
            "2026-12-05 10:00",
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
    print(" 3 weeks ka demo history data PostgreSQL mein insert ho gaya!")


if __name__ == "__main__":
    seed_history()
