#!/usr/bin/env python3
import os
import json
import random
import string
import hashlib
import urllib.request
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import numpy as np
import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

CONN_NAME = os.getenv("SNOWFLAKE_CONNECTION_NAME") or "my_connection"
DATABASE = os.getenv("MKC_DATABASE") or "MKC_CUSTOMER_360"
WAREHOUSE = os.getenv("MKC_WAREHOUSE") or "MKC_TRANSFORM_WH"

random.seed(42)
np.random.seed(42)

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def get_conn():
    conn = snowflake.connector.connect(connection_name=CONN_NAME)
    conn.cursor().execute(f"USE WAREHOUSE {WAREHOUSE}")
    conn.cursor().execute(f"USE DATABASE {DATABASE}")
    return conn

def load_df(conn, df, schema, table):
    conn.cursor().execute(f"USE SCHEMA {schema}")
    print(f"  Loading {len(df):,} rows into {schema}.{table}...")
    write_pandas(conn, df, table, auto_create_table=True, overwrite=True, quote_identifiers=False)
    print(f"  ✓ {schema}.{table} loaded.")

def rand_ts(start, end):
    delta = (end - start).total_seconds()
    return start + timedelta(seconds=random.random() * delta)

def rand_ts_array(start, end, n):
    delta = (end - start).total_seconds()
    offsets = np.random.random(n) * delta
    return [start + timedelta(seconds=float(s)) for s in offsets]

NOW = datetime(2026, 4, 2, tzinfo=timezone.utc)
YEAR_AGO = NOW - timedelta(days=365)
TWO_YEARS_AGO = NOW - timedelta(days=730)
THREE_YEARS_AGO = NOW - timedelta(days=1095)

FIRST_NAMES = [
    "James","Mary","Robert","Patricia","John","Jennifer","Michael","Linda","David","Elizabeth",
    "William","Barbara","Richard","Susan","Joseph","Jessica","Thomas","Sarah","Christopher","Karen",
    "Charles","Lisa","Daniel","Nancy","Matthew","Betty","Anthony","Margaret","Mark","Sandra",
    "Donald","Ashley","Steven","Kimberly","Paul","Emily","Andrew","Donna","Joshua","Michelle",
    "Kenneth","Carol","Kevin","Amanda","Brian","Dorothy","George","Melissa","Timothy","Deborah",
    "Ronald","Stephanie","Jason","Rebecca","Edward","Sharon","Jeffrey","Laura","Ryan","Cynthia",
    "Jacob","Kathleen","Gary","Amy","Nicholas","Angela","Eric","Shirley","Jonathan","Anna",
    "Stephen","Brenda","Larry","Pamela","Justin","Emma","Scott","Nicole","Brandon","Helen",
    "Benjamin","Samantha","Samuel","Katherine","Frank","Christine","Gregory","Debra","Raymond","Rachel",
    "Alexander","Carolyn","Patrick","Janet","Jack","Catherine","Dennis","Maria","Jerry","Heather",
    "Tyler","Diane","Aaron","Ruth","Jose","Julie","Adam","Olivia","Nathan","Joyce",
    "Henry","Virginia","Peter","Victoria","Zachary","Kelly","Douglas","Lauren","Harold","Christina",
    "Carl","Joan","Arthur","Evelyn","Gerald","Judith","Roger","Megan","Keith","Andrea",
    "Jeremy","Cheryl","Terry","Hannah","Sean","Jacqueline","Austin","Martha","Christian","Gloria",
    "Levi","Teresa","Jaxon","Ann","Lucas","Sara","Mason","Madison","Logan","Frances",
    "Cole","Wyatt","Hunter","Tanner","Colton","Tucker","Cody","Dakota","Carson","Sawyer",
]
LAST_NAMES = [
    "Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Rodriguez","Martinez",
    "Hernandez","Lopez","Gonzalez","Wilson","Anderson","Thomas","Taylor","Moore","Jackson","Martin",
    "Lee","Perez","Thompson","White","Harris","Sanchez","Clark","Ramirez","Lewis","Robinson",
    "Walker","Young","Allen","King","Wright","Scott","Torres","Nguyen","Hill","Flores",
    "Green","Adams","Nelson","Baker","Hall","Rivera","Campbell","Mitchell","Carter","Roberts",
    "Turner","Phillips","Evans","Collins","Edwards","Stewart","Morris","Morales","Murphy","Cook",
    "Rogers","Gutierrez","Ortiz","Morgan","Cooper","Peterson","Bailey","Reed","Kelly","Howard",
    "Ramos","Kim","Cox","Ward","Richardson","Watson","Brooks","Chavez","Wood","James",
    "Bennett","Gray","Mendoza","Ruiz","Hughes","Price","Alvarez","Castillo","Sanders","Patel",
    "Myers","Long","Ross","Foster","Jimenez","Powell","Jenkins","Perry","Russell","Sullivan",
]
STATES_MW = [
    ("MT","Montana"),("WY","Wyoming"),("ID","Idaho"),("CO","Colorado"),("UT","Utah"),
    ("SD","South Dakota"),("ND","North Dakota"),("NE","Nebraska"),("OR","Oregon"),("WA","Washington"),
    ("AK","Alaska"),("NM","New Mexico"),("AZ","Arizona"),("NV","Nevada"),("TX","Texas"),
    ("OK","Oklahoma"),("KS","Kansas"),("MN","Minnesota"),("WI","Wisconsin"),("IA","Iowa"),
    ("MO","Missouri"),("AR","Arkansas"),("TN","Tennessee"),("GA","Georgia"),("AL","Alabama"),
    ("PA","Pennsylvania"),("OH","Ohio"),("MI","Michigan"),("IN","Indiana"),("IL","Illinois"),
    ("VA","Virginia"),("NC","North Carolina"),("SC","South Carolina"),("FL","Florida"),("CA","California"),
    ("NY","New York"),("NJ","New Jersey"),("MA","Massachusetts"),
]
STATE_WEIGHTS = [
    12,8,8,7,5,3,2,3,4,5,4,2,3,3,5,2,2,3,2,2,2,2,2,2,1,2,2,2,1,2,1,2,1,3,4,3,1,1,
]
CITIES_BY_STATE = {
    "MT":["Missoula","Billings","Great Falls","Bozeman","Helena","Kalispell","Butte","Whitefish","Frenchtown","Lincoln"],
    "WY":["Cheyenne","Casper","Laramie","Jackson","Sheridan","Cody","Gillette"],
    "ID":["Boise","Idaho Falls","Meridian","Coeur d'Alene","Twin Falls","Pocatello"],
    "CO":["Denver","Colorado Springs","Fort Collins","Boulder","Durango","Grand Junction","Pueblo"],
    "UT":["Salt Lake City","Provo","Ogden","St. George","Park City","Logan"],
}
DEFAULT_CITIES = ["Springfield","Madison","Franklin","Clinton","Georgetown","Arlington","Salem","Fairview"]

