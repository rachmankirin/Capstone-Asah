"""QRIS scope enhancement acceptance and regression tests."""

import pytest

from app.services.classification_service import ClassificationService
from app.services.domain_rules import check_domain
from app.services.guardrail_service import GuardrailService
from app.services.routing_recovery import recover_intent


PROCEDURAL_CASES = [
    (
        "Apa yang harus dilakukan jika pembayaran QRIS gagal?",
        "keluhan",
        0.7419,
    ),
    (
        "Bagaimana prosedur pembayaran QRIS?",
        "tanya_sop",
        0.9388,
    ),
    (
        "Bagaimana SOP jika pembayaran QR gagal?",
        "tanya_sop",
        0.8757,
    ),
    (
        "Apa langkah yang harus dilakukan ketika pembayaran QRIS gagal?",
        "tanya_sop",
        0.5142,
    ),
    (
        "Bagaimana cara mengganti pembayaran QRIS menjadi tunai?",
        "tanya_sop",
        0.7755,
    ),
    (
        "Kalau QRIS gagal harus gimana?",
        "keluhan",
        0.7512,
    ),
]

COMPLAINT_CONTROLS = [
    (
        "Pembayaran QRIS gagal terus dari tadi",
        0.9346,
    ),
    (
        "Pelanggan mengeluh karena pembayaran QRIS gagal",
        0.9371,
    ),
]

ADDITIONAL_PROCEDURES = [
    "SOP pembayaran QRIS",
    "Panduan pembayaran QRIS",
    "Bagaimana cara bayar QRIS?",
    "Apa yang perlu dilakukan jika pembayaran QRIS gagal?",
    "QRIS sering gagal, harus bagaimana?",
    "  BAGAIMANA   PROSEDUR   QRIS?  ",
]

DOMAIN_CONTROLS = [
    "Pembayaran QR gagal",
    "Pembayaran QR di toko gagal",
    "Pembayaran QRIS gagal terus dari tadi",
    "Pelanggan mengeluh karena pembayaran QRIS gagal",
    "Printer kasir rusak",
    "Panduan melakukan opname",
    "Langkah void nota kasir",
    "Bagaimana prosedur membuka toko?",
    "Bagaimana cara mencatat penggorengan ayam?",
    "Berapa stok paha atas sekarang?",
    "Berapa omzet hari ini?",
]


class ReplayClassifier:
    def __init__(self, intent, confidence):
        self.intent = intent
        self.confidence = confidence

    def predict(self, text):
        return self.intent, self.confidence


@pytest.mark.parametrize(
    "text, predicted, confidence",
    PROCEDURAL_CASES,
)
def test_qris_procedure_domain_rejection(
    text, predicted, confidence
):
    assert check_domain(text) == (
        False,
        "unsupported_qris_procedure",
    )


@pytest.mark.parametrize("text", ADDITIONAL_PROCEDURES)
def test_additional_qris_procedure_variants(text):
    assert check_domain(text) == (
        False,
        "unsupported_qris_procedure",
    )


@pytest.mark.parametrize("text", DOMAIN_CONTROLS)
def test_valid_domain_not_explicitly_rejected(text):
    assert check_domain(text)[0] is True


@pytest.mark.parametrize("product_names", [[], None])
@pytest.mark.parametrize(
    "text, predicted, confidence",
    PROCEDURAL_CASES,
)
def test_qris_procedure_classification_rejected(
    text, predicted, confidence, product_names
):
    service = ClassificationService(
        ReplayClassifier(predicted, confidence),
        GuardrailService(),
    )

    result = service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == "unsupported_qris_procedure"
    assert result.predicted_intent == predicted
    assert result.confidence == confidence


@pytest.mark.parametrize("product_names", [[], None])
@pytest.mark.parametrize(
    "text, confidence",
    COMPLAINT_CONTROLS,
)
def test_qris_complaint_preserved(
    text, confidence, product_names
):
    service = ClassificationService(
        ReplayClassifier("keluhan", confidence),
        GuardrailService(),
    )

    result = service.classify(
        text=text,
        product_names=product_names,
    )

    assert result.accepted is True
    assert result.routing_intent == "keluhan"
    assert result.predicted_intent == "keluhan"
    assert result.confidence == confidence


