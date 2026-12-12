"""
Market Watch - AI — Multi-Brand Competitor Intelligence Dashboard
Run with:  streamlit run app.py
"""

import base64
import io
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

from analyzer import detect_currency, looks_non_pkr, extract_products, match_products
from brand import ICON_B64, LOGO_DARK_B64, LOGO_LIGHT_B64, LOGO_WHITE_B64
from database import (
    get_connection,
    get_product_history,
    get_tracked_products,
    init_db,
    save_and_compare,
)
from insights import generate_insights, simulate_price
from scraper import scrape_competitor


APP_NAME = "Market Watch - AI"

st.set_page_config(
    page_title=APP_NAME,
    page_icon=Image.open(io.BytesIO(base64.b64decode(ICON_B64))),
    layout="wide",
    initial_sidebar_state="expanded",
)


def is_dark_theme() -> bool:
    """Detect the active Streamlit theme (light / dark)."""
    try:
        theme_type = st.context.theme.type
        if theme_type:
            return theme_type == "dark"
    except Exception:
        pass
    try:
        return st.get_option("theme.base") == "dark"
    except Exception:
        return False


DARK = is_dark_theme()
LOGO_HERO = "data:image/png;base64," + LOGO_WHITE_B64  # white logo on gradient banner
LOGO_SIDEBAR = "data:image/png;base64," + (LOGO_DARK_B64 if DARK else LOGO_LIGHT_B64)

BRAND_URLS = {
    "Khaadi": "https://pk.khaadi.com/new-in/",
    "Sapphire": "https://pk.sapphireonline.pk/collections/woman",
    "Limelight": "https://www.limelight.pk/collections/women",
    "Gul Ahmed": "https://www.gulahmedshop.com/women",
    "Junaid Jamshed": "https://www.junaidjamshed.com/women",
    "Sana Safinaz": "https://sanasafinaz.com/",
}
FABRICS = ["Lawn", "Light Khaddar", "Jacquard", "Cotton Dobby", "Crepe"]

ACCENT = "#7C5CFF"
TEAL = "#2DD4BF"
AMBER = "#F59E0B"
RED = "#EF4444"
GREEN = "#22C55E"
BRAND_COLORS = px.colors.qualitative.Vivid


st.markdown(
    """
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1400px;}
    #MainMenu, footer {visibility: hidden;}

    .hero {
        background: linear-gradient(120deg, #4C2FD6 0%, #7C5CFF 45%, #2DD4BF 100%);
        border-radius: 18px; padding: 2rem 2.2rem; margin-bottom: 1.4rem;
        box-shadow: 0 10px 40px rgba(124, 92, 255, 0.25);
    }
    .hero-logo {height: 64px; width: auto; display: block; margin-bottom: 6px;}
    .side-logo {width: 100%; max-width: 250px; height: auto; display: block; margin: 0 0 4px 0;}
    .hero h1 {margin: 0; font-size: 2.2rem; font-weight: 800; color: #fff; letter-spacing: -0.5px;}
    .hero p {margin: 0.5rem 0 0 0; font-size: 1.02rem; color: rgba(255,255,255,0.88);}
    .pill {
        display: inline-block; padding: 3px 12px; margin: 14px 8px 0 0; font-size: 0.78rem;
        border-radius: 999px; background: rgba(255,255,255,0.18); color: #fff; font-weight: 600;
    }

    .kpi {
        background: rgba(128,128,128,0.09); border: 1px solid rgba(128,128,128,0.28); border-radius: 14px;
        padding: 1.05rem 1.2rem; height: 100%;
    }
    .kpi-label {font-size: 0.78rem; text-transform: uppercase; letter-spacing: 1px; opacity: 0.65; font-weight: 600;}
    .kpi-value {font-size: 1.85rem; font-weight: 800; margin-top: 4px;}
    .kpi-sub {font-size: 0.8rem; opacity: 0.65; margin-top: 2px;}

    .alert-drop {
        background: linear-gradient(90deg, rgba(239,68,68,0.18), rgba(239,68,68,0.05));
        border: 1px solid rgba(239,68,68,0.55); border-left: 5px solid #EF4444;
        border-radius: 12px; padding: 0.95rem 1.2rem; margin-bottom: 1.2rem;
    }
    .alert-drop b {color: #fff;}

    .step {
        background: rgba(128,128,128,0.09); border: 1px solid rgba(128,128,128,0.28); border-radius: 14px;
        padding: 1.3rem; height: 100%;
    }
    .step .num {
        display:inline-block; width: 32px; height: 32px; line-height: 32px; text-align:center;
        border-radius: 50%; background: #7C5CFF; color: #fff; font-weight: 700; margin-bottom: 10px;
    }
    .step h4 {margin: 0 0 6px 0;}
    .step p {margin: 0; opacity: 0.7; font-size: 0.92rem;}

    .section-title {font-size: 1.15rem; font-weight: 700; margin: 0.4rem 0 0.6rem 0;}
    .verdict-box {
        background: rgba(128,128,128,0.09); border: 1px solid rgba(128,128,128,0.28); border-left: 5px solid #7C5CFF;
        border-radius: 12px; padding: 1rem 1.2rem;
    }

    div[data-testid="stTabs"] button[role="tab"] {font-weight: 600; font-size: 0.98rem;}
    section[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,0.25);}
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #7C5CFF, #4C2FD6); border: none; font-weight: 700;
    }
</style>
""",
    unsafe_allow_html=True,
)