DOMAINS = ["gmail.com","yahoo.com","outlook.com","hotmail.com","icloud.com","protonmail.com","aol.com","live.com"]

COLLECTIONS = [
    {"handle":"hunting","title":"HUNTING"},
    {"handle":"mkc-culinary","title":"MKC CULINARY"},
    {"handle":"everyday-carry","title":"EVERYDAY CARRY"},
    {"handle":"big-game","title":"BIG GAME"},
    {"handle":"whitetail","title":"WHITETAIL"},
    {"handle":"fin-feather","title":"FIN & FEATHER"},
    {"handle":"hike-camp","title":"HIKE & CAMP"},
    {"handle":"bushcraft","title":"BUSHCRAFT"},
    {"handle":"apparel","title":"APPAREL"},
    {"handle":"blades-in-stock","title":"BLADES IN STOCK"},
    {"handle":"all-blades","title":"ALL BLADES"},
    {"handle":"accessories","title":"ACCESSORIES"},
    {"handle":"knife-care","title":"KNIFE CARE"},
    {"handle":"leather-stitch","title":"LEATHER GOODS"},
    {"handle":"blackfoot-blades","title":"BLACKFOOT BLADES"},
    {"handle":"the-speedgoat-blade","title":"SPEEDGOAT BLADES"},
    {"handle":"stonewall-skinner","title":"STONEWALL SKINNER"},
    {"handle":"mini-speedgoat-fixed-blade","title":"MINI SPEEDGOAT BLADES"},
]

SITE_PAGES = [
    "/","/pages/about","/pages/contact","/blogs/news","/pages/mkc-corporate-gifting",
    "/pages/josh-smith-master-bladesmith","/pages/referrals","/search",
]

KLAVIYO_METRICS = [
    {"id":1,"name":"Received Email"},
    {"id":2,"name":"Opened Email"},
    {"id":3,"name":"Clicked Email"},
    {"id":4,"name":"Bounced Email"},
    {"id":5,"name":"Marked Email as Spam"},
    {"id":6,"name":"Unsubscribed"},
    {"id":7,"name":"Subscribed to List"},
    {"id":8,"name":"Active on Site"},
    {"id":9,"name":"Viewed Product"},
    {"id":10,"name":"Added to Cart"},
    {"id":11,"name":"Started Checkout"},
    {"id":12,"name":"Placed Order"},
    {"id":13,"name":"Fulfilled Order"},
    {"id":14,"name":"Cancelled Order"},
    {"id":15,"name":"Refunded Order"},
]

KLAVIYO_FLOWS = [
    {"id":1,"name":"Welcome Series","status":"live","trigger_type":"List Trigger"},
    {"id":2,"name":"Abandoned Cart","status":"live","trigger_type":"Metric Trigger"},
    {"id":3,"name":"Post-Purchase Thank You","status":"live","trigger_type":"Metric Trigger"},
    {"id":4,"name":"Back in Stock Alert","status":"live","trigger_type":"Metric Trigger"},
    {"id":5,"name":"Win-Back 60 Day","status":"live","trigger_type":"Metric Trigger"},
    {"id":6,"name":"VIP Early Access","status":"live","trigger_type":"Segment Trigger"},
    {"id":7,"name":"Drop Night Reminder","status":"live","trigger_type":"Date Trigger"},
    {"id":8,"name":"Birthday Discount","status":"live","trigger_type":"Date Trigger"},
    {"id":9,"name":"Review Request","status":"live","trigger_type":"Metric Trigger"},
    {"id":10,"name":"Browse Abandonment","status":"live","trigger_type":"Metric Trigger"},
    {"id":11,"name":"Sunset Unengaged","status":"live","trigger_type":"Segment Trigger"},
    {"id":12,"name":"Referral Nudge","status":"live","trigger_type":"Metric Trigger"},
    {"id":13,"name":"New Collection Alert","status":"draft","trigger_type":"Segment Trigger"},
    {"id":14,"name":"Price Drop Alert","status":"draft","trigger_type":"Metric Trigger"},
    {"id":15,"name":"Loyalty Tier Upgrade","status":"live","trigger_type":"Segment Trigger"},
]

