# MKC Customer 360

A Snowflake demo built for Montana Knife Company showing a unified Customer 360 platform across Shopify, Klaviyo, and Google Tag Manager — powered by Dynamic Tables, Cortex Search, and Cortex Analyst.

## Background

Montana Knife Company (MKC) had 17 disconnected dashboards and no unified way to answer granular customer questions. The core use case driving this demo:

> *"If someone lands on a sold-out product, where do they go next?"*

This repo builds that answer end-to-end: from raw data ingestion through a Dynamic Table pipeline to a Streamlit dashboard and Cortex Search service over the full MKC product catalog.

---

## Architecture

```
montanaknifecompany.com
    │
    ├── /products.json  ──────────────────────────────────┐
    ├── Shopify (simulated 50K customers, 120K orders)     │
    ├── Klaviyo (simulated 75K profiles, 2M events)        │
    └── Google Tag Manager (simulated 5M page views)       │
                                                           ▼
                                              <your_database> (Snowflake)
                                            ├── RAW_SHOPIFY
                                            ├── RAW_KLAVIYO
                                            ├── RAW_GTM
                                            ├── RAW_CONTENT       ← Cortex Search
                                            ├── STAGING           ← Views
                                            └── MARTS             ← Dynamic Tables
                                                ├── INT_CUSTOMER_IDENTITY_GRAPH
                                                ├── INT_ORDER_SUMMARY
                                                ├── INT_EMAIL_ENGAGEMENT
                                                ├── INT_WEB_BEHAVIOR
                                                ├── DIM_CUSTOMER_360
                                                └── FCT_SOLD_OUT_NAVIGATION
```

---

## Prerequisites

- Snowflake trial account (or any account with Cortex features enabled)
- A warehouse — any size XS or larger; an XS warehouse is sufficient for the full build
- A named connection configured in `~/.snowflake/connections.toml` or via SnowSQL
- Python 3.9+
- Required packages:

```bash
pip install snowflake-connector-python pandas numpy
```

---

## Configuration

