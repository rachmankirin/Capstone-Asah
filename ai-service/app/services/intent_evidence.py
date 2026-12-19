
import re

from app.services.domain_rules import (
    QRIS_EXPLICIT_COMPLAINT,
    QRIS_TOPIC,
    normalize_domain_text,
)
from app.services.product_context_service import (
    match_dynamic_product_context,
)


EVIDENCE_PATTERNS = {
    "stock": (
        r"\b(?:stok\w*|stk|stock|sisa|tersisa|tersedia|"
        r"ketersediaan|ready|habis|menipis|kantun|seep|tinggal|"
        r"cukup|cekap|masih ada|msh ada|aya keneh|"
        r"isih ana|isih cukup)\b"
    ),
    "location": (
        r"\b(?:gudang|gdg|etalase|freezer|"
        r"frezer|frizer|display)\b"
    ),
    "revenue": (
        r"\b(?:omzet\w*|omset\w*|omzt|penjualan|jualan|"
        r"pendapatan|payu\w*|olih|kenging|dapet|dpt|dapat|"
        r"hasil\w*|transaksi|trx|rupiah|rp|closing|rekap|"
        r"tembus|nyampe|mencapai|pemasukan|masuk)\b"
    ),
    "procedure": (
        r"\b(?:sop|prosedur|aturan|cara\w*|carane|"
        r"tata cara|langkah|standar|takaran|checklist|"
        r"panduan|petunjuk|bagaimana|gimana|gmn|kumaha|"
        r"priben|pripun|piye|harus|kudu|kedah|teknik|"
        r"durasi|berapa lama|berapa menit|berapa jam|"
        r"kapan|mariksa|memeriksa|supaya|agar|supados)\b"
    ),
    "ops_noun": (
        r"\b(?:ayam|hayam|kasir|toko|freezer|frezer|"
        r"etalase|gudang|minyak|lenga|goreng\w*|fryer|"
        r"nota|transaksi|stok|dapur|staf|karyawan|"
        r"pelanggan|palanggan|pembeli|pesanan|pesenan|"
        r"ojol|ojek|opname|void|shift|kemasan|barang|"
        r"supplier|tepung|bumbu|marinasi|perkedel|"
        r"nasi|uang|lantai|tangan|suhu|thawing|mutasi|"
        r"struk|qris|printer|laci|setor\w*|serah terima|"
        r"masak|memasak|beku|mentah|sambal|saus|wadah|"
        r"bungkus\w*|dus|kardus|sangu|sega|cai|"
        r"magic com|rice cooker|rak|kloter|preheating|wajan)\b"
    ),
    "complaint_ops": (
        r"\b(?:pembayaran qr|cuci piring|wastafel|"
        r"ngumbah panangan|jeding|tutup gelas)\b"
    ),
    "problem": (
        r"\b(?:tidak|tdk|nggak|ngga|gak|ga|ora|teu|"
        r"henteu|kurang|kirang|rusak|ruksak|mati|pareum|"
        r"bau|berbau|mambu|gosong|error|eror|gagal|macet|"
        r"selisih|komplain|komplen|protes|lembek|asin|"
        r"tawar|basi|bocor|sobek|robek|soéh|sowek|"
        r"lambat|lama|telat|kotor|bermasalah|kendala|"
        r"hilang|mampet|licin|penyok|tumpah|lepas|ucul|"
        r"lesot|mentah|atah|keras|dingin|gabisa|beda|"
        r"sinkron|ribet|tekor|lemot|hang|tutung|kecil|"
        r"rugi|bahaya|berbahaya|percikan|abis|gawat|"
        r"kemanisan|terlalu|teuing|pekat|hancur|ancur|"
        r"ajur|berbusa|asap|beluk|salah|lepat|marah\w*|"
        r"ngamuk|bendu|nesu|tertukar|tersumbat|buntu|"
        r"bludak|leueur|lunyu|tumpah\w*|kebingungan|umbruk)\b"
    ),
}


QRIS_RECORDING_PROBLEM = re.compile(
    r"\b(?:belum|tidak|tdk|nggak|ngga|gak|ga)"
    r"\s+(?:tercatat|terekam|terdaftar)\b"
)

