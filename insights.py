import os

from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

MODEL = "gemini-3.1-flash-lite"


def generate_insights(
    comparison_data: list,
    my_brand: str = "Brand A",
    my_data: list | None = None,
    matches: list | None = None,
) -> str:
    if not comparison_data:
        return "There is no product data available for analysis yet."

    summary_lines = []
    for item in comparison_data:
        summary_lines.append(
            f"- {item['brand']} | {item['product_name']} ({item['fabric']}): "
            f"Old Price: {item['old_price']}, New Price: {item['new_price']}, "
            f"Discount: {item['discount_percent']}%, Price Change: {item['change_percent']}%"
        )
    data_text = "\n".join(summary_lines)

    own_text = "Your brand's products have not been scraped yet."
    if my_data:
        own_text = "\n".join(
            f"- {i['product_name']} ({i['fabric']}): {i['new_price']} "
            f"(discount {i['discount_percent']}%)"
            for i in my_data[:15]
        )

    match_text = "No direct product matches were found."
    if matches:
        match_text = "\n".join(
            f"- {m['my_product']} ({m['my_price']}) vs {m['competitor']} "
            f"{m['competitor_product']} ({m['competitor_price']}): "
            f"{m['price_gap_percent']}% -> {m['verdict']}"
            for m in matches[:15]
        )

    prompt = f"""
    You are a senior e-commerce pricing strategist for {my_brand}.
    Analyze the competitor data below and answer in English with 3 short, clear sections (bullet points):

    1. Key Price Movements: Which competitor cut prices or offered bigger discounts?
    2. Fabric & Category Trends: Which fabrics (Lawn, Khaddar, Jacquard, etc.) face the most competition?
    3. Actionable Strategy for {my_brand}: What should the brand do immediately?

    Rely only on the real scraped data below. Do not invent numbers. All prices are in PKR.

    {my_brand}'s own products:
    {own_text}

    {my_brand} vs competitors (matched products):
    {match_text}

    Competitor data:
    {data_text}
    """

    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


def simulate_price(
    my_brand: str,
    product_name: str,
    fabric: str,
    my_price: float,
    market_data: list,
) -> str:
    if market_data:
        avg_price = sum(item["new_price"] for item in market_data) / len(market_data)
        market_summary = "\n".join(
            f"- {i['brand']}: {i['product_name']} ({i['fabric']}) = {i['new_price']}"
            for i in market_data[:10]
        )
    else:
        avg_price = my_price
        market_summary = "No live competitor data yet."

    prompt = f"""
    You are a pricing advisor for {my_brand}. The user is launching a new product:
    - Product: {product_name}
    - Fabric: {fabric}
    - Proposed Price (PKR): {my_price}
    - Current Market Average Price (PKR): {avg_price:.2f}

    Competitor data:
    {market_summary}

    Answer in English with exactly 3 short bullet points:
    1. Verdict: Is this price Overpriced, Competitive, or Underpriced?
    2. Comparison: How far is it from the competitors?
    3. Recommendation: What exact price or discount should be used at launch?
    """

    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


if __name__ == "__main__":
    sample_data = [
        {
            "brand": "Khaadi",
            "product_name": "Embroidered Lawn Suit",
            "fabric": "Lawn",
            "old_price": 5000.0,
            "new_price": 4500.0,
            "discount_percent": 10,
            "change_percent": -10.0,
        },
        {
            "brand": "Sapphire",
            "product_name": "Printed Khaddar Kurta",
            "fabric": "Khaddar",
            "old_price": 3200.0,
            "new_price": 3200.0,
            "discount_percent": 0,
            "change_percent": 0.0,
        },
    ]

    print("Generating strategy...\n")
    print(generate_insights(sample_data, my_brand="Alkaram Studio"))

    print("\n--- Testing price simulator ---\n")
    print(simulate_price("Alkaram Studio", "Luxury Lawn 3-Piece", "Lawn", 4200.0, sample_data))
