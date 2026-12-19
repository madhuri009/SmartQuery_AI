
import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from athena_executor import AthenaQueryError, execute_query
from backend.context_retrieval import retrieve_context
from backend.llm import LLMError, generate_sql
from backend.summarizer import summarize_results
from sql_validator import SQLValidationError, validate_sql
from utils.logger import get_logger, redact_for_log


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env", override=True)

logger = get_logger(__name__)

AWS_REGION = os.getenv(
    "AWS_DEFAULT_REGION",
    "ap-southeast-2"
)

DATABASE = os.getenv(
    "ATHENA_DATABASE",
    "ecommerce_db"
)

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


# --------------------------------------------------
# EXAMPLE QUESTIONS
# --------------------------------------------------

EXAMPLE_QUESTIONS = [
    "What were the monthly sales?",
    "What were the monthly sales by product category?",
    "Which products generated the highest revenue?",
    "What is the average order value by month?",
    "Which city generated the highest sales?",
    "Which payment method is most commonly used?",
    "How many orders are delivered, shipped, processing and cancelled?",
    "Which customers placed the most orders?",
    "Which product category generated the highest revenue?",
    "What are the top 10 products by quantity sold?",
]


# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------

def initialize_session_state():

    defaults = {
        "question": "",
        "example_question": "Choose an example...",
        "generated_sql": "",
        "sql_explanation": "",
        "validated_sql": None,
        "results": None,
        "insights": None,
        "generated_question": None,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def clear_previous_results():

    st.session_state.generated_sql = ""
    st.session_state.sql_explanation = ""
    st.session_state.validated_sql = None
    st.session_state.results = None
    st.session_state.insights = None
    st.session_state.generated_question = None


def apply_example():

    selected = st.session_state.example_question

    if selected != "Choose an example...":

        st.session_state.question = selected

        clear_previous_results()


def on_question_change():

    if (
        st.session_state.generated_question is not None
        and st.session_state.question != st.session_state.generated_question
    ):
        clear_previous_results()


# --------------------------------------------------
# SIDEBAR CONFIGURATION
# --------------------------------------------------

def show_connection_configuration():

    st.sidebar.subheader("Configuration")

    st.sidebar.caption(
        f"AWS Region: {AWS_REGION}"
    )

    st.sidebar.caption(
        f"Athena Database: {DATABASE}"
    )

    st.sidebar.caption(
        f"Groq Model: {GROQ_MODEL}"
    )

    st.sidebar.write(
        "Groq API Key: "
        + (
            "Configured"
            if os.getenv("GROQ_API_KEY")
            else "Missing"
        )
    )

    profile = os.getenv("AWS_PROFILE")

    st.sidebar.write(
        f"AWS Credentials: Profile '{profile}'"
        if profile
        else "AWS Credentials: Default AWS credential chain"
    )

    st.sidebar.caption(
        "Credentials are resolved when a query is submitted."
    )


# --------------------------------------------------
# RESULTS DISPLAY
# --------------------------------------------------

def render_results(dataframe: pd.DataFrame):

    st.subheader("📊 Query Results")

    if dataframe.empty:

        st.info("The query returned no data rows.")
        return

    # Summary metrics
    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Total Rows",
            len(dataframe)
        )

    with col2:

        st.metric(
            "Total Columns",
            len(dataframe.columns)
        )

    # Results table
    st.subheader("Results Table")

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True
    )

    # CSV download
    csv_data = dataframe.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇️ Download Results as CSV",
        data=csv_data,
        file_name="smartquery_results.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Chart generation
    if len(dataframe.columns) < 2:
        return

    chart_frame = dataframe.copy()

    numeric_columns = []

    for column in dataframe.columns:

        numeric_values = pd.to_numeric(
            dataframe[column],
            errors="coerce"
        )

        if numeric_values.notna().any():

            chart_frame[column] = numeric_values

            numeric_columns.append(column)

    if not numeric_columns:
        return

    label_column = next(
        (
            column
            for column in chart_frame.columns
            if column not in numeric_columns
        ),
        None
    )

    if label_column is None:

        chart_data = chart_frame[
            numeric_columns
        ].reset_index(drop=True)

    else:

        chart_data = chart_frame.set_index(
            label_column
        )[numeric_columns]

    st.subheader("📈 Data Visualization")

    st.bar_chart(
        chart_data,
        use_container_width=True
    )