def kpi_card(label: str, value: str, sub: str = "", accent: str = ACCENT) -> str:
    return (
        f'<div class="kpi" style="border-top:3px solid {accent}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub">{sub}</div></div>'
    )


def style_fig(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_dark" if DARK else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=10, r=10, t=40, b=10),
        font=dict(family="sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)")
    return fig


@st.cache_data(ttl=30, show_spinner=False)
def db_is_online() -> bool:
    try:
        conn = get_connection()
        conn.close()
        return True
    except Exception:
        return False


def page_url(url: str, n: int) -> str:
    if n == 1:
        return url
    return f"{url}{'&' if '?' in url else '?'}page={n}"


def scrape_brand(brand: str, url: str, log: list[str], pages: int = 1) -> list[dict]:
    """Scrape N listing pages -> extract with Gemini -> store + compare with history."""
    all_products, seen = [], set()

    for n in range(1, pages + 1):
        st.write(f"🔎 **{brand}** — scraping page {n}")
        raw = scrape_competitor(page_url(url, n))
        markdown = (raw or {}).get("result", {}).get("markdown_content")

        if not markdown:
            if n == 1:
                log.append(f"{brand}: the page could not be scraped. Check the URL ({url}) and your Olostep API key.")
                st.write(f"❌ {brand}: scraping failed")
                return []
            break

        if detect_currency(markdown) == "USD":
            log.append(
                f"{brand}: prices came back in USD instead of PKR, so this brand was skipped to avoid "
                "saving wrong prices. The site shows foreign currency to visitors outside Pakistan. "
                "Try a direct PKR collection page URL."
            )
            st.write(f"⚠️ {brand}: prices are in USD, skipped")
            return []

        st.write(f"🧠 **{brand}** — extracting page {n} with Gemini")
        extracted = extract_products(markdown, brand)
        found = getattr(extracted, "products", None) or []
        if found and looks_non_pkr(found):
            log.append(
                f"{brand}: prices look too low to be PKR (median below PKR 500), most likely USD or "
                "another currency, so this brand was skipped to avoid saving wrong prices. "
                "Try a direct collection page URL."
            )
            st.write(f"⚠️ {brand}: prices do not look like PKR, skipped")
            return []
        fresh = [p for p in found if p.product_name.strip().lower() not in seen]
        if not fresh:
            break  # no new products: end of listing
        seen.update(p.product_name.strip().lower() for p in fresh)
        all_products.extend(fresh)

    if not all_products:
        log.append(
            f"{brand}: no products could be extracted from the page. "
            "Use a product listing (collection) page URL instead of a homepage."
        )
        st.write(f"⚠️ {brand}: no products extracted")
        return []

    rows = [save_and_compare(brand, p) for p in all_products]
    st.write(f"✅ {brand}: {len(rows)} real products stored")
    return rows


def run_pipeline(targets: dict[str, str], own: tuple[str, str] | None, pages: int = 1):
    """Scrape competitors + your own brand, all live. Returns (competitors, own, log)."""
    comp_results, own_results, log = [], [], []
    init_db()

    jobs = [(name, url, False) for name, url in targets.items()]
    if own:
        jobs.append((own[0], own[1], True))

    with st.status("Running market analysis…", expanded=True) as status:
        progress = st.progress(0.0)
        for i, (name, url, is_own) in enumerate(jobs):
            rows = scrape_brand(name, url, log, pages)
            (own_results if is_own else comp_results).extend(rows)
            progress.progress((i + 1) / len(jobs))

        if comp_results:
            status.update(label="Analysis complete", state="complete", expanded=False)
        else:
            status.update(label="Analysis finished with no competitor data", state="error")
    return comp_results, own_results, log



for key, default in {
    "market_data": [],
    "advice": None,
    "last_run": None,
    "run_log": [],
    "my_brand": "Alkaram Studio",
    "my_brand_url": "",
    "own_data": [],
    "matches": [],
}.items():
    st.session_state.setdefault(key, default)


with st.sidebar:
    st.markdown(
        f'<img class="side-logo" src="{LOGO_SIDEBAR}" alt="{APP_NAME}">',
        unsafe_allow_html=True,
    )
    st.caption("Competitor price intelligence")
    st.divider()

    my_brand = st.text_input("Your brand name", value=st.session_state["my_brand"])
    my_url = st.text_input(
        "Your brand URL (collection page)",
        value=st.session_state["my_brand_url"],
        placeholder="https://yourbrand.com/collections/women",
    )
    selected_brands = st.multiselect(
        "Competitors to track",
        options=list(BRAND_URLS.keys()),
        default=["Khaadi", "Sapphire"],
    )
    with st.expander("➕ Add custom competitor"):
        custom_name = st.text_input("Brand name", key="custom_name")
        custom_url = st.text_input("Collection URL", key="custom_url")
    pages = st.slider("Pages per brand", 1, 5, 2, help="More pages = more products, but also more scrape credits")
    analyze_btn = st.button("🔍 Start Analysis", type="primary", use_container_width=True)

    st.divider()
    online = db_is_online()
    st.markdown(
        f"**Database:** {'🟢 Connected' if online else '🔴 Offline'}  \n"
        f"**AI Engine:** 🟢 Gemini  \n"
        f"**Scraper:** 🟢 Olostep"
    )
    if st.session_state["last_run"]:
        st.caption(f"Last analysis: {st.session_state['last_run']}")


if analyze_btn:
    st.session_state["my_brand"] = my_brand
    st.session_state["my_brand_url"] = my_url

    targets = {b: BRAND_URLS[b] for b in selected_brands}
    if custom_name.strip() and custom_url.strip():
        targets[custom_name.strip()] = custom_url.strip()
    targets.pop(my_brand.strip(), None)  # your own brand is not a competitor

    own = (my_brand.strip(), my_url.strip()) if my_brand.strip() and my_url.strip() else None

    if not targets:
        st.sidebar.warning("Please select at least one competitor.")
    else:
        try:
            comp, own_rows, log = run_pipeline(targets, own, pages)
            if own is None:
                log.append("No URL was provided for your brand, so the head-to-head comparison was skipped.")
            st.session_state["market_data"] = comp
            st.session_state["own_data"] = own_rows
            st.session_state["matches"] = match_products(own_rows, comp) if own_rows and comp else []
            st.session_state["run_log"] = log
            st.session_state["advice"] = None
            if comp:
                st.session_state["advice"] = generate_insights(
                    comp, my_brand, own_rows, st.session_state["matches"]
                )
                st.session_state["last_run"] = datetime.now().strftime("%d %b %Y, %H:%M")
        except Exception as exc:
            st.error(f"The pipeline encountered an error: {exc}")

data = st.session_state["market_data"]
df = pd.DataFrame(data) if data else pd.DataFrame()


st.markdown(
    f"""
<div class="hero">
    <img class="hero-logo" src="{LOGO_HERO}" alt="{APP_NAME}">
    <p>Real-time multi-competitor price tracking, historical comparison and AI-driven pricing strategy.</p>
    <span class="pill">Olostep Scraping</span>
    <span class="pill">Gemini Extraction</span>
    <span class="pill">PostgreSQL History</span>
    <span class="pill">What-If Simulator</span>
</div>
""",
    unsafe_allow_html=True,
)

if st.session_state["run_log"]:
    with st.expander(f"ℹ️ Scrape report — {len(st.session_state['run_log'])} note(s)", expanded=False):
        for msg in st.session_state["run_log"]:
            st.markdown(f"- {msg}")

tab_overview, tab_data, tab_h2h, tab_ai, tab_sim, tab_hist = st.tabs(
    ["🏠 Overview", "📋 Market Data", "⚔️ Head-to-Head", "🤖 AI Strategy", "🎯 Price Simulator", "📈 Price History"]
)


with tab_overview:
    if df.empty:
        st.markdown('<div class="section-title">How it works</div>', unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        steps = [
            ("1", "Select", "Choose your brand and the competitors you want to track from the sidebar."),
            ("2", "Scrape", "Product pages are scraped and converted into clean markdown."),
            ("3", "Extract", "Gemini turns raw content into structured product and price data."),
            ("4", "Decide", "Compare against history, spot price drops and get AI strategy."),
        ]
        for col, (num, title, text) in zip((c1, c2, c3, c4), steps):
            col.markdown(
                f'<div class="step"><div class="num">{num}</div><h4>{title}</h4><p>{text}</p></div>',
                unsafe_allow_html=True,
            )
        st.info("Click **Start Analysis** in the sidebar to begin.")
    else:
        drops = df[df["change_percent"] < 0]
        if not drops.empty:
            big = drops.loc[drops["change_percent"].idxmin()]
            st.markdown(
                f'<div class="alert-drop">🚨 <b>Price drop alert:</b> {len(drops)} product(s) became cheaper. '
                f'Largest drop: <b>{big["brand"]}</b> — “{big["product_name"]}” '
                f'({big["change_percent"]}%, now PKR {big["new_price"]:,.0f}).</div>',
                unsafe_allow_html=True,
            )

        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(
            kpi_card("Products tracked", f"{len(df)}", f"{df['brand'].nunique()} brands"),
            unsafe_allow_html=True,
        )
        k2.markdown(
            kpi_card("Average price", f"PKR {df['new_price'].mean():,.0f}", "across all brands", TEAL),
            unsafe_allow_html=True,
        )
        k3.markdown(
            kpi_card("Price drops", f"{len(drops)}", "vs. previous scrape", RED),
            unsafe_allow_html=True,
        )
        k4.markdown(
            kpi_card("Average discount", f"{df['discount_percent'].mean():.1f}%", "currently offered", AMBER),
            unsafe_allow_html=True,
        )

        st.write("")
        left, right = st.columns(2)

        with left:
            brand_avg = df.groupby("brand", as_index=False)["new_price"].mean()
            fig = px.bar(
                brand_avg, x="brand", y="new_price", color="brand", text_auto=",.0f",
                title="Average price by brand (PKR)", color_discrete_sequence=BRAND_COLORS,
            )
            fig.update_traces(textposition="outside")
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None)
            st.plotly_chart(style_fig(fig), use_container_width=True)

        with right:
            vc = df["fabric"].value_counts()
            if len(vc) > 8:
                vc = pd.concat([vc.head(8), pd.Series({"Other": vc.iloc[8:].sum()})])
            fabric_counts = vc.reset_index()
            fabric_counts.columns = ["fabric", "count"]
            fig = px.pie(
                fabric_counts, names="fabric", values="count", hole=0.55,
                title="Fabric distribution", color_discrete_sequence=BRAND_COLORS,
            )
            st.plotly_chart(style_fig(fig), use_container_width=True)

        left, right = st.columns(2)
        with left:
            fig = px.box(
                df, x="brand", y="new_price", color="brand", points="all",
                title="Price spread by brand", color_discrete_sequence=BRAND_COLORS,
            )
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="PKR")
            st.plotly_chart(style_fig(fig), use_container_width=True)

        with right:
            movers = df[df["change_percent"] != 0].sort_values("change_percent")
            if movers.empty:
                st.markdown('<div class="section-title">Price movements</div>', unsafe_allow_html=True)
                st.info("No price changes detected yet. Run the analysis again later to see movements.")
            else:
                movers = movers.assign(
                    label=movers["brand"] + " — " + movers["product_name"].str.slice(0, 28)
                )
                fig = px.bar(
                    movers, x="change_percent", y="label", orientation="h",
                    color=movers["change_percent"] < 0,
                    color_discrete_map={True: RED, False: GREEN},
                    title="Price change vs. previous scrape (%)",
                )
                fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None)
                st.plotly_chart(style_fig(fig), use_container_width=True)


