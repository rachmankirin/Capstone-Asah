"""Generation failover service for SOP-based chatbot responses."""

import logging
from dataclasses import dataclass
from typing import Literal

from app.services import gemini_service, ollama_service


logger = logging.getLogger(__name__)


FALLBACK_RESPONSE = (
    "Mohon maaf, layanan AI sedang mengalami gangguan. "
    "Silakan coba kembali beberapa saat lagi."
)


@dataclass(frozen=True)
class GenerationResult:
    """Result of the generation failover process."""

    answer: str
    source: Literal["rag", "fallback"]
    fallback: bool
    engine: Literal["gemini", "ollama"] | None


async def generate_with_failover(
    prompt: str,
) -> GenerationResult:
    """Try Gemini, then Ollama, then a static fallback response."""

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt tidak boleh kosong")

    providers = (
        (
            "gemini",
            gemini_service.generate_response_async,
        ),
        (
            "ollama",
            ollama_service.generate_response_async,
        ),
    )

    for engine, generate in providers:
        try:
            answer = await generate(prompt)

            if (
                not isinstance(answer, str)
                or not answer.strip()
            ):
                raise RuntimeError(
                    "Respons generation tidak valid"
                )

            return GenerationResult(
                answer=answer.strip(),
                source="rag",
                fallback=False,
                engine=engine,
            )

        except Exception as exc:
            # Isolate provider failures without logging
            # prompts, credentials, or raw error details.
            logger.warning(
                "Generation provider %s failed (%s)",
                engine,
                type(exc).__name__,
            )

    logger.warning(
        "All generation providers failed; using fallback"
    )

    return GenerationResult(
        answer=FALLBACK_RESPONSE,
        source="fallback",
        fallback=True,
        engine=None,
    )