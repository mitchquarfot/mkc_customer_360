-- ============================================================
-- MKC Customer 360 - Verified Queries for Semantic View
-- ============================================================
-- Add these as verified_queries in your Semantic View YAML.
-- Each query is tested against MKC_CUSTOMER_360 demo data.
-- Tables: DIM_CUSTOMER_360, FCT_SOLD_OUT_NAVIGATION,
--         STG_SHOPIFY_PRODUCTS, STG_SHOPIFY_ORDER_LINES
-- ============================================================

-- ─────────────────────────────────────────────
-- VQR 1: Customer Segmentation Overview
-- Question: "How many customers are in each segment?"
-- ─────────────────────────────────────────────
SELECT
    CUSTOMER_SEGMENT,
    COUNT(*) AS CUSTOMER_COUNT,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LIFETIME_REVENUE,
    ROUND(AVG(TOTAL_ORDERS), 1) AS AVG_ORDERS
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
GROUP BY CUSTOMER_SEGMENT
ORDER BY CUSTOMER_COUNT DESC;

-- ─────────────────────────────────────────────
-- VQR 2: Top Customers by Lifetime Revenue
-- Question: "Who are the top 10 customers by lifetime revenue?"
-- ─────────────────────────────────────────────
SELECT
    EMAIL,
    FIRST_NAME,
    LAST_NAME,
    CUSTOMER_SEGMENT,
    LIFETIME_REVENUE,
    TOTAL_ORDERS,
    AVG_ORDER_VALUE
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
WHERE LIFETIME_REVENUE IS NOT NULL
ORDER BY LIFETIME_REVENUE DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- VQR 3: Platform Coverage Breakdown
-- Question: "What is our platform coverage breakdown across Shopify, Klaviyo, and GTM?"
-- ─────────────────────────────────────────────
SELECT
    PLATFORM_COVERAGE,
    COUNT(*) AS CUSTOMER_COUNT,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LIFETIME_REVENUE
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
GROUP BY PLATFORM_COVERAGE
ORDER BY CUSTOMER_COUNT DESC;

-- ─────────────────────────────────────────────
-- VQR 4: Most-Viewed Sold-Out Products
-- Question: "Which sold-out products get the most views?"
-- ─────────────────────────────────────────────
SELECT
    SOLD_OUT_PRODUCT_TITLE,
    COUNT(*) AS TOTAL_VIEWS,
    COUNT(DISTINCT CLIENT_ID) AS UNIQUE_VISITORS,
    ROUND(AVG(SECONDS_TO_NEXT), 1) AS AVG_SECONDS_BEFORE_LEAVING
FROM MKC_CUSTOMER_360.MARTS.FCT_SOLD_OUT_NAVIGATION
GROUP BY SOLD_OUT_PRODUCT_TITLE
ORDER BY TOTAL_VIEWS DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- VQR 5: Where Do People Go After Seeing a Sold-Out Product?
-- Question: "Where do customers navigate after viewing a sold-out product?"
-- ─────────────────────────────────────────────
SELECT
    SOLD_OUT_PRODUCT_TITLE,
    NEXT_PAGE_TYPE,
    COUNT(*) AS NAVIGATION_COUNT
FROM MKC_CUSTOMER_360.MARTS.FCT_SOLD_OUT_NAVIGATION
GROUP BY SOLD_OUT_PRODUCT_TITLE, NEXT_PAGE_TYPE
ORDER BY SOLD_OUT_PRODUCT_TITLE, NAVIGATION_COUNT DESC;

-- ─────────────────────────────────────────────
-- VQR 6: Top-Selling Products by Revenue
-- Question: "What are the top-selling products by revenue?"
-- ─────────────────────────────────────────────
SELECT
    p.PRODUCT_TITLE,
    p.VENDOR AS CATEGORY,
    p.INVENTORY_STATUS,
    p.MIN_PRICE,
    COUNT(DISTINCT ol.ORDER_ID) AS TOTAL_ORDERS,
    SUM(ol.QUANTITY) AS UNITS_SOLD,
    ROUND(SUM(ol.PRICE * ol.QUANTITY), 2) AS TOTAL_REVENUE
FROM MKC_CUSTOMER_360.STAGING.STG_SHOPIFY_PRODUCTS p
JOIN MKC_CUSTOMER_360.STAGING.STG_SHOPIFY_ORDER_LINES ol
    ON p.PRODUCT_ID = ol.PRODUCT_ID
