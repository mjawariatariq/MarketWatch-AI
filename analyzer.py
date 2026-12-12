import difflib
import os
import re

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MAX_CHARS = 60000


class Product(BaseModel):
    product_name: str
    fabric: str
    category: str = "Other"
    current_price: float
    original_price: float | None = None
    discount_percent: int = 0


class ProductList(BaseModel):
    products: list[Product]


def clean_markdown(text: str) -> str:
    """Remove image tags / empty lines so more real products fit in the prompt."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def detect_currency(markdown_text: str) -> str:
    """Detect whether prices on the page are shown in PKR or USD (sites switch currency by IP)."""
    pkr = len(re.findall(r"\b(?:PKR|Rs\.?)\s?\d", markdown_text, flags=re.I))
    usd = len(re.findall(r"(?:\$|USD\s?)\s?\d", markdown_text, flags=re.I))
    if usd > pkr:
        return "USD"
    return "PKR" if pkr else "UNKNOWN"


def looks_non_pkr(products) -> bool:
    """A median price below PKR 500 is not realistic for Pakistani clothing, so it is probably USD."""
    prices = sorted(p.current_price for p in products)
    return bool(prices) and prices[len(prices) // 2] < 500


def extract_products(markdown_text, brand_name, max_products: int = 25):
    prompt = (
        f"You are an e-commerce product information extractor. Extract up to {max_products} "
        f"products that are actually listed in the markdown text below for the brand {brand_name}. "
        "Rules: use ONLY information present in the text, never invent products or prices. "
        "Prices are in PKR: return plain numbers without 'Rs', commas or currency symbols. "
        "current_price is the price a customer pays now; original_price is the crossed-out "
        "price (null if there is no sale). If a fabric is not stated, infer it only from the "
        "product name (lawn, khaddar, cotton, jacquard, etc.), otherwise use 'Not specified'. "
        "category must be exactly one of: '3-Piece Suit', '2-Piece Suit', 'Kurta/Shirt', 'Trousers', "
        "'Dupatta/Shawl', 'Knitwear', 'Jacket/Coat', 'Accessories', 'Other'. "
        "Skip items without a price. Return structured JSON."
    )
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=f"{prompt}\n\nData:\n{clean_markdown(markdown_text)[:MAX_CHARS]}",
        config={
            "response_mime_type": "application/json",
            "response_schema": ProductList,
        },
    )
    parsed = response.parsed
    if not parsed or not parsed.products:
        return parsed

    # Re-verify in Python: calculate the discount ourselves instead of trusting the LLM
    cleaned, seen = [], set()
    for p in parsed.products:
        key = p.product_name.strip().lower()
        if p.current_price <= 0 or key in seen:
            continue
        seen.add(key)
        p.fabric = (p.fabric or "Not specified").strip().title()
        if p.original_price and p.original_price > p.current_price:
            p.discount_percent = round(
                (p.original_price - p.current_price) / p.original_price * 100
            )
        else:
            p.original_price = None
            p.discount_percent = 0
        cleaned.append(p)
    parsed.products = cleaned
    return parsed



def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower()).strip()


def _fabric_key(fabric: str) -> str:
    f = _norm(fabric)
    for key in ("khaddar", "lawn", "jacquard", "cotton", "crepe", "linen", "silk", "chiffon", "velvet", "wool"):
        if key in f:
            return key
    return f


def match_products(own: list[dict], competitors: list[dict], top_n: int = 3) -> list[dict]:
    """For each of your products, find the closest competitor products
    (same fabric + similar name + similar price)."""
    matches = []
    for o in own:
        scored = []
        for c in competitors:
            name_sim = difflib.SequenceMatcher(
                None, _norm(o["product_name"]), _norm(c["product_name"])
            ).ratio()
            oc, cc = o.get("category", "Other"), c.get("category", "Other")
            if oc != cc and "Other" not in (oc, cc):
                continue  # never match a suit against a dupatta or sweater
            same_fabric = _fabric_key(o["fabric"]) == _fabric_key(c["fabric"])
            gap = abs(o["new_price"] - c["new_price"]) / max(o["new_price"], 1)
            score = 0.5 * same_fabric + 0.3 * name_sim + 0.2 * max(0.0, 1 - gap)
            scored.append((score, c))
        scored.sort(key=lambda x: x[0], reverse=True)

        for score, c in scored[:top_n]:
            if score < 0.3:
                continue
            diff = (o["new_price"] - c["new_price"]) / c["new_price"] * 100
            matches.append({
                "category": o.get("category", "Other"),
                "my_product": o["product_name"],
                "my_fabric": o["fabric"],
                "my_price": o["new_price"],
                "competitor": c["brand"],
                "competitor_product": c["product_name"],
                "competitor_fabric": c["fabric"],
                "competitor_price": c["new_price"],
                "price_gap_percent": round(diff, 1),
                "verdict": "Costlier" if diff > 5 else "Cheaper" if diff < -5 else "Similar",
                "match_score": round(score * 100),
            })
    return matches


if __name__ == "__main__":
    from scraper import scrape_competitor

    raw_data = scrape_competitor("https://pk.khaadi.com/new-in/")
    extracted = extract_products(raw_data["result"]["markdown_content"], "Khaadi")
    for product in extracted.products:
        print(f"{product.product_name} | {product.fabric} | {product.current_price} | -{product.discount_percent}%")
