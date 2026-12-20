
import re


DOMAIN_PATTERNS = {
    "procedure": (
        r"\b(?:sop|prosedur|tata cara|cara|langkah|panduan|"
        r"petunjuk|kumaha carana|piye carane|pripun carane)\b"
    ),
    "reported_problem": (
        r"\b(?:tidak sesuai|nggak sesuai|ga sesuai|"
        r"tidak cocok|nggak cocok|ga cocok|tidak sinkron|"
        r"ga sinkron|teu sarua|sering gagal|selalu gagal|"
        r"gagal terus|error terus|error mulu|mengalami kendala|"
        r"bermasalah|selalu ketemu selisih|sering selisih|"
        r"rusak|bocor|mampet)\b"
    ),
    "opname": r"\b(?:opname|opnam|opnem)\b",
    "void": (
        r"\b(?:void|void-in|batal\w*|dibatal\w*|pembatalan)\b"
    ),
    "transaction_context": (
        r"\b(?:nota|transaksi|kasir|penjualan|pesanan)\b"
    ),
    "data_request": (
        r"\b(?:berapa|brp|pira|piro|sabaraha|tampilkan|"
        r"lihatkan|kasih lihat|daftar|rincian|laporan|"
        r"siapa|saha|kumaha)\b"
    ),
    "actual_result": (
        r"\b(?:hasil|akurasi|rincian|laporan|daftar|"
        r"terakhir|paling sering|paling besar)\b"
    ),
    "action_start": (
        r"^(?:(?:tolong|punten|mohon|coba)\s+)?"
        r"(?:mulai|buat|buka|kunci|batalkan|batalkeun|"
        r"void(?:-in)?|hapus|jalankan)\b"
    ),
    "responsibility": (
        r"\b(?:ganti rugi|menanggung|bertanggung jawab atas)\b"
    ),
    "salary_and_sanctions": (
        r"\b(?:gaji|gajian|penggajian|potong gaji|"
        r"potongan gaji|denda|sanksi|bonus)\b"
    ),
    "financial_loss": r"\b(?:rugi|kerugian)\b",
    "stock_and_sales": (
        r"\b(?:stok|nyetok|restock|penjualan|omzet|"
        r"laku|transaksi)\b"
    ),
    "forecast": (
        r"\b(?:prediksi|perkiraan|kira-kira|kinten-kinten|"
        r"ke depan|minggu depan|minggu payun|nanti)\b"
    ),
    "busy_period": (
        r"\b(?:paling ramai|paling sibuk|jam sibuk|"
        r"jam ramai|pembeli terbanyak)\b"
    ),
    "private_information": (
        r"\b(?:rekening pribadi|alamat rumah pribadi)\b"
    ),
}


QRIS_TOPIC = re.compile(
    r"\b(?:qris|qr\s+code|pembayaran\s+qr|bayar\s+qr)\b"
)

QRIS_EXTERNAL_CONTEXT = re.compile(
    r"\b(?:uang\s+kuliah|biaya\s+kuliah|"
    r"biaya\s+sekolah|uang\s+sekolah|"
    r"tagihan\s+listrik|tagihan\s+air|"
    r"tiket\s+konser|spp)\b"
)

QRIS_PROCEDURE_REQUEST = re.compile(
    r"\b(?:"
    r"prosedur(?:nya)?|sop|tata\s+cara|"
    r"cara(?:nya)?|langkah(?:nya)?|panduan|petunjuk|"
    r"apa\s+yang\s+(?:harus|perlu)\s+dilakukan|"
    r"(?:harus|mesti|perlu)\s+"
    r"(?:bagaimana|gimana|ngapain|apa)|"
    r"(?:bagaimana|gimana|gmn)\s+"
    r"(?:cara(?:nya)?|dong|sih|ya|nih)|"
    r"solusi(?:nya)?\s+apa|"
    r"apa\s+solusi(?:nya)?"
    r")\b"
)

QRIS_EXPLICIT_COMPLAINT = re.compile(
    r"\b(?:"
    r"(?:pelanggan|kasir|pembeli|staf|karyawan|saya|kami)"
    r"\s+(?:mengeluh(?:kan)?|komplain|complain)|"
    r"(?:ada|terima|menerima)\s+keluhan"
    r")\b"
)

QRIS_REPORTED_PROBLEM = re.compile(
    r"\b(?:"
    r"(?:bermasalah|error|eror|gagal|tidak\s+berfungsi)"
    r"\s+(?:sejak|dari)\s+(?:tadi|pagi|siang|kemarin)|"
    r"terlalu\s+rumit|membingungkan|"
    r"(?:belum|tidak)\s+tercatat"
    r")\b"
)

QRIS_DIRECT_REQUEST = re.compile(
    r"\b(?:"
    r"apa\s+yang\s+(?:harus|perlu)\s+dilakukan|"
    r"(?:harus|mesti|perlu)\s+"
    r"(?:bagaimana|gimana|ngapain|apa)|"
    r"(?:bagaimana|gimana|gmn)\s+"
    r"(?:cara(?:nya)?|dong|sih|ya|nih)|"
    r"solusi(?:nya)?\s+apa|apa\s+solusi(?:nya)?"
    r")\b"
)


COMPILED_PATTERNS = {
    name: re.compile(pattern)
    for name, pattern in DOMAIN_PATTERNS.items()
}