GROUP BY p.PRODUCT_TITLE, p.VENDOR, p.INVENTORY_STATUS, p.MIN_PRICE
ORDER BY TOTAL_REVENUE DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- VQR 7: VIP Customers by State
-- Question: "Which states have the most VIP customers?"
-- ─────────────────────────────────────────────
SELECT
    STATE_NAME,
    COUNT(*) AS VIP_CUSTOMERS,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LIFETIME_REVENUE,
    ROUND(SUM(LIFETIME_REVENUE), 2) AS TOTAL_REVENUE
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
WHERE CUSTOMER_SEGMENT = 'VIP'
AND STATE_NAME IS NOT NULL
GROUP BY STATE_NAME
ORDER BY VIP_CUSTOMERS DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- VQR 8: Email Open Rate by Customer Segment
-- Question: "What is the email open rate by customer segment?"
-- ─────────────────────────────────────────────
SELECT
    CUSTOMER_SEGMENT,
    COUNT(*) AS CUSTOMERS,
    ROUND(AVG(OPEN_RATE), 4) AS AVG_OPEN_RATE,
    ROUND(AVG(CLICK_TO_OPEN_RATE), 4) AS AVG_CLICK_TO_OPEN_RATE,
    ROUND(AVG(EMAILS_RECEIVED_TOTAL), 0) AS AVG_EMAILS_RECEIVED
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
WHERE OPEN_RATE IS NOT NULL
GROUP BY CUSTOMER_SEGMENT
ORDER BY AVG_OPEN_RATE DESC;

-- ─────────────────────────────────────────────
-- VQR 9: In-Stock Products People Navigate To After Sold-Out
-- Question: "Which in-stock products do customers look at after viewing a sold-out item?"
-- ─────────────────────────────────────────────
SELECT
    f.SOLD_OUT_PRODUCT_TITLE,
    f.NEXT_PRODUCT_TITLE,
    f.NEXT_PRODUCT_INVENTORY_STATUS,
    f.NEXT_PRODUCT_PRICE,
    COUNT(*) AS TIMES_NAVIGATED
FROM MKC_CUSTOMER_360.MARTS.FCT_SOLD_OUT_NAVIGATION f
WHERE f.NEXT_PAGE_TYPE = 'product'
AND f.NEXT_PRODUCT_TITLE IS NOT NULL
AND f.NEXT_PRODUCT_INVENTORY_STATUS = 'in_stock'
GROUP BY f.SOLD_OUT_PRODUCT_TITLE, f.NEXT_PRODUCT_TITLE,
         f.NEXT_PRODUCT_INVENTORY_STATUS, f.NEXT_PRODUCT_PRICE
ORDER BY TIMES_NAVIGATED DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- VQR 10: Lost Revenue — Customers Who Viewed Sold-Out But Never Purchased
-- Question: "How many customers viewed sold-out products but never purchased?"
-- ─────────────────────────────────────────────
SELECT
    COUNT(*) AS CUSTOMERS,
    ROUND(AVG(SOLD_OUT_VIEWS), 1) AS AVG_SOLD_OUT_VIEWS,
    ROUND(AVG(TOTAL_SESSIONS), 1) AS AVG_SESSIONS
FROM MKC_CUSTOMER_360.MARTS.DIM_CUSTOMER_360
WHERE SOLD_OUT_VIEWS > 0
AND (LIFETIME_REVENUE IS NULL OR LIFETIME_REVENUE = 0);

-- ─────────────────────────────────────────────
-- VQR 11: Revenue by Product Category
-- Question: "What is total revenue by product category?"
-- ─────────────────────────────────────────────
SELECT
    p.VENDOR AS CATEGORY,
    COUNT(DISTINCT p.PRODUCT_ID) AS PRODUCTS,
    COUNT(DISTINCT ol.ORDER_ID) AS TOTAL_ORDERS,
    SUM(ol.QUANTITY) AS UNITS_SOLD,
    ROUND(SUM(ol.PRICE * ol.QUANTITY), 2) AS TOTAL_REVENUE
FROM MKC_CUSTOMER_360.STAGING.STG_SHOPIFY_PRODUCTS p
JOIN MKC_CUSTOMER_360.STAGING.STG_SHOPIFY_ORDER_LINES ol
    ON p.PRODUCT_ID = ol.PRODUCT_ID
GROUP BY p.VENDOR
ORDER BY TOTAL_REVENUE DESC;

-- ─────────────────────────────────────────────
-- VQR 12: Sold-Out vs In-Stock Product Counts for Knives
-- Question: "How many knives are sold out vs in stock?"
-- ─────────────────────────────────────────────
SELECT
    INVENTORY_STATUS,
    COUNT(*) AS PRODUCT_COUNT,
    ROUND(AVG(MIN_PRICE), 2) AS AVG_PRICE
FROM MKC_CUSTOMER_360.STAGING.STG_SHOPIFY_PRODUCTS
WHERE PRODUCT_TYPE = 'KNIVES'
GROUP BY INVENTORY_STATUS;
