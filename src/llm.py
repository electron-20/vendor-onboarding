import os
import re
import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=20000),
)
MODELS = [m.strip() for m in os.getenv("GEMINI_MODELS", "gemini-3.5-flash-lite").split(",")]


def ask_gemini(prompt, retries=2):
    """Try each model in order; retry briefly on temporary errors."""
    if os.getenv("USE_LLM", "true").lower() == "false":
        raise RuntimeError("LLM disabled via USE_LLM=false")
    last_error = None
    for model in MODELS:
        for attempt in range(1, retries + 1):
            try:
                response = client.models.generate_content(model=model, contents=prompt)
                return response.text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "429" in str(e) or "timed out" in str(e).lower():
                    time.sleep(2)
                else:
                    break
    raise RuntimeError(f"All models failed. Last error: {last_error}")


def ask_json(prompt):
    """Ask Gemini and parse the reply as JSON."""
    text = ask_gemini(prompt)
    text = re.sub(r"```json|```", "", text).strip()
    return json.loads(text)