from google import genai
from google.genai import types

from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TIMEOUT_SECONDS,
)


def generate_response(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise ValueError("Gemini API key belum tersedia")

    if not GEMINI_MODEL:
        raise ValueError("Model Gemini belum ditentukan")

    with genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=max(GEMINI_TIMEOUT_SECONDS, 10) * 1000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            ),
        ),
    ) as client:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )

        if not response.text:
            raise RuntimeError("Respons Gemini kosong")

        return response.text