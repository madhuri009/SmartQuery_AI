from typing import Any

import pandas as pd

from backend.llm import LLMError, generate_insights


IDENTIFIER_COLUMNS = {
    "customer_id",
    "customer_name",
    "order_id",
    "order_item_id",
    "product_id",
}


def _result_summary(dataframe: pd.DataFrame, max_rows: int = 20) -> dict[str, Any]:
    """Prepare a bounded summary while omitting direct customer identifiers."""
    safe_columns = [
        column
        for column in dataframe.columns
        if column.casefold() not in IDENTIFIER_COLUMNS
    ]
    safe = dataframe[safe_columns].head(max_rows)
    return {
        "columns": safe.columns.tolist(),
        "row_count_returned": int(len(dataframe)),
        "sample_rows": safe.astype(object).where(pd.notna(safe), None).to_dict(
            orient="records"
        ),
    }


def summarize_results(dataframe: pd.DataFrame, question: str = "") -> str:
    if dataframe.empty:
        return "The query returned no rows, so there are no findings to summarize."
    try:
        return generate_insights(question, _result_summary(dataframe))
    except LLMError:
        raise
