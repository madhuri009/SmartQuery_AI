
from sql_generator import generate_sql
from sql_validator import validate_sql, SQLValidationError
from athena_executor import execute_query


# --------------------------------------------------
# SMARTQUERY AI - QUERY ENGINE
# --------------------------------------------------

def run_smartquery():

    print("\n" + "=" * 65)
    print("          SMARTQUERY AI - DATA ANALYTICS ASSISTANT")
    print("=" * 65)

    print("\nAsk questions about your e-commerce database.")
    print("Type 'exit' to close the application.")

    while True:

        # Step 1: Get user question
        question = input("\nEnter your question: ").strip()

        if question.lower() in ("exit", "quit"):
            print("\nThank you for using SmartQuery AI!")
            break

        if not question:
            print("Please enter a valid question.")
            continue

        try:

            # Step 2: Generate SQL using Groq
            print("\n[1] Generating SQL using Groq...")

            generated_sql = generate_sql(question)

            print("\nGenerated SQL:")
            print("-" * 65)
            print(generated_sql)

            # Step 3: Validate SQL
            print("\n[2] Validating SQL...")

            validated_sql = validate_sql(generated_sql)

            print("SQL validation successful!")

            print("\nValidated SQL:")
            print("-" * 65)
            print(validated_sql)

            # Step 4: User approval
            print("\n[3] SQL APPROVAL")

            approval = input(
                "\nDo you approve this SQL query? (yes/no): "
            ).strip().lower()

            if approval != "yes":

                print("\nQuery cancelled by user.")
                continue

            # Step 5: Execute query in Athena
            print("\n[4] Executing query in Amazon Athena...")

            results = execute_query(
                validated_sql,
                require_approval=False
            )

            # Step 6: Completion message
            print("\n[5] QUERY PROCESS COMPLETED")

            if results:
                print("Query executed and results retrieved successfully.")
            else:
                print("Query completed, but no result rows were returned.")

        except SQLValidationError as error:

            print("\nSQL VALIDATION ERROR:")
            print(error)

        except Exception as error:

            print("\nQUERY ERROR:")
            print(error)


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    run_smartquery()