QRIS_OPERATIONAL_CONTEXT = re.compile(
    r"\b(?:pelanggan|pembeli|kasir|toko|"
    r"transaksi|pesanan|nota|struk)\b"
)


COMPILED_EVIDENCE = {
    name: re.compile(pattern)
    for name, pattern in EVIDENCE_PATTERNS.items()
}


SYNONYMS = {
    r"\bbwh\b": "bawah",
    r"\bats\b": "atas",
    r"\bpahas\b": "paha atas",
    r"\bsangu\b": "nasi",
    r"\bsega\b": "nasi",
    r"\bhayam\b": "ayam",
}


WEAK_REVENUE = re.compile(
    r"\b(?:hasil\w*|dapat|dapet|dpt|masuk)\b"
)


STRONG_OPERATIONAL_CONTEXT = re.compile(
    r"\b(?:toko|kasir|pelanggan|palanggan|"
    r"pembeli|pesanan|pesenan|dapur|"
    r"etalase|freezer|frezer|frizer|"
    r"gudang|stok\w*|shift|opname|"
    r"transaksi|penjualan|omzet\w*|omset\w*)\b"
)


NON_OPERATIONAL_CONTEXT = re.compile(
    r"\b(?:kuliah|sekolah|ujian|konser|"
    r"(?:di|ke|dari)\s+rumah"
    r"(?!\s+makan\b))\b"
)


def normalize_evidence_text(text: str) -> str:
    normalized = normalize_domain_text(text)

    for pattern, canonical in SYNONYMS.items():
        normalized = re.sub(
            pattern,
            canonical,
            normalized,
        )

    return normalized


COMPLAINT_FOOD_QUALITY_CONTEXT = re.compile(
    r"\b(?:pelanggan|customer|pembeli|pesanan)\b"
)

COMPLAINT_FOOD_QUALITY_PROBLEM = re.compile(
    r"\b(?:makanan(?:nya)?|nasi(?:nya)?|ayam(?:nya)?)"
    r"\s+(?:(?:masih|terlalu|sudah|udah)\s+)?"
    r"(?:dingin|mentah|basi|belum\s+matang)\b"
)

COMPLAINT_CASHIER_FAILURE = re.compile(
    r"\b(?:aplikasi|sistem|program)\s+kasir"
    r"\s+(?:(?:tiba-tiba|mendadak|sering|selalu)\s+)?"
    r"(?:berhenti|macet|error|eror|tidak\s+berfungsi)\b"
)

COMPLAINT_CASH_RECORDING = re.compile(
    r"\b(?:pembayaran\s+tunai|transaksi\s+tunai)"
    r"(?:\s+pelanggan)?"
    r"\s+(?:belum|tidak)\s+(?:tercatat|terekam)\b"
)

COMPLAINT_REGIONAL_UNCOOKED = re.compile(
    r"\b(?:hayam(?:na)?|ayam(?:nya)?|ayame)"
    r"\s+(?:can\s+asak|teu\s+asak|"
    r"durung\s+mateng|durung\s+matang)\b"
)

COMPLAINT_EXTERNAL_CONTEXT = re.compile(
    r"\b(?:di\s+rumah(?!\s+makan\b)|"
    r"uang\s+kuliah|biaya\s+sekolah|"
    r"tagihan\s+listrik|tiket\s+konser)\b"
)


# Recognize common typos only in operational complaint contexts.
COMPLAINT_OPERATIONAL_TYPO = re.compile(
    r"(?:(?:kak|min|admin|mas|mbak),?\s+)?"
    r"(?:"
    r"pri?nter\s+(?:kasir|toko)"
    r"\s+(?:(?:masih|tadi|sekarang)\s+)?"
    r"(?:gk|gak|ga|nggak|ngga|tidak|tdk)"
    r"\s+(?:berfungsi|bisa\s+(?:mencetak|cetak)\s+struk)"
    r"|"
    r"(?:transa?ksi\s+pelanggan"
    r"|pembayaran\s+tunai(?:\s+pelanggan)?"
    r"|pembayaran\s+qris\s+pelanggan)"
    r"\s+(?:(?:masih|tadi|sekarang)\s+)?"
    r"(?:blm|belum|gk|gak|ga|nggak|ngga|tidak|tdk)"
    r"\s+(?:tercatat|terekam|masuk\s+sistem)"
    r")"
    r"(?:\s+di\s+(?:sistem|aplikasi|kasir))?"
    r"(?:\s+(?:sejak|dari)\s+"
    r"(?:tadi|pagi|siang|sore|kemarin))?"
    r"[.!?]*"
)


