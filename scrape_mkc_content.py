#!/usr/bin/env python3
import os
import re
import json
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone
from io import StringIO

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

CONN_NAME = os.getenv("SNOWFLAKE_CONNECTION_NAME") or "my_connection"
DATABASE = os.getenv("MKC_DATABASE") or "MKC_CUSTOMER_360"
WAREHOUSE = os.getenv("MKC_WAREHOUSE") or "MKC_TRANSFORM_WH"
SCHEMA = "RAW_CONTENT"
TABLE = "WEBSITE_CONTENT"
MAX_CHUNK_WORDS = 400
BASE_URL = "https://montanaknifecompany.com"


class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reset()
        self.strict = False
        self.convert_charrefs = True
        self.text = StringIO()
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip = True
        if tag in ("br", "p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"):
            self.text.write("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = False
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.text.write("\n")

    def handle_data(self, d):
        if not self._skip:
            self.text.write(d)

    def get_text(self):
        return self.text.getvalue()


def strip_html(html_str):
    if not html_str:
        return ""
    s = HTMLStripper()
    s.feed(html_str)
    text = s.get_text()
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    return text.strip()


def chunk_text(text, max_words=MAX_CHUNK_WORDS):
    if not text:
        return []
    words = text.split()
    if len(words) <= max_words:
        return [text]

    paragraphs = text.split("\n\n")
    chunks = []
    current = []
    current_words = 0

    for para in paragraphs:
        para_words = len(para.split())
        if current_words + para_words > max_words and current:
            chunks.append("\n\n".join(current))
            current = [para]
            current_words = para_words
        else:
            current.append(para)
            current_words += para_words

    if current:
        chunks.append("\n\n".join(current))

    return chunks


def fetch_json(path, max_pages=20):
    all_items = []
    page = 1
    while page <= max_pages:
        sep = "&" if "?" in path else "?"
        url = f"{BASE_URL}{path}{sep}page={page}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                key = list(data.keys())[0]
                items = data.get(key, [])
                if not items:
                    break
                all_items.extend(items)
                print(f"  {path} page {page}: {len(items)} items (total: {len(all_items)})")
                page += 1
        except Exception as e:
            print(f"  Error on {path} page {page}: {e}")
            break
    return all_items


def scrape_products():
    print("Fetching products...")
    products = fetch_json("/products.json?limit=250")
    rows = []
    for p in products:
        body_html = p.get("body_html", "") or ""
        body_text = strip_html(body_html)
        handle = p.get("handle", "")
        title = p.get("title", "")
        vendor = p.get("vendor", "")
        product_type = p.get("product_type", "")
        tags = ", ".join(p.get("tags", []))
        updated = p.get("updated_at", "")
        pid = p.get("id", "")

        variants = p.get("variants", [])
        any_available = any(v.get("available", False) for v in variants)
        inventory_status = "in_stock" if any_available else "sold_out"
        prices = [float(v.get("price", 0)) for v in variants if float(v.get("price", 0)) > 0]
        min_price = min(prices) if prices else None

        title_line = f"{title}\n\n"
        if vendor:
            title_line += f"Category: {vendor}\n"
        if product_type:
            title_line += f"Type: {product_type}\n"
        if inventory_status == "sold_out":
            title_line += "Status: SOLD OUT\n"
        if min_price:
            title_line += f"Price: ${min_price:.2f}\n"
        if tags:
            title_line += f"Tags: {tags}\n"

        full_text = title_line + "\n" + body_text if body_text else title_line

        chunks = chunk_text(full_text)
        for i, chunk in enumerate(chunks):
            content_id = f"product_{pid}" if len(chunks) == 1 else f"product_{pid}_chunk_{i}"
            rows.append({
                "CONTENT_ID": content_id,
                "CONTENT_TYPE": "product",
                "TITLE": title,
                "BODY_TEXT": chunk,
                "URL": f"/products/{handle}",
                "CATEGORY": vendor or None,
                "PRODUCT_TYPE": product_type or None,
                "INVENTORY_STATUS": inventory_status,
                "PRICE": min_price,
                "TAGS": tags or None,
                "HANDLE": handle,
                "UPDATED_AT": updated,
            })

    print(f"  Products: {len(products)} scraped -> {len(rows)} rows (after chunking)")
    return rows


def scrape_collections():
    print("Fetching collections...")
    collections = fetch_json("/collections.json")
    rows = []
    for c in collections:
        title = c.get("title", "")
        handle = c.get("handle", "")
        desc = strip_html(c.get("description", "") or c.get("body_html", "") or "")
        updated = c.get("updated_at", "")
        cid = c.get("id", "")
        products_count = c.get("products_count", 0)

        body = f"{title}\n\nCollection with {products_count} products."
        if desc:
            body += f"\n\n{desc}"

        rows.append({
            "CONTENT_ID": f"collection_{cid}",
            "CONTENT_TYPE": "collection",
            "TITLE": title,
            "BODY_TEXT": body,
            "URL": f"/collections/{handle}",
            "CATEGORY": None,
            "PRODUCT_TYPE": None,
            "INVENTORY_STATUS": None,
            "PRICE": None,
            "TAGS": None,
            "HANDLE": handle,
            "UPDATED_AT": updated,
        })
    print(f"  Collections: {len(rows)} rows")
    return rows


def scrape_pages():
    print("Fetching pages...")
    pages = fetch_json("/pages.json")
    rows = []
    for p in pages:
        title = p.get("title", "")
        handle = p.get("handle", "")
        body_html = p.get("body_html", "") or ""
        body_text = strip_html(body_html)
        updated = p.get("updated_at", "")
        pid = p.get("id", "")

        if not body_text or len(body_text.strip()) < 20:
            continue

        full_text = f"{title}\n\n{body_text}"
        chunks = chunk_text(full_text)
        for i, chunk in enumerate(chunks):
            content_id = f"page_{pid}" if len(chunks) == 1 else f"page_{pid}_chunk_{i}"
            rows.append({
                "CONTENT_ID": content_id,
                "CONTENT_TYPE": "page",
                "TITLE": title,
                "BODY_TEXT": chunk,
                "URL": f"/pages/{handle}",
                "CATEGORY": None,
                "PRODUCT_TYPE": None,
                "INVENTORY_STATUS": None,
                "PRICE": None,
                "TAGS": None,
                "HANDLE": handle,
                "UPDATED_AT": updated,
            })
    print(f"  Pages: {len(rows)} rows (skipped empty pages)")
    return rows


def main():
    print("=" * 60)
    print("MKC Website Content Scraper for Cortex Search")
    print("=" * 60)

    all_rows = []
    all_rows.extend(scrape_products())
    all_rows.extend(scrape_collections())
    all_rows.extend(scrape_pages())

    df = pd.DataFrame(all_rows)
    df["UPDATED_AT"] = pd.to_datetime(df["UPDATED_AT"], utc=True, errors="coerce")
    df["UPDATED_AT"] = df["UPDATED_AT"].dt.tz_localize(None)
    df["PRICE"] = pd.to_numeric(df["PRICE"], errors="coerce")

    print(f"\nTotal rows: {len(df)}")
    print(f"  Products: {len(df[df['CONTENT_TYPE'] == 'product'])}")
    print(f"  Collections: {len(df[df['CONTENT_TYPE'] == 'collection'])}")
    print(f"  Pages: {len(df[df['CONTENT_TYPE'] == 'page'])}")

    print(f"\nConnecting to Snowflake ({CONN_NAME})...")
    conn = snowflake.connector.connect(connection_name=CONN_NAME)
    cur = conn.cursor()
    cur.execute(f"USE WAREHOUSE {WAREHOUSE}")
    cur.execute(f"USE DATABASE {DATABASE}")
    cur.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    cur.execute(f"USE SCHEMA {SCHEMA}")

    print(f"Loading {len(df)} rows into {DATABASE}.{SCHEMA}.{TABLE}...")
    write_pandas(conn, df, TABLE, auto_create_table=True, overwrite=True, quote_identifiers=False)
    print(f"  Loaded.")

    count = cur.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
    print(f"  Verified: {count} rows in {DATABASE}.{SCHEMA}.{TABLE}")

    conn.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
