# 📊 MarketWatch AI — Multi-Brand Competitor Intelligence

MarketWatch AI is a competitor price-intelligence dashboard for Pakistani fashion brands. It scrapes **live** product pages for your own brand and your competitors, uses a Gemini LLM to turn the raw page content into structured product data, stores every observation in PostgreSQL to build a real price history, matches your products against competitor products, and generates AI pricing strategy and what-if price simulations through a Streamlit interface.

> **Real data only.** The app contains no demo or seed data. Everything on screen comes from a live scrape, and price history builds up with each analysis run.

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
11. [Data Quality Safeguards](#data-quality-safeguards)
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
| **Your brand vs. competitors** | Enter your own brand name and collection URL. Your products are scraped with the same pipeline as the competitors and compared against them. |
| **Six built-in competitors** | Khaadi, Sapphire, Limelight, Gul Ahmed, Junaid Jamshed and Sana Safinaz, plus an **Add custom competitor** option for any other collection URL. |
| **Multi-page scraping** | A *Pages per brand* slider (1–5) scrapes `?page=N` listing pages and removes duplicate products. |
| **AI extraction** | Gemini converts page markdown into validated JSON: product name, fabric, category, current price, original price and discount. Discounts are recalculated in Python rather than trusted from the model. |
| **Category-aware matching** | Each of your products is matched with the closest competitor products (same category, similar fabric, name and price), so suits are compared with suits, not with dupattas or sweaters. |
| **Head-to-Head tab** | KPI cards, average price by fabric, a *Compare category* filter and a matched-products table with a Cheaper / Similar / Costlier verdict. |
| **Price history in PostgreSQL** | Every scrape is stored. The latest stored price is compared with the new price to calculate the change percentage. |
| **Price-drop alert** | A red banner highlights the largest price drop since the previous scrape. |
| **AI strategy** | Three-section English recommendation: key price movements, fabric/category trends and actionable steps, based on your products, the matches and the competitor data. |
| **What-If Price Simulator** | Enter a product, fabric and proposed price. The gauge and the AI verdict use the same same-fabric market pool. |
| **Historical price trend** | Pick any tracked product and see its price over time. |
| **Scrape report** | If a brand returns no usable data, a collapsed *Scrape report* explains why and what to try. |
| **Currency safeguards** | Brands whose prices come back in USD (or look too low to be PKR) are skipped instead of saving wrong data. |

---

## Tech Stack

- **UI:** [Streamlit](https://streamlit.io/) with Plotly charts
- **Web scraping:** [Olostep API](https://www.olostep.com/) (returns page content as markdown)
- **LLM:** Google Gemini via the `google-genai` SDK (model: `gemini-3.1-flash-lite`)
- **Validation:** Pydantic
- **Database:** PostgreSQL via `psycopg2` (local or cloud, e.g. Neon)
- **Data handling:** pandas
- **Configuration:** `python-dotenv`
- **HTTP client:** `requests`

---

## System Architecture

```
┌──────────────┐   ┌──────────────┐   ┌───────────────┐   ┌────────────────┐
│  Streamlit   │──▶│  scraper.py  │──▶│  analyzer.py  │──▶│  database.py   │
│  (app.py)    │   │  Olostep     │   │  Gemini JSON  │   │  PostgreSQL    │
│  UI & control│   │  → markdown  │   │  → products   │   │  save/compare  │
└──────┬───────┘   └──────────────┘   └───────┬───────┘   └────────────────┘
       │                                      │ match_products()
       │            ┌──────────────┐          │ (your brand ↔ competitors)
       └───────────▶│ insights.py  │◀─────────┘
                    │ Gemini: AI   │
                    │ strategy &   │
                    │ simulator    │
                    └──────────────┘
```

### Pipeline (per brand: each competitor, then your own brand)

1. **Scrape** — `scrape_competitor(url)` requests the page from Olostep (Pakistani IP, short wait for JavaScript to render). Pages 2…N use `?page=N`.
2. **Currency check** — pages priced in USD are skipped (`detect_currency`).
3. **Extract** — `extract_products(markdown, brand)` sends cleaned markdown (up to 60,000 characters per page) to Gemini and receives up to 25 validated products per page.
4. **Plausibility check** — brands whose median price is below PKR 500 are skipped (`looks_non_pkr`).
5. **Compare & store** — `save_and_compare(brand, product)` finds the latest stored price, calculates the change percentage, inserts the new row and returns a comparison dictionary.
6. **Match** — `match_products(own, competitors)` links each of your products to its closest competitor products.
7. **Advise** — `generate_insights(...)` sends your products, the matches and the competitor data to Gemini for the strategy.

---

## Project Structure

```
marketwatch-ai/
├── .streamlit/
│   └── config.toml         # Dark theme and colours
├── assets/                 # Logos and icon (icon.png, logo_horizontal_*.png)
├── app.py                  # Streamlit dashboard (main entry point)
├── brand.py                # Embedded logo images (base64)
├── scraper.py              # Olostep scraping client
├── analyzer.py             # Gemini extraction, currency checks, product matching
├── database.py             # PostgreSQL connection, schema, save/compare, history queries
├── insights.py             # Gemini strategy generator and what-if simulator
├── copy_to_cloud.py        # Optional: copy local history to a cloud PostgreSQL database
├── test_setup.py           # Quick check that requests / dotenv / pydantic work
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (never commit this file)
├── .gitignore
└── README.md
```

---

## Module Reference

### `app.py` — Streamlit Dashboard
- **`BRAND_URLS`** — competitor name → listing-page URL (Khaadi, Sapphire, Limelight, Gul Ahmed, Junaid Jamshed, Sana Safinaz).
- **Sidebar** — your brand name and URL, competitor multiselect, *Add custom competitor*, *Pages per brand* slider and the **Start Analysis** button.
- **Pipeline** — `scrape_brand()` scrapes, checks currency, extracts and stores one brand; `run_pipeline()` runs it for every competitor and for your brand.
- **Tabs** — Overview, Market Data, Head-to-Head, AI Strategy, Price Simulator, Price History.
- **Scrape report** — a collapsed expander listing, in plain English, why any brand returned no data.

### `scraper.py`
- `scrape_competitor(url, retries=2, wait_ms=4000)` — POSTs to `https://api.olostep.com/v1/scrapes` with `formats: ["markdown"]`, `country: "PK"` and a wait for JavaScript content. If the API rejects an optional parameter it retries without it.
- Returns the parsed JSON on success, otherwise `None`. The app reads `raw["result"]["markdown_content"]`.

### `analyzer.py`
- `Product` / `ProductList` — Pydantic models (`product_name`, `fabric`, `category`, `current_price`, `original_price`, `discount_percent`).
- `extract_products(markdown, brand, max_products=25)` — schema-constrained Gemini extraction. The prompt forbids inventing data. Results are de-duplicated, fabric names are normalised and discounts recalculated.
- `detect_currency(markdown)` — returns `PKR`, `USD` or `UNKNOWN`.
- `looks_non_pkr(products)` — `True` if the median price is below PKR 500.
- `match_products(own, competitors, top_n=3)` — category-aware matching by fabric, name similarity and price proximity; returns the gap percentage and a Cheaper / Similar / Costlier verdict.

### `database.py`
- `get_connection()` — uses `DATABASE_URL` if set, otherwise the `DB_*` variables.
- `init_db()` — creates `price_history` if it does not exist.
- `save_and_compare(brand, product)` — computes `change_percent = (new − old) / old × 100`, inserts the row and returns the comparison dictionary (including the product category).
- `get_tracked_products()` / `get_product_history()` — feed the Price History tab.
- `clear_history()` — deletes all saved history. Not exposed in the UI; use it only for manual maintenance.

### `insights.py`
- `generate_insights(comparison_data, my_brand, my_data, matches)` — English strategy with three sections, grounded only in scraped data.
- `simulate_price(my_brand, product_name, fabric, my_price, market_data)` — verdict, comparison and recommended launch price.

### `copy_to_cloud.py`
- Copies the local `price_history` table to a cloud database. Credentials come from `.env` (`DB_*` for local, `CLOUD_DATABASE_URL` for cloud); nothing is hardcoded.

---

## Database Schema

Table: `price_history`

| Column | Type | Description |
|---|---|---|
| `id` | `SERIAL PRIMARY KEY` | Auto-incrementing record ID (also used for ordering). |
| `brand` | `TEXT` | Brand name (competitor or your own). |
| `product_name` | `TEXT` | Product name as extracted. |
| `fabric` | `TEXT` | Fabric type (e.g. Lawn, Khaddar, Jacquard). |
| `price` | `FLOAT` | Price in PKR at scrape time. |
| `original_price` | `FLOAT` | Price before discount (may be `NULL`). |
| `discount_percent` | `INTEGER` | Discount percentage (0 if none). |
| `scraped_at` | `TEXT` | Timestamp in `YYYY-MM-DD HH:MM` format. |

> The product `category` is used for matching and comparison within a session but is not stored in the table.

---

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- PostgreSQL (local, or a cloud instance such as Neon)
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
```bash
pip install -r requirements.txt
```

### 4. Create the database
```sql
CREATE DATABASE marketwatch;
```
The `price_history` table is created automatically on the first run.

### 5. Configure environment variables
Create a `.env` file in the project root (see below).

---

## Environment Variables

```dotenv
OLOSTEP_API_KEY=your_olostep_api_key
GEMINI_API_KEY=your_gemini_api_key

# Local PostgreSQL
DB_HOST=localhost
DB_NAME=marketwatch
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_PORT=5432

# Optional: use a cloud database instead (takes priority over DB_*)
# DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require

# Optional: only for copy_to_cloud.py
# CLOUD_DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

| Variable | Required | Description |
|---|---|---|
| `OLOSTEP_API_KEY` | Yes | Authenticates scraping requests. |
| `GEMINI_API_KEY` | Yes | Authenticates Gemini requests. |
| `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PORT` | No | Defaults: `localhost`, `marketwatch`, `postgres`, `5432`. |
| `DB_PASSWORD` | Yes (local) | PostgreSQL password. |
| `DATABASE_URL` | No | Full connection string; if set, the `DB_*` values are ignored. |
| `CLOUD_DATABASE_URL` | Only for `copy_to_cloud.py` | Destination database for the copy script. |

> ⚠️ Never commit `.env` or any file containing a password or API key. `.env` is already listed in `.gitignore`.

---

## Running the Application

```bash
streamlit run app.py
```

The dashboard opens at `http://localhost:8501`.

---

## Using the Dashboard

1. **Enter your brand name and URL** in the sidebar. Use a *product listing* (collection) page, e.g. `https://yourbrand.com/collections/women`.
2. **Select competitors** from the list, or add one with **Add custom competitor**.
3. Choose **Pages per brand** (more pages = more products, but more scrape credits).
4. Click **🔍 Start Analysis**. Every brand is scraped live and stored.
5. Review the tabs:
   - **Overview** — price-drop alert, KPIs, average price by brand, fabric mix, price spread and price movements.
   - **Market Data** — all competitor products with filters and CSV download.
   - **Head-to-Head** — your brand vs. competitors. Use **Compare category** (e.g. *3-Piece Suit*) for a like-for-like position; *All* mixes every product type.
   - **AI Strategy** — written recommendations for your brand.
   - **Price Simulator** — test a proposed price. Choose a fabric that matches your product name.
   - **Price History** — price trend per product. A product needs at least two records, so run the analysis again on later days.
6. If a brand is missing from the results, open the **Scrape report** below the banner to see why.

---

## Data Quality Safeguards

Because competitor sites change currency by visitor location and layouts change often, the app protects the database:

- **USD detection** — a page that shows more `$`/USD prices than PKR prices is skipped.
- **Plausibility check** — a brand whose median price is below PKR 500 is skipped.
- **Deduplication** — repeated products within one run are removed.
- **No invented data** — the extraction prompt only allows information present on the page; missing fabrics become *Not Specified*.
- **No demo data** — the app never writes sample records.

---

## Testing Individual Modules

```bash
python test_setup.py      # Verify core libraries
python analyzer.py        # Scrape and extract products from the Khaadi page
python database.py        # Create the table
python insights.py        # Run strategy + simulator on dummy data
```

---

## Configuration & Customization

- **Add a competitor permanently:** add an entry to `BRAND_URLS` in `app.py`.
- **Change the Gemini model:** edit the model name in `analyzer.py` and the `MODEL` constant in `insights.py`.
- **Products per page / input size:** change `max_products` and `MAX_CHARS` in `analyzer.py`.
- **Currency plausibility threshold:** change the `500` value in `looks_non_pkr()` in `analyzer.py`.
- **Wait time for JavaScript pages:** change `wait_ms` in `scraper.py`.
- **Theme:** edit `.streamlit/config.toml`.

---

## Known Limitations

- **Listing URLs matter:** the default URLs for Gul Ahmed, Junaid Jamshed and Sana Safinaz are best guesses. If a brand returns nothing, open its women/new-arrivals page in a browser and use that URL as a custom competitor.
- **Currency by location:** some sites (e.g. Khaadi, Sana Safinaz) may still return USD prices; those brands are skipped and explained in the Scrape report.
- **Pagination:** `?page=N` works on Shopify-style sites. Other sites may ignore it; scraping then stops when no new products appear.
- **Extraction variability:** fabric, category and prices come from LLM output. The same product can occasionally be extracted with a different name or price on different runs, which can create false price changes. Treat a change as real only when it repeats.
- **History needs time:** trends only appear after several runs on different days.
- **Matching is approximate:** products are matched by category, fabric, name similarity and price, not by identical design.
- **Duplicate rows:** every run inserts new rows even when the price is unchanged.
- **`scraped_at` is text:** a `TIMESTAMP` column would be better for date queries.
- **Scraping etiquette:** review each website's terms of service and robots policy before scraping at scale.

---

## Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| `ImportError: cannot import name ... from analyzer` | An old file is still in your folder. Replace `app.py`, `analyzer.py`, `scraper.py`, `database.py` and `insights.py` together. |
| `psycopg2.OperationalError` | PostgreSQL is not running or the `DB_*` / `DATABASE_URL` values are wrong. |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt`. |
| A brand is missing from the results | Open the **Scrape report**. Common causes: USD prices, a homepage URL instead of a listing page, an invalid Olostep key or exhausted quota. |
| Prices look like 25–75 instead of thousands | The site returned USD. The safeguards skip these brands; remove old rows if you saved them earlier. |
| Price History shows "only one record" | Run the analysis again on a later day. |
| Head-to-Head position looks odd | Switch **Compare category** from *All* to a specific category such as *3-Piece Suit*. |
| Simulator verdict looks off | Make sure the product name and the selected fabric agree, and that competitors have that fabric in the data. |

---

## Future Improvements

- Scheduled daily scraping (Task Scheduler / cron / APScheduler)
- Email or WhatsApp alerts on significant price drops
- Skip inserting a row when the price is unchanged
- Store category in the database and use stable product URLs as identifiers
- Migrate `scraped_at` to `TIMESTAMP` and add a connection pool
- Export to PDF reports
- Authentication and multi-user support
- Docker setup for one-command deployment

---

## Author

**Jawaria Tariq** — AI Engineer

- GitHub: https://github.com/mjawariatariq?tab=repositories
- LinkedIn: https://www.linkedin.com/in/m-jawaria-tariq
