CREATE DATABASE IF NOT EXISTS ecommerce_db;

-- Upload each headered CSV to its matching S3 prefix before querying the table.
-- These tables use comma-delimited, unquoted CSV fields. Dates are declared
-- DATE as specified; keep source dates in ISO-8601 yyyy-MM-dd format.
CREATE EXTERNAL TABLE IF NOT EXISTS ecommerce_db.customers (
    customer_id STRING,
    customer_name STRING,
    city STRING,
    signup_date DATE,
    customer_segment STRING
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://smartquery-ecommerce/data/customers/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS ecommerce_db.products (
    product_id STRING,
    product_name STRING,
    category STRING,
    price DECIMAL(10,2)
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://smartquery-ecommerce/data/products/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS ecommerce_db.orders (
    order_id STRING,
    customer_id STRING,
    order_date DATE,
    order_status STRING,
    payment_method STRING,
    total_amount DECIMAL(10,2)
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://smartquery-ecommerce/data/orders/'
TBLPROPERTIES ('skip.header.line.count' = '1');

CREATE EXTERNAL TABLE IF NOT EXISTS ecommerce_db.order_items (
    order_item_id STRING,
    order_id STRING,
    product_id STRING,
    quantity INT,
    unit_price DECIMAL(10,2)
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://smartquery-ecommerce/data/order_items/'
TBLPROPERTIES ('skip.header.line.count' = '1');

-- Run separately after table creation to verify each S3 location is readable.
SELECT COUNT(*) AS customer_rows FROM ecommerce_db.customers;
SELECT COUNT(*) AS product_rows FROM ecommerce_db.products;
SELECT COUNT(*) AS order_rows FROM ecommerce_db.orders;
SELECT COUNT(*) AS order_item_rows FROM ecommerce_db.order_items;
