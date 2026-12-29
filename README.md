# SmartQuery AI – Natural Language to SQL Analytics Assistant

**SmartQuery AI** is an AI-powered analytics assistant built with Streamlit that enables users to query synthetic e-commerce data using natural-language questions. It converts user questions into SQL queries using Groq, validates them with SQLGlot, and executes approved queries against Amazon Athena.

The application provides an interactive and auditable workflow in which users can review, validate, and explicitly approve SQL queries before execution. Query results are presented through Pandas dataframes, visualizations, downloadable CSV files, and AI-generated explanations grounded in the returned data.

## Demo

**Project Demo Video:** [Watch SmartQuery AI Demo](https://drive.google.com/file/d/1aEjk84dYsT440AVhslngHW3yMQyvW-Ga/view?usp=sharing)

## Problem Statement

Traditional data analytics requires users to understand database schemas, business definitions, table relationships, and SQL syntax before retrieving meaningful information.

This creates challenges for business analysts and non-technical users who need quick access to business insights.

SmartQuery AI addresses this problem by providing a natural-language interface that simplifies database exploration while maintaining SQL transparency, validation, and execution control.

## Project Objectives

- Enable users to interact with e-commerce data using natural-language questions.
- Automatically generate Athena-compatible SQL queries using an LLM.
- Retrieve relevant schema information and business definitions before SQL generation.
- Validate generated SQL queries to prevent unauthorized or unsafe operations.
- Require explicit user approval before executing queries.
- Display query results through tables, charts, and CSV exports.
- Generate explanations based on actual query results.
- Implement security and cost controls for AWS resource usage.

## System Architecture

```text
                 USER
                   |
                   v
       Natural Language Question
                   |
                   v
          Streamlit Application
                   |
                   v
       Schema and Context Retrieval
          (config/schema.json)
                   |
                   v
          Groq LLM Integration
              SQL Generation
                   |
                   v
          SQLGlot Validation
       (Read-only Query Enforcement)
                   |
                   v
           User SQL Review
                   |
                   v
        Explicit User Approval
                   |
                   v
          Amazon Athena
                   |
                   v
          Amazon S3 Data
                   |
                   v
          Pandas Processing
                   |
          +--------+---------+
          |        |         |
          v        v         v
        Results  Charts   CSV Export
                   |
                   v
          Grounded AI Summary
```

## Application Workflow

1. **Natural-language input:** The user enters a business question through the Streamlit interface.

2. **Schema retrieval:** The application retrieves relevant table definitions, column information, relationships, and business rules from `config/schema.json` using keyword-based matching.

3. **SQL generation:** The retrieved context and user question are sent to the Groq API, which generates an Athena-compatible SQL query.

4. **SQL validation:** SQLGlot parses and validates the generated query using the Athena SQL dialect.

5. **Query review:** The generated SQL is displayed to the user for inspection and approval.

6. **Query execution:** Athena execution starts only after the user clicks **Execute Approved Query**. The query is revalidated at the execution boundary.

7. **Result processing:** Query results are retrieved using Boto3 and processed using Pandas.

8. **Data visualization:** Results are displayed as interactive data tables and charts, with an option to download the output as a CSV file.

9. **AI-generated explanation:** Groq generates a concise explanation using a bounded sample of the returned results.

SQL generation, validation, and execution are separate operations. The application does not automatically execute generated SQL.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core application development |
| Streamlit | Interactive user interface |
| Groq API | Natural-language-to-SQL generation |
| GPT-OSS-20B | Configurable LLM model |
| SQLGlot | SQL parsing and security validation |
| Amazon Athena | Serverless SQL query execution |
| Amazon S3 | E-commerce dataset storage and query output |
| Boto3 | AWS service integration |
| Pandas | Data processing and result handling |
| Pytest | Automated testing |
| Python Logging | Application-level operational logging |
| AWS IAM | Access control and permissions |

**Note:** The application does not use Amazon Bedrock, AWS Glue ETL, Glue Crawlers, Lambda, Amazon Redshift, embeddings, or vector databases. CloudWatch integration is not implemented in the application.

## Database Design

The project uses a synthetic e-commerce dataset containing four relational tables.

### 1. Customers

| Column | Data Type | Description |
|---|---|---|
| customer_id | STRING (PK) | Unique customer identifier |
| customer_name | STRING | Customer name |
| city | STRING | Customer location |
| signup_date | DATE | Customer registration date |
| customer_segment | STRING | Customer classification |

### 2. Products

| Column | Data Type | Description |
|---|---|---|
| product_id | STRING (PK) | Unique product identifier |
| product_name | STRING | Product name |
| category | STRING | Product category |
| price | DECIMAL(10,2) | Product price |

### 3. Orders

| Column | Data Type | Description |
|---|---|---|
| order_id | STRING (PK) | Unique order identifier |
| customer_id | STRING (FK) | Customer reference |
| order_date | DATE | Date of order |
| order_status | STRING | Order status |
| payment_method | STRING | Payment method |
| total_amount | DECIMAL(10,2) | Total order value |

### 4. Order Items

| Column | Data Type | Description |
|---|---|---|
| order_item_id | STRING (PK) | Unique order item identifier |
| order_id | STRING (FK) | Order reference |
| product_id | STRING (FK) | Product reference |
| quantity | INT | Number of units purchased |
| unit_price | DECIMAL(10,2) | Price per unit at purchase |

### Table Relationships

- `customers.customer_id = orders.customer_id`
- `orders.order_id = order_items.order_id`
- `products.product_id = order_items.product_id`

### Business Logic

Business definitions are maintained in `config/schema.json` to ensure consistent SQL generation and result interpretation.

- Order value is calculated using `orders.total_amount`.
- Product, item, and category revenue is calculated using `order_items.quantity * order_items.unit_price`.
- `products.price` represents the current product price and is not used as the historical item revenue source.
- Cancelled orders are excluded from sales and revenue calculations unless explicitly requested.
- Cancelled orders remain available for order-status analysis.

## AWS Infrastructure and Configuration

### AWS Region

`ap-south-2`

### S3 Bucket

`smartquery-ecommerce`

### Dataset Storage Structure

Upload the four CSV files to the following S3 locations:

```text
s3://smartquery-ecommerce/
│
├── data/
│   ├── customers/
│   │   └── customers.csv
│   │
│   ├── products/
│   │   └── products.csv
│   │
│   ├── orders/
│   │   └── orders.csv
│   │
│   └── order_items/
│       └── order_items.csv
│
└── query-results/
```

The `data/` directory stores source datasets, while `query-results/` stores Amazon Athena query output.

### Athena Database and Tables

Create the database and four external tables using the SQL statements provided in:

`sql/create_tables.sql`

Execute the database and table creation statements individually through the Amazon Athena query editor.

After creating the tables and uploading the datasets, execute the included row-count validation queries to verify successful data loading.

**CSV requirements:**

- CSV files must contain headers.
- Athena uses `skip.header.line.count = 1`.
- Dates must follow the ISO `yyyy-MM-dd` format.
- The configured CSV SerDe expects compatible comma-delimited input without embedded commas or newlines in unquoted fields.

If Athena exposes date columns as `VARCHAR`, use explicit date conversion:

```sql
CAST(orders.order_date AS DATE)
```

For monthly aggregations, an example is:

```sql
date_trunc(
    'month',
    CAST(orders.order_date AS DATE)
)
```

## Security and Cost Management

Security and controlled execution are important aspects of SmartQuery AI.

### SQL Validation

- SQLGlot parses queries using the Athena dialect.
- Only a single `SELECT` or `WITH`-based SELECT statement is accepted.
- DML and DDL statements are rejected.
- Multiple SQL statements are rejected.
- Only the configured database `ecommerce_db` and four approved tables are permitted.
- The application adds or enforces an outer query limit of 100 rows.
- The configured `MAX_ROWS` cannot exceed the application-level maximum.
- Queries are validated again immediately before execution.

### AWS Credential Management

- AWS credentials are obtained through the standard AWS credential provider chain.
- Credentials are not hardcoded in the source code.
- AWS credentials are never included in Groq prompts.
- A dedicated IAM identity with least-privilege permissions should be used.

### IAM Permissions

The IAM identity should have only the permissions required for:

- Athena query execution and status/result retrieval.
- Read access to the four approved S3 dataset prefixes.
- Access to the configured Athena query-result location.
- Required AWS Glue Data Catalog metadata read operations.
- Necessary S3 and Athena metadata operations.

Avoid unrestricted S3 access and administrative permissions.

### Athena Cost Controls

- Configure an Athena workgroup with an enforced query-result location.
- Set a per-query data-scanned cutoff.
- Configure the application timeout, which defaults to 90 seconds.
- Stop queries that exceed the configured execution timeout.
- Consider S3 lifecycle policies for managing old query-result files.

Athena charges are based on data scanned, so query scope and dataset organization should be considered as the project grows.

## Groq API Configuration

The application uses the Groq API for SQL generation and result explanations.

Default model:

`openai/gpt-oss-20b`

The SQL-generation request contains:

- User's natural-language question.
- Relevant database schema.
- Table relationships.
- Business definitions and query-generation instructions.

AWS credentials are never sent to Groq.

For result explanations, the application provides a bounded sample of query results while omitting customer names and direct identifier columns.

API usage should follow the applicable institutional data-handling and approval requirements.

## Installation and Execution

### Prerequisites

Install the following before running the application:

- Python 3.10 or later.
- AWS CLI.
- An AWS identity with the required permissions.
- Groq API key.
- Access to the configured S3 bucket and Athena database.

### Step 1: Clone the Repository

```cmd
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd SmartQuery_AI
```

### Step 2: Create a Virtual Environment

```cmd
py -3 -m venv .venv
.venv\Scripts\activate
```

### Step 3: Install Dependencies

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create the `.env` file:

```cmd
copy .env.example .env
notepad .env
```

Configure the following variables:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b

AWS_REGION=ap-south-2
AWS_PROFILE=your_aws_profile

ATHENA_DATABASE=ecommerce_db
ATHENA_WORKGROUP=your_athena_workgroup
ATHENA_OUTPUT=s3://smartquery-ecommerce/query-results/

ATHENA_TIMEOUT_SECONDS=90
MAX_ROWS=100
```

Replace the example values with your actual configuration.

**Important:** Never upload `.env` or expose your Groq API key or AWS credentials in GitHub.

### Step 5: Configure AWS Credentials

For a local AWS CLI profile, configure authentication separately:

```cmd
aws configure --profile your_aws_profile
```

Verify the configured identity:

```cmd
aws sts get-caller-identity --profile your_aws_profile
```

Ensure that the configured AWS identity has the required S3, Athena, and Glue Data Catalog permissions.

### Step 6: Run Automated Tests

```cmd
python -m pytest -q
```

### Step 7: Start the Streamlit Application

```cmd
streamlit run app.py
```

Open the local Streamlit URL displayed in the terminal to access SmartQuery AI.

Before using the application, ensure that the S3 datasets have been uploaded and the Athena database and tables have been created successfully.

## Testing

The project includes automated tests using Pytest.

The tests cover:

- Valid SELECT queries.
- Valid CTE-based queries.
- Automatic LIMIT insertion.
- Maximum row-limit enforcement.
- Invalid SQL syntax.
- Unauthorized database access.
- Unauthorized table access.
- Multiple-statement rejection.
- DML and DDL rejection.
- SQL-generation prompt and context rules.

Negative test cases must raise `SQLValidationError` before Athena execution.

The automated tests do not make actual Groq API or AWS requests.

## Key Features

1. **Natural Language Querying:** Ask business questions without manually writing SQL.
2. **AI-Powered SQL Generation:** Uses Groq to generate SQL based on retrieved schema and business context.
3. **Schema-Aware Query Generation:** Uses relevant table definitions and relationships to improve query accuracy.
4. **SQL Security Validation:** Uses SQLGlot to enforce read-only query policies.
5. **Human-in-the-Loop Execution:** Users review and approve SQL before execution.
6. **AWS Athena Integration:** Queries e-commerce datasets stored in Amazon S3.
7. **Data Visualization:** Presents query results through tables and charts.
8. **CSV Export:** Allows users to download query results.
9. **AI-Generated Insights:** Explains query results using bounded, sanitized result samples.
10. **Execution Controls:** Implements query limits and configurable execution timeouts.

## Limitations and Future Enhancements

### Current Limitations

- Schema retrieval uses keyword-based matching rather than semantic search.
- The application is designed as a demonstration and is not yet a production-grade analytics platform.
- SQL validation and IAM policies require additional security review before production deployment.
- CSV parsing and date conversion depend on the actual source-file format.
- Application logs are written locally under `logs/`.
- CloudWatch dashboards, alarms, and AWS-side monitoring must be configured separately.
- User authentication and advanced audit management are not currently implemented.

### Future Enhancements

- User authentication and role-based access control.
- Improved schema and business-metric retrieval.
- Advanced SQL validation and audit logging.
- More intelligent chart selection.
- Support for additional datasets and database systems.
- Query history and saved queries.
- Production-grade monitoring and alerting.
- Improved data governance and metric definitions.

## Project Summary

SmartQuery AI demonstrates how Large Language Models can simplify data analytics by translating natural-language questions into SQL while maintaining transparency and execution control.

By integrating Groq, SQLGlot, Streamlit, Amazon Athena, Amazon S3, and Boto3, the project combines AI-powered query generation with cloud-based data analytics and SQL security validation.

The key focus is not just generating SQL automatically, but ensuring that every query is reviewed, validated, and explicitly approved before execution.

---

**Project:** SmartQuery AI  
**Category:** AI-Powered Data Analytics | Natural Language to SQL | Cloud Data Engineering  
**Primary Technologies:** Python, Streamlit, Groq, SQLGlot, Amazon Athena, Amazon S3

#SmartQueryAI #Python #GenerativeAI #SQL #AWS #AmazonAthena #DataAnalytics #DataEngineering
