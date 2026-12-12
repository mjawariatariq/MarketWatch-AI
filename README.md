# 📊 MarketWatch AI — Multi-Brand Competitor Intelligence

MarketWatch AI is a competitor price-intelligence dashboard for Pakistani fashion brands. It scrapes competitor product pages, uses a Gemini LLM to convert the raw page content into structured product data, stores every observation in PostgreSQL to build a price history, and generates AI-driven pricing strategy and what-if price simulations through a Streamlit interface.

---

## Table of Contents

1. [Key Features](#key-features)
2. [Tech Stack](#tech-stack)
3. [System Architecture](#system-architecture)
4. [Project Structure](#project-structure)
5. [Module Reference](#module-reference)
6. [Database Schema](#database-schema)
7. [Installation & Setup](#installation--setup)
8. [Environment Variables](#environment-variables)
9. [Running the Application](#running-the-application)
10. [Using the Dashboard](#using-the-dashboard)
11. [Seeding Demo Data](#seeding-demo-data)
12. [Testing Individual Modules](#testing-individual-modules)
13. [Configuration & Customization](#configuration--customization)
14. [Known Limitations](#known-limitations)
15. [Troubleshooting](#troubleshooting)
16. [Future Improvements](#future-improvements)
17. [Author](#author)

---

## Key Features

| Feature | Description |
|---|---|
| **Multi-brand scraping** | Scrape product listing pages of multiple competitors (Khaadi, Sapphire, Limelight) in one run. |
| **AI-based extraction** | Gemini converts unstructured markdown into validated, structured JSON (product name, fabric, current price, original price, discount %). |
| **Price history in PostgreSQL** | Every scrape is stored. The latest stored price is compared with the new price to calculate the change percentage. |
| **Price-drop alert banner** | A red alert is displayed when any product's price has decreased, highlighting the biggest drop. |
| **KPI cards** | Total products tracked, overall average price (PKR), and number of price drops found. |
| **Comparison charts & table** | Brand-wise average price bar chart, product-wise old vs. new price chart, and a full comparison table. |
| **Gemini AI strategy** | Three-section strategic recommendation: key price movements, fabric/category trends, and actionable steps for your brand. |
| **What-If Price Simulator** | Enter your own product, fabric, and proposed price; Gemini returns a verdict (Overpriced / Competitive / Underpriced), a comparison against competitors, and a recommended launch price or discount. |
| **Historical price trend** | Select any tracked product and view its price over time as a line chart. |
| **Session persistence** | Analysis results are kept in `st.session_state`, so the simulator works without re-scraping. |

---

## Tech Stack

- **Frontend / UI:** [Streamlit](https://streamlit.io/)
- **Web scraping:** [Olostep API](https://www.olostep.com/) (returns page content as markdown)
- **LLM:** Google Gemini via the `google-genai` SDK (model: `gemini-3.1-flash-lite`)
- **Structured output / validation:** Pydantic
- **Database:** PostgreSQL via `psycopg2`
- **Data handling:** pandas
- **Configuration:** `python-dotenv`
- **HTTP client:** `requests`

---

## System Architecture

```
┌──────────────┐    ┌───────────────┐    ┌────────────────┐    ┌──────────────────┐
│  Streamlit   │───▶│  scraper.py   │───▶│  analyzer.py   │───▶│   database.py    │
│  (app.py)    │    │  Olostep API  │    │  Gemini + JSON │    │  PostgreSQL      │
│  UI & Control│    │  → markdown   │    │  → Product list│    │  save & compare  │
└──────┬───────┘    └───────────────┘    └────────────────┘    └────────┬─────────┘
       │                                                                │
       │            ┌───────────────┐                                   │
       └───────────▶│  insights.py  │◀──────────────────────────────────┘
                    │ Gemini: AI    │      comparison results
                    │ strategy &    │
                    │ price sim.    │
                    └───────────────┘
```

### Pipeline (per selected brand)

1. **Scrape** — `scrape_competitor(url)` sends the brand URL to Olostep and receives the page as markdown.
2. **Extract** — `extract_products(markdown, brand)` sends up to the first 15,000 characters to Gemini, which returns up to 10 products as a validated `ProductList`.
3. **Compare & store** — `save_and_compare(brand, product)` looks up the most recent stored price, calculates the percentage change, inserts the new record, and returns a comparison dictionary.
4. **Visualize** — The UI builds a DataFrame from all results and renders alerts, KPIs, charts, and tables.
5. **Advise** — `generate_insights(...)` sends the aggregated data to Gemini for strategic recommendations.

---

## Project Structure

> File names for `app.py`, `seed_history.py`, and `check_setup.py` are suggested names; rename them to match your repository. The module names `analyzer`, `database`, `insights`, and `scraper` are fixed by the import statements in the code.

```
marketwatch-ai/
├── app.py              # Streamlit dashboard (main entry point)
├── scraper.py          # Olostep scraping client
├── analyzer.py         # Gemini-based structured product extraction
├── database.py         # PostgreSQL connection, schema, save/compare, history queries
├── insights.py         # Gemini strategy generator and what-if price simulator
├── seed_history.py     # Script to insert demo historical data
├── check_setup.py      # Quick check that requests / dotenv / pydantic work
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (never commit this file)
└── README.md
```

---

## Module Reference

### `app.py` — Streamlit Dashboard
- Configures the page (title, icon, wide layout).
- Defines `BRAND_URLS`, the mapping of competitor names to listing-page URLs:
  - Khaadi → `https://pk.khaadi.com/new-in/`
  - Sapphire → `https://pk.sapphireonline.pk/collections/woman`
  - Limelight → `https://www.limelight.pk/collections/women`
- **Sidebar:** your brand name (default `Alkaram Studio`), competitor multiselect, and the **Start Analysis** button.
- **Main pipeline:** runs scrape → extract → store/compare for each selected brand, then renders the alert banner, KPI cards, charts, table, and the Gemini strategy.
- **What-If Simulator:** always visible; uses the last analysis stored in `st.session_state["market_data"]`.
- **Historical Price Trend:** always visible; reads from PostgreSQL and draws a line chart once a product has more than one record.

### `scraper.py`
- `scrape_competitor(url)` — POSTs to `https://api.olostep.com/v1/scrapes` with `{"url_to_scrape": url, "formats": ["markdown"]}` using a Bearer token from `OLOSTEP_API_KEY`.
- Returns the parsed JSON on HTTP 200, otherwise prints the error and returns `None`.
- The app reads the content from `raw_data["result"]["markdown_content"]`.

### `analyzer.py`
- Defines `Product` and `ProductList` Pydantic models.
- `extract_products(markdown_text, brand_name)` calls Gemini with `response_mime_type="application/json"` and `response_schema=ProductList`, so the output is schema-validated and available via `response.parsed`.
- Input is truncated to the first 15,000 characters; the prompt requests up to 10 products.
- Running `python analyzer.py` performs a standalone test on the Khaadi page.

### `database.py`
- `Product` — Pydantic model (`product_name`, `fabric`, `current_price`, `original_price`, `discount_percent`).
- `get_connection()` — opens a PostgreSQL connection from environment variables.
- `init_db()` — creates the `price_history` table if it does not exist.
- `save_and_compare(brand, product)` — fetches the latest price for the brand/product pair, computes `change_percent = (new − old) / old × 100` (rounded to 1 decimal), inserts the new row, and returns the comparison dictionary. If there is no previous record, `old_price` equals the current price and `change_percent` is `0.0`.
- `get_tracked_products()` — distinct `(brand, product_name)` pairs, used for the history dropdown.
- `get_product_history(brand, product_name)` — `(scraped_at, price)` rows in insertion order, used for the line chart.
- `seed_demo_history()` — optional helper to insert sample history for a demo.

### `insights.py`
- `generate_insights(comparison_data, my_brand)` — builds a text summary of all products and asks Gemini (acting as a senior e-commerce pricing strategist) for three bullet-point sections: Key Price Movements, Fabric & Category Trend, and Actionable Strategy.
- `simulate_price(my_brand, product_name, fabric, my_price, market_data)` — computes the market average and sends up to 10 competitor products to Gemini, which answers in three short points: Verdict, Comparison, Recommendation. If no market data is available, it falls back to a "No live competitor data yet" context.
- Running `python insights.py` executes both functions on built-in dummy data.

### `seed_history.py`
- Inserts three weeks of demo records for Khaadi and Sapphire products so that a live scrape immediately shows price drops and a visible trend line.

### `check_setup.py`
- Prints the installed versions of `requests` and `pydantic` and runs a small Pydantic model test to confirm the environment is working.

---

## Database Schema

Table: `price_history`

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Auto-incrementing record ID (also used for ordering). |
| `brand` | `TEXT` | Competitor brand name. |
| `product_name` | `TEXT` | Product name as extracted. |
| `fabric` | `TEXT` | Fabric type (e.g., Lawn, Khaddar, Jacquard). |
| `price` | `FLOAT` | Current price at scrape time. |
| `original_price` | `FLOAT` | Price before discount (may be `NULL`). |
| `discount_percent` | `INTEGER` | Discount percentage (0 if none). |
| `scraped_at` | `TEXT` | Timestamp in `YYYY-MM-DD HH:MM` format. |

---

## Installation & Setup

### Prerequisites
- Python 3.10 or higher (the code uses the `float | None` type syntax)
- PostgreSQL installed and running locally (or a reachable remote instance)
- An [Olostep](https://www.olostep.com/) API key
- A [Google Gemini](https://aistudio.google.com/) API key

### 1. Clone and enter the project
```bash
git clone <your-repository-url>
cd marketwatch-ai
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
The listed `requirements.txt` does not yet include every package the code imports. Make sure the following are installed:

```bash
pip install requests python-dotenv pydantic google-genai olostep fastapi uvicorn
pip install streamlit pandas psycopg2-binary
```

Recommended: add `streamlit`, `pandas`, and `psycopg2-binary` to `requirements.txt`, then install with `pip install -r requirements.txt`.

### 4. Create the PostgreSQL database
```sql
CREATE DATABASE marketwatch;
```
The `price_history` table is created automatically on first run by `init_db()`.

### 5. Configure environment variables
Create a `.env` file in the project root (see the next section).

---

## Environment Variables

```dotenv
OLOSTEP_API_KEY=your_olostep_api_key
GEMINI_API_KEY=your_gemini_api_key

APP_NAME=MarketWatch AI
DEBUG=True

DB_HOST=localhost
DB_NAME=marketwatch
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_PORT=5432
```

| Variable | Required | Description |
|---|---|---|
| `OLOSTEP_API_KEY` | Yes | Authenticates scraping requests. |
| `GEMINI_API_KEY` | Yes | Authenticates Gemini requests. |
| `DB_HOST` | No (default `localhost`) | PostgreSQL host. |
| `DB_NAME` | No (default `marketwatch`) | Database name. Set this explicitly. |
| `DB_USER` | No (default `postgres`) | Database user. |
| `DB_PASSWORD` | Yes | Database password. |
| `DB_PORT` | No (default `5432`) | Database port. |
| `APP_NAME`, `DEBUG` | No | General settings, not currently used in the code. |

> ⚠️ Never commit `.env` to version control. Add it to `.gitignore`.

---

## Running the Application

```bash
streamlit run app.py
```

The dashboard opens at `http://localhost:8501`.

---

## Using the Dashboard

1. **Set your brand name** in the sidebar (default: `Alkaram Studio`).
2. **Select competitors** from the multiselect (default: Khaadi and Sapphire).
3. Click **🔍 Start Analysis**. For each brand, the app scrapes the page, extracts products, and saves them to PostgreSQL.
4. Review the results:
   - 🚨 **Price drop alert** (if any product became cheaper)
   - **KPI cards** — total products, average price, price drops
   - **Brand-wise average price** bar chart
   - **Comparison table** of all products
   - **Old vs. new price** chart
   - **Gemini AI strategy** for your brand
5. Use the **What-If Simulator**: enter a product name, fabric, and proposed price, then click **💡 Check Market Fit**.
6. Scroll to **Historical Price Trend**, pick a product, and view its price line. A product needs at least two records for the chart to appear, so run the analysis again on a later date or seed demo data.

---

## Seeding Demo Data

To demonstrate price drops and trend lines without waiting for real changes:

```bash
python seed_history.py
```

This inserts earlier-dated records (28 Nov and 5 Dec 2026) for sample Khaadi and Sapphire products. The next live scrape will compare against these records. Note that the demo prices are small numbers (e.g., 65.0, 55.0), so the percentage changes against real PKR prices will look extreme; adjust the seed values to realistic PKR amounts for a believable demo.

`database.py` also contains an optional `seed_demo_history()` function (commented out in `__main__`) that inserts three records for a single "Embroidered Lawn Suit".

---

## Testing Individual Modules

```bash
python check_setup.py     # Verify core libraries
python scraper.py         # Scrape the Khaadi page (prints errors on failure)
python analyzer.py        # Scrape + extract products from Khaadi
python database.py        # Create the table
python insights.py        # Run strategy + simulator on dummy data
```

---

## Configuration & Customization

- **Add a competitor:** add a new entry to `BRAND_URLS` in `app.py`. The multiselect updates automatically.
- **Change the Gemini model:** edit the `model=` argument in `analyzer.py` and `insights.py`.
- **Products per brand:** change "up to 10 products" in the prompt inside `analyzer.py`.
- **Input size limit:** adjust `markdown_text[:15000]` in `analyzer.py`.
- **Default brand / simulator values:** edit the `text_input`, `selectbox`, and `number_input` defaults in `app.py`.
- **Language of AI output:** the prompts in `insights.py` are written in Roman Urdu; change the prompt language if English output is preferred.

---

## Known Limitations

- **Single-page scrape:** only the first listing page of each brand is scraped, and only the first 15,000 characters are analyzed, so extraction covers a small subset of the catalog.
- **Duplicate records:** every analysis run inserts new rows, even if the price has not changed, which can create repeated entries.
- **Product matching by name:** history is matched on exact `brand + product_name`. If a brand renames a product or the LLM extracts a slightly different name, the history will not link.
- **LLM extraction variability:** extracted fabric and prices depend on model output and page structure; website layout changes may reduce accuracy.
- **`scraped_at` stored as text:** the timestamp is stored as `TEXT`, which limits date-based querying; a `TIMESTAMP` column is more suitable.
- **Module-level test call in `scraper.py`:** the file executes a scrape of the Khaadi page at import time. This triggers an API call whenever `app.py` imports it. Wrap it in `if __name__ == "__main__":`.
- **Duplicate `Product` model:** `Product` is defined in both `analyzer.py` and `database.py`; consider keeping a single shared definition.
- **Connection handling:** each function opens and closes its own database connection; a connection pool would be more efficient at scale.
- **Scraping etiquette:** review each website's terms of service and robots policy before scraping at scale.

---

## Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| `psycopg2.OperationalError` | PostgreSQL is not running, or `DB_*` values in `.env` are wrong. Make sure `DB_NAME` is set and the database exists. |
| `ModuleNotFoundError: streamlit / pandas / psycopg2` | These packages are missing from `requirements.txt`; install them manually. |
| "Data scrape nahi ho saka" | Invalid or missing `OLOSTEP_API_KEY`, quota exhausted, or the URL is blocked. Check the terminal for the printed status code. |
| "Koi product extract nahi ho saka" | The scraped markdown did not contain product data, or the Gemini key or model name is invalid. |
| Historical chart shows "sirf 1 record" | Only one record exists. Re-run the analysis later or use the seed script. |
| Price-drop alert never appears | No previous record exists to compare against, or prices have not decreased. |

---

## Future Improvements

- Pagination and multi-page scraping for full catalog coverage
- Scheduled scraping (cron / APScheduler) for automatic daily tracking
- Email or WhatsApp alerts on significant price drops
- Skip inserting a record when the price is unchanged
- Fuzzy product matching to link renamed items
- Migration to `TIMESTAMP` columns and a connection pool
- Category-level analytics (fabric-wise price bands)
- Export to CSV / PDF reports
- Authentication and multi-user support
- Docker setup for one-command deployment

---

## Author

**Jawaria Tariq** — AI Engineer

- GitHub: https://github.com/mjawariatariq?tab=repositories
- LinkedIn: https://www.linkedin.com/in/m-jawaria-tariq