All scripts are driven by environment variables. Set these before running:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SNOWFLAKE_CONNECTION_NAME` | Yes | `my_connection` | Named connection from your Snowflake config |
| `MKC_DATABASE` | No | `MKC_CUSTOMER_360` | Database name to create |
| `MKC_WAREHOUSE` | No | `MKC_TRANSFORM_WH` | Warehouse to use for transforms |

The database and all schemas are created automatically by the scripts. You only need a warehouse to already exist.

**Example — create a warehouse and set your env:**

```sql
-- Run once in Snowflake to create the warehouse
CREATE WAREHOUSE IF NOT EXISTS MKC_TRANSFORM_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;
```

```bash
export SNOWFLAKE_CONNECTION_NAME=my_connection
export MKC_WAREHOUSE=MKC_TRANSFORM_WH   # or any existing warehouse
```

For the SQL files, replace the `MY_DATABASE` and `MY_WAREHOUSE` placeholders at the top of each file with your values before running.

---

## Setup — Run in Order

### 1. `generate_data.py` — Build the demo database

Fetches the real MKC product catalog from `montanaknifecompany.com/products.json`, generates synthetic customers, orders, Klaviyo events, and GTM web behavior, then loads everything into Snowflake.

```bash
SNOWFLAKE_CONNECTION_NAME=my_connection python3 generate_data.py
```

**What it creates:**

| Table | Rows |
|-------|------|
| `RAW_SHOPIFY.PRODUCT` | 657 real MKC products |
| `RAW_SHOPIFY.CUSTOMER` | 50,000 customers |
| `RAW_SHOPIFY.ORDER` | 120,000 orders |
| `RAW_SHOPIFY.ORDER_LINE` | ~198,000 line items |
| `RAW_KLAVIYO.PERSON` | 75,000 profiles |
| `RAW_KLAVIYO.EVENT` | 2,000,000 events |
| `RAW_GTM.PAGE_VIEWS` | 5,000,000 page views |
| `RAW_GTM.ECOMMERCE_EVENTS` | 1,500,000 ecommerce events |

> **Note:** This script takes ~15-20 minutes to run. The real product catalog is fetched live from the MKC website on each run.

---

### 2. `staging_views.sql` — Create staging views

Lightweight views that normalize raw data with consistent column names and email casing.

Before running, replace `MY_DATABASE` at the top of the file with your database name.

**Views created (8 total):**

- `STAGING.STG_SHOPIFY_CUSTOMERS`
- `STAGING.STG_SHOPIFY_ORDERS`
- `STAGING.STG_SHOPIFY_ORDER_LINES`
- `STAGING.STG_SHOPIFY_PRODUCTS` — includes computed `INVENTORY_STATUS` from variant availability
- `STAGING.STG_KLAVIYO_PROFILES`
- `STAGING.STG_KLAVIYO_EVENTS`
- `STAGING.STG_GTM_PAGE_VIEWS` — includes computed `PAGE_TYPE` and `PRODUCT_HANDLE`
- `STAGING.STG_GTM_ECOMMERCE_EVENTS`

---

### 3. `dynamic_tables.sql` — Build the Dynamic Table pipeline

Creates 6 chained Dynamic Tables in the `MARTS` schema. Intermediate tables use `TARGET_LAG = DOWNSTREAM`; the two final output tables refresh every hour.

Before running, replace `MY_DATABASE` and `MY_WAREHOUSE` at the top of the file.

**Pipeline (created in order):**

| # | Table | Description | Lag |
|---|-------|-------------|-----|
| 1 | `INT_CUSTOMER_IDENTITY_GRAPH` | Email-based identity resolution across all 3 platforms | DOWNSTREAM |
| 2 | `INT_ORDER_SUMMARY` | Per-customer purchase aggregation | DOWNSTREAM |
| 3 | `INT_EMAIL_ENGAGEMENT` | Rolling Klaviyo open/click/unsubscribe metrics | DOWNSTREAM |
| 4 | `INT_WEB_BEHAVIOR` | Sessionized GTM page view activity | DOWNSTREAM |
| 5 | `DIM_CUSTOMER_360` | Unified customer record with segment and recency labels | 1 hour |
| 6 | `FCT_SOLD_OUT_NAVIGATION` | Next-page navigation after viewing a sold-out product | 1 hour |

**Customer segments defined in `DIM_CUSTOMER_360`:**

| Segment | Criteria |
|---------|----------|
| VIP | Revenue ≥ $1,000 AND orders ≥ 5 |
| Loyal | Revenue ≥ $500 OR orders ≥ 3 |
| Active | At least 1 order |
| Engaged | Email opened or web session, no purchase |
| Prospect | No activity |

---

### 4. `scrape_mkc_content.py` — Build the Cortex Search index

Scrapes all text content from the MKC website (products with descriptions, collections, pages), loads it into Snowflake, and creates a Cortex Search Service for natural language search over the full catalog.

```bash
SNOWFLAKE_CONNECTION_NAME=my_connection python3 scrape_mkc_content.py
```

After the script loads the data, create the Cortex Search Service in Snowflake (replace `MY_DATABASE` and `MY_WAREHOUSE`):

```sql
CREATE OR REPLACE CORTEX SEARCH SERVICE MY_DATABASE.RAW_CONTENT.MKC_SITE_SEARCH
    ON BODY_TEXT
    PRIMARY KEY (CONTENT_ID)
    ATTRIBUTES CONTENT_TYPE, CATEGORY, PRODUCT_TYPE, INVENTORY_STATUS
    WAREHOUSE = MY_WAREHOUSE
    TARGET_LAG = '1 day'
