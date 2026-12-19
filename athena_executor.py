
import os
import time
import boto3

from dotenv import load_dotenv
from botocore.exceptions import ClientError

from sql_validator import validate_sql, SQLValidationError


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv(override=True)

AWS_REGION = os.getenv(
    "AWS_DEFAULT_REGION",
    "ap-southeast-2"
)

DATABASE = os.getenv(
    "ATHENA_DATABASE",
    "ecommerce_db"
)

CATALOG = os.getenv(
    "ATHENA_CATALOG",
    "AwsDataCatalog"
)

WORKGROUP = os.getenv(
    "ATHENA_WORKGROUP",
    "primary"
)

OUTPUT_LOCATION = os.getenv(
    "ATHENA_OUTPUT_LOCATION"
)

POLL_INTERVAL = 2
QUERY_TIMEOUT = 120

MAX_RESULT_ROWS = 100


class AthenaQueryError(RuntimeError):
    """Raised when an Athena query fails, is cancelled, or exceeds its timeout."""


# --------------------------------------------------
# ATHENA CLIENT
# --------------------------------------------------

athena = boto3.client(
    "athena",
    region_name=AWS_REGION
)


# --------------------------------------------------
# WAIT FOR QUERY COMPLETION
# --------------------------------------------------

def wait_for_query(query_execution_id):

    start_time = time.time()

    while True:

        response = athena.get_query_execution(
            QueryExecutionId=query_execution_id
        )

        query_status = response[
            "QueryExecution"
        ]["Status"]

        state = query_status["State"]

        print("Query status:", state)

        # Query successful
        if state == "SUCCEEDED":
            return query_status

        # Query failed or cancelled
        if state in ("FAILED", "CANCELLED"):

            reason = query_status.get(
                "StateChangeReason",
                "Unknown error"
            )

            raise AthenaQueryError(
                f"Athena query {state}: {reason}"
            )

        # Timeout check
        if time.time() - start_time > QUERY_TIMEOUT:

            athena.stop_query_execution(
                QueryExecutionId=query_execution_id
            )

            raise AthenaQueryError(
                "Query timed out. Cancellation requested."
            )

        time.sleep(POLL_INTERVAL)


# --------------------------------------------------
# FETCH QUERY RESULTS
# --------------------------------------------------

def fetch_results(query_execution_id):

    results = []

    paginator = athena.get_paginator(
        "get_query_results"
    )

    for page in paginator.paginate(
        QueryExecutionId=query_execution_id,
        PaginationConfig={
            "MaxItems": MAX_RESULT_ROWS + 1,
            "PageSize": 100
        }
    ):

        rows = page["ResultSet"]["Rows"]

        for row in rows:

            values = [
                item.get("VarCharValue", "")
                for item in row.get("Data", [])
            ]

            results.append(values)

    return results


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

def display_results(results):

    if not results:
        print("\nNo results returned.")
        return

    headers = results[0]

    print("\nQUERY RESULTS")
    print("=" * 80)

    print(" | ".join(headers))

    print("-" * 80)

    for row in results[1:]:

        print(" | ".join(row))

    print("=" * 80)

    print(
        "Total result rows:",
        max(0, len(results) - 1)
    )


# --------------------------------------------------
# EXECUTE ATHENA QUERY
# --------------------------------------------------

def execute_query(sql, require_approval=True):

    # Step 1: Validate SQL
    try:

        validated_sql = validate_sql(sql)

    except SQLValidationError as error:

        raise ValueError(
            f"SQL validation failed: {error}"
        ) from error

    print("\nVALIDATED SQL")
    print("-" * 60)
    print(validated_sql)

    # Step 2: User approval
    if require_approval:

        approval = input(
            "\nDo you want to execute this query? (yes/no): "
        ).strip().lower()

        if approval != "yes":

            print("Query execution cancelled.")

            return []

    # Step 3: Check output location
    if not OUTPUT_LOCATION:

        raise AthenaQueryError(
            "ATHENA_OUTPUT_LOCATION is missing in .env"
        )

    # Step 4: Submit query
    try:

        print("\nSubmitting query to Amazon Athena...")

        response = athena.start_query_execution(

            QueryString=validated_sql,

            QueryExecutionContext={
                "Database": DATABASE,
                "Catalog": CATALOG
            },

            ResultConfiguration={
                "OutputLocation": OUTPUT_LOCATION
            },

            WorkGroup=WORKGROUP
        )

        query_execution_id = response[
            "QueryExecutionId"
        ]

        print("\nQuery submitted successfully.")

        print(
            "Query Execution ID:",
            query_execution_id
        )

    except ClientError as error:

        raise AthenaQueryError(
            f"Athena submission failed: {error}"
        ) from error

    # Step 5: Wait for completion
    print("\nWaiting for Athena query...")

    query_status = wait_for_query(
        query_execution_id
    )

    # Step 6: Fetch results
    print("\nFetching query results...")

    results = fetch_results(
        query_execution_id
    )

    # Step 7: Display results
    display_results(results)

    # Step 8: Return results
    return results


# --------------------------------------------------
# TESTING
# --------------------------------------------------

if __name__ == "__main__":

    sample_sql = """
        SELECT
            order_status,
            COUNT(*) AS total_orders,
            ROUND(SUM(total_amount), 2) AS total_sales
        FROM ecommerce_db.orders
        GROUP BY order_status
        ORDER BY total_sales DESC
    """

    try:

        results = execute_query(
            sample_sql,
            require_approval=True
        )

        print("\nAthena execution completed.")

    except Exception as error:

        print("\nERROR:", error)
