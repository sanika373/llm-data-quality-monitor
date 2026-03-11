-- seed_sample_db.sql
-- Creates a demo 'orders' table with intentionally messy data
-- so you can test the DQ monitor without connecting to a real DB.
--
-- Run: psql -U postgres -f sample_data/seed_sample_db.sql

DROP DATABASE IF EXISTS dq_demo;
CREATE DATABASE dq_demo;
\c dq_demo;

CREATE TABLE public.orders (
    order_id        SERIAL PRIMARY KEY,
    customer_id     INT,
    customer_email  VARCHAR(255),
    order_date      DATE,
    ship_date       DATE,
    status          VARCHAR(50),
    unit_price      NUMERIC(10,2),
    quantity        INT,
    discount_pct    NUMERIC(5,2),
    total_amount    NUMERIC(10,2),
    region          VARCHAR(50)
);

-- Insert clean records
INSERT INTO public.orders
    (customer_id, customer_email, order_date, ship_date, status, unit_price, quantity, discount_pct, total_amount, region)
SELECT
    (random()*1000)::INT,
    'user' || gs || '@example.com',
    CURRENT_DATE - (random()*365)::INT,
    CURRENT_DATE - (random()*300)::INT,
    (ARRAY['pending','shipped','delivered','cancelled'])[ceil(random()*4)::INT],
    round((random()*200 + 5)::NUMERIC, 2),
    (random()*10 + 1)::INT,
    round((random()*20)::NUMERIC, 2),
    round((random()*500 + 10)::NUMERIC, 2),
    (ARRAY['North','South','East','West'])[ceil(random()*4)::INT]
FROM generate_series(1, 950) AS gs;

-- Inject DQ problems (so the monitor finds real failures):

-- 1. Null customer_ids
UPDATE orders SET customer_id = NULL WHERE order_id IN (1,2,3,4,5);

-- 2. Invalid emails (no @ sign)
UPDATE orders SET customer_email = 'bademail.com' WHERE order_id IN (10,11,12);

-- 3. Negative prices (data entry error)
UPDATE orders SET unit_price = -15.00 WHERE order_id IN (20,21,22);

-- 4. Ship date before order date (impossible)
UPDATE orders SET ship_date = order_date - 5 WHERE order_id IN (30,31);

-- 5. Invalid status
UPDATE orders SET status = 'unknown_status' WHERE order_id IN (40,41);

-- 6. Discount > 100% (impossible)
UPDATE orders SET discount_pct = 150 WHERE order_id IN (50);

-- 7. Future order dates
UPDATE orders SET order_date = CURRENT_DATE + 30 WHERE order_id IN (60,61,62);

SELECT 'Seeded ' || COUNT(*) || ' orders' AS result FROM orders;