with tab_data:
    if df.empty:
        st.info("No market data yet. Run an analysis from the sidebar.")
    else:
        f1, f2, f3 = st.columns([2, 2, 1])
        brand_filter = f1.multiselect("Brand", sorted(df["brand"].unique()), default=sorted(df["brand"].unique()))
        fabric_filter = f2.multiselect("Fabric", sorted(df["fabric"].unique()), default=sorted(df["fabric"].unique()))
        only_drops = f3.toggle("Price drops only", value=False)

        view = df[df["brand"].isin(brand_filter) & df["fabric"].isin(fabric_filter)]
        if only_drops:
            view = view[view["change_percent"] < 0]

        st.dataframe(
            view,
            use_container_width=True,
            hide_index=True,
            column_config={
                "brand": "Brand",
                "product_name": "Product",
                "fabric": "Fabric",
                "old_price": st.column_config.NumberColumn("Old price", format="PKR %.0f"),
                "new_price": st.column_config.NumberColumn("New price", format="PKR %.0f"),
                "discount_percent": st.column_config.NumberColumn("Discount", format="%d%%"),
                "change_percent": st.column_config.NumberColumn("Change", format="%.1f%%"),
            },
        )
        st.download_button(
            "⬇️ Download CSV",
            data=view.to_csv(index=False).encode("utf-8"),
            file_name="marketwatch_data.csv",
            mime="text/csv",
        )

        top = view.sort_values("new_price", ascending=False).head(20)
        if not top.empty:
            fig = go.Figure()
            fig.add_bar(x=top["product_name"], y=top["old_price"], name="Old price", marker_color="#64748B")
            fig.add_bar(x=top["product_name"], y=top["new_price"], name="New price", marker_color=ACCENT)
            fig.update_layout(barmode="group", title="Old vs. new price (top 20 by price)", xaxis_tickangle=-35)
            st.plotly_chart(style_fig(fig, 420), use_container_width=True)


