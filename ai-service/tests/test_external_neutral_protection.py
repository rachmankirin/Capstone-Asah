"""Regression tests for external and neutral complaint protection."""

import pytest

from app.services.classification_service import ClassificationService
from app.services.domain_rules import check_domain
from app.services.guardrail_service import GuardrailService
from app.services.intent_service import IntentService


CATALOG_MODES = [
    pytest.param(
        ["Paha Atas", "Dada Atas", "Sayap"],
        id="synthetic",
    ),
    pytest.param([], id="empty"),
    pytest.param(None, id="unavailable"),
]


EXTERNAL_REPORTS = [
    (
        "Transksi uang kuliah saya blm tercatat.",
        "unsupported_external_payment_context",
    ),
    (
        "Transaksi biaya sekolah anak saya belum tercatat.",
        "unsupported_external_payment_context",
    ),
    (
        "Transksi pembayaran SPP blm tercatat.",
        "unsupported_external_payment_context",
    ),
    (
        "Transaksi tagihan listrik saya belum tercatat.",
        "unsupported_external_payment_context",
    ),
    (
        "Printer kampus saya rusak.",
        "unsupported_external_printer_context",
    ),
    (
        "Prnter kantor pribadi saya gk berfungsi.",
        "unsupported_external_printer_context",
    ),
]


NEUTRAL_REPORTS = [
    (
        "Transksi pelanggan sudah masuk sistem.",
        "neutral_recording_statement",
    ),
    (
        "Printer kasir tidak mengalami masalah.",
        "neutral_printer_statement",
    ),
    (
        "Transaksi pelanggan berhasil tercatat.",
        "neutral_recording_statement",
    ),
]


UNAVAILABLE_NEUTRAL_REPORTS = [
    "Transksi pelanggan sudah tercatat.",
    "Pembayaran QRIS pelanggan sudah tercatat.",
    "Pembayaran tunai pelanggan sudah terekam.",
]


VALID_OPERATIONAL_COMPLAINTS = [
    "Prnter kasir gk berfungsi.",
    "Printer kasir tidak berfungsi.",
    "Transksi pelanggan blm tercatat.",
    "Transksi pelanggan belum tercatat.",
    "Pembayaran tunai blm tercatat.",
    "Pembayaran QRIS pelanggan blm tercatat.",
]


@pytest.fixture(scope="module")
def classification_service():
    return ClassificationService(
        IntentService(),
        GuardrailService(),
    )


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize(
    ("text", "expected_reason"),
    EXTERNAL_REPORTS,
)
def test_external_report_is_rejected(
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
@pytest.mark.parametrize(
    ("text", "expected_reason"),
    NEUTRAL_REPORTS,
)
def test_neutral_statement_is_not_accepted_as_complaint(
    classification_service,
    text,
    expected_reason,
    product_names,
):
    domain_passed, _ = check_domain(text)

    assert domain_passed is True

    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.predicted_intent == "keluhan"
    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == expected_reason


@pytest.mark.parametrize("text", UNAVAILABLE_NEUTRAL_REPORTS)
def test_neutral_statement_preserves_unavailable_catalog_contract(
    classification_service,
    text,
):
    result = classification_service.classify(
        text=text,
        product_names=None,
    )

    assert result.accepted is None
    assert result.routing_intent is None
    assert result.reason == "product_context_unavailable"


@pytest.mark.parametrize("product_names", CATALOG_MODES)
@pytest.mark.parametrize("text", VALID_OPERATIONAL_COMPLAINTS)
def test_valid_operational_complaint_remains_accepted(
    classification_service,
    text,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is True
    assert result.routing_intent == "keluhan"
