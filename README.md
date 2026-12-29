Demo video:
https://drive.google.com/file/d/1aEjk84dYsT440AVhslngHW3yMQyvW-Ga/view?usp=sharing

# SmartQuery AI

SmartQuery AI is a Streamlit analytics assistant for asking natural-language  
questions about synthetic e-commerce data stored in Amazon S3 and queried with
Amazon Athena. Groq generates SQL, SQLGlot validates it, and the user explicitly
reviews, validates, and executes each query.

## Problem and objectives

Analysts often need to know the schema, business definitions, and SQL syntax
before exploring data. This project provides a small, auditable workflow that
turns a natural-language question into a bounded, read-only Athena query, then
shows results and a grounded explanation.

## Architecture and workflow

```text
Streamlit question
  -> keyword-based schema retrieval (config/schema.json)
  -> Groq SQL generation (no AWS credentials sent)
  -> SQLGlot parsing and policy validation
  -> user review and explicit execution action
  -> Boto3 / Amazon Athena
  -> Pandas results, chart, CSV export, and grounded summary
```

SQL generation, validation, and execution are separate actions. The validator
accepts one SELECT/WITH-SELECT statement, restricts database and tables, and
adds or enforces a 100-row outer limit. Athena is not called until the user
clicks **Execute Approved Query**. Queries exceeding the configured timeout are
stopped.

## Technology and AWS services

- Python 3.10+, Streamlit, Pandas, Boto3, Pytest, and Python logging
- Groq API using the configurable `openai/gpt-oss-20b` model
- SQLGlot for Athena SQL parsing and validation
- Amazon S3 for CSV files and Athena query output
- Amazon Athena for interactive SQL
- AWS IAM for least-privilege access
- Amazon CloudWatch for AWS-side monitoring when configured

This project does not use Bedrock, Glue ETL, Glue Crawlers, Lambda, Redshift,
embeddings, or a vector database. CloudWatch integration is not configured by
the application; Athena and S3 monitoring can be enabled in AWS separately.

## Data model

| Table | Columns |
|---|---|
| `customers` | `customer_id` STRING (PK), `customer_name` STRING, `city` STRING, `signup_date` DATE, `customer_segment` STRING |
| `products` | `product_id` STRING (PK), `product_name` STRING, `category` STRING, `price` DECIMAL(10,2) |
| `orders` | `order_id` STRING (PK), `customer_id` STRING (FK), `order_date` DATE, `order_status` STRING, `payment_method` STRING, `total_amount` DECIMAL(10,2) |
| `order_items` | `order_item_id` STRING (PK), `order_id` STRING (FK), `product_id` STRING (FK), `quantity` INT, `unit_price` DECIMAL(10,2) |

Relationships:

- `customers.customer_id = orders.customer_id`
- `orders.order_id = order_items.order_id`
- `products.product_id = order_items.product_id`

Business definitions are stored in [config/schema.json](config/schema.json).
Order value is `orders.total_amount`; item/product/category revenue is based on
`order_items.quantity * order_items.unit_price`, not `products.price`.
Cancelled orders are excluded from sales and revenue metrics unless explicitly
requested; they are retained for order-status analysis.

## S3 and Athena setup

Use the required AWS region `ap-south-2` and bucket `smartquery-ecommerce`.
Upload the headered CSVs to:

```text
s3://smartquery-ecommerce/data/customers/customers.csv
s3://smartquery-ecommerce/data/products/products.csv
s3://smartquery-ecommerce/data/orders/orders.csv
s3://smartquery-ecommerce/data/order_items/order_items.csv
```

Keep Athena output separate from source data:

```text
s3://smartquery-ecommerce/query-results/
```

In the Athena query editor, run the database/table DDL statements from
[sql/create_tables.sql](sql/create_tables.sql) individually to create the
database and four external tables. The file also contains four row-count
validation queries; run those individually after creation and upload. CSV headers
are skipped using `skip.header.line.count`. The DDL uses Hive's comma-delimited
SerDe so the declared DATE types are parsed by Athena; dates must be ISO
`yyyy-MM-dd`. The expected synthetic CSVs use unquoted fields with no embedded
commas or newlines. If your source uses quoted fields or embedded commas, convert
those fields to a compatible plain CSV format before upload.