AS (
    SELECT
        CONTENT_ID, CONTENT_TYPE, TITLE, BODY_TEXT, URL,
        CATEGORY, PRODUCT_TYPE, INVENTORY_STATUS, PRICE, TAGS, HANDLE, UPDATED_AT
    FROM MY_DATABASE.RAW_CONTENT.WEBSITE_CONTENT
    WHERE BODY_TEXT IS NOT NULL AND LENGTH(BODY_TEXT) > 10
);
```

**What it creates:**

| Object | Rows / Detail |
|--------|---------------|
| `RAW_CONTENT.WEBSITE_CONTENT` | 935 rows |
| `RAW_CONTENT.MKC_SITE_SEARCH` | Cortex Search Service, filterable by `CONTENT_TYPE`, `CATEGORY`, `PRODUCT_TYPE`, `INVENTORY_STATUS` |

---

## Demo Scripts

### `sample_queries.sql` — Narrated demo walkthrough (12 queries)

SQL to run live during the demo, designed to tell the MKC story in sequence. Replace `MY_DATABASE` and `MY_WAREHOUSE` at the top before running.

1. Data volume overview
2. Platform coverage — identity resolution breakdown
3. Customer segmentation by value
4. **The key question: where do people go after viewing a sold-out product?**
5. Drill into a specific sold-out product's next-page navigation
6. VIP customer deep dive
7. Geographic distribution (Mountain West focus)
8. Email engagement by Klaviyo LTV tier
9. Product performance using real MKC catalog
10. Purchase recency distribution
11. Dynamic Table pipeline health check
12. Cross-sell: customers with sold-out views who never purchased

### `verified_queries.sql` — Cortex Analyst verified queries (12 VQRs)

Pre-tested SQL for use as `verified_queries` in a Cortex Analyst Semantic View. Queries use schema-qualified references (`MARTS.*`, `STAGING.*`) without a hardcoded database prefix — the semantic view resolves physical paths at runtime via its `base_table` definitions.

Covers all four recommended semantic view tables: `DIM_CUSTOMER_360`, `FCT_SOLD_OUT_NAVIGATION`, `STG_SHOPIFY_PRODUCTS`, `STG_SHOPIFY_ORDER_LINES`.

---

## Streamlit App

`streamlit_app.py` — 3-tab dashboard deployable as a Snowflake Native Streamlit app.

| Tab | Description |
|-----|-------------|
| Customer 360 Lookup | Search any customer by email; see Shopify, Klaviyo, and GTM data side-by-side |
| Sold-Out Navigation Analysis | Stacked bar chart of where visitors go after sold-out products; drill into any product |
| Platform Coverage & Insights | Donut chart of identity resolution, segment bar chart, data volume summary |

**To run locally:**

```bash
SNOWFLAKE_CONNECTION_NAME=my_connection streamlit run streamlit_app.py
```

**To deploy to Snowflake:**

Upload `streamlit_app.py` to a Snowflake stage and create a Streamlit app in Snowsight pointing to your database.

---

## Key Demo Talking Points

- **Real product data** — 657 products fetched live from montanaknifecompany.com at build time
- **Identity resolution** — email-based cross-platform matching across 3 systems, no third-party CDP required
- **Dynamic Tables as a pipeline** — 6-table DAG that refreshes automatically, replacing manual exports and ETL scripts
- **Sold-out navigation** — `FCT_SOLD_OUT_NAVIGATION` directly answers MKC's core business question; surfaces production demand signals and backstop product opportunities
- **Cortex Search** — natural language search over the full product catalog, filterable by category and inventory status

---

## Snowflake Objects Summary

| Object | Type | Schema |
|--------|------|--------|
| `RAW_SHOPIFY.*` | Tables (8) | RAW_SHOPIFY |
| `RAW_KLAVIYO.*` | Tables (6) | RAW_KLAVIYO |
| `RAW_GTM.*` | Tables (2) | RAW_GTM |
| `RAW_CONTENT.WEBSITE_CONTENT` | Table | RAW_CONTENT |
| `RAW_CONTENT.MKC_SITE_SEARCH` | Cortex Search Service | RAW_CONTENT |
| `STAGING.STG_*` | Views (8) | STAGING |
| `MARTS.INT_*` | Dynamic Tables (4) | MARTS |
| `MARTS.DIM_CUSTOMER_360` | Dynamic Table | MARTS |
| `MARTS.FCT_SOLD_OUT_NAVIGATION` | Dynamic Table | MARTS |
