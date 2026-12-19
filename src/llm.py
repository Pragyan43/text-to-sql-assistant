"""Turn a plain-English question into DuckDB SQL using Gemini."""
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SCHEMA = (Path(__file__).parent / "schema.md").read_text(encoding="utf-8")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

SYSTEM_PROMPT = f"""You are an expert data analyst who writes DuckDB SQL.

Use ONLY the tables and columns described below. Follow the business
definitions and pitfalls exactly.

{SCHEMA}

Rules:
- Return ONLY one SQL query. No explanation, no markdown, no comments.
- Write a single SELECT (or WITH ... SELECT) statement.
- Use readable column aliases (e.g. total_revenue, order_count).
- Sort results sensibly and use LIMIT for "top N" questions.
- If the question cannot be answered from this data, return exactly: CANNOT_ANSWER
"""

_client = None


def _get_client():
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not found. Check your .env file.")
        _client = genai.Client(api_key=key)
    return _client


def extract_sql(text: str) -> str:
    """Strip markdown fences if the model adds them."""
    text = text.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text).strip()


def generate_sql(question: str, previous_sql: str = None, error: str = None) -> str:
    prompt = f"Question: {question}"
    if previous_sql and error:
        prompt += (
            f"\n\nYour previous SQL failed.\nSQL:\n{previous_sql}\n"
            f"Error:\n{error}\n\nReturn a corrected query."
        )
    response = _get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0,
        ),
    )
    return extract_sql(response.text or "")



def summarize(question: str, df) -> str:
    """Write a short plain-English summary of a query result."""
    preview = df.head(20).to_csv(index=False)
    prompt = (
        f"Question: {question}\n\nQuery result (CSV):\n{preview}\n\n"
        "Write 1-3 sentences answering the question for a business reader. "
        "Use only numbers that appear in the result. Do not invent causes; "
        "describe patterns as associations, not proof of cause. No markdown."
    )
    response = _get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    return (response.text or "").strip()

