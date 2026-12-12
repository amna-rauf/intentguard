import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

key = os.getenv("GEMINI_API_KEY")
if not key or "paste_your_key_here" in key:
    raise SystemExit("API key not found. Check your .env file.")

client = genai.Client(api_key=key)

response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents="Say hello to INTENTGUARD in one short sentence.",
)
print(response.text)