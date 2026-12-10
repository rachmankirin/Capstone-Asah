
import asyncio
from unittest.mock import AsyncMock

import pytest

from app.services.sop_service import (
    SOP_UNAVAILABLE_ANSWER,
    SopResult,
    SopService,
)


QUESTION = "Bagaimana prosedur stock opname?"


def run_answer(
    service,
    text=QUESTION,
):

    return asyncio.run(
        service.answer(text)
    )


@pytest.fixture
def rag_provider():

    provider = AsyncMock()

    provider.answer.return_value = SopResult(
        answer="Jawaban berdasarkan dokumen pengujian.",
        source="rag",
        fallback=False,
    )

    return provider


def test_sop_without_rag_provider():

    service = SopService()

    result = run_answer(service)

    assert result.answer == SOP_UNAVAILABLE_ANSWER
    assert result.source == "rag"
    assert result.fallback is False


def test_sop_information_not_found(
    rag_provider,
):

    rag_provider.answer.return_value = None

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == SOP_UNAVAILABLE_ANSWER
    assert result.source == "rag"
    assert result.fallback is False

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_successful_rag_response(
    rag_provider,
):

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == (
        "Jawaban berdasarkan dokumen pengujian."
    )

    assert result.source == "rag"
    assert result.fallback is False


def test_generation_fallback_response(
    rag_provider,
):

    rag_provider.answer.return_value = SopResult(
        answer="Maaf, layanan SOP sedang tidak tersedia.",
        source="fallback",
        fallback=True,
    )

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.source == "fallback"
    assert result.fallback is True


def test_question_whitespace_is_trimmed(
    rag_provider,
):

    service = SopService(rag_provider)

    run_answer(
        service,
        f"   {QUESTION}   ",
    )

    rag_provider.answer.assert_awaited_once_with(
        QUESTION
    )


def test_answer_whitespace_is_trimmed(
    rag_provider,
):

    rag_provider.answer.return_value = SopResult(
        answer="   Jawaban SOP pengujian.   ",
        source="rag",
        fallback=False,
    )

    service = SopService(rag_provider)

    result = run_answer(service)

    assert result.answer == (
        "Jawaban SOP pengujian."
    )


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        None,
        123,
        "a" * 2001,
    ],
)
def test_invalid_sop_input(
    text,
    rag_provider,
):

    service = SopService(rag_provider)

    with pytest.raises(ValueError):

        run_answer(
            service,
            text,
        )

    rag_provider.answer.assert_not_awaited()


def test_maximum_input_length(
    rag_provider,
):

    service = SopService(rag_provider)

    text = "a" * 2000

    result = run_answer(
        service,
        text,
    )

    assert result.source == "rag"

    rag_provider.answer.assert_awaited_once_with(
        text
    )


@pytest.mark.parametrize(
    "response",
    [
        "",
        {},
        SopResult(
            answer="",
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer="   ",
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer=None,
            source="rag",
            fallback=False,
        ),
        SopResult(
            answer="Test answer",
            source="unknown",
            fallback=False,
        ),
        SopResult(
            answer="Test answer",
            source="rag",
            fallback="false",
        ),
        SopResult(
            answer="Test answer",
            source="rag",
            fallback=True,
        ),
        SopResult(
            answer="Test answer",
            source="fallback",
            fallback=False,
        ),
    ],
)
def test_invalid_rag_response(
    response,
    rag_provider,
):

    rag_provider.answer.return_value = response

    service = SopService(rag_provider)

    with pytest.raises(RuntimeError):

        run_answer(service)


def test_rag_provider_failure_is_propagated(
    rag_provider,
):

    rag_provider.answer.side_effect = RuntimeError(
        "Simulated RAG provider failure"
    )

    service = SopService(rag_provider)

    with pytest.raises(
        RuntimeError,
        match="Simulated RAG provider failure",
    ):

        run_answer(service)
