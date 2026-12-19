import pytest

from sql_validator import SQLValidationError, validate_sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT order_id FROM orders",
        "WITH recent AS (SELECT order_id FROM ecommerce_db.orders) "
        "SELECT order_id FROM recent",
        "SELECT c.customer_id FROM customers c JOIN orders o "
        "ON c.customer_id = o.customer_id LIMIT 10",
        "SELECT category, SUM(quantity * unit_price) "
        "FROM order_items JOIN products USING (product_id) "
        "GROUP BY category LIMIT 100",
    ],
)
def test_accepts_read_only_queries(sql):
    assert "LIMIT" in validate_sql(sql).upper()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM orders;",
        "DROP TABLE customers;",
        "UPDATE products SET price = 0;",
        "INSERT INTO orders VALUES ('x');",
        "SELECT * FROM unauthorized_table;",
        "SELECT * FROM customers; DROP TABLE customers;",
        "SELECT * FROM other_db.orders;",
        "WITH orders AS (SELECT * FROM other_db.orders) SELECT * FROM orders;",
        "SELECT * FROM ecommerce_db.customers LIMIT 101;",
        "SELECT * FROM customers WHERE customer_id = 'x' INTO OUTFILE 'x';",
    ],
)
def test_rejects_unsafe_queries(sql):
    with pytest.raises(SQLValidationError):
        validate_sql(sql)


def test_adds_limit_when_missing():
    assert validate_sql("SELECT customer_id FROM customers").endswith("LIMIT 100")


def test_rejects_invalid_sql():
    with pytest.raises(SQLValidationError, match="Invalid SQL"):
        validate_sql("SELECT FROM")


def test_max_rows_cannot_raise_policy_ceiling():
    with pytest.raises(SQLValidationError):
        validate_sql("SELECT * FROM orders", max_rows=101)
