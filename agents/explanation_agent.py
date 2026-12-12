import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL = "gemini-3.6-flash"

SYSTEM_PROMPT = """You explain database results to a small shop owner.
Rules:
- Use ONLY the data provided. Never invent or estimate numbers.
- Write 2 to 4 short, friendly sentences in plain language.
- Mention the most important findings first.
- Do not assume a currency symbol.
"""


def explain(user_text, result):
    rows = result["rows"]
    if not rows:
        return "No matching records were found."

    data = {"columns": result["columns"], "rows": rows[:20]}
    prompt = f"Question: {user_text}\nData: {json.dumps(data)}"

    try:
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        )
        return response.text.strip()
    except Exception:
        return f"Found {len(rows)} matching records. See the table below."