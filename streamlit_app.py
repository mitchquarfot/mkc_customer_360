import streamlit as st
import pandas as pd
import altair as alt

try:
    from snowflake.snowpark.context import get_active_session
    session = get_active_session()
except:
    from snowflake.snowpark import Session
    import os
    session = Session.builder.config("connection_name", os.getenv("SNOWFLAKE_CONNECTION_NAME") or "my_connection").create()

st.set_page_config(layout="wide", page_title="MKC Customer 360", page_icon=":material/person:")

DATABASE = "MKC_CUSTOMER_360"
SCHEMA = "MARTS"

@st.cache_data(ttl=300)
def run_query(sql):
    return session.sql(sql).to_pandas()

tab1, tab2, tab3 = st.tabs([
    ":material/person_search: Customer 360 Lookup",
    ":material/trending_flat: Sold-Out Navigation Analysis",
    ":material/hub: Platform Coverage & Insights",
])

# ─────────────────────────────────────────────
# Tab 1: Customer 360 Lookup
# ─────────────────────────────────────────────
with tab1:
    st.header("Customer 360 lookup")
    st.caption("Unified view across Shopify, Klaviyo, and Google Tag Manager")

    search_email = st.text_input("Search by email", placeholder="e.g. james.smith1234@gmail.com")

    if search_email:
        customer = run_query(f"""
            SELECT * FROM {DATABASE}.{SCHEMA}.DIM_CUSTOMER_360
            WHERE EMAIL = LOWER(TRIM('{search_email}'))
        """)

        if len(customer) == 0:
            st.warning("No customer found with that email.")
        else:
            c = customer.iloc[0]

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Segment", c.get("CUSTOMER_SEGMENT", "N/A"))
            col2.metric("Lifetime revenue", f"${c.get('LIFETIME_REVENUE', 0):,.2f}")
            col3.metric("Total orders", f"{c.get('TOTAL_ORDERS', 0):,.0f}")
            col4.metric("Platforms matched", f"{c.get('PLATFORMS_MATCHED', 0):.0f}")

            st.divider()

            col_a, col_b, col_c = st.columns(3)

            with col_a:
                st.subheader(":material/shopping_cart: Shopify")
                if c.get("SHOPIFY_CUSTOMER_ID"):
                    st.success("Connected")
                    st.write(f"**Name**: {c.get('FIRST_NAME', '')} {c.get('LAST_NAME', '')}")
                    st.write(f"**Location**: {c.get('CITY', '')}, {c.get('STATE_NAME', '')}")
                    st.write(f"**First order**: {c.get('FIRST_ORDER_DATE', 'N/A')}")
                    st.write(f"**Last order**: {c.get('LAST_ORDER_DATE', 'N/A')}")
                    st.write(f"**Avg order value**: ${c.get('AVG_ORDER_VALUE', 0):,.2f}")
                    st.write(f"**Unique products**: {c.get('UNIQUE_PRODUCTS_PURCHASED', 0):.0f}")
                    st.write(f"**Purchase recency**: {c.get('PURCHASE_RECENCY', 'N/A')}")
                else:
                    st.error("Not matched")

            with col_b:
                st.subheader(":material/email: Klaviyo")
                if c.get("KLAVIYO_LTV_TIER"):
                    st.success("Connected")
                    st.write(f"**LTV tier**: {c.get('KLAVIYO_LTV_TIER', 'N/A')}")
                    st.write(f"**Source**: {c.get('KLAVIYO_SOURCE', 'N/A')}")
                    st.write(f"**Emails received**: {c.get('EMAILS_RECEIVED_TOTAL', 0):,.0f}")
                    st.write(f"**Open rate**: {c.get('OPEN_RATE', 0):.1%}")
                    st.write(f"**Click-to-open**: {c.get('CLICK_TO_OPEN_RATE', 0):.1%}")
                    st.write(f"**Opens (30d)**: {c.get('OPENS_LAST_30D', 0):,.0f}")
                    st.write(f"**Last activity**: {c.get('LAST_EMAIL_ACTIVITY', 'N/A')}")
                else:
                    st.error("Not matched")

            with col_c:
                st.subheader(":material/language: Web (GTM)")
                if c.get("GTM_CLIENT_ID"):
                    st.success("Connected")
                    st.write(f"**Total sessions**: {c.get('TOTAL_SESSIONS', 0):,.0f}")
                    st.write(f"**Page views**: {c.get('TOTAL_PAGE_VIEWS', 0):,.0f}")
                    st.write(f"**Products viewed**: {c.get('UNIQUE_PRODUCTS_VIEWED', 0):,.0f}")
                    st.write(f"**Add to carts**: {c.get('ADD_TO_CART_COUNT', 0):,.0f}")
                    st.write(f"**Sold-out views**: {c.get('SOLD_OUT_VIEWS', 0):,.0f}")
                    st.write(f"**First visit**: {c.get('FIRST_VISIT', 'N/A')}")
                    st.write(f"**Last visit**: {c.get('LAST_VISIT', 'N/A')}")
                else:
                    st.error("Not matched")

            st.divider()
            with st.expander("View raw Customer 360 record"):
                st.dataframe(customer)
    else:
        top_customers = run_query(f"""
            SELECT EMAIL, FIRST_NAME, LAST_NAME, CUSTOMER_SEGMENT, PLATFORM_COVERAGE,
                   LIFETIME_REVENUE, TOTAL_ORDERS, PLATFORMS_MATCHED
            FROM {DATABASE}.{SCHEMA}.DIM_CUSTOMER_360
            WHERE LIFETIME_REVENUE IS NOT NULL
            ORDER BY LIFETIME_REVENUE DESC NULLS LAST
            LIMIT 25
        """)
        st.caption("Top 25 customers by lifetime revenue (click an email to search)")
        st.dataframe(top_customers)