Some existing Athena catalogs may expose CSV date columns as `VARCHAR`. In that
case, date functions must cast explicitly, for example
`date_trunc('month', CAST(orders.order_date AS DATE))`. The SQL-generation
prompt now requests this cast so monthly queries work with string-backed dates.

## IAM and cost controls

Use a dedicated IAM role/profile, not account credentials. Scope permissions to:

- Athena query execution and status/result retrieval in the intended workgroup.
- Read access only to the four `smartquery-ecommerce/data/*/` prefixes.
- Write/read access only to `smartquery-ecommerce/query-results/` as required by
  Athena, plus the required Athena/S3 metadata permissions.
- The required AWS Glue Data Catalog read actions for Athena metadata; no
  crawler or ETL permissions are needed.

Do not grant unrestricted S3 access or administrative permissions. Configure
the Athena workgroup with an enforced output location and a per-query data
scanned cutoff. The app uses `ATHENA_WORKGROUP`, the configured output S3 URI,
and a default 90-second timeout. Set S3 lifecycle rules for query output if
appropriate. Athena charges for scanned data, so keep data partitioning and
query scope in mind as the dataset grows.

For monitoring, enable Athena query metrics/logging and S3 data events or
CloudTrail as required by your account. CloudWatch dashboards/alarms must be
created in AWS; this application only writes local operational logs under
`logs/` and does not claim CloudWatch is active.

## Groq configuration

Create a Groq API key in the approved account. The application sends the user
question and only retrieved schema/business context to Groq for SQL generation.
AWS credentials are never included in the prompt. Result explanations receive
a bounded sample with customer names and direct identifier columns omitted.
Review your institution's data and API approval requirements before use.

Copy `.env.example` to `.env`, then set the API key. `.env` is ignored by Git:

```cmd
copy .env.example .env
notepad .env
```

`GROQ_MODEL`, `AWS_REGION`, `AWS_PROFILE`, `ATHENA_DATABASE`,
`ATHENA_WORKGROUP`, `ATHENA_OUTPUT`, `ATHENA_TIMEOUT_SECONDS`, and `MAX_ROWS`
can be adjusted in `.env`. The enforced SQL row limit remains capped at 100.

Configure local AWS access using an AWS CLI profile or an IAM role. For a CLI
profile, configure the AWS CLI separately and set `AWS_PROFILE` in `.env`.
The app does not collect or store AWS credentials.

## Windows setup and run

From the project directory in Command Prompt:

```cmd
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
notepad .env
python -m pytest -q
streamlit run app.py
```

Before running, complete the AWS S3 upload and Athena table setup above, and
ensure the chosen AWS identity can execute Athena queries.

## Tests and expected behavior

Run `python -m pytest -q`. Tests cover safe SELECT and CTE queries, automatic
LIMIT insertion, the maximum row cap, invalid SQL, unauthorized tables and
databases, multiple statements, DML/DDL rejection, and prompt/context rules.
The negative SQL cases must raise `SQLValidationError` before Athena execution.
Tests do not call Groq or AWS.

## Security controls and limitations

- SQL is parsed as Athena dialect and rejected unless it is one read-only query.
- Only `ecommerce_db` and the four declared tables are permitted.
- The outer result limit is added or capped at 100; configured `MAX_ROWS` cannot
  raise this policy maximum.
- User approval is required before execution; the query is revalidated at the
  execution boundary.
- Credentials are resolved through the standard AWS credential chain and are
  not hardcoded or sent to Groq.
- Logs redact common email/phone patterns and do not log query result rows or
  credentials.
- This is a demonstration app. SQL policy and IAM controls should be reviewed
  before production; use an enforced Athena workgroup and least-privilege IAM.
- Keyword retrieval is intentionally simple. It is not a semantic search system.
- Athena CSV SerDe/date parsing depends on the actual CSV formatting; verify
  tables with the included row-count queries and sample data before demos.

Potential future enhancements include user authentication, stronger audit
controls, curated metric definitions, richer chart selection, and partitioned
datasets.
#   S m a r t Q u e r y _ A I 
 
 #   S m a r t Q u e r y _ A I 
 
 
