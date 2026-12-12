import pandas as pd
from analyzer import extract_products
from database import (
    get_product_history,
    get_tracked_products,
    init_db,
    save_and_compare,
)
from insights import generate_insights, simulate_price
from scraper import scrape_competitor
import streamlit as st

st.set_page_config(page_title="MarketWatch AI", page_icon="📊", layout="wide")

# 2. Header
st.title("📊 MarketWatch AI — Multi-Brand Competitor Intelligence")
st.markdown(
    "Real-time multi-competitor price tracking, PostgreSQL history comparison, and Gemini AI strategy."
)

# 3. Competitor Brand URLs
BRAND_URLS = {
    "Khaadi": "https://pk.khaadi.com/new-in/",
    "Sapphire": "https://pk.sapphireonline.pk/collections/woman",
    "Limelight": "https://www.limelight.pk/collections/women",
}

# 4. Sidebar Controls
with st.sidebar:
    st.header("⚙️ Settings")
    my_brand = st.text_input("Your Brand Name", value="Alkaram Studio")

    selected_brands = st.multiselect(
        "Select Competitors",
        options=list(BRAND_URLS.keys()),
        default=["Khaadi", "Sapphire"],
    )

    analyze_btn = st.button(
        "🔍 Start Analysis", type="primary", use_container_width=True
    )

# 5. Main Pipeline Execution (On Button Click)
if analyze_btn:
    if not selected_brands:
        st.warning("Kam az kam aik competitor brand select karein!")
    else:
        try:
            init_db()
            all_results = []

            for brand in selected_brands:
                url = BRAND_URLS[brand]

                with st.spinner(f"Scraping & Analyzing {brand}..."):
                    raw_data = scrape_competitor(url)

                    if raw_data and raw_data.get("result", {}).get(
                        "markdown_content"
                    ):
                        markdown = raw_data["result"]["markdown_content"]
                        extracted = extract_products(markdown, brand)

                        if extracted and getattr(extracted, "products", None):
                            for product in extracted.products:
                                comp = save_and_compare(brand, product)
                                all_results.append(comp)
                        else:
                            st.warning(
                                f"{brand} ke page se koi product extract nahi ho saka."
                            )
                    else:
                        st.error(
                            f"{brand} ka data scrape nahi ho saka. URL check karein."
                        )

            if all_results:
                # Session state mein save karein taake simulator button par data gayab na ho
                st.session_state["market_data"] = all_results

                st.success(
                    f"Total {len(all_results)} products ({len(selected_brands)} brands se) successfully analyze ho gaye!"
                )
                df = pd.DataFrame(all_results)

                # Feature 1: Red Price-Drop Alert Banner
                drops = df[df["change_percent"] < 0]
                if not drops.empty:
                    biggest_drop = drops.loc[drops["change_percent"].idxmin()]
                    st.error(
                        f"🚨 PRICE DROP ALERT: {len(drops)} product(s) par price kam hui hai! "
                        f"Sab se bara drop: {biggest_drop['brand']} ka '{biggest_drop['product_name']}' "
                        f"({biggest_drop['change_percent']}% kam ho kar {biggest_drop['new_price']} par aa gaya)."
                    )

                # KPI Cards
                col1, col2, col3 = st.columns(3)
                col1.metric("Total Products Tracked", len(df))
                col2.metric(
                    "Overall Average Price (PKR)",
                    f"{df['new_price'].mean():,.2f}",
                )
                col3.metric(
                    "Price Drops Found", len(df[df["change_percent"] < 0])
                )

                st.divider()

                # Brand-wise Average Price Comparison Chart
                st.subheader("📊 Brand-wise Average Price Comparison")
                brand_avg = df.groupby("brand")["new_price"].mean()
                st.bar_chart(brand_avg)

                # Multi-Brand Comparison Table
                st.subheader("📋 Multi-Brand Price Comparison Table")
                st.dataframe(df, use_container_width=True)

                # Product-wise Old vs New Price Chart
                st.subheader("📈 Product-wise Old vs. New Price Chart")
                chart_df = df.set_index("product_name")[
                    ["old_price", "new_price"]
                ]
                st.bar_chart(chart_df)

                st.divider()

                # Gemini AI Strategic Recommendations
                st.subheader("🤖 Gemini AI Multi-Brand Strategy")
                advice = generate_insights(all_results, my_brand)
                st.info(advice)
            else:
                st.warning(
                    "Kisi bhi selected brand se valid products nahi mil sake."
                )

        except Exception as e:
            st.error(f"Pipeline mein error aa gaya: {e}")

# 6. Feature 2: What-If Price Simulator Section (Always Visible)
st.divider()
st.subheader("🎯 Test Your Product Price (What-If Simulator)")

sim_col1, sim_col2, sim_col3 = st.columns(3)
sim_name = sim_col1.text_input(
    "Your Product Name", value="3-Piece Embroidered Lawn"
)
sim_fabric = sim_col2.selectbox(
    "Fabric", ["Lawn", "Light Khaddar", "Jacquard", "Cotton Dobby", "Crepe"]
)
sim_price = sim_col3.number_input(
    "Your Proposed Price", min_value=1.0, value=4500.0, step=100.0
)

if st.button("💡 Check Market Fit"):
    saved_data = st.session_state.get("market_data", [])
    with st.spinner("Gemini aapki price test kar raha hai..."):
        verdict = simulate_price(
            my_brand, sim_name, sim_fabric, sim_price, saved_data
        )
        st.success(verdict)

# 7. Historical Price Trend Section (Always Visible)
st.divider()
st.subheader("📈 Historical Price Trend")

try:
    init_db()
    tracked = get_tracked_products()

    if tracked:
        options = {
            f"{brand} — {name}": (brand, name) for brand, name in tracked
        }
        selected_label = st.selectbox(
            "Select Product to View Price History", list(options.keys())
        )

        brand_name, prod_name = options[selected_label]
        history_rows = get_product_history(brand_name, prod_name)

        if len(history_rows) > 1:
            hist_df = pd.DataFrame(history_rows, columns=["Date", "Price"])
            st.line_chart(hist_df.set_index("Date")["Price"])
        else:
            st.info(
                "Is product ka abhi sirf 1 record hai. Trend dekhne ke liye dobara scrape karein."
            )
    else:
        st.info(
            "Database mein abhi koi tracked product nahi hai. Pehle upar se analysis run karein."
        )
except Exception as e:
    st.error(f"History load karne mein masla aaya: {e}")