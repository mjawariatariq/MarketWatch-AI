import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

OLOSTEP_KEY = os.getenv("OLOSTEP_API_KEY")
API_URL = "https://api.olostep.com/v1/scrapes"


def scrape_competitor(url: str, retries: int = 2, wait_ms: int = 4000):
    """Scrape a page via Olostep and return the raw JSON (markdown inside).

    JS-heavy shops (Pakistani lawn sites) need a short wait so the product
    grid loads before the page is captured.
    """
    if not OLOSTEP_KEY:
        print("Error: OLOSTEP_API_KEY is missing from your .env file.")
        return None

    headers = {
        "Authorization": f"Bearer {OLOSTEP_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "url_to_scrape": url,
        "formats": ["markdown"],
        "wait_before_scraping": wait_ms,
        "country": "PK",  # scrape from a Pakistani IP so prices are shown in PKR, not USD
    }

    for attempt in range(retries + 1):
        try:
            response = requests.post(API_URL, headers=headers, json=payload, timeout=120)
        except requests.RequestException as exc:
            print(f"Request error ({attempt + 1}): {exc}")
            time.sleep(2)
            continue

        if response.status_code == 200:
            return response.json()

        if response.status_code == 400:
            for optional in ("country", "wait_before_scraping"):
                if optional in payload:
                    payload.pop(optional)
                    break
            else:
                print("Error:", response.status_code, response.text)
                return None
            continue

        print("Error:", response.status_code, response.text)
        time.sleep(2)

    return None
