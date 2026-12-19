"""Regression tests for context-aware operational complaint typos."""

import pytest

from app.services.classification_service import ClassificationService
from app.services.domain_rules import check_domain
from app.services.guardrail_service import GuardrailService
from app.services.intent_evidence import extract_intent_evidence
from app.services.intent_service import IntentService


CATALOG_MODES = [
    pytest.param(
        ["Paha Atas", "Dada Atas", "Sayap"],
        id="synthetic",
    ),
    pytest.param([], id="empty"),
    pytest.param(None, id="unavailable"),
]


VALID_COMPLAINTS = [
    "Prnter kasir gk berfungsi.",
    "Printer kasir gk berfungsi.",
    "Prnter toko gk berfungsi.",
    "Transksi pelanggan blm tercatat.",
    "Transksi pelanggan belum tercatat.",
    "Transksi pelanggan gk tercatat.",
    "Pembayaran tunai blm tercatat.",
    "Pembayaran QRIS pelanggan blm tercatat.",
]


EXTERNAL_COMPLAINTS = [
    (
        "Prnter rumah saya gk berfungsi.",
        "unsupported_external_printer_context",
    ),
    (
        "Transksi uang kuliah blm tercatat.",
        "unsupported_external_transaction_context",
    ),
    (
        "Prnter di rumah saya rusak.",
        "unsupported_external_printer_context",
    ),
    (
        "Prnter pribadi saya rusak.",
        "unsupported_external_printer_context",
    ),
    (
        "Prnter sekolah gk berfungsi.",
        "unsupported_external_printer_context",
    ),
    (
        "Transksi biaya sekolah blm tercatat.",
        "unsupported_external_transaction_context",
    ),
]


NEUTRAL_STATEMENTS = [
    "Prnter kasir berfungsi normal.",
    "Transksi pelanggan sudah tercatat.",
    "Pembayaran tunai sudah tercatat.",
    "Aplikasi kasir berfungsi normal.",
]


@pytest.fixture(scope="module")
def classification_service():
    return ClassificationService(
        IntentService(),
        GuardrailService(),
    )


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize("text", VALID_COMPLAINTS)
def test_actual_e13_operational_typo_accepted(
    classification_service,
    text,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.predicted_intent == "keluhan"
    assert result.accepted is True
    assert result.routing_intent == "keluhan"

    evidence = extract_intent_evidence(
        text,
        product_names or [],
    )

    assert evidence["keluhan"] is True


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize(
    ("text", "expected_reason"),
    EXTERNAL_COMPLAINTS,
)
def test_actual_e13_external_typo_rejected(
    classification_service,
    text,
    expected_reason,
    product_names,
):
    allowed, reason = check_domain(text)

    assert allowed is False
    assert reason == expected_reason

    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == expected_reason


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize("text", NEUTRAL_STATEMENTS)
def test_actual_e13_neutral_typo_not_accepted(
    classification_service,
    text,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    if product_names is None:
        assert result.accepted is None
        assert result.routing_intent is None
        assert result.reason == "product_context_unavailable"
    else:
        assert result.accepted is False
        assert result.routing_intent == "out_of_scope"

    assert result.routing_intent != "keluhan"


@pytest.mark.parametrize("text", VALID_COMPLAINTS)
def test_operational_typo_has_complaint_evidence(text):
    allowed, _ = check_domain(text)
    evidence = extract_intent_evidence(text, [])

    assert allowed is True
    assert evidence["keluhan"] is True


@pytest.mark.parametrize("text", NEUTRAL_STATEMENTS)
def test_neutral_typo_has_no_complaint_evidence(text):
    evidence = extract_intent_evidence(text, [])

    assert evidence["keluhan"] is False


GENERALIZED_TYPO_COMPLAINTS = [
    "Prnter kasir gk berfungsi sejak tadi.",
    "Kak, prnter kasir gk berfungsi.",
    "Prnter toko gk berfungsi dari pagi.",
    "Prnter kasir masih gk berfungsi.",
    "Prnter kasir gk bisa mencetak struk.",
    "Transksi pelanggan blm tercatat di sistem.",
    "Transksi pelanggan blm tercatat dari tadi.",
    "Kak, transksi pelanggan blm tercatat.",
    "Transksi pelanggan tadi blm terekam.",
    "Pembayaran QRIS pelanggan blm tercatat dari tadi.",
    "Pembayaran QRIS pelanggan masih blm tercatat.",
    "Pembayaran tunai pelanggan blm tercatat di kasir.",
]


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize("text", GENERALIZED_TYPO_COMPLAINTS)
def test_generalized_operational_typo_complaint(
    classification_service,
    text,
    product_names,
):
    allowed, _ = check_domain(text)

    assert allowed is True

    evidence = extract_intent_evidence(
        text,
        product_names or [],
    )

    assert evidence["keluhan"] is True

    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.predicted_intent == "keluhan"
    assert result.accepted is True
    assert result.routing_intent == "keluhan"
