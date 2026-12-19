
import os

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATABASE = "ecommerce_db"
CATALOG = "AwsDataCatalog"

ALLOWED_TABLES = {
    "customers",
    "products",
    "orders",
    "order_items"
}

MAX_ROWS = 100


# --------------------------------------------------
# CUSTOM VALIDATION ERROR
# --------------------------------------------------

class SQLValidationError(ValueError):
    """Raised when SQL violates the read-only query policy."""


# --------------------------------------------------
# FORBIDDEN SQL OPERATIONS
# --------------------------------------------------

def _forbidden_expression_types() -> tuple[type, ...]:

    names = (
        "Alter",
        "Command",
        "Copy",
        "Create",
        "Delete",
        "Drop",
        "Insert",
        "Into",
        "Lock",
        "Merge",
        "Set",
        "Transaction",
        "TruncateTable",
        "Update",
    )

    return tuple(
        expression_type
        for expression_type in (
            getattr(exp, name, None) for name in names
        )
        if isinstance(expression_type, type)
    )


# --------------------------------------------------
# IDENTIFY CTE NAMES
# --------------------------------------------------

def _cte_names(expression: exp.Expression) -> set[str]:

    return {
        cte.alias_or_name.casefold()
        for cte in expression.find_all(exp.CTE)
        if cte.alias_or_name
    }


# --------------------------------------------------
# VALIDATE TABLE REFERENCES
# --------------------------------------------------

def _validate_tables(expression: exp.Expression) -> None:

    cte_names = _cte_names(expression)

    for table in expression.find_all(exp.Table):

        name = table.name.casefold()

        # Allow references to CTEs
        if name in cte_names and not table.db and not table.catalog:
            continue

        database = table.db.casefold() if table.db else ""
        catalog = table.catalog.casefold() if table.catalog else ""

        if database and database != DATABASE.casefold():
            raise SQLValidationError(
                f"Unauthorized database '{table.db}'. "
                f"Only {DATABASE} is allowed."
            )

        if catalog and catalog != CATALOG.casefold():
            raise SQLValidationError(
                f"Unauthorized catalog '{table.catalog}'. "
                f"Only {CATALOG} is allowed."
            )

        if name not in ALLOWED_TABLES:
            raise SQLValidationError(
                f"Unauthorized table '{table.name}'."
            )


# --------------------------------------------------
# VALIDATE OUTER LIMIT
# --------------------------------------------------

def _outer_limit(
    expression: exp.Expression,
    max_rows: int
) -> exp.Expression | None:

    limit = expression.args.get("limit")

    if limit is None:
        return None

    value = limit.args.get("expression")

    if not isinstance(value, exp.Literal) or not value.is_int:
        raise SQLValidationError(
            "LIMIT must be a non-negative integer literal."
        )

    try:
        row_count = int(value.this)

    except (TypeError, ValueError) as exc:
        raise SQLValidationError(
            "LIMIT must be a non-negative integer literal."
        ) from exc

    if row_count < 0:
        raise SQLValidationError("LIMIT cannot be negative.")

    if row_count > max_rows:
        raise SQLValidationError(
            f"LIMIT cannot exceed {max_rows}."
        )

    return value


# --------------------------------------------------
# MAIN SQL VALIDATION FUNCTION
# --------------------------------------------------

def validate_sql(
    sql: str,
    max_rows: int | None = None
) -> str:

    """
    Validate a single read-only Athena SQL query.

    Checks:
    1. SQL must not be empty.
    2. Only one statement is allowed.
    3. Only SELECT or UNION queries are allowed.
    4. Forbidden operations are rejected.
    5. Only approved tables and database are allowed.
    6. LIMIT cannot exceed the configured maximum.
    7. LIMIT is automatically added when missing.

    Returns:
        Validated Athena SQL query.

    Raises:
        SQLValidationError: If validation fails.
    """

    # Check empty input
    if not isinstance(sql, str) or not sql.strip():
        raise SQLValidationError(
            "SQL query must not be empty."
        )

    # Load default row limit
    if max_rows is None:

        try:
            max_rows = int(
                os.getenv("MAX_ROWS", str(MAX_ROWS))
            )

        except ValueError as exc:
            raise SQLValidationError(
                "MAX_ROWS must be an integer."
            ) from exc

    # Validate row limit type
    if not isinstance(max_rows, int) or isinstance(max_rows, bool):
        raise SQLValidationError(
            "MAX_ROWS must be an integer."
        )

    # Validate row limit range
    if max_rows < 1 or max_rows > MAX_ROWS:
        raise SQLValidationError(
            f"MAX_ROWS must be between 1 and {MAX_ROWS}."
        )

    # Parse SQL using Athena dialect
    try:
        statements = sqlglot.parse(
            sql,
            read="athena"
        )

    except ParseError as exc:
        raise SQLValidationError(
            f"Invalid SQL: {exc}"
        ) from exc

    # Only one statement
    if len(statements) != 1 or statements[0] is None:
        raise SQLValidationError(
            "Exactly one SQL statement is allowed."
        )

    expression = statements[0]

    # Only SELECT and UNION
    if not isinstance(expression, (exp.Select, exp.Union)):
        raise SQLValidationError(
            "Only SELECT queries, optionally using WITH, are allowed."
        )

    # Reject forbidden expressions
    forbidden_types = _forbidden_expression_types()

    if forbidden_types and any(
        expression.find_all(*forbidden_types)
    ):
        raise SQLValidationError(
            "Query contains a forbidden or state-changing operation."
        )

    # Validate all table references
    _validate_tables(expression)

    # Check outer LIMIT
    limit_value = _outer_limit(
        expression,
        max_rows
    )

    # Add LIMIT when missing
    if limit_value is None:
        expression = expression.limit(
            max_rows,
            copy=False
        )

    # Return formatted Athena SQL
    return expression.sql(
        dialect="athena"
    )


# --------------------------------------------------
# TESTING
# --------------------------------------------------

if __name__ == "__main__":

    test_queries = [

        # Test 1: Valid SELECT
        "SELECT * FROM ecommerce_db.customers LIMIT 10",

        # Test 2: SELECT without LIMIT
        "SELECT * FROM ecommerce_db.orders",

        # Test 3: Forbidden DELETE
        "DELETE FROM ecommerce_db.orders",

        # Test 4: Unauthorized table
        "SELECT * FROM ecommerce_db.salary",

        # Test 5: Unauthorized database
        "SELECT * FROM otherdb.orders",

        # Test 6: LIMIT above maximum
        "SELECT * FROM ecommerce_db.products LIMIT 500",

        # Test 7: Valid aggregation
        """
        SELECT city, COUNT(*) AS total_customers
        FROM ecommerce_db.customers
        GROUP BY city
        LIMIT 10
        """
    ]

    print("=" * 60)
    print("SMARTQUERY AI - SQL VALIDATOR TEST")
    print("=" * 60)

    for index, query in enumerate(test_queries, start=1):

        print(f"\nTEST CASE {index}")
        print("-" * 60)

        print("Original SQL:")
        print(query.strip())

        try:

            validated_sql = validate_sql(query)

            print("\nSTATUS: APPROVED")
            print("Validated SQL:")
            print(validated_sql)

        except SQLValidationError as error:

            print("\nSTATUS: REJECTED")
            print("Reason:", error)

    print("\n" + "=" * 60)
    print("SQL VALIDATOR TESTING COMPLETED")
    print("=" * 60)
