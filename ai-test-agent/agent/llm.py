import os
import json
import pathlib

from dotenv import load_dotenv
from groq import BadRequestError, Groq

# Load .env from the project root (the folder above agent/), wherever you run from.
load_dotenv(pathlib.Path(__file__).resolve().parent.parent / ".env")

api_key = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
if not api_key:
    raise SystemExit("GROQ_API_KEY is missing. Put it in the .env file in the project root.")

client = Groq(api_key=api_key)


def ask_json(system: str, user: str, retries: int = 3) -> dict:
    """Ask the LLM for JSON. The model sometimes returns broken JSON, so retry a few times."""
    last_error = None
    for _ in range(retries):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                temperature=0.2,
                max_completion_tokens=8000,
                reasoning_effort="medium",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return json.loads(resp.choices[0].message.content)
        except (BadRequestError, json.JSONDecodeError) as e:
            last_error = e
    raise last_error