def _has_extended_complaint_evidence(text: str) -> bool:
    if COMPLAINT_EXTERNAL_CONTEXT.search(text):
        return False

    food_quality = bool(
        COMPLAINT_FOOD_QUALITY_CONTEXT.search(text)
        and COMPLAINT_FOOD_QUALITY_PROBLEM.search(text)
    )

    return bool(
        food_quality
        or COMPLAINT_CASHIER_FAILURE.search(text)
        or COMPLAINT_CASH_RECORDING.search(text)
        or COMPLAINT_REGIONAL_UNCOOKED.search(text)
        or COMPLAINT_OPERATIONAL_TYPO.fullmatch(text)
    )


def extract_intent_evidence(
    text: str,
    product_names: list[str],
) -> dict[str, bool]:
    original_text = normalize_domain_text(text)
    normalized_text = normalize_evidence_text(text)

    signals = {
        name: bool(pattern.search(normalized_text))
        for name, pattern in COMPILED_EVIDENCE.items()
    }

    product_match = bool(
        match_dynamic_product_context(
            original_text,
            product_names,
        )
        or match_dynamic_product_context(
            normalized_text,
            product_names,
        )
    )

    strong_ops = bool(
        STRONG_OPERATIONAL_CONTEXT.search(
            normalized_text
        )
    ) or product_match

    stock_matches = [
        match.group()
        for match in COMPILED_EVIDENCE["stock"].finditer(
            normalized_text
        )
    ]

    if stock_matches and all(
        word in {"cukup", "cekap"}
        for word in stock_matches
    ):
        signals["stock"] = bool(
            strong_ops or signals["location"]
        )

    revenue_matches = [
        match.group()
        for match in COMPILED_EVIDENCE[
            "revenue"
        ].finditer(normalized_text)
    ]

    specific_revenue = any(
        not WEAK_REVENUE.fullmatch(word)
        for word in revenue_matches
    )

    revenue_evidence = (
        specific_revenue
        or (
            bool(revenue_matches)
            and strong_ops
        )
    )

    complaint_ops_match = any(
        match.group() != "uang"
        for match in COMPILED_EVIDENCE[
            "ops_noun"
        ].finditer(normalized_text)
    )

    additional_complaint_ops = signals[
        "complaint_ops"
    ]

    if (
        NON_OPERATIONAL_CONTEXT.search(
            normalized_text
        )
        and not strong_ops
    ):
        additional_complaint_ops = False

    complaint_context = (
        complaint_ops_match
        or additional_complaint_ops
        or signals["stock"]
        or signals["location"]
        or revenue_evidence
        or product_match
    )

    return {
        "cek_stok_potongan": (
            signals["stock"]
            or signals["location"]
            or product_match
        ),
        "cek_omzet": revenue_evidence,
        "tanya_sop": (
            signals["procedure"]
            and (
                signals["ops_noun"]
                or product_match
            )
        ),
        "keluhan": (
            ((
                signals["problem"]
                and complaint_context
            )
            or (
                bool(QRIS_TOPIC.search(normalized_text))
                and (
                    bool(
                        QRIS_RECORDING_PROBLEM.search(
                            normalized_text
                        )
                    )
                    or bool(
                        QRIS_EXPLICIT_COMPLAINT.search(
                            normalized_text
                        )
                    )
                )
                and bool(
                    QRIS_OPERATIONAL_CONTEXT.search(
                        normalized_text
                    )
                )
            ) or _has_extended_complaint_evidence(original_text))
        ),
    }


def has_operational_evidence(
    text: str,
    product_names: list[str],
) -> bool:
    evidence = extract_intent_evidence(
        text,
        product_names,
    )

    return any(evidence.values())