@pytest.mark.parametrize(
    "text, predicted, confidence",
    PROCEDURAL_CASES,
)
def test_explicit_qris_rejection_not_recovered(
    text, predicted, confidence
):
    assert recover_intent(
        text,
        predicted,
        False,
        "unsupported_qris_procedure",
        [],
    ) is None


def test_guardrail_threshold_unchanged():
    assert GuardrailService().confidence_threshold == 0.39


REFINEMENT_PROCEDURES = [
    "Kalo QRIS gagal gimana dong?",
    "QRIS ga bisa dipake, mesti gimana?",
    "Bayar QRIS tuh gimana sih?",
    "QRIS gagal, solusinya apa?",
    "Pembayaran QRIS error sejak pagi, harus gimana?",
    "Apa solusi pembayaran QRIS yang gagal?",
]

REFINEMENT_COMPLAINTS = [
    "Pembayaran QRIS pelanggan belum tercatat",
    "Saya komplain karena cara pembayaran QRIS membingungkan",
    "Cara pembayaran QRIS di kasir bermasalah sejak tadi",
    "Kasir mengeluh prosedur pembayaran QRIS membingungkan",
    "Pembeli komplain cara bayar QRIS terlalu rumit",
    "Transaksi QRIS pelanggan belum terekam",
]

REFINEMENT_EXTERNAL = [
    "Pembayaran QR uang kuliah gagal",
    "Pembayaran QRIS biaya sekolah gagal",
    "Pembayaran QRIS tagihan listrik gagal",
    "Pembayaran QRIS biaya kuliah bermasalah",
    "Bayar QRIS tiket konser gagal",
]


@pytest.mark.parametrize("text", REFINEMENT_PROCEDURES)
def test_refinement_procedure_domain(text):
    assert check_domain(text) == (
        False,
        "unsupported_qris_procedure",
    )


@pytest.mark.parametrize("text", REFINEMENT_COMPLAINTS)
def test_refinement_complaint_domain(text):
    assert check_domain(text)[0] is True


@pytest.mark.parametrize("text", REFINEMENT_EXTERNAL)
def test_refinement_external_domain(text):
    assert check_domain(text) == (
        False,
        "unsupported_qris_external_context",
    )


@pytest.mark.parametrize(
    "catalog",
    [[], None, ["Paha Atas", "Dada Atas"]],
)
@pytest.mark.parametrize(
    "predicted",
    ["tanya_sop", "keluhan"],
)
@pytest.mark.parametrize("text", REFINEMENT_PROCEDURES)
def test_refinement_procedure_routing(
    text, predicted, catalog
):
    service = ClassificationService(
        ReplayClassifier(predicted, 0.90),
        GuardrailService(),
    )

    result = service.classify(
        text=text,
        product_names=catalog,
    )

    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == "unsupported_qris_procedure"


@pytest.mark.parametrize(
    "catalog",
    [[], None, ["Paha Atas", "Dada Atas"]],
)
@pytest.mark.parametrize("text", REFINEMENT_COMPLAINTS)
def test_refinement_complaint_routing(text, catalog):
    service = ClassificationService(
        ReplayClassifier("keluhan", 0.90),
        GuardrailService(),
    )

    result = service.classify(
        text=text,
        product_names=catalog,
    )

    assert result.accepted is True
    assert result.routing_intent == "keluhan"


@pytest.mark.parametrize(
    "catalog",
    [[], None, ["Paha Atas", "Dada Atas"]],
)
@pytest.mark.parametrize("text", REFINEMENT_EXTERNAL)
def test_refinement_external_routing(text, catalog):
    service = ClassificationService(
        ReplayClassifier("keluhan", 0.90),
        GuardrailService(),
    )

    result = service.classify(
        text=text,
        product_names=catalog,
    )

    assert result.accepted is False
    assert result.routing_intent == "out_of_scope"
    assert result.reason == "unsupported_qris_external_context"


@pytest.mark.parametrize("text", REFINEMENT_EXTERNAL)
def test_refinement_external_not_recovered(text):
    assert recover_intent(
        text,
        "keluhan",
        False,
        "unsupported_qris_external_context",
        [],
    ) is None