with tab_h2h:
    own_df = pd.DataFrame(st.session_state["own_data"])
    matches_df = pd.DataFrame(st.session_state["matches"])
    my_name = st.session_state["my_brand"]

    if own_df.empty or df.empty:
        st.info(
            "Enter **Your brand URL** in the sidebar and click Start Analysis — "
            "your products will then be matched against competitors here."
        )
    else:
        cats = sorted(set(own_df.get("category", pd.Series(["Other"]))) | set(df.get("category", pd.Series(["Other"]))))
        cat = st.selectbox("Compare category", ["All"] + cats, help="Compare like with like, e.g. suits against suits")
        if cat != "All":
            own_df = own_df[own_df["category"] == cat]
            df_cmp = df[df["category"] == cat]
            if not matches_df.empty and "category" in matches_df:
                matches_df = matches_df[matches_df["category"] == cat]
        else:
            df_cmp = df
        if own_df.empty or df_cmp.empty:
            st.warning("This category has no data on one side, so all products are shown instead.")
            own_df = pd.DataFrame(st.session_state["own_data"])
            df_cmp = df
            matches_df = pd.DataFrame(st.session_state["matches"])
        my_avg, mkt_avg = own_df["new_price"].mean(), df_cmp["new_price"].mean()
        gap = (my_avg - mkt_avg) / mkt_avg * 100
        k1, k2, k3 = st.columns(3)
        k1.markdown(kpi_card(f"{my_name} avg price", f"PKR {my_avg:,.0f}", f"{len(own_df)} products", ACCENT), unsafe_allow_html=True)
        k2.markdown(kpi_card("Competitor avg price", f"PKR {mkt_avg:,.0f}", f"{df_cmp['brand'].nunique()} brands, {len(df_cmp)} products", TEAL), unsafe_allow_html=True)
        k3.markdown(
            kpi_card("Your position", f"{gap:+.1f}%", "vs competitor average", RED if gap > 5 else GREEN if gap < -5 else AMBER),
            unsafe_allow_html=True,
        )

        st.write("")
        combo = pd.concat(
            [own_df.assign(group=my_name), df_cmp.assign(group="Competitors")], ignore_index=True
        )
        top_fabrics = combo["fabric"].value_counts().head(10).index
        fabric_avg = (
            combo[combo["fabric"].isin(top_fabrics)]
            .groupby(["fabric", "group"], as_index=False)["new_price"].mean()
        )
        fig = px.bar(
            fabric_avg, x="fabric", y="new_price", color="group", barmode="group",
            title="Average price by fabric (PKR) — top 10 fabrics",
            color_discrete_sequence=[ACCENT, TEAL],
        )
        fig.update_layout(xaxis_title=None, yaxis_title=None)
        st.plotly_chart(style_fig(fig), use_container_width=True)

        st.markdown('<div class="section-title">Matched products</div>', unsafe_allow_html=True)
        if matches_df.empty:
            st.info("No comparable products were found.")
        else:
            st.dataframe(
                matches_df, use_container_width=True, hide_index=True,
                column_config={
                    "my_product": "Your product",
                    "my_fabric": "Fabric",
                    "my_price": st.column_config.NumberColumn("Your price", format="PKR %.0f"),
                    "competitor": "Competitor",
                    "competitor_product": "Competitor product",
                    "competitor_fabric": "Their fabric",
                    "competitor_price": st.column_config.NumberColumn("Their price", format="PKR %.0f"),
                    "price_gap_percent": st.column_config.NumberColumn("Gap", format="%.1f%%"),
                    "verdict": "Verdict",
                    "match_score": st.column_config.ProgressColumn("Match", min_value=0, max_value=100, format="%d"),
                },
            )