# --------------------------------------------------
# GENERATE SQL
# --------------------------------------------------

def generate_query(question):

    if not question.strip():

        st.warning(
            "Please enter a question before generating SQL."
        )

        return

    if not os.getenv("GROQ_API_KEY"):

        st.error(
            "GROQ_API_KEY is missing. "
            "Add your API key to the local .env file."
        )

        return

    clear_previous_results()

    try:

        logger.info(
            "Question received: %s",
            redact_for_log(question)
        )

        with st.spinner("Retrieving database context..."):

            context = retrieve_context(question)

        with st.spinner("Generating SQL using Groq..."):

            response = generate_sql(
                question,
                context
            )

        generated_sql = response.get("sql", "").strip()

        explanation = response.get(
            "explanation",
            "No explanation provided."
        )

        if not generated_sql:

            st.error("Groq did not return an SQL query.")
            return

        st.session_state.generated_sql = generated_sql

        st.session_state.sql_explanation = explanation

        st.session_state.generated_question = question

        logger.info("SQL generation succeeded")

        st.success(
            "SQL generated successfully. Review it before validation."
        )

    except LLMError as error:

        logger.error(
            "SQL generation failed: %s",
            error
        )

        st.error(
            f"Could not generate SQL: {error}"
        )

    except Exception as error:

        logger.exception(
            "Unexpected SQL generation error"
        )

        st.error(
            f"An unexpected error occurred: {error}"
        )


# --------------------------------------------------
# VALIDATE SQL
# --------------------------------------------------

def validate_generated_query():

    generated_sql = st.session_state.generated_sql

    if not generated_sql:

        st.warning("No SQL query is available.")
        return

    try:

        validated_sql = validate_sql(
            generated_sql
        )

        st.session_state.validated_sql = validated_sql

        logger.info("SQL validation succeeded")

        st.success(
            "SQL validation passed. Review the validated query before execution."
        )

    except SQLValidationError as error:

        st.session_state.validated_sql = None

        logger.warning(
            "SQL validation failed: %s",
            error
        )

        st.error(
            f"SQL validation failed: {error}"
        )


# --------------------------------------------------
# EXECUTE APPROVED SQL
# --------------------------------------------------

def execute_approved_query():

    approved_sql = st.session_state.validated_sql

    if not approved_sql:

        st.warning("Validate SQL before execution.")
        return

    execution_started = time.monotonic()

    try:

        # Revalidate at execution boundary
        approved_sql = validate_sql(
            approved_sql
        )

        with st.spinner(
            "Executing approved query in Amazon Athena..."
        ):

            raw_results = execute_query(
                approved_sql,
                require_approval=False
            )

        # Convert Athena results into DataFrame
        if raw_results and len(raw_results) > 1:

            headers = raw_results[0]

            rows = raw_results[1:]

            dataframe = pd.DataFrame(
                rows,
                columns=headers
            )

        else:

            dataframe = pd.DataFrame()

        st.session_state.results = dataframe

        logger.info(
            "Athena query succeeded; rows returned: %d; duration_seconds: %.2f",
            len(dataframe),
            time.monotonic() - execution_started
        )

        st.success(
            f"Query completed successfully. "
            f"{len(dataframe)} result row(s) returned."
        )

        # Generate AI explanation
        if not dataframe.empty:

            try:

                with st.spinner(
                    "Generating AI insights..."
                ):

                    insights = summarize_results(
                        dataframe,
                        st.session_state.question
                    )

                st.session_state.insights = insights

            except LLMError as error:

                st.session_state.insights = None

                st.warning(
                    f"Could not generate AI insights: {error}"
                )

        else:

            st.session_state.insights = None

    except (
        SQLValidationError,
        AthenaQueryError,
        ValueError,
        RuntimeError
    ) as error:

        st.session_state.results = None

        logger.error(
            "Athena query failed; duration_seconds: %.2f; error: %s",
            time.monotonic() - execution_started,
            error
        )

        st.error(
            f"Query could not be completed: {error}"
        )

    except Exception as error:

        st.session_state.results = None

        logger.exception(
            "Unexpected query execution error"
        )

        st.error(
            f"Unexpected error: {error}"
        )


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