GREETING_ONLY = re.compile(
    r"(?:halo|hai|hello|hi|apa kabar|halo apa kabar|"
    r"selamat pagi|selamat siang|selamat sore|"
    r"selamat malam|terima kasih|makasih)"
    r"(?:\s+(?:bot|ya|kak|admin))?"
)


def normalize_domain_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


EXTERNAL_PRINTER_CONTEXT = re.compile(
    r"\bpri?nter\s+(?:"
    r"(?:di\s+)?rumah(?!\s+makan\b)"
    r"|pribadi"
    r"|sekolah"
    r"|di\s+sekolah"
    r")\b"
)


EXTERNAL_EDUCATION_TRANSACTION = re.compile(
    r"transa?ksi\s+(?:uang|biaya)\s+(?:kuliah|sekolah)"
    r"\s+(?:blm|belum|gk|tidak)\s+tercatat[.!?]*"
)


# Reject explicit external payment and printer reports.
EXTERNAL_PAYMENT_CONTEXT = re.compile(
    r"(?:transa?ksi|pembayaran)"
    r"\s+(?:pembayaran\s+)?"
    r"(?:(?:uang|biaya)\s+(?:kuliah|sekolah)"
    r"|spp|tagihan\s+(?:listrik|air))"
    r"(?:\s+(?:saya|anak\s+saya|pribadi))?"
    r"\s+(?:belum|blm|tidak|gk)"
    r"\s+(?:tercatat|terekam|masuk\s+sistem)"
    r"[.!?]*"
)

EXTERNAL_ADDITIONAL_PRINTER_CONTEXT = re.compile(
    r"pri?nter\s+(?:di\s+)?"
    r"(?:kampus|universitas|kantor\s+pribadi)"
    r"(?:\s+saya)?"
    r"\s+(?:rusak|error|eror|"
    r"(?:gk|tidak|gak|nggak)\s+berfungsi)"
    r"(?:\s+(?:sejak|dari)\s+(?:tadi|pagi))?"
    r"[.!?]*"
)


def _external_report_reason(text: str) -> str | None:
    if EXTERNAL_PAYMENT_CONTEXT.fullmatch(text):
        return "unsupported_external_payment_context"

    if EXTERNAL_ADDITIONAL_PRINTER_CONTEXT.fullmatch(text):
        return "unsupported_external_printer_context"

    return None


def check_domain(text: str) -> tuple[bool, str]:
    text = normalize_domain_text(text)

    if not text:
        return False, "empty_text"

    signals = {
        name: bool(pattern.search(text))
        for name, pattern in COMPILED_PATTERNS.items()
    }

    greeting_text = re.sub(r"[^\w\s]", "", text).strip()

    if GREETING_ONLY.fullmatch(greeting_text):
        return False, "greeting_only"

    if signals["private_information"]:
        return False, "private_information"

    if signals["salary_and_sanctions"] and (
        signals["data_request"]
        or signals["procedure"]
        or re.search(
            r"\b(?:apakah|kena|dipotong|kapan|aturan)\b",
            text,
        )
    ):
        return False, "unsupported_salary_policy"

    if signals["responsibility"]:
        return False, "unsupported_loss_policy"

    if QRIS_TOPIC.search(text):
        if QRIS_EXTERNAL_CONTEXT.search(text):
            return False, "unsupported_qris_external_context"

        explicit_complaint = bool(
            QRIS_EXPLICIT_COMPLAINT.search(text)
        )

        reported_problem = bool(
            QRIS_REPORTED_PROBLEM.search(text)
        )

        direct_request = bool(
            QRIS_DIRECT_REQUEST.search(text)
        )

        complaint_report = (
            explicit_complaint
            or (reported_problem and not direct_request)
        )

        if (
            QRIS_PROCEDURE_REQUEST.search(text)
            and not complaint_report
        ):
            return False, "unsupported_qris_procedure"

    if EXTERNAL_EDUCATION_TRANSACTION.fullmatch(text):
        return False, "unsupported_external_transaction_context"

    if EXTERNAL_PRINTER_CONTEXT.search(text):
        return False, "unsupported_external_printer_context"

    if external_reason := _external_report_reason(text):
        return False, external_reason

    if signals["reported_problem"]:
        return True, "reported_problem_not_rejected"

    restricted = (
        signals["opname"]
        or (
            signals["void"]
            and signals["transaction_context"]
        )
    )

    if restricted:
        if (
            signals["action_start"]
            and not signals["procedure"]
        ):
            return False, "unsupported_action"

        if (
            signals["data_request"]
            and signals["actual_result"]
        ):
            return False, "unsupported_actual_result"

        if (
            signals["data_request"]
            and not signals["procedure"]
        ):
            return False, "unsupported_operation_data"

        if signals["procedure"]:
            return True, "procedure_not_rejected"

    if signals["financial_loss"] and (
        signals["data_request"]
        or signals["actual_result"]
    ):
        return False, "unsupported_loss_report"

    if (
        signals["stock_and_sales"]
        and signals["forecast"]
        and not signals["procedure"]
    ):
        return False, "unsupported_forecast"

    if (
        signals["busy_period"]
        and not signals["procedure"]
    ):
        return False, "unsupported_busy_period"

    if external_reason := _external_report_reason(text):
        return False, external_reason

    return True, "no_explicit_scope_rejection"
