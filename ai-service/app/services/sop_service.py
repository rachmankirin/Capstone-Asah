
from dataclasses import dataclass
from typing import Literal, Protocol


SopSource = Literal["rag", "fallback"]

SOP_UNAVAILABLE_ANSWER = (
    "Maaf, informasi SOP yang Anda tanyakan "
    "belum tersedia dalam dokumen SOP toko."
)


@dataclass(frozen=True)
class SopResult:

    answer: str
    source: SopSource
    fallback: bool


class RagProvider(Protocol):

    async def answer(
        self,
        text: str,
    ) -> SopResult | None:
        ...


class SopService:

    def __init__(
        self,
        rag_provider: RagProvider | None = None,
    ):
        self._rag_provider = rag_provider

    @staticmethod
    def _validate_text(text: str) -> str:

        if not isinstance(text, str):
            raise ValueError(
                "Text must be a string."
            )

        text = text.strip()

        if not text:
            raise ValueError(
                "Text must not be empty."
            )

        if len(text) > 2000:
            raise ValueError(
                "Text must not exceed 2000 characters."
            )

        return text

    @staticmethod
    def _unavailable_response() -> SopResult:

        return SopResult(
            answer=SOP_UNAVAILABLE_ANSWER,
            source="rag",
            fallback=False,
        )

    @staticmethod
    def _validate_result(
        result: SopResult,
    ) -> SopResult:

        if not isinstance(result, SopResult):
            raise RuntimeError(
                "RAG provider returned an invalid result."
            )

        if (
            not isinstance(result.answer, str)
            or not result.answer.strip()
        ):
            raise RuntimeError(
                "RAG provider returned an invalid answer."
            )

        if result.source not in ("rag", "fallback"):
            raise RuntimeError(
                "RAG provider returned an invalid source."
            )

        if not isinstance(result.fallback, bool):
            raise RuntimeError(
                "RAG provider returned an invalid fallback flag."
            )

        if result.fallback != (
            result.source == "fallback"
        ):
            raise RuntimeError(
                "RAG source and fallback flag are inconsistent."
            )

        return SopResult(
            answer=result.answer.strip(),
            source=result.source,
            fallback=result.fallback,
        )

    async def answer(
        self,
        text: str,
    ) -> SopResult:

        text = self._validate_text(text)

        if self._rag_provider is None:
            return self._unavailable_response()

        result = await self._rag_provider.answer(
            text
        )

        if result is None:
            return self._unavailable_response()

        return self._validate_result(result)
