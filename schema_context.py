
DATABASE_SCHEMA = """
Database: ecommerce_db

Table: customers
- customer_id STRING
- customer_name STRING
- city STRING
- signup_date STRING
- customer_segment STRING

Table: products
- product_id STRING
- product_name STRING
- category STRING
- price DECIMAL(10,2)

Table: orders
- order_id STRING
- customer_id STRING
- order_date STRING
- order_status STRING
- payment_method STRING
- total_amount DECIMAL(10,2)

Table: order_items
- order_item_id STRING
- order_id STRING
- product_id STRING
- quantity INT
- unit_price DECIMAL(10,2)

Relationships:
- orders.customer_id = customers.customer_id
- order_items.order_id = orders.order_id
- order_items.product_id = products.product_id

Business rules:
- Order Value = orders.total_amount
- Average Order Value = AVG(orders.total_amount)
- Item Revenue = quantity * unit_price
- Exclude cancelled orders from sales calculations
  unless the user specifically asks about order statuses.
- Use order_items.unit_price for item revenue.
- Use products.price only for product price.
"""