KLAVIYO_LISTS = [
    {"id":1,"name":"Newsletter","person_count":60000},
    {"id":2,"name":"VIP Customers","person_count":5000},
    {"id":3,"name":"Hunting Enthusiasts","person_count":15000},
    {"id":4,"name":"Culinary Collection Interest","person_count":8000},
    {"id":5,"name":"EDC Enthusiasts","person_count":10000},
    {"id":6,"name":"Thursday Drop Notifications","person_count":45000},
    {"id":7,"name":"Back in Stock - Blackfoot","person_count":12000},
    {"id":8,"name":"Back in Stock - Speedgoat","person_count":9000},
    {"id":9,"name":"New Subscribers","person_count":7500},
    {"id":10,"name":"Wholesale Inquiries","person_count":500},
    {"id":11,"name":"Bushcraft & Survival","person_count":6000},
    {"id":12,"name":"Gift Buyers","person_count":4000},
    {"id":13,"name":"Whitetail Season","person_count":11000},
    {"id":14,"name":"Culinary Professionals","person_count":2000},
    {"id":15,"name":"Military & First Responders","person_count":8000},
    {"id":16,"name":"Big Game Hunters","person_count":7000},
    {"id":17,"name":"Fin & Feather","person_count":3000},
    {"id":18,"name":"Collector Series","person_count":6000},
    {"id":19,"name":"Apparel Interest","person_count":5000},
    {"id":20,"name":"SMS Subscribers","person_count":20000},
]

# ─────────────────────────────────────────────
# Step 1: Fetch real MKC product catalog
# ─────────────────────────────────────────────
def fetch_mkc_products():
    print("Fetching MKC product catalog from montanaknifecompany.com...")
    all_products = []
    page = 1
    while True:
        url = f"https://montanaknifecompany.com/products.json?limit=250&page={page}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                products = data.get("products", [])
                if not products:
                    break
                all_products.extend(products)
                print(f"  Page {page}: {len(products)} products (total: {len(all_products)})")
                page += 1
        except Exception as e:
            print(f"  Error on page {page}: {e}")
            break
    print(f"  ✓ Fetched {len(all_products)} products total.")
    return all_products

