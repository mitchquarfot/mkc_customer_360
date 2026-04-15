-- ============================================================
-- MKC Customer 360 - Sample Queries for Demo
-- ============================================================
-- These queries demonstrate the power of the Customer 360 platform.
-- Run them in sequence during the demo to tell the MKC story.
-- ============================================================
-- CONFIG: Set these to match your environment before running.
-- Replace MY_DATABASE and MY_WAREHOUSE with your actual names.
-- ============================================================

USE DATABASE MY_DATABASE;   -- replace with your database name (default: MKC_CUSTOMER_360)
USE WAREHOUSE MY_WAREHOUSE; -- replace with your warehouse name

-- ─────────────────────────────────────────────
-- 1. Data Volume Overview - Show the scale
-- ─────────────────────────────────────────────
SELECT 'Shopify Customers' AS SOURCE, COUNT(*) AS ROWS FROM RAW_SHOPIFY.CUSTOMER
UNION ALL SELECT 'Shopify Orders', COUNT(*) FROM RAW_SHOPIFY."ORDER"
UNION ALL SELECT 'Shopify Order Lines', COUNT(*) FROM RAW_SHOPIFY.ORDER_LINE
UNION ALL SELECT 'Shopify Products (Real MKC Catalog)', COUNT(*) FROM RAW_SHOPIFY.PRODUCT
UNION ALL SELECT 'Klaviyo Profiles', COUNT(*) FROM RAW_KLAVIYO.PERSON
UNION ALL SELECT 'Klaviyo Events', COUNT(*) FROM RAW_KLAVIYO.EVENT
UNION ALL SELECT 'GTM Page Views', COUNT(*) FROM RAW_GTM.PAGE_VIEWS
UNION ALL SELECT 'GTM Ecommerce Events', COUNT(*) FROM RAW_GTM.ECOMMERCE_EVENTS
UNION ALL SELECT 'Customer 360 Unified Profiles', COUNT(*) FROM MARTS.DIM_CUSTOMER_360
UNION ALL SELECT 'Sold-Out Navigation Events', COUNT(*) FROM MARTS.FCT_SOLD_OUT_NAVIGATION
ORDER BY ROWS DESC;

-- ─────────────────────────────────────────────
-- 2. Platform Coverage - Identity Resolution
-- ─────────────────────────────────────────────
SELECT
    PLATFORM_COVERAGE,
    COUNT(*) AS CUSTOMER_COUNT,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LTV,
    ROUND(AVG(TOTAL_ORDERS), 1) AS AVG_ORDERS,
    ROUND(AVG(OPEN_RATE), 3) AS AVG_EMAIL_OPEN_RATE,
    ROUND(AVG(TOTAL_SESSIONS), 1) AS AVG_WEB_SESSIONS
FROM MARTS.DIM_CUSTOMER_360
GROUP BY PLATFORM_COVERAGE
ORDER BY CUSTOMER_COUNT DESC;

-- ─────────────────────────────────────────────
-- 3. Customer Segmentation by Value
-- ─────────────────────────────────────────────
SELECT
    CUSTOMER_SEGMENT,
    COUNT(*) AS CUSTOMERS,
    ROUND(SUM(LIFETIME_REVENUE), 2) AS TOTAL_REVENUE,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_REVENUE,
    ROUND(AVG(TOTAL_ORDERS), 1) AS AVG_ORDERS,
    ROUND(AVG(OPEN_RATE), 3) AS AVG_OPEN_RATE
FROM MARTS.DIM_CUSTOMER_360
GROUP BY CUSTOMER_SEGMENT
ORDER BY AVG_REVENUE DESC;

-- ─────────────────────────────────────────────
-- 4. THE KEY QUESTION: Where do people go after sold-out?
-- ─────────────────────────────────────────────
SELECT
    SOLD_OUT_PRODUCT_TITLE,
    COUNT(*) AS TIMES_VIEWED_SOLD_OUT,
    COUNT(DISTINCT CLIENT_ID) AS UNIQUE_VISITORS,
    COUNT(CASE WHEN NEXT_PAGE_TYPE = 'product' THEN 1 END) AS WENT_TO_ANOTHER_PRODUCT,
    COUNT(CASE WHEN NEXT_PAGE_TYPE = 'collection' THEN 1 END) AS WENT_TO_COLLECTION,
    COUNT(CASE WHEN NEXT_PAGE_TYPE = 'homepage' THEN 1 END) AS LEFT_TO_HOME,
    ROUND(AVG(SECONDS_TO_NEXT), 1) AS AVG_SECONDS_TO_LEAVE
FROM MARTS.FCT_SOLD_OUT_NAVIGATION
GROUP BY SOLD_OUT_PRODUCT_TITLE
ORDER BY TIMES_VIEWED_SOLD_OUT DESC
LIMIT 15;

-- ─────────────────────────────────────────────
-- 5. For a specific sold-out product, what did people look at next?
-- ─────────────────────────────────────────────
SELECT
    NEXT_PRODUCT_TITLE,
    NEXT_PRODUCT_INVENTORY_STATUS,
    NEXT_PRODUCT_PRICE,
    COUNT(*) AS NAVIGATION_COUNT,
    COUNT(DISTINCT CLIENT_ID) AS UNIQUE_VISITORS
FROM MARTS.FCT_SOLD_OUT_NAVIGATION
WHERE SOLD_OUT_PRODUCT_HANDLE = (
    SELECT SOLD_OUT_PRODUCT_HANDLE
    FROM MARTS.FCT_SOLD_OUT_NAVIGATION
    GROUP BY SOLD_OUT_PRODUCT_HANDLE
    ORDER BY COUNT(*) DESC LIMIT 1
)
AND NEXT_PAGE_TYPE = 'product'
AND NEXT_PRODUCT_TITLE IS NOT NULL
GROUP BY NEXT_PRODUCT_TITLE, NEXT_PRODUCT_INVENTORY_STATUS, NEXT_PRODUCT_PRICE
ORDER BY NAVIGATION_COUNT DESC
LIMIT 10;

