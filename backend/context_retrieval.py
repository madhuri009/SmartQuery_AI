import json
from pathlib import Path
from typing import Any


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "config" / "schema.json"

TABLE_KEYWORDS = {
    "customers": {
        "customer",
        "customers",
        "city",
        "cities",
        "segment",
        "signup",
        "customer name",
    },
    "products": {"product", "products", "category", "categories"},
    "orders": {
        "order",
        "orders",
        "sales",
        "monthly",
        "month",
        "payment",
        "status",
        "delivered",
        "shipped",
        "processing",
        "cancelled",
        "canceled",
        "average order value",
        "aov",
        "revenue",
        "quantity",
        "units",
    },
    "order_items": {
        "item",
        "items",
        "quantity",
        "units",
        "revenue",
        "top products",
        "product revenue",
    },
}

QUESTION_TABLES = {
    "monthly sales": {"orders", "order_items", "products"},
    "top products": {"orders", "order_items", "products"},
    "customer analysis": {"customers", "orders"},
    "payment analysis": {"orders"},
    "city-wise sales": {"customers", "orders"},
}


def load_schema() -> dict[str, Any]:
    with SCHEMA_PATH.open(encoding="utf-8") as schema_file:
        return json.load(schema_file)


def retrieve_context(question: str) -> dict[str, Any]:
    """Return only the tables and definitions relevant to a question."""
    schema = load_schema()
    normalized = question.casefold()
    selected = set()

    for phrase, tables in QUESTION_TABLES.items():
        if phrase in normalized:
            selected.update(tables)

    for table_name, keywords in TABLE_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            selected.add(table_name)

    # Unknown questions need the full schema so the model can still form a
    # grounded query; known question patterns use a narrower context.
    if not selected:
        selected = set(schema["tables"])

    return {
        "database": schema["database"],
        "tables": {
            name: schema["tables"][name]
            for name in schema["tables"]
            if name in selected
        },
        "relationships": [
            relationship
            for relationship in schema["relationships"]
            if relationship["tables"][0] in selected
            and relationship["tables"][1] in selected
        ],
        "business_definitions": schema["business_definitions"],
    }
