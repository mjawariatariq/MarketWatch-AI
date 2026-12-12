from google import genai
from pydantic import BaseModel

from config import get_secret

client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))


class Product(BaseModel):
    product_name: str
    fabric: str
    current_price: float
    original_price: float | None = None
    discount_percent: int = 0


class ProductList(BaseModel):
    products: list[Product]


def extract_products(markdown_text, brand_name):
    prompt = (
        f"You are an e-commerce product information extractor. Extract up to 10 products "
        f"from the following markdown text for the brand {brand_name} and return structured JSON "
        f"with product_name, fabric, current_price, original_price (null if none), and discount_percent (0 if none)."
    )
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=f"{prompt}\n\nData:\n{markdown_text[:15000]}",
        config={
            "response_mime_type": "application/json",
            "response_schema": ProductList,
        },
    )
    return response.parsed


# Sirf tab chalega jab aap seedha 'python analyzer.py' run karengi
if __name__ == "__main__":
    from scraper import scrape_competitor

    raw_data = scrape_competitor("https://pk.khaadi.com/new-in/")
    extracted = extract_products(raw_data["result"]["markdown_content"], "Khaadi")
    for product in extracted.products:
        print(
            f"Product: {product.product_name}, Fabric: {product.fabric}, "
            f"Current Price: {product.current_price}"
        )