-- ─────────────────────────────────────────────
-- 6. VIP Customer Deep Dive
-- ─────────────────────────────────────────────
SELECT
    EMAIL,
    FIRST_NAME || ' ' || LAST_NAME AS NAME,
    CITY || ', ' || STATE_NAME AS LOCATION,
    LIFETIME_REVENUE,
    TOTAL_ORDERS,
    AVG_ORDER_VALUE,
    OPEN_RATE,
    TOTAL_SESSIONS,
    SOLD_OUT_VIEWS,
    PURCHASE_RECENCY,
    PLATFORM_COVERAGE
FROM MARTS.DIM_CUSTOMER_360
WHERE CUSTOMER_SEGMENT = 'VIP'
ORDER BY LIFETIME_REVENUE DESC
LIMIT 20;

-- ─────────────────────────────────────────────
-- 7. Geographic Distribution (Mountain West focus)
-- ─────────────────────────────────────────────
SELECT
    STATE_NAME,
    STATE_CODE,
    COUNT(*) AS CUSTOMERS,
    ROUND(SUM(LIFETIME_REVENUE), 2) AS TOTAL_REVENUE,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LTV,
    ROUND(AVG(TOTAL_ORDERS), 1) AS AVG_ORDERS
FROM MARTS.DIM_CUSTOMER_360
WHERE STATE_NAME IS NOT NULL
GROUP BY STATE_NAME, STATE_CODE
ORDER BY CUSTOMERS DESC
LIMIT 15;

-- ─────────────────────────────────────────────
-- 8. Email Engagement by Klaviyo LTV Tier
-- ─────────────────────────────────────────────
SELECT
    KLAVIYO_LTV_TIER,
    COUNT(*) AS PROFILES,
    ROUND(AVG(OPEN_RATE), 3) AS AVG_OPEN_RATE,
    ROUND(AVG(CLICK_TO_OPEN_RATE), 3) AS AVG_CTOR,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_REVENUE,
    ROUND(AVG(TOTAL_SESSIONS), 1) AS AVG_SESSIONS
FROM MARTS.DIM_CUSTOMER_360
WHERE KLAVIYO_LTV_TIER IS NOT NULL
GROUP BY KLAVIYO_LTV_TIER
ORDER BY AVG_REVENUE DESC;

-- ─────────────────────────────────────────────
-- 9. Product Performance - Real MKC Products
-- ─────────────────────────────────────────────
SELECT
    p.PRODUCT_TITLE,
    p.VENDOR AS CATEGORY,
    p.INVENTORY_STATUS,
    p.MIN_PRICE,
    COUNT(DISTINCT ol.ORDER_ID) AS ORDERS,
    SUM(ol.QUANTITY) AS UNITS_SOLD,
    ROUND(SUM(ol.PRICE * ol.QUANTITY), 2) AS REVENUE
FROM STAGING.STG_SHOPIFY_PRODUCTS p
JOIN STAGING.STG_SHOPIFY_ORDER_LINES ol ON p.PRODUCT_ID = ol.PRODUCT_ID
GROUP BY p.PRODUCT_TITLE, p.VENDOR, p.INVENTORY_STATUS, p.MIN_PRICE
ORDER BY REVENUE DESC
LIMIT 20;

-- ─────────────────────────────────────────────
-- 10. Purchase Recency Distribution
-- ─────────────────────────────────────────────
SELECT
    PURCHASE_RECENCY,
    COUNT(*) AS CUSTOMERS,
    ROUND(AVG(LIFETIME_REVENUE), 2) AS AVG_LTV,
    ROUND(AVG(TOTAL_ORDERS), 1) AS AVG_ORDERS
FROM MARTS.DIM_CUSTOMER_360
GROUP BY PURCHASE_RECENCY
ORDER BY
    CASE PURCHASE_RECENCY
        WHEN 'Recent Buyer' THEN 1
        WHEN 'Active Buyer' THEN 2
        WHEN 'Lapsing' THEN 3
        WHEN 'Churned' THEN 4
        WHEN 'Never Purchased' THEN 5
    END;

-- ─────────────────────────────────────────────
-- 11. Dynamic Table Pipeline Health Check
-- ─────────────────────────────────────────────
SELECT name, scheduling_state, last_completed_refresh_state,
       refresh_mode, target_lag
FROM TABLE(INFORMATION_SCHEMA.DYNAMIC_TABLES())
ORDER BY name;

-- ─────────────────────────────────────────────
-- 12. Cross-sell Opportunity: Customers with sold-out views who haven't purchased
-- ─────────────────────────────────────────────
SELECT
    c.EMAIL,
    c.FIRST_NAME || ' ' || c.LAST_NAME AS NAME,
    c.SOLD_OUT_VIEWS,
    c.TOTAL_SESSIONS,
    c.LIFETIME_REVENUE,
    c.CUSTOMER_SEGMENT,
    c.KLAVIYO_LTV_TIER
FROM MARTS.DIM_CUSTOMER_360 c
WHERE c.SOLD_OUT_VIEWS > 0
  AND (c.LIFETIME_REVENUE IS NULL OR c.LIFETIME_REVENUE = 0)
ORDER BY c.SOLD_OUT_VIEWS DESC, c.TOTAL_SESSIONS DESC
LIMIT 20;