def main():

    st.set_page_config(
        page_title="SmartQuery AI",
        page_icon="📊",
        layout="wide"
    )

    initialize_session_state()

    # Header
    st.title("📊 SmartQuery AI")

    st.subheader(
        "GenAI-Powered Data Analytics and SQL Assistant"
    )

    st.markdown(
        """
        Ask questions about your e-commerce data in simple English.

        SmartQuery AI uses Generative AI to convert your questions
        into SQL, validates the queries, and retrieves results
        from Amazon Athena.
        """
    )

    st.divider()

    # Sidebar
    with st.sidebar:

        st.title("SmartQuery AI")

        st.markdown(
            """
            Your AI-powered analytics assistant.

            **Application Modules**

            - 🤖 Groq – SQL Generation
            - 🔍 Context Retrieval
            - 🛡️ SQLGlot – SQL Validation
            - ☁️ Amazon Athena – Query Execution
            - 🪣 Amazon S3 – Data Storage
            - 📊 Pandas – Data Analysis
            """
        )

        st.divider()

        show_connection_configuration()

        st.divider()

        st.caption(
            "SmartQuery AI | 2026"
        )

    # Example question selector
    st.subheader("💬 Ask Your Data Question")

    st.selectbox(
        "Choose an example question",
        ["Choose an example..."] + EXAMPLE_QUESTIONS,
        key="example_question",
        on_change=apply_example
    )

    # User question
    question = st.text_area(
        "Enter your question",
        key="question",
        height=100,
        placeholder=(
            "Example: What were the monthly sales "
            "by product category?"
        ),
        on_change=on_question_change
    )

    # Generate SQL button
    if st.button(
        "✨ Generate SQL",
        type="primary",
        use_container_width=True
    ):

        generate_query(question)

    # Generated SQL section
    if st.session_state.generated_sql:

        st.divider()

        st.subheader("📝 Generated SQL")

        st.code(
            st.session_state.generated_sql,
            language="sql"
        )

        # AI explanation
        if st.session_state.sql_explanation:

            st.subheader("💡 SQL Explanation")

            st.write(
                st.session_state.sql_explanation
            )

        # Validation button
        if st.button(
            "🛡️ Validate SQL",
            use_container_width=True
        ):

            validate_generated_query()

    # Validated SQL section
    if st.session_state.validated_sql:

        st.divider()

        st.subheader("✅ SQL Validation Successful")

        st.caption(
            "Validated SQL with enforced row limit:"
        )

        st.code(
            st.session_state.validated_sql,
            language="sql"
        )

        st.info(
            "Review the SQL carefully before approving execution."
        )

        # User approval
        approval = st.checkbox(
            "I have reviewed this SQL query and approve its execution.",
            key="sql_approval"
        )

        # Execute button
        if st.button(
            "▶ Execute Approved Query",
            type="primary",
            disabled=not approval,
            use_container_width=True
        ):

            execute_approved_query()

    # Results section
    if isinstance(
        st.session_state.results,
        pd.DataFrame
    ):

        st.divider()

        render_results(
            st.session_state.results
        )

        # AI Insights section
        if st.session_state.insights:

            st.divider()

            st.subheader("🧠 AI Insights")

            st.write(
                st.session_state.insights
            )


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    main()