def build_product_tables(raw_products):
    products = []
    variants = []
    tags_list = []
    sold_out_product_ids = []
    in_stock_product_ids = []

    for p in raw_products:
        pid = p["id"]
        product_type = p.get("product_type", "") or "KNIVES"
        vendor = p.get("vendor", "") or "MKC"
        status = "ACTIVE"
        created = p.get("created_at", "2025-01-01T00:00:00-07:00")
        updated = p.get("updated_at", created)

        products.append({
            "ID": pid,
            "TITLE": p["title"],
            "HANDLE": p["handle"],
            "PRODUCT_TYPE": product_type,
            "VENDOR": vendor,
            "STATUS": status,
            "CREATED_AT": created,
            "UPDATED_AT": updated,
            "PUBLISHED_AT": p.get("published_at", created),
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

        any_available = False
        for t in p.get("tags", []):
            tags_list.append({"PRODUCT_ID": pid, "VALUE": t})

        for v in p.get("variants", []):
            avail = v.get("available", False)
            if avail:
                any_available = True
            variants.append({
                "ID": v["id"],
                "PRODUCT_ID": pid,
                "TITLE": v.get("title", "Default"),
                "PRICE": float(v.get("price", "0")),
                "SKU": v.get("sku", ""),
                "AVAILABLE": avail,
                "CREATED_AT": v.get("created_at", created),
                "UPDATED_AT": v.get("updated_at", updated),
                "INVENTORY_QUANTITY": random.randint(0, 200) if avail else 0,
                "POSITION": v.get("position", 1),
                "OPTION1": v.get("option1"),
                "OPTION2": v.get("option2"),
                "OPTION3": v.get("option3"),
                "REQUIRES_SHIPPING": True,
                "TAXABLE": True,
                "_FIVETRAN_SYNCED": NOW.isoformat(),
            })

        if any_available:
            in_stock_product_ids.append(pid)
        else:
            sold_out_product_ids.append(pid)

    print(f"  Products: {len(products)}, Variants: {len(variants)}, Tags: {len(tags_list)}")
    print(f"  In stock: {len(in_stock_product_ids)}, Sold out: {len(sold_out_product_ids)}")

    return (
        pd.DataFrame(products),
        pd.DataFrame(variants),
        pd.DataFrame(tags_list) if tags_list else pd.DataFrame(columns=["PRODUCT_ID","VALUE"]),
        sold_out_product_ids,
        in_stock_product_ids,
    )

def build_collections_table():
    rows = []
    for i, c in enumerate(COLLECTIONS):
        rows.append({
            "ID": 300000000 + i,
            "TITLE": c["title"],
            "HANDLE": c["handle"],
            "PUBLISHED_AT": YEAR_AGO.isoformat(),
            "UPDATED_AT": NOW.isoformat(),
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })
    return pd.DataFrame(rows)

def build_collection_products(products_df):
    rows = []
    for _, p in products_df.iterrows():
        vendor = str(p["VENDOR"]).upper()
        ptype = str(p["PRODUCT_TYPE"]).upper()
        title = str(p["TITLE"]).upper()

        assigned = []
        assigned.append("all-blades")
        if "HUNT" in vendor or "HUNT" in ptype or any(k in title for k in ["BLACKFOOT","SPEEDGOAT","SKINNER","STONED GOAT"]):
            assigned.append("hunting")
        if "CULINARY" in vendor or "CULINARY" in ptype or "CULINARY" in title or "CHEF" in title or "SANTOKU" in title:
            assigned.append("mkc-culinary")
        if "EDC" in vendor or "EDC" in ptype or "EVERYDAY" in title or "FOLDER" in title:
            assigned.append("everyday-carry")
        if "APPAREL" in ptype or "HOODIE" in title or "HAT" in title or "SHIRT" in title or "ZIP" in title:
            assigned.append("apparel")
        if "BLACKFOOT" in title:
            assigned.append("blackfoot-blades")
        if "SPEEDGOAT" in title and "MINI" not in title:
            assigned.append("the-speedgoat-blade")
        if "MINI SPEEDGOAT" in title or "MINI SPEED" in title:
            assigned.append("mini-speedgoat-fixed-blade")
        if "STONEWALL" in title or "SKINNER" in title:
            assigned.append("stonewall-skinner")
        if "BUSHCRAFT" in title:
            assigned.append("bushcraft")

        coll_handles = {c["handle"]: c for c in COLLECTIONS}
        for h in assigned:
            if h in coll_handles:
                rows.append({
                    "COLLECTION_ID": 300000000 + list(coll_handles.keys()).index(h),
                    "PRODUCT_ID": p["ID"],
                    "_FIVETRAN_SYNCED": NOW.isoformat(),
                })
    return pd.DataFrame(rows)

# ─────────────────────────────────────────────
# Step 2: Generate 50K customers
# ─────────────────────────────────────────────
def generate_customers(n=50000):
    print(f"Generating {n:,} customers...")
    rows = []
    emails_used = set()

    state_codes = [s[0] for s in STATES_MW]

    for i in range(n):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        suffix = random.randint(1, 9999)
        email = f"{first.lower()}.{last.lower()}{suffix}@{random.choice(DOMAINS)}"
        while email in emails_used:
            suffix = random.randint(1, 99999)
            email = f"{first.lower()}.{last.lower()}{suffix}@{random.choice(DOMAINS)}"
        emails_used.add(email)

        state_code = random.choices(state_codes, weights=STATE_WEIGHTS, k=1)[0]
        state_name = dict(STATES_MW)[state_code]
        cities = CITIES_BY_STATE.get(state_code, DEFAULT_CITIES)
        city = random.choice(cities)

        created = rand_ts(THREE_YEARS_AGO, NOW - timedelta(days=7))
        phone = f"+1{random.randint(2000000000, 9999999999)}" if random.random() < 0.6 else None
        orders_count = 0
        total_spent = 0.0
        tags = []
        if random.random() < 0.08:
            tags.append("VIP")
        if random.random() < 0.05:
            tags.append("Collector")
        if random.random() < 0.03:
            tags.append("Wholesale")

        rows.append({
            "ID": 7000000000 + i,
            "EMAIL": email,
            "FIRST_NAME": first,
            "LAST_NAME": last,
            "PHONE": phone,
            "CREATED_AT": created,
            "UPDATED_AT": created + timedelta(days=random.randint(0, 30)),
            "ORDERS_COUNT": orders_count,
            "TOTAL_SPENT": total_spent,
            "STATE": state_name,
            "CITY": city,
            "COUNTRY": "United States",
            "COUNTRY_CODE": "US",
            "PROVINCE": state_name,
            "PROVINCE_CODE": state_code,
            "VERIFIED_EMAIL": True,
            "TAX_EXEMPT": False,
            "CURRENCY": "USD",
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

    df = pd.DataFrame(rows)
    print(f"  ✓ Generated {len(df):,} customers.")
    return df

# ─────────────────────────────────────────────
# Step 3: Generate 120K orders + 180K lines
# ─────────────────────────────────────────────
def generate_orders(customers_df, variants_df, n_orders=120000):
    print(f"Generating {n_orders:,} orders...")
    purchasable = variants_df[variants_df["PRICE"] > 0].copy()
    if len(purchasable) == 0:
        purchasable = variants_df.copy()

    variant_ids = purchasable["ID"].values
    variant_prices = purchasable["PRICE"].values
    variant_titles = purchasable["TITLE"].values
    variant_product_ids = purchasable["PRODUCT_ID"].values

    customer_ids = customers_df["ID"].values
    customer_emails = customers_df["EMAIL"].values
    customer_created = pd.to_datetime(customers_df["CREATED_AT"]).values

    weights = np.ones(len(customer_ids))
    weights[:int(len(customer_ids) * 0.08)] *= 5
    weights = weights / weights.sum()

    order_rows = []
    line_rows = []
    order_id_base = 5500000000000

    customer_order_counts = np.zeros(len(customer_ids), dtype=int)
    customer_total_spent = np.zeros(len(customer_ids), dtype=float)

    chosen_customers = np.random.choice(len(customer_ids), size=n_orders, p=weights)

    for i in range(n_orders):
        ci = chosen_customers[i]
        cust_id = int(customer_ids[ci])
        cust_email = customer_emails[ci]
        cust_created_ts = pd.Timestamp(customer_created[ci])
        if pd.isna(cust_created_ts):
            cust_created_ts = pd.Timestamp(YEAR_AGO)

        order_date = rand_ts(
            max(cust_created_ts.to_pydatetime().replace(tzinfo=timezone.utc), THREE_YEARS_AGO),
            NOW - timedelta(hours=1)
        )

        dow = order_date.weekday()
        hour = order_date.hour
        if random.random() < 0.3:
            order_date = order_date.replace(hour=random.randint(18, 21))
            while order_date.weekday() != 3:
                order_date += timedelta(days=1)

        n_lines = np.random.choice([1, 2, 3, 4], p=[0.55, 0.30, 0.10, 0.05])
        chosen_variant_idx = np.random.choice(len(variant_ids), size=n_lines, replace=False if n_lines <= len(variant_ids) else True)

        total_price = 0.0
        oid = order_id_base + i

        for li, vi in enumerate(chosen_variant_idx):
            qty = 1
            price = float(variant_prices[vi])
            total_price += price * qty
            line_rows.append({
                "ID": oid * 10 + li,
                "ORDER_ID": oid,
                "PRODUCT_ID": int(variant_product_ids[vi]),
                "VARIANT_ID": int(variant_ids[vi]),
                "TITLE": str(variant_titles[vi]),
                "QUANTITY": qty,
                "PRICE": price,
                "_FIVETRAN_SYNCED": NOW.isoformat(),
            })

        fin_status = np.random.choice(["paid","refunded","partially_refunded"], p=[0.95, 0.03, 0.02])

        order_rows.append({
            "ID": oid,
            "EMAIL": cust_email,
            "CUSTOMER_ID": cust_id,
            "TOTAL_PRICE": round(total_price, 2),
            "SUBTOTAL_PRICE": round(total_price, 2),
            "FINANCIAL_STATUS": fin_status,
            "FULFILLMENT_STATUS": "fulfilled" if fin_status == "paid" else None,
            "CREATED_AT": order_date,
            "UPDATED_AT": order_date + timedelta(hours=random.randint(1, 48)),
            "PROCESSED_AT": order_date,
            "CURRENCY": "USD",
            "ORDER_NUMBER": 1000 + i,
            "CANCEL_REASON": None,
            "CANCELLED_AT": None,
            "TOTAL_DISCOUNTS": round(total_price * random.uniform(0, 0.15), 2) if random.random() < 0.2 else 0,
            "TOTAL_TAX": round(total_price * 0.06, 2),
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

        customer_order_counts[ci] += 1
        customer_total_spent[ci] += total_price

        if i % 20000 == 0 and i > 0:
            print(f"  ...{i:,} orders generated")

    orders_df = pd.DataFrame(order_rows)
    lines_df = pd.DataFrame(line_rows)

    for ci in range(len(customer_ids)):
        customers_df.iloc[ci, customers_df.columns.get_loc("ORDERS_COUNT")] = int(customer_order_counts[ci])
        customers_df.iloc[ci, customers_df.columns.get_loc("TOTAL_SPENT")] = round(float(customer_total_spent[ci]), 2)

    print(f"  ✓ Generated {len(orders_df):,} orders, {len(lines_df):,} order lines.")
    return orders_df, lines_df

# ─────────────────────────────────────────────
# Step 4: Klaviyo data
# ─────────────────────────────────────────────
def generate_klaviyo_data(customers_df, products_df, n_extra_profiles=25000, n_events=2000000):
    print("Generating Klaviyo data...")

    customer_emails = customers_df["EMAIL"].values.tolist()
    customer_firsts = customers_df["FIRST_NAME"].values.tolist()
    customer_lasts = customers_df["LAST_NAME"].values.tolist()
    customer_phones = customers_df["PHONE"].values.tolist()
    customer_cities = customers_df["CITY"].values.tolist()
    customer_states = customers_df["PROVINCE_CODE"].values.tolist()

    persons = []
    for i in range(len(customer_emails)):
        ltv_tier = np.random.choice(["platinum","gold","silver","bronze"], p=[0.05, 0.15, 0.35, 0.45])
        source = np.random.choice(["shopify_sync","website_signup","referral"], p=[0.7, 0.2, 0.1])
        persons.append({
            "ID": f"KLAV_{8000000000 + i}",
            "EMAIL": customer_emails[i],
            "PHONE_NUMBER": customer_phones[i],
            "FIRST_NAME": customer_firsts[i],
            "LAST_NAME": customer_lasts[i],
            "CITY": customer_cities[i],
            "REGION": customer_states[i],
            "COUNTRY": "US",
            "CREATED": rand_ts(TWO_YEARS_AGO, NOW - timedelta(days=30)),
            "UPDATED": rand_ts(NOW - timedelta(days=60), NOW),
            "CUSTOM_SOURCE": source,
            "CUSTOM_LTV_TIER": ltv_tier,
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

    emails_used = set(customer_emails)
    for i in range(n_extra_profiles):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        suffix = random.randint(10000, 99999)
        email = f"{first.lower()}.{last.lower()}{suffix}@{random.choice(DOMAINS)}"
        while email in emails_used:
            suffix += 1
            email = f"{first.lower()}.{last.lower()}{suffix}@{random.choice(DOMAINS)}"
        emails_used.add(email)

        persons.append({
            "ID": f"KLAV_{8000000000 + len(customer_emails) + i}",
            "EMAIL": email,
            "PHONE_NUMBER": f"+1{random.randint(2000000000, 9999999999)}" if random.random() < 0.3 else None,
            "FIRST_NAME": first,
            "LAST_NAME": last,
            "CITY": random.choice(DEFAULT_CITIES),
            "REGION": random.choice([s[0] for s in STATES_MW]),
            "COUNTRY": "US",
            "CREATED": rand_ts(YEAR_AGO, NOW - timedelta(days=7)),
            "UPDATED": rand_ts(NOW - timedelta(days=30), NOW),
            "CUSTOM_SOURCE": np.random.choice(["website_signup","drop_waitlist","social_ad"], p=[0.5, 0.3, 0.2]),
            "CUSTOM_LTV_TIER": "bronze",
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

    persons_df = pd.DataFrame(persons)
    print(f"  ✓ {len(persons_df):,} Klaviyo profiles generated.")

    print(f"  Generating {n_events:,} Klaviyo events...")
    metric_weights = [0.30, 0.09, 0.018, 0.005, 0.002, 0.005, 0.01, 0.25, 0.20, 0.05, 0.03, 0.06, 0.02, 0.005, 0.005]
    metric_weights = [w / sum(metric_weights) for w in metric_weights]
    metric_ids = [m["id"] for m in KLAVIYO_METRICS]

    person_ids = persons_df["ID"].values
    product_handles = products_df["HANDLE"].values.tolist()
    product_titles = products_df["TITLE"].values.tolist()

    n_persons = len(person_ids)
    batch_size = 500000
    all_events = []

    for batch_start in range(0, n_events, batch_size):
        batch_n = min(batch_size, n_events - batch_start)
        person_indices = np.random.randint(0, n_persons, size=batch_n)
        metric_choices = np.random.choice(metric_ids, size=batch_n, p=metric_weights)
        timestamps = rand_ts_array(YEAR_AGO, NOW, batch_n)

        for j in range(batch_n):
            eid = batch_start + j
            mid = int(metric_choices[j])
            pid_idx = random.randint(0, len(product_handles) - 1)

            evt = {
                "ID": f"EVT_{9000000000 + eid}",
                "PERSON_ID": person_ids[person_indices[j]],
                "METRIC_ID": mid,
                "DATETIME": timestamps[j],
                "PROPERTY_SUBJECT": None,
                "PROPERTY_URL": None,
                "PROPERTY_PRODUCT_ID": None,
                "PROPERTY_PRODUCT_TITLE": None,
                "PROPERTY_CAMPAIGN_NAME": None,
                "_FIVETRAN_SYNCED": NOW.isoformat(),
            }

            if mid in (1, 2, 3, 4, 5, 6):
                camp_idx = random.randint(0, 199)
                evt["PROPERTY_SUBJECT"] = f"MKC Campaign #{camp_idx + 1}"
                evt["PROPERTY_CAMPAIGN_NAME"] = f"Campaign_{camp_idx + 1}"
            if mid in (9, 10, 11, 12):
                evt["PROPERTY_URL"] = f"https://www.montanaknifecompany.com/products/{product_handles[pid_idx]}"
                evt["PROPERTY_PRODUCT_ID"] = product_handles[pid_idx]
                evt["PROPERTY_PRODUCT_TITLE"] = product_titles[pid_idx]

            all_events.append(evt)

        print(f"  ...{batch_start + batch_n:,} events generated")

    events_df = pd.DataFrame(all_events)

    print("  Generating campaigns...")
    campaigns = []
    camp_date = YEAR_AGO
    subjects = [
        "🔥 NEW DROP: {product} - Thursday 7PM MST",
        "BACK IN STOCK: {product}",
        "🎁 Holiday Gift Guide - Free Shipping Over $200",
        "⚡ Secret Drop Alert - Don't Miss Out",
        "New Arrival: {product} Now Available",
        "Limited Edition {product} - Only 500 Made",
        "Hunting Season Prep - 10% Off All Fixed Blades",
        "MKC Culinary Collection Launch",
        "Your VIP Early Access Starts NOW",
        "Last Chance: {product} Almost Gone",
    ]
    for i in range(200):
        prod_title = random.choice(product_titles)
        subj = random.choice(subjects).replace("{product}", prod_title[:40])
        send_time = camp_date + timedelta(days=i * 1.8, hours=random.randint(8, 20))
        campaigns.append({
            "ID": 100000 + i,
            "NAME": f"Campaign_{i + 1}",
            "STATUS": "sent",
            "SEND_TIME": send_time,
            "SUBJECT": subj,
            "NUM_RECIPIENTS": random.randint(5000, 60000),
            "CREATED_AT": send_time - timedelta(days=random.randint(1, 5)),
            "UPDATED_AT": send_time,
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })
    campaigns_df = pd.DataFrame(campaigns)

    metrics_df = pd.DataFrame(KLAVIYO_METRICS)
    metrics_df.columns = ["ID", "NAME"]
    metrics_df["INTEGRATION_ID"] = "klaviyo"
    metrics_df["_FIVETRAN_SYNCED"] = NOW.isoformat()

    flows_df = pd.DataFrame(KLAVIYO_FLOWS)
    flows_df.columns = ["ID", "NAME", "STATUS", "TRIGGER_TYPE"]
    flows_df["CREATED"] = YEAR_AGO.isoformat()
    flows_df["UPDATED"] = NOW.isoformat()
    flows_df["_FIVETRAN_SYNCED"] = NOW.isoformat()

    lists_rows = []
    for l in KLAVIYO_LISTS:
        lists_rows.append({
            "ID": 200000 + l["id"],
            "NAME": l["name"],
            "CREATED": rand_ts(TWO_YEARS_AGO, YEAR_AGO),
            "UPDATED": NOW,
            "PERSON_COUNT": l["person_count"],
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })
    lists_df = pd.DataFrame(lists_rows)

    print(f"  ✓ Klaviyo data: {len(persons_df):,} profiles, {len(events_df):,} events, {len(campaigns_df):,} campaigns")
    return persons_df, events_df, campaigns_df, metrics_df, flows_df, lists_df

# ─────────────────────────────────────────────
# Step 5: GTM data
# ─────────────────────────────────────────────
def generate_gtm_data(customers_df, products_df, variants_df, sold_out_ids, in_stock_ids, n_page_views=5000000, n_ecom_events=1500000):
    print("Generating GTM data...")

    customer_emails = customers_df["EMAIL"].values[:10000]
    identified_client_ids = {}
    for i, email in enumerate(customer_emails):
        cid = hashlib.md5(f"client_{i}_{email}".encode()).hexdigest()[:20]
        identified_client_ids[cid] = email

    n_anon_clients = 200000
    anon_client_ids = [hashlib.md5(f"anon_{i}".encode()).hexdigest()[:20] for i in range(n_anon_clients)]
    all_client_ids = list(identified_client_ids.keys()) + anon_client_ids
    client_weights = np.ones(len(all_client_ids))
    client_weights[:len(identified_client_ids)] *= 3
    client_weights = client_weights / client_weights.sum()

    product_handles = products_df["HANDLE"].values.tolist()
    product_titles = products_df["TITLE"].values.tolist()
    product_ids = products_df["ID"].values.tolist()

    sold_out_handles = products_df[products_df["ID"].isin(sold_out_ids)]["HANDLE"].values.tolist()
    in_stock_handles = products_df[products_df["ID"].isin(in_stock_ids)]["HANDLE"].values.tolist()

    collection_handles = [c["handle"] for c in COLLECTIONS]

    page_options = (
        [f"/products/{h}" for h in product_handles] +
        [f"/collections/{h}" for h in collection_handles] +
        SITE_PAGES +
        ["/cart", "/checkout"]
    )
    product_page_indices = list(range(len(product_handles)))
    collection_page_indices = list(range(len(product_handles), len(product_handles) + len(collection_handles)))
    site_page_indices = list(range(len(product_handles) + len(collection_handles), len(product_handles) + len(collection_handles) + len(SITE_PAGES)))
    cart_idx = len(page_options) - 2
    checkout_idx = len(page_options) - 1

    page_weights = np.ones(len(page_options))
    page_weights[:len(product_handles)] = 3
    page_weights[len(product_handles):len(product_handles) + len(collection_handles)] = 2
    page_weights[cart_idx] = 1.5
    page_weights[checkout_idx] = 0.8
    page_weights = page_weights / page_weights.sum()

    print(f"  Generating {n_page_views:,} page views...")
    session_counter = 0
    pv_rows = []
    batch = 500000

    for batch_start in range(0, n_page_views, batch):
        batch_n = min(batch, n_page_views - batch_start)
        client_indices = np.random.choice(len(all_client_ids), size=batch_n, p=client_weights)
        page_indices = np.random.choice(len(page_options), size=batch_n, p=page_weights)
        timestamps = rand_ts_array(YEAR_AGO, NOW, batch_n)

        sorted_indices = sorted(range(batch_n), key=lambda x: (client_indices[x], timestamps[x]))

        prev_client = -1
        prev_ts = None
        sess_id = None

        for idx in sorted_indices:
            ci = int(client_indices[idx])
            ts = timestamps[idx]
            pi = int(page_indices[idx])

            if ci != prev_client or prev_ts is None or (ts - prev_ts).total_seconds() > 1800:
                session_counter += 1
                sess_id = f"S_{session_counter:010d}"
                prev_client = ci
            prev_ts = ts

            pv_rows.append({
                "EVENT_ID": f"PV_{batch_start + idx:010d}",
                "CLIENT_ID": all_client_ids[ci],
                "SESSION_ID": sess_id,
                "EVENT_TIMESTAMP": ts,
                "PAGE_PATH": page_options[pi],
                "PAGE_TITLE": page_options[pi].split("/")[-1].replace("-", " ").title() if page_options[pi] != "/" else "Home",
                "PAGE_REFERRER": random.choice(["https://www.google.com","https://www.instagram.com","https://www.facebook.com","direct","https://www.youtube.com","https://email.klaviyo.com"]) if random.random() < 0.3 else None,
                "USER_AGENT": random.choice(["Mozilla/5.0 (iPhone; CPU iPhone OS)","Mozilla/5.0 (Windows NT 10.0)","Mozilla/5.0 (Macintosh; Intel Mac OS X)","Mozilla/5.0 (Linux; Android)"]),
                "_FIVETRAN_SYNCED": NOW.isoformat(),
            })

        print(f"  ...{batch_start + batch_n:,} page views generated")

    pv_df = pd.DataFrame(pv_rows)

    print(f"  Generating {n_ecom_events:,} ecommerce events...")
    ecom_rows = []
    event_type_weights = [0.53, 0.20, 0.10, 0.07, 0.10]
    event_types = ["view_item", "add_to_cart", "begin_checkout", "purchase", "view_item_list"]

    handle_to_idx = {h: i for i, h in enumerate(product_handles)}
    pid_to_price = {}
    for _, row in variants_df.iterrows():
        pid = row["PRODUCT_ID"]
        if pid not in pid_to_price:
            pid_to_price[pid] = float(row["PRICE"])

    sold_out_view_count = 0
    target_sold_out = 50000

    client_indices_ecom = np.random.choice(len(all_client_ids), size=n_ecom_events, p=client_weights)
    event_choices = np.random.choice(len(event_types), size=n_ecom_events, p=event_type_weights)
    timestamps_ecom = rand_ts_array(YEAR_AGO, NOW, n_ecom_events)

    for i in range(n_ecom_events):
        client_id = all_client_ids[int(client_indices_ecom[i])]
        ts = timestamps_ecom[i]
        event_name = event_types[int(event_choices[i])]

        if event_name == "view_item" and sold_out_view_count < target_sold_out and sold_out_handles and random.random() < 0.08:
            handle = random.choice(sold_out_handles)
            sold_out_view_count += 1
            inventory_status = "sold_out"
        elif event_name == "view_item_list":
            handle = random.choice(collection_handles)
            inventory_status = None
        else:
            handle = random.choice(in_stock_handles) if in_stock_handles else random.choice(product_handles)
            inventory_status = "in_stock"

        p_idx = handle_to_idx.get(handle)

        ecom_rows.append({
            "EVENT_ID": f"EC_{i:010d}",
            "CLIENT_ID": client_id,
            "SESSION_ID": f"S_{random.randint(1, session_counter):010d}",
            "EVENT_TIMESTAMP": ts,
            "EVENT_NAME": event_name,
            "PRODUCT_ID": product_ids[p_idx] if p_idx is not None else None,
            "PRODUCT_TITLE": product_titles[p_idx] if p_idx is not None else None,
            "PRODUCT_HANDLE": handle,
            "PRODUCT_PRICE": pid_to_price.get(product_ids[p_idx]) if p_idx is not None else None,
            "INVENTORY_STATUS": inventory_status,
            "PAGE_PATH": f"/products/{handle}" if event_name != "view_item_list" else f"/collections/{handle}",
            "EMAIL": identified_client_ids.get(client_id),
            "_FIVETRAN_SYNCED": NOW.isoformat(),
        })

        if i % 300000 == 0 and i > 0:
            print(f"  ...{i:,} ecom events generated ({sold_out_view_count:,} sold-out views)")

    ecom_df = pd.DataFrame(ecom_rows)
    print(f"  ✓ GTM data: {len(pv_df):,} page views, {len(ecom_df):,} ecom events ({sold_out_view_count:,} sold-out views)")
    return pv_df, ecom_df

# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
def main():
    print("=" * 60)
    print("MKC Customer 360 - Data Generation")
    print("=" * 60)

    conn = get_conn()

    raw_products = fetch_mkc_products()
    products_df, variants_df, tags_df, sold_out_ids, in_stock_ids = build_product_tables(raw_products)
    collections_df = build_collections_table()
    collection_products_df = build_collection_products(products_df)

    load_df(conn, products_df, "RAW_SHOPIFY", "PRODUCT")
    load_df(conn, variants_df, "RAW_SHOPIFY", "PRODUCT_VARIANT")
    if len(tags_df) > 0:
        load_df(conn, tags_df, "RAW_SHOPIFY", "PRODUCT_TAG")
    load_df(conn, collections_df, "RAW_SHOPIFY", "COLLECTION")
    load_df(conn, collection_products_df, "RAW_SHOPIFY", "COLLECTION_PRODUCT")

    customers_df = generate_customers(50000)
    orders_df, lines_df = generate_orders(customers_df, variants_df, 120000)

    load_df(conn, customers_df, "RAW_SHOPIFY", "CUSTOMER")
    load_df(conn, orders_df, "RAW_SHOPIFY", "ORDER")
    load_df(conn, lines_df, "RAW_SHOPIFY", "ORDER_LINE")

    persons_df, events_df, campaigns_df, metrics_df, flows_df, lists_df = generate_klaviyo_data(
        customers_df, products_df, n_extra_profiles=25000, n_events=2000000
    )

    load_df(conn, persons_df, "RAW_KLAVIYO", "PERSON")
    load_df(conn, metrics_df, "RAW_KLAVIYO", "METRIC")
    load_df(conn, flows_df, "RAW_KLAVIYO", "FLOW")
    load_df(conn, lists_df, "RAW_KLAVIYO", "LIST")
    load_df(conn, campaigns_df, "RAW_KLAVIYO", "CAMPAIGN")

    print("  Loading Klaviyo events in chunks...")
    chunk_size = 500000
    for i in range(0, len(events_df), chunk_size):
        chunk = events_df.iloc[i:i + chunk_size]
        if i == 0:
            load_df(conn, chunk, "RAW_KLAVIYO", "EVENT")
        else:
            conn.cursor().execute("USE SCHEMA RAW_KLAVIYO")
            write_pandas(conn, chunk, "EVENT", auto_create_table=False, overwrite=False, quote_identifiers=False)
            print(f"    Appended chunk {i:,}-{i + len(chunk):,}")

    pv_df, ecom_df = generate_gtm_data(customers_df, products_df, variants_df, sold_out_ids, in_stock_ids, n_page_views=5000000, n_ecom_events=1500000)

    print("  Loading GTM page views in chunks...")
    for i in range(0, len(pv_df), chunk_size):
        chunk = pv_df.iloc[i:i + chunk_size]
        if i == 0:
            load_df(conn, chunk, "RAW_GTM", "PAGE_VIEWS")
        else:
            conn.cursor().execute("USE SCHEMA RAW_GTM")
            write_pandas(conn, chunk, "PAGE_VIEWS", auto_create_table=False, overwrite=False, quote_identifiers=False)
            print(f"    Appended chunk {i:,}-{i + len(chunk):,}")

    print("  Loading GTM ecommerce events in chunks...")
    for i in range(0, len(ecom_df), chunk_size):
        chunk = ecom_df.iloc[i:i + chunk_size]
        if i == 0:
            load_df(conn, chunk, "RAW_GTM", "ECOMMERCE_EVENTS")
        else:
            conn.cursor().execute("USE SCHEMA RAW_GTM")
            write_pandas(conn, chunk, "ECOMMERCE_EVENTS", auto_create_table=False, overwrite=False, quote_identifiers=False)
            print(f"    Appended chunk {i:,}-{i + len(chunk):,}")

    conn.close()

    print()
    print("=" * 60)
    print("DATA GENERATION COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()
