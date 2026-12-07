-- Normalized schema (3NF) for Merithi
CREATE DATABASE IF NOT EXISTS merithi_db;
USE merithi_db;

DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS restaurants;
DROP TABLE IF EXISTS delivery_partners;

CREATE TABLE customers (
    customer_id      VARCHAR(20) PRIMARY KEY
);

CREATE TABLE restaurants (
    restaurant_id      VARCHAR(20) PRIMARY KEY,
    restaurant_name    VARCHAR(120),
    cuisine_type       VARCHAR(40),
    restaurant_rating  DECIMAL(3,2)
);

CREATE TABLE delivery_partners (
    delivery_partner_id VARCHAR(20) PRIMARY KEY
);

CREATE TABLE orders (
    order_id             VARCHAR(20) PRIMARY KEY,
    customer_id          VARCHAR(20) NOT NULL,
    restaurant_id        VARCHAR(20) NOT NULL,
    delivery_partner_id  VARCHAR(20),
    customer_age         TINYINT UNSIGNED,
    customer_gender      ENUM('Male','Female','Other'),
    city                 VARCHAR(60),
    area                 VARCHAR(80),
    order_date           DATE,
    order_time           TIME,
    order_hour           TINYINT,
    order_month          CHAR(7),
    order_day            ENUM('Weekday','Weekend'),
    peak_hour            BOOLEAN,
    delivery_time_min    SMALLINT,
    distance_km          DECIMAL(6,2),
    order_value          DECIMAL(10,2),
    discount_applied     DECIMAL(10,2),
    discount_pct         DECIMAL(6,2),
    final_amount         DECIMAL(10,2),
    payment_mode         VARCHAR(20),
    order_status         ENUM('Delivered','Cancelled'),
    cancellation_reason  VARCHAR(60),
    delivery_rating      TINYINT NULL,
    profit_margin        DECIMAL(6,2),
    profit_amount        DECIMAL(10,2),
    age_group            VARCHAR(10),
    delivery_performance VARCHAR(10),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (restaurant_id) REFERENCES restaurants(restaurant_id),
    FOREIGN KEY (delivery_partner_id) REFERENCES delivery_partners(delivery_partner_id),
    INDEX idx_city (city), INDEX idx_date (order_date), INDEX idx_status (order_status)
);

-- Flat view for Power BI / Streamlit
CREATE OR REPLACE VIEW vw_orders_flat AS
SELECT o.*,
       r.restaurant_name, r.cuisine_type, r.restaurant_rating
FROM orders o
JOIN restaurants r ON r.restaurant_id = o.restaurant_id;