with tab_ai:
    if not st.session_state["advice"]:
        st.info("Run an analysis to generate AI strategy recommendations.")
    else:
        st.markdown(
            f'<div class="section-title">Strategy for {st.session_state["my_brand"]}</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            st.markdown(st.session_state["advice"])
        st.download_button(
            "⬇️ Download strategy (TXT)",
            data=st.session_state["advice"],
            file_name="marketwatch_strategy.txt",
        )


with tab_sim:
    st.markdown('<div class="section-title">What-If Price Simulator</div>', unsafe_allow_html=True)
    st.caption("Test a proposed price against the live competitor market before launch.")

    c1, c2, c3 = st.columns(3)
    sim_name = c1.text_input("Product name", value="3-Piece Embroidered Lawn")
    fabric_opts = sorted(set(FABRICS) | (set(df["fabric"]) if not df.empty else set()))
    top_fabric = df["fabric"].value_counts().idxmax() if not df.empty else None
    sim_fabric = c2.selectbox(
        "Fabric", fabric_opts,
        index=fabric_opts.index(top_fabric) if top_fabric in fabric_opts else 0,
    )
    sim_price = c3.number_input("Proposed price (PKR)", min_value=1.0, value=4500.0, step=100.0)

    if st.button("💡 Check Market Fit", type="primary"):
        pool_records = data
        if not df.empty:
            same_f = df[df["fabric"].str.lower() == sim_fabric.lower()]
            pool_records = (same_f if len(same_f) >= 2 else df).to_dict("records")
        with st.spinner("Analyzing market position…"):
            verdict = simulate_price(
                st.session_state["my_brand"], sim_name, sim_fabric, sim_price, pool_records
            )

        if df.empty:
            st.warning("No live competitor data loaded. Run an analysis first for an accurate comparison.")
        else:
            same = df[df["fabric"].str.lower() == sim_fabric.lower()]
            pool = same if len(same) >= 2 else df
            prices = pool["new_price"]
            low, q1, avg, q3, high = prices.min(), prices.quantile(0.25), prices.mean(), prices.quantile(0.75), prices.max()
            axis_max = max(high, sim_price) * 1.15

            g1, g2 = st.columns([3, 2])
            with g1:
                fig = go.Figure(
                    go.Indicator(
                        mode="gauge+number+delta",
                        value=sim_price,
                        number={"prefix": "PKR ", "valueformat": ",.0f"},
                        delta={"reference": avg, "valueformat": ",.0f", "prefix": "vs avg PKR "},
                        gauge={
                            "axis": {"range": [0, axis_max]},
                            "bar": {"color": "#FFFFFF" if DARK else "#0F172A", "thickness": 0.25},
                            "steps": [
                                {"range": [0, q1], "color": "rgba(45,212,191,0.55)"},
                                {"range": [q1, q3], "color": "rgba(34,197,94,0.55)"},
                                {"range": [q3, high], "color": "rgba(245,158,11,0.55)"},
                                {"range": [high, axis_max], "color": "rgba(239,68,68,0.55)"},
                            ],
                            "threshold": {"line": {"color": ACCENT, "width": 4}, "value": avg},
                        },
                        title={"text": f"Position vs. {'same-fabric' if pool is same else 'overall'} market"},
                    )
                )
                st.plotly_chart(style_fig(fig, 340), use_container_width=True)
            with g2:
                st.markdown(
                    kpi_card("Market average", f"PKR {avg:,.0f}", f"{len(pool)} comparable products", TEAL),
                    unsafe_allow_html=True,
                )
                st.write("")
                st.markdown(
                    kpi_card("Market range", f"{low:,.0f} – {high:,.0f}", "PKR, min to max", AMBER),
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="section-title">AI verdict</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(verdict)

with tab_hist:
    st.markdown('<div class="section-title">Historical Price Trend</div>', unsafe_allow_html=True)
    try:
        init_db()
        tracked = get_tracked_products()

        if not tracked:
            st.info("No tracked products in the database yet. Run an analysis first.")
        else:
            options = {f"{b} — {n}": (b, n) for b, n in tracked}
            label = st.selectbox("Select a product", list(options.keys()))
            brand_name, prod_name = options[label]
            rows = get_product_history(brand_name, prod_name)

            if len(rows) < 2:
                st.info("This product has only one record. Run the analysis again later to see a trend.")
            else:
                hist = pd.DataFrame(rows, columns=["Date", "Price"])
                hist["Date"] = pd.to_datetime(hist["Date"], errors="coerce")
                first, last = hist["Price"].iloc[0], hist["Price"].iloc[-1]
                change = (last - first) / first * 100 if first else 0.0

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("First recorded", f"PKR {first:,.0f}")
                m2.metric("Latest", f"PKR {last:,.0f}", f"{change:.1f}%")
                m3.metric("Lowest", f"PKR {hist['Price'].min():,.0f}")
                m4.metric("Highest", f"PKR {hist['Price'].max():,.0f}")

                fig = px.line(hist, x="Date", y="Price", markers=True, title=f"{label}")
                fig.update_traces(line=dict(color=ACCENT, width=3), marker=dict(size=9))
                fig.update_layout(xaxis_title=None, yaxis_title="PKR")
                st.plotly_chart(style_fig(fig, 420), use_container_width=True)
    except Exception as exc:
        st.error(f"Could not load history: {exc}")

st.divider()
st.caption(f"{APP_NAME} · Olostep · Google Gemini · PostgreSQL · Streamlit")