# ─────────────────────────────────────────────
# Tab 2: Sold-Out Navigation Analysis
# ─────────────────────────────────────────────
with tab2:
    st.header("Sold-out product navigation analysis")
    st.caption("When a customer lands on a sold-out product, where do they go next?")

    col_left, col_right = st.columns([2, 1])

    with col_right:
        top_n = st.slider("Top N sold-out products", 5, 30, 10)

    nav_summary = run_query(f"""
        SELECT
            SOLD_OUT_PRODUCT_TITLE,
            SOLD_OUT_PRODUCT_HANDLE,
            COUNT(*) AS TOTAL_VIEWS,
            COUNT(DISTINCT CLIENT_ID) AS UNIQUE_VISITORS,
            COUNT(CASE WHEN NEXT_PAGE_TYPE = 'product' THEN 1 END) AS WENT_TO_PRODUCT,
            COUNT(CASE WHEN NEXT_PAGE_TYPE = 'collection' THEN 1 END) AS WENT_TO_COLLECTION,
            COUNT(CASE WHEN NEXT_PAGE_TYPE = 'homepage' THEN 1 END) AS WENT_TO_HOME,
            COUNT(CASE WHEN NEXT_PAGE_TYPE = 'cart' THEN 1 END) AS WENT_TO_CART,
            AVG(SECONDS_TO_NEXT) AS AVG_SECONDS_TO_NEXT
        FROM {DATABASE}.{SCHEMA}.FCT_SOLD_OUT_NAVIGATION
        GROUP BY SOLD_OUT_PRODUCT_TITLE, SOLD_OUT_PRODUCT_HANDLE
        ORDER BY TOTAL_VIEWS DESC
        LIMIT {top_n}
    """)

    with col_left:
        if len(nav_summary) > 0:
            m1, m2, m3 = st.columns(3)
            total_events = int(nav_summary["TOTAL_VIEWS"].sum())
            m1.metric("Total sold-out navigation events", f"{total_events:,}")
            m2.metric("Unique visitors hitting sold-out", f"{int(nav_summary['UNIQUE_VISITORS'].sum()):,}")
            pct_product = nav_summary["WENT_TO_PRODUCT"].sum() / max(total_events, 1)
            m3.metric("% who viewed another product", f"{pct_product:.1%}")

    if len(nav_summary) > 0:
        st.subheader("Most-viewed sold-out products")

        chart_data = nav_summary[["SOLD_OUT_PRODUCT_TITLE", "WENT_TO_PRODUCT", "WENT_TO_COLLECTION", "WENT_TO_HOME", "WENT_TO_CART"]].melt(
            id_vars=["SOLD_OUT_PRODUCT_TITLE"],
            var_name="Destination",
            value_name="Count"
        )
        chart_data["Destination"] = chart_data["Destination"].map({
            "WENT_TO_PRODUCT": "Another Product",
            "WENT_TO_COLLECTION": "Collection Page",
            "WENT_TO_HOME": "Homepage",
            "WENT_TO_CART": "Cart",
        })

        chart = alt.Chart(chart_data).mark_bar().encode(
            y=alt.Y("SOLD_OUT_PRODUCT_TITLE:N", sort="-x", title="Sold-out product"),
            x=alt.X("Count:Q", title="Navigation events"),
            color=alt.Color("Destination:N", scale=alt.Scale(
                domain=["Another Product", "Collection Page", "Homepage", "Cart"],
                range=["#2196F3", "#FF9800", "#9E9E9E", "#4CAF50"]
            )),
            tooltip=["SOLD_OUT_PRODUCT_TITLE", "Destination", "Count"]
        ).properties(height=400)
        st.altair_chart(chart, use_container_width=True)

        st.divider()
        st.subheader("Where do visitors go after viewing a specific sold-out product?")

        selected_product = st.selectbox(
            "Select a sold-out product",
            nav_summary["SOLD_OUT_PRODUCT_HANDLE"].tolist(),
            format_func=lambda x: nav_summary[nav_summary["SOLD_OUT_PRODUCT_HANDLE"] == x]["SOLD_OUT_PRODUCT_TITLE"].iloc[0]
        )

        if selected_product:
            next_products = run_query(f"""
                SELECT
                    NEXT_PRODUCT_TITLE,
                    NEXT_PRODUCT_HANDLE,
                    NEXT_PRODUCT_INVENTORY_STATUS,
                    NEXT_PRODUCT_PRICE,
                    COUNT(*) AS VIEWS,
                    COUNT(DISTINCT CLIENT_ID) AS UNIQUE_VISITORS,
                    AVG(SECONDS_TO_NEXT) AS AVG_SECONDS
                FROM {DATABASE}.{SCHEMA}.FCT_SOLD_OUT_NAVIGATION
                WHERE SOLD_OUT_PRODUCT_HANDLE = '{selected_product}'
                  AND NEXT_PAGE_TYPE = 'product'
                  AND NEXT_PRODUCT_TITLE IS NOT NULL
                GROUP BY NEXT_PRODUCT_TITLE, NEXT_PRODUCT_HANDLE, NEXT_PRODUCT_INVENTORY_STATUS, NEXT_PRODUCT_PRICE
                ORDER BY VIEWS DESC
                LIMIT 15
            """)

            if len(next_products) > 0:
                display_df = next_products.rename(columns={
                        "NEXT_PRODUCT_TITLE": "Product",
                        "NEXT_PRODUCT_INVENTORY_STATUS": "Availability",
                        "NEXT_PRODUCT_PRICE": "Price",
                        "VIEWS": "Navigation events",
                        "UNIQUE_VISITORS": "Unique visitors",
                        "AVG_SECONDS": "Avg seconds to navigate",
                    })
                display_df.drop(columns=["NEXT_PRODUCT_HANDLE"], errors="ignore", inplace=True)
                display_df["Price"] = display_df["Price"].apply(lambda x: f"${x:,.2f}" if pd.notnull(x) else "")
                display_df["Avg seconds to navigate"] = display_df["Avg seconds to navigate"].apply(lambda x: f"{x:.0f}" if pd.notnull(x) else "")
                st.dataframe(display_df)
            else:
                st.info("No product-to-product navigation data for this selection.")
    else:
        st.info("No sold-out navigation data available yet. Dynamic tables may still be initializing.")

