from google import genai

from config import get_secret

# 1. Gemini Client setup
client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))


# 2. Strategy Function
def generate_insights(comparison_data: list, my_brand: str = "Brand A") -> str:
    if not comparison_data:
        return "Abhi analysis ke liye koi product data mojood nahi hai."

    summary_lines = []
    for item in comparison_data:
        line = (
            f"- {item['brand']} | {item['product_name']} ({item['fabric']}): "
            f"Old Price: {item['old_price']}, New Price: {item['new_price']}, "
            f"Discount: {item['discount_percent']}%, Price Change: {item['change_percent']}%"
        )
        summary_lines.append(line)

    data_text = "\n".join(summary_lines)

    prompt = f"""
    Aap {my_brand} ke senior e-commerce pricing strategist hain. 
    Neeche diye gaye competitor data ka analysis kar ke 3 mukhtasar aur clear sections (bullet points mein) dein:

    1. Key Price Movements: Kis competitor ne price kam ki ya zyada discount diya?
    2. Fabric & Category Trend: Kaun se fabric (Lawn, Khaddar, Jacquard waghera) par zyada competition hai?
    3. Actionable Strategy for {my_brand}: Hamari brand ko foran kya qadam uthana chahiye?

    Competitor Data:
    {data_text}
    """

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
    )
    return response.text


# 3. What-If Price Simulator Function
def simulate_price(
    my_brand: str,
    product_name: str,
    fabric: str,
    my_price: float,
    market_data: list,
) -> str:
    if market_data:
        avg_price = sum(item["new_price"] for item in market_data) / len(
            market_data
        )
        market_summary = "\n".join(
            [
                f"- {i['brand']}: {i['product_name']} ({i['fabric']}) = {i['new_price']}"
                for i in market_data[:10]
            ]
        )
    else:
        avg_price = my_price
        market_summary = "No live competitor data yet."

    prompt = f"""
    Aap {my_brand} ke pricing advisor hain. User apni nayi product launch kar raha hai:
    - Product: {product_name}
    - Fabric: {fabric}
    - Proposed Price: {my_price}
    - Current Market Average Price: {avg_price:.2f}

    Competitor Data:
    {market_summary}

    Sirf 3 short bullet points mein jawab dein:
    1. Verdict: Kya ye price Overpriced, Competitive, ya Underpriced hai?
    2. Comparison: Competitors ke muqable kitna farq hai?
    3. Recommendation: Launch ke waqt exact kya price ya discount rakhna chahiye?
    """

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt,
    )
    return response.text


# 4. Dummy Data Se Test Karein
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
        {
            "brand": "Sana Safinaz",
            "product_name": "Jacquard Festive 3-Piece",
            "fabric": "Jacquard",
            "old_price": 8500.0,
            "new_price": 6800.0,
            "discount_percent": 20,
            "change_percent": -20.0,
        },
    ]

    print("Gemini Strategy Generate Ho Rahi Hai...\n")
    print(generate_insights(sample_data, my_brand="Alkaram Studio"))

    print("\n--- Testing Price Simulator ---\n")
    print(
        simulate_price(
            "Alkaram Studio", "Luxury Lawn 3-Piece", "Lawn", 4200.0, sample_data
        )
    )
