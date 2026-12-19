"""Regression coverage for AI-09 complaint scope enhancement."""

import pytest

from app.services.classification_service import ClassificationService
from app.services.domain_rules import check_domain
from app.services.guardrail_service import GuardrailService
from app.services.intent_evidence import extract_intent_evidence
from app.services.intent_service import IntentService


CATALOGS = [
    pytest.param(
        ["Paha Atas", "Dada Atas", "Sayap"],
        id="synthetic-catalog",
    ),
    pytest.param([], id="empty-catalog"),
    pytest.param(None, id="unavailable-catalog"),
]


EXTERNAL_PRINTER_CASES = [
    "Printer di rumah saya rusak.",
    "Printer pribadi saya rusak.",
    "Printer sekolah rusak.",
    "Printer di sekolah tidak berfungsi.",
]


OPERATIONAL_PRINTER_CASES = [
    "Printer kasir tidak berfungsi.",
    "Printer kasir rusak.",
    "Printer di toko rusak.",
    "Printer di rumah makan rusak.",
]


EXTENDED_COMPLAINT_CASES = [
    "Customer protes makanannya dingin.",
    "Pelanggan bilang nasinya belum matang.",
    "Aplikasi kasir tiba-tiba berhenti.",
    "Pembayaran tunai belum tercatat.",
    "Hayamna can asak.",
    "Ayame durung mateng.",
    "Pelanggan protes makanannya dingin.",
    "Customer protes ayamnya dingin.",
    "Pelanggan bilang ayamnya belum matang.",
    "Aplikasi kasir mendadak berhenti.",
    "Pembayaran tunai pelanggan belum tercatat.",
    "Ayamnya can asak.",
    "Ayamnya durung mateng.",
]


NEGATIVE_CONTROLS = [
    "Aplikasi kasir berfungsi normal.",
    "Pembayaran tunai sudah tercatat.",
    "Pelanggan bilang makanannya enak.",
    "Nasi di rumah saya belum matang.",
]


@pytest.fixture(scope="module")
def classification_service():
    return ClassificationService(
        IntentService(),
        GuardrailService(),
    )


@pytest.mark.parametrize("text", EXTERNAL_PRINTER_CASES)
def test_external_printer_domain_rejection(text):
    accepted, reason = check_domain(text)

    assert accepted is False
    assert reason == "unsupported_external_printer_context"


@pytest.mark.parametrize("text", OPERATIONAL_PRINTER_CASES)
def test_operational_printer_domain_preserved(text):
    accepted, _ = check_domain(text)

    assert accepted is True


@pytest.mark.parametrize("text", EXTENDED_COMPLAINT_CASES)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_extended_complaint_evidence(text, product_names):
    evidence = extract_intent_evidence(
        text,
        product_names or [],
    )

    assert evidence["keluhan"] is True


@pytest.mark.parametrize("text", NEGATIVE_CONTROLS)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_negative_control_complaint_evidence(text, product_names):
    evidence = extract_intent_evidence(
        text,
        product_names or [],
    )

    assert evidence["keluhan"] is False


@pytest.mark.parametrize("text", EXTERNAL_PRINTER_CASES)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_actual_e13_external_printer_rejection(
    classification_service,
    text,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == "unsupported_external_printer_context"


@pytest.mark.parametrize(
    "text",
    OPERATIONAL_PRINTER_CASES + EXTENDED_COMPLAINT_CASES,
)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_actual_e13_valid_complaint_preserved(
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


@pytest.mark.parametrize("text", NEGATIVE_CONTROLS)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_actual_e13_negative_control_not_accepted(
    classification_service,
    text,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is not True
    assert result.routing_intent != "keluhan"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Berapa stok paha atas sekarang?",
            "cek_stok_potongan",
        ),
        (
            "Berapa omzet hari ini?",
            "cek_omzet",
        ),
        (
            "Bagaimana prosedur membuka toko?",
            "tanya_sop",
        ),
        (
            "Bagaimana cara mencatat penggorengan ayam?",
            "tanya_sop",
        ),
        (
            "Bagaimana prosedur pembayaran QRIS?",
            "out_of_scope",
        ),
        (
            "Pembayaran QRIS gagal terus dari tadi.",
            "keluhan",
        ),
        (
            "Pembayaran QRIS biaya sekolah gagal.",
            "out_of_scope",
        ),
        (
            "Stok fisik ayam berbeda dengan stok di sistem.",
            "keluhan",
        ),
    ],
)
@pytest.mark.parametrize("product_names", CATALOGS)
def test_actual_e13_existing_behavior_preserved(
    classification_service,
    text,
    expected,
    product_names,
):
    result = classification_service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.routing_intent == expected
    assert result.accepted is (expected != "out_of_scope")
