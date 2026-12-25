
import logging

from functools import lru_cache

from google import genai
from google.genai import types

from app.config import get_settings


logger = logging.getLogger(__name__)


class LLMServiceError(Exception):
    pass


@lru_cache(maxsize=1)
def get_llm_client():

    settings = get_settings()

    if settings.LLM_PROVIDER.lower() != "gemini":
        raise LLMServiceError("Unsupported LLM provider")

    api_key = settings.LLM_API_KEY.get_secret_value()

    if not api_key:
        raise LLMServiceError("LLM API key is not configured")

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
        timeout=15000,
        retry_options=types.HttpRetryOptions(
        attempts=1,
        ),
    ),
    )


def generate_text(
    prompt: str,
    system_instruction: str,
    max_output_tokens: int = 256,
    temperature: float = 0.2,
) -> str:

    settings = get_settings()

    if not settings.LLM_MODEL:
        raise LLMServiceError("LLM model is not configured")

    try:
        client = get_llm_client()

        response = client.models.generate_content(
            model=settings.LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
        )

        text = response.text

        if not text or not text.strip():
            raise LLMServiceError("Empty LLM response")

        return text.strip()

    except LLMServiceError:
        raise

    except Exception as exc:

        logger.warning(
            "LLM request failed: %s",
            type(exc).__name__,
        )

        raise LLMServiceError(
            "AI service temporarily unavailable"
        ) from exc
