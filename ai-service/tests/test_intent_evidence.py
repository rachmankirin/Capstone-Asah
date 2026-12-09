
import pytest

from app.services.intent_evidence import (
    normalize_evidence_text,
    extract_intent_evidence,
    has_operational_evidence,
)


@pytest.mark.parametrize(
    "text, expected_intents",
    [
        (
            "Cek stok produk baru",
            {"cek_stok_potongan"},
        ),
        (
            "Berapa omzet kemarin?",
            {"cek_omzet"},
        ),
        (
            "Cara membersihkan fryer",
            {"tanya_sop"},
        ),
        (
            "Printer kasir rusak",
            {"keluhan"},
        ),
        (
            "Isih ana?",
            {"cek_stok_potongan"},
        ),
        (
            "Olih pira?",
            {"cek_omzet"},
        ),
        (
            "Kumaha carana ngumbah wajan?",
            {"tanya_sop"},
        ),
        (
            "Teu sinkron",
            {"keluhan"},
        ),
        (
            "Belajar astronomi",
            set(),
        ),
        (
            "Cara belajar astronomi",
            set(),
        ),
    ],
)
def test_extract_intent_evidence(
    text, expected_intents
):
    evidence = extract_intent_evidence(
        text,
        [],
    )

    active_intents = {
        intent
        for intent, matched in evidence.items()
        if matched
    }

    assert active_intents == expected_intents

    assert has_operational_evidence(
        text,
        [],
    ) == bool(expected_intents)


@pytest.mark.parametrize(
    "text, product_name",
    [
        ("pahas", "Paha Atas"),
        ("paha ats", "Paha Atas"),
        ("paha luhur", "Paha Atas"),
        ("dada bwh", "Dada Bawah"),
        ("sangu", "Nasi"),
        ("sega", "Nasi"),
        ("hayam", "Ayam"),
    ],
)
def test_product_synonyms(
    text, product_name
):
    evidence = extract_intent_evidence(
        text,
        [product_name],
    )

    assert evidence["cek_stok_potongan"] is True


def test_normalize_evidence_text():
    result = normalize_evidence_text(
        "   PAHA   ATS   "
    )

    assert result == "paha atas"


def test_dynamic_new_product():
    text = "Produk Contoh Delta"

    assert not has_operational_evidence(
        text,
        [],
    )

    evidence = extract_intent_evidence(
        text,
        ["Produk Contoh Delta"],
    )

    assert evidence["cek_stok_potongan"] is True


def test_procedure_with_dynamic_product():
    evidence = extract_intent_evidence(
        "Cara menyiapkan Produk Contoh Alpha",
        ["Produk Contoh Alpha"],
    )

    assert evidence["tanya_sop"] is True
    assert evidence["cek_stok_potongan"] is True


def test_product_word_boundary():
    evidence = extract_intent_evidence(
        "Alphabeta",
        ["Alpha"],
    )

    assert evidence["cek_stok_potongan"] is False
    assert not any(evidence.values())


def test_stock_evidence_without_catalog():
    evidence = extract_intent_evidence(
        "Stok produk baru berapa?",
        [],
    )

    assert evidence["cek_stok_potongan"] is True
