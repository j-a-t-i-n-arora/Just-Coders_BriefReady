import os
from dotenv import load_dotenv
from openai import OpenAI

# Load API keys from Backend/.env
load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY not found in .env file")

# Connect to OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

try:
    response = client.chat.completions.create(
        model="openrouter/free",
        messages=[
            {
                "role": "user",
                "content": "Reply with: BriefReady AI connection successful!"
            }
        ],
        max_tokens=100
    )

    print("OpenRouter response:")
    print(response.choices[0].message.content)

except Exception as error:
    print("Connection failed.")
    print("Error:", error)