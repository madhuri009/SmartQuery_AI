
import os
from dotenv import load_dotenv
from groq import Groq
from schema_context import DATABASE_SCHEMA

load_dotenv(override=True)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ_MODEL")


def generate_sql(question):

    prompt = f"""
You are an expert SQL analytics assistant.

Generate one Amazon Athena SQL SELECT query
based on the following database schema.

DATABASE SCHEMA:
{DATABASE_SCHEMA}

USER QUESTION:
{question}

RULES:
1. Generate only SELECT queries.
2. Use only the provided tables and columns.
3. Use proper table aliases.
4. Do not generate INSERT, UPDATE, DELETE or DROP.
5. Do not generate multiple SQL statements.
6. Exclude CANCELLED orders from sales calculations
   unless the question specifically concerns statuses.
7. Return the SQL query only.
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "Generate accurate Amazon Athena SQL."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content.strip()


if __name__ == "__main__":

    question = "What are the top 5 products by revenue?"

    sql = generate_sql(question)

    print("\nGenerated SQL:")
    print(sql)