# ─────────────────────────────────────────────
# Tab 3: Platform Coverage & Insights
# ─────────────────────────────────────────────
with tab3:
    st.header("Platform coverage & insights")
    st.caption("Cross-platform identity resolution across Shopify, Klaviyo, and GTM")

    coverage = run_query(f"""
        SELECT
            PLATFORM_COVERAGE,
            PLATFORMS_MATCHED,
            COUNT(*) AS CUSTOMER_COUNT,
            AVG(COALESCE(LIFETIME_REVENUE, 0)) AS AVG_LTV,
            AVG(COALESCE(TOTAL_ORDERS, 0)) AS AVG_ORDERS
        FROM {DATABASE}.{SCHEMA}.DIM_CUSTOMER_360
        GROUP BY PLATFORM_COVERAGE, PLATFORMS_MATCHED
        ORDER BY CUSTOMER_COUNT DESC
    """)

    if len(coverage) > 0:
        total_profiles = int(coverage["CUSTOMER_COUNT"].sum())
        multi_platform = int(coverage[coverage["PLATFORMS_MATCHED"] >= 2]["CUSTOMER_COUNT"].sum())
        all_three = int(coverage[coverage["PLATFORMS_MATCHED"] == 3]["CUSTOMER_COUNT"].sum())

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total unified profiles", f"{total_profiles:,}")
        m2.metric("Multi-platform matches", f"{multi_platform:,}")
        m3.metric("All 3 platforms", f"{all_three:,}")
        m4.metric("Identity resolution rate", f"{multi_platform/max(total_profiles,1):.1%}")

        st.divider()

        col_chart, col_table = st.columns([1, 1])

        with col_chart:
            st.subheader("Platform overlap distribution")
            chart = alt.Chart(coverage).mark_arc(innerRadius=60).encode(
                theta=alt.Theta("CUSTOMER_COUNT:Q"),
                color=alt.Color("PLATFORM_COVERAGE:N", title="Coverage"),
                tooltip=["PLATFORM_COVERAGE", "CUSTOMER_COUNT", "AVG_LTV"]
            ).properties(height=350)
            st.altair_chart(chart, use_container_width=True)

        with col_table:
            st.subheader("Coverage breakdown")
            cov_display = coverage.rename(columns={
                    "PLATFORM_COVERAGE": "Platform combination",
                    "PLATFORMS_MATCHED": "# Platforms",
                    "CUSTOMER_COUNT": "Customers",
                    "AVG_LTV": "Avg LTV",
                    "AVG_ORDERS": "Avg orders",
                })
            cov_display["Avg LTV"] = cov_display["Avg LTV"].apply(lambda x: f"${x:,.2f}" if pd.notnull(x) else "")
            cov_display["Avg orders"] = cov_display["Avg orders"].apply(lambda x: f"{x:.1f}" if pd.notnull(x) else "")
            st.dataframe(cov_display)

        st.divider()
        st.subheader("Customer segments")

        segments = run_query(f"""
            SELECT
                CUSTOMER_SEGMENT,
                COUNT(*) AS CUSTOMER_COUNT,
                AVG(COALESCE(LIFETIME_REVENUE, 0)) AS AVG_REVENUE,
                AVG(COALESCE(TOTAL_ORDERS, 0)) AS AVG_ORDERS,
                AVG(COALESCE(OPEN_RATE, 0)) AS AVG_OPEN_RATE,
                AVG(COALESCE(TOTAL_SESSIONS, 0)) AS AVG_SESSIONS
            FROM {DATABASE}.{SCHEMA}.DIM_CUSTOMER_360
            GROUP BY CUSTOMER_SEGMENT
            ORDER BY AVG_REVENUE DESC
        """)

        if len(segments) > 0:
            seg_chart = alt.Chart(segments).mark_bar().encode(
                x=alt.X("CUSTOMER_SEGMENT:N", sort="-y", title="Segment"),
                y=alt.Y("CUSTOMER_COUNT:Q", title="Customers"),
                color=alt.Color("AVG_REVENUE:Q", scale=alt.Scale(scheme="blues"), title="Avg revenue"),
                tooltip=["CUSTOMER_SEGMENT", "CUSTOMER_COUNT", "AVG_REVENUE", "AVG_ORDERS"]
            ).properties(height=300)
            st.altair_chart(seg_chart, use_container_width=True)

        st.divider()

        st.subheader("Data volume summary")
        volumes = run_query(f"""
            SELECT 'RAW_SHOPIFY.CUSTOMER' AS SOURCE_TABLE, COUNT(*) AS ROW_COUNT FROM {DATABASE}.RAW_SHOPIFY.CUSTOMER
            UNION ALL SELECT 'RAW_SHOPIFY.ORDER', COUNT(*) FROM {DATABASE}.RAW_SHOPIFY."ORDER"
            UNION ALL SELECT 'RAW_SHOPIFY.ORDER_LINE', COUNT(*) FROM {DATABASE}.RAW_SHOPIFY.ORDER_LINE
            UNION ALL SELECT 'RAW_SHOPIFY.PRODUCT', COUNT(*) FROM {DATABASE}.RAW_SHOPIFY.PRODUCT
            UNION ALL SELECT 'RAW_KLAVIYO.PERSON', COUNT(*) FROM {DATABASE}.RAW_KLAVIYO.PERSON
            UNION ALL SELECT 'RAW_KLAVIYO.EVENT', COUNT(*) FROM {DATABASE}.RAW_KLAVIYO.EVENT
            UNION ALL SELECT 'RAW_GTM.PAGE_VIEWS', COUNT(*) FROM {DATABASE}.RAW_GTM.PAGE_VIEWS
            UNION ALL SELECT 'RAW_GTM.ECOMMERCE_EVENTS', COUNT(*) FROM {DATABASE}.RAW_GTM.ECOMMERCE_EVENTS
            UNION ALL SELECT 'MARTS.DIM_CUSTOMER_360', COUNT(*) FROM {DATABASE}.{SCHEMA}.DIM_CUSTOMER_360
            UNION ALL SELECT 'MARTS.FCT_SOLD_OUT_NAVIGATION', COUNT(*) FROM {DATABASE}.{SCHEMA}.FCT_SOLD_OUT_NAVIGATION
        """)
        vol_display = volumes.rename(columns={"SOURCE_TABLE": "Table", "ROW_COUNT": "Row count"})
        vol_display["Row count"] = vol_display["Row count"].apply(lambda x: f"{x:,}")
        st.dataframe(vol_display)
    else:
        st.info("Dynamic tables may still be initializing. Please check back in a few minutes.")
