
import os
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

if not model:
    raise ValueError("GROQ_MODEL is missing from .env")

# Connect to Groq
client = Groq(api_key=api_key)

# Send a test request
response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "user",
            "content": "Reply with: Groq connection successful"
        }
    ],
    temperature=0
)

print("Groq connection successful!")
print("Model:", model)
print("Response:", response.choices[0].message.content)
