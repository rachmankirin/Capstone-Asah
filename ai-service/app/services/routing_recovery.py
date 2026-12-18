"""Recover clearly worded in-scope questions after the locked guardrail (AI-09).

The classifier (E13) and guardrail (C2-R4B) stay exactly as evaluated. This
layer only looks at two leftovers from them:

1. the guardrail found no operational evidence or the confidence was low, or
2. the question was accepted, but nothing in its wording supports the
   predicted intent (for example "jumlah ayam di freezer" as a complaint).

Explicit domain rejections (salary, forecasts, void actions, greetings) are
never reconsidered. Without a clear cue the original decision is kept.
"""

import re

from app.services.domain_rules import check_domain
from app.services.intent_evidence import (
    extract_intent_evidence,
    normalize_evidence_text,
)
from app.services.product_context_service import match_dynamic_product_context
from app.services.stock_service import LOW_STOCK_PATTERN


RECOVERED_REASON = "recovered_by_rule"
RECOVERABLE_REJECTIONS = frozenset({"no_operational_evidence", "low_confidence"})

COUNT_REQUEST = re.compile(
    r"\b(?:berapa|brp|jumlah\w*|total|persediaan|cek|lihat)\b"
)
STOCK_SUBJECT = re.compile(
    r"\b(?:stok\w*|stk|persediaan|ayam(?:nya)?|paha|dada|sayap|"
    r"minuman|perkedel|paket)\b"
)
# The question is about something other than the current balance.
NOT_A_BALANCE = re.compile(
    r"\b(?:harga\w*|dunia|pasar|indonesia|kota|negara|kandang|ternak\w*|"
    r"telur|umur|kalori|protein|gizi|berat|kilo|kg|gram|lama|jam|menit|"
    r"detik|suhu|derajat|resep|beli|dibeli|jual|dijual|modal|biaya|untung|"
    r"laba|laku|terjual|kejual|hilang|rusak|dibuang|rating|ulasan|"
    r"pelanggan|pesanan|transaksi|omzet\w*|omset\w*|besok|lusa|depan|"
    r"kemarin|kemaren|lalu|nilai\w*|rupiah|rp|kedaluwarsa|kadaluarsa)\b"
)

# "minyak mau habis" is a report, "apa yang mau habis" is a question.
LOW_STOCK_QUESTION = re.compile(
    r"\b(?:apa|mana|berapa|brp|cek|lihat|daftar|list)\b|\?"
)

SALES_REQUEST = re.compile(
    r"\b(?:laku|terjual|uang\s+(?:yang\s+)?masuk|(?:dapat|dapet|dpt)\s+uang)\b"
)
NOT_SALES = re.compile(
    r"\b(?:gaji\w*|pribadi|rekening|modal|untung|laba|utang|hutang|pinjaman|"
    r"saham|rumah|motor|mobil|tiket|besok|lusa|depan)\b"
)

PROCEDURE_REQUEST = re.compile(
    r"\b(?:cara(?:nya)?|prosedur(?:nya)?|sop|langkah|kapan|"
    r"berapa\s+(?:lama|jam|menit))\b"
)
# Covered by the SOP, but worded without a noun the guardrail recognizes.
PROCEDURE_TOPIC = re.compile(
    r"\b(?:(?:cara|prosedur|sop|langkah)\b.*\bpenggorengan|"
    r"suhu\s+(?:minyak|freezer|etalase)|"
    r"jam\s+(?:buka|tutup|operasional)\s+toko)\b"
)
SHELF_LIFE = re.compile(
    r"\b(?:tahan|disimpan|simpan)\b.*\bberapa\s+(?:lama|jam|menit|hari)\b|"
    r"\bberapa\s+(?:lama|jam|menit|hari)\b.*\b(?:tahan|disimpan|simpan)\b"
)


def recover_intent(
    text: str,
    predicted_intent: str,
    accepted: bool,
    reason: str,
    product_names: list[str] | None,
) -> str | None:
    """Return a better supported intent, or None to keep the decision."""
    if not accepted and reason not in RECOVERABLE_REJECTIONS:
        return None
    # Low confidence is checked after the domain rules, but stay explicit.
    if not check_domain(text)[0]:
        return None

    normalized = normalize_evidence_text(text)
    names = product_names or []
    evidence = extract_intent_evidence(text, names)

    if SHELF_LIFE.search(normalized) and evidence["tanya_sop"]:
        return "tanya_sop" if not evidence["keluhan"] else None

    if accepted and evidence[predicted_intent]:
        return None
    # A reported problem stays a complaint, whatever else it mentions.
    if evidence["keluhan"]:
        return None

    if PROCEDURE_TOPIC.search(normalized) or (
        PROCEDURE_REQUEST.search(normalized) and evidence["tanya_sop"]
    ):
        return "tanya_sop"

    if LOW_STOCK_PATTERN.search(normalized) and LOW_STOCK_QUESTION.search(
        normalized
    ):
        return "cek_stok_potongan"

    if not COUNT_REQUEST.search(normalized):
        return "cek_stok_potongan" if _bare_stock_request(normalized) else None

    if SALES_REQUEST.search(normalized) and not NOT_SALES.search(normalized):
        return "cek_omzet"

    if NOT_A_BALANCE.search(normalized):
        return None
    if STOCK_SUBJECT.search(normalized) or match_dynamic_product_context(
        normalized, names
    ):
        return "cek_stok_potongan"
    return None


def _bare_stock_request(text: str) -> bool:
    """Recognize short requests such as "stok hari ini"."""
    return re.fullmatch(
        r"(?:stok|stk|persediaan)(?:\s+(?:barang|ayam|toko|hari ini|sekarang))*"
        r"\s*[?.!]*",
        text,
    ) is not None
