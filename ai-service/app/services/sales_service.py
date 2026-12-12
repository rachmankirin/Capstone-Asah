"""Read-only daily sales routing and templates for AI-06."""

import asyncio
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import httpx

from app.services.product_context_service import normalize_product_context


class SalesDataUnavailable(RuntimeError):
    """Sales summary could not be fetched or validated."""


WIB = timezone(timedelta(hours=7))
PERIOD_UNSUPPORTED = "Omzet baru bisa dicek per tanggal. Silakan tanyakan hari ini, kemarin, atau satu tanggal tertentu."
DATE_UNCLEAR = "Tanggal yang dimaksud belum jelas atau tidak valid. Silakan gunakan satu tanggal, misalnya 20 November 2026 atau 2026-11-20."

SCOPE_UNSUPPORTED = (
    "Saat ini omzet hanya dapat ditampilkan sebagai total "
    "seluruh penjualan per tanggal, belum dapat difilter "
    "berdasarkan produk, kategori, atau metode pembayaran."
)

MONTHS = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
}

MONTH_PATTERN = "|".join(MONTHS)
DATE_PATTERN = re.compile(
    rf"(?<!\w)(?:"
    rf"(?P<iso>\d{{4}}-\d{{1,2}}-\d{{1,2}})"
    rf"|(?P<numeric>\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{4}})"
    rf"|(?P<day>\d{{1,2}})\s+(?P<month>{MONTH_PATTERN})(?:\s+(?P<year>\d{{4}}))?"
    rf")(?!\w)",
    re.IGNORECASE,
)
RELATIVE_PATTERN = re.compile(r"\b(hari ini|kemarin|kemaren)\b")
UNSUPPORTED_PATTERN = re.compile(
    r"\b(?:minggu|mingguan|pekan|bulan|bulanan|tahun|tahunan|kuartal|semester|"
    r"rentang|sejak|hingga|sampai|selama|antara|s\s*/\s*d|"
    r"lusa|besok|kemarin lusa|hari yang lalu|hari lalu|hari terakhir|hari ke depan|"
    r"sebelum|sebelumnya|sesudah|sesudahnya|setelah|setelahnya|"
    r"hari berikutnya|hari terdahulu|hari lampau|hari mendatang|"
    r"pagi|siang|sore|malam|jam|per jam|semua waktu|seluruh waktu|"
    r"senin|selasa|rabu|kamis|jumat|sabtu|ahad)\b"
)
DATE_CUE = re.compile(
    rf"\b(?:tanggal|tgl|{MONTH_PATTERN})\b|\b\d{{1,4}}[/-]\d{{1,4}}\b"
    r"|\b\d+\b|\b(?:kemaren|kemarin|hari ini)\b"
)

AGGREGATE_SALES_TERMS = frozenset(
    {
        "omzet",
        "omset",
        "omzetnya",
        "omsetnya",
        "pendapatan",
        "pemasukan",
        "penjualan",
        "transaksi",
    }
)

AGGREGATE_SALES_WORDS = AGGREGATE_SALES_TERMS | frozenset(
    """
    berapa brp berapakah total jumlah
    cek lihat tampilkan tunjukkan
    tolong mohon coba minta kasih
    info informasi data ringkasan laporan hasil
    semua seluruh toko kita saya kami
    sekarang tanggal tgl periode wib
    ya dong nih sih kah dan
    """.split()
)

@dataclass(frozen=True)
class SalesPeriod:
    business_date: date | None
    answer: str | None = None


@dataclass(frozen=True)
class SalesSummary:
    business_date: date
    timezone: str
    total_omzet: Decimal
    jumlah_transaksi: int


def wib_today(now: datetime | None = None) -> date:
    """WIB is UTC+07:00; no host-local timezone or Windows tzdata dependency."""
    now = datetime.now(timezone.utc) if now is None else now
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Datetime must be timezone-aware")
    return now.astimezone(WIB).date()


def resolve_sales_period(text: str, *, today: date | None = None) -> SalesPeriod:
    """Parse one daily period; never silently default an invalid explicit date."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must not be empty")
    today = wib_today() if today is None else today
    normalized = normalize_product_context(text)
    explicit = list(DATE_PATTERN.finditer(normalized))
    relative = list(RELATIVE_PATTERN.finditer(normalized))
    # Remove recognized dates before inspecting words such as month names.
    remainder = DATE_PATTERN.sub(" ", normalized)
    if UNSUPPORTED_PATTERN.search(remainder) or re.search(r"\b\d+\s+hari\b", remainder):
        return SalesPeriod(None, PERIOD_UNSUPPORTED)
    if len(explicit) + len(relative) > 1:
        return SalesPeriod(None, PERIOD_UNSUPPORTED)
    if explicit:
        match = explicit[0]
        try:
            if match.group("iso"):
                year, month, day = map(int, match.group("iso").split("-"))
            elif match.group("numeric"):
                day, month, year = map(int, re.split(r"[/-]", match.group("numeric")))
                # Mixed separators are not a supported format.
                if "/" in match.group("numeric") and "-" in match.group("numeric"):
                    raise ValueError("Mixed separators")
            else:
                day = int(match.group("day"))
                month = MONTHS[match.group("month")]
                year = int(match.group("year") or today.year)
            selected = date(year, month, day)
        except ValueError:
            return SalesPeriod(None, DATE_UNCLEAR)
        # Residual numeric date fragments indicate malformed or multiple dates.
        if re.search(r"\b\d+\b", remainder) or re.search(rf"\b(?:{MONTH_PATTERN})\b", remainder):
            return SalesPeriod(None, DATE_UNCLEAR)
    elif relative:
        rest = RELATIVE_PATTERN.sub(" ", normalized)
        if DATE_CUE.search(rest):
            return SalesPeriod(None, DATE_UNCLEAR)
        selected = today - timedelta(days=1) if relative[0].group() in ("kemarin", "kemaren") else today
    else:
        if DATE_CUE.search(normalized):
            return SalesPeriod(None, DATE_UNCLEAR)
        selected = today
    if selected > today:
        return SalesPeriod(None, "Tanggal tersebut belum terjadi. Silakan pilih hari ini atau tanggal sebelumnya.")
    return SalesPeriod(selected)

def _is_supported_sales_scope(text: str) -> bool:
    """Allow only recognized aggregate daily sales requests.

    Call this after successful date resolution.

    Date expressions are removed before checking the remaining
    words. Unrecognized scope qualifiers are rejected rather
    than silently interpreted as aggregate sales.
    """

    normalized = normalize_product_context(text)

    # Remove date expressions already validated by the resolver.
    remaining = DATE_PATTERN.sub(" ", normalized)
    remaining = RELATIVE_PATTERN.sub(" ", remaining)

    # Explicit requests for all products represent aggregate sales.
    remaining = re.sub(
        r"\b(?:semua|seluruh)\s+produk\b",
        " semua ",
        remaining,
    )

    remaining = remaining.strip()

    # Reject unsupported symbols instead of silently discarding them.
    if not re.fullmatch(r"[\w\s?!.,]+", remaining):
        return False

    words = set(re.findall(r"\w+", remaining))

    # Require at least one recognized sales-related term.
    if not words.intersection(AGGREGATE_SALES_TERMS):
        return False

    # Unknown remaining words may represent unsupported filters.
    return words.issubset(AGGREGATE_SALES_WORDS)

def parse_sales_summary(payload: dict, requested_date: date) -> SalesSummary:
    """Validate exact requested business date and numeric backend fields."""
    try:
        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise ValueError("Invalid sales envelope")
        data = payload["data"]
        if not isinstance(data, dict):
            raise ValueError("Invalid sales data")
        if data["business_date"] != requested_date.isoformat() or data["timezone"] != "Asia/Jakarta":
            raise ValueError("Business date or timezone mismatch")
        amount = data["total_omzet"]
        count = data["jumlah_transaksi"]
        if type(amount) not in (int, float, Decimal):
            raise ValueError("Invalid amount type")
        amount = Decimal(str(amount))
        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid amount")
        if type(count) is not int or count < 0:
            raise ValueError("Invalid transaction count")
        if count == 0 and amount != 0:
            raise ValueError("Nonzero sales without transactions")
        return SalesSummary(requested_date, "Asia/Jakarta", amount, count)
    except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
        raise SalesDataUnavailable("Data omzet backend tidak valid") from exc


async def fetch_sales_summary(client: httpx.AsyncClient, business_date: date) -> SalesSummary:
    """Fetch once with a total two-second deadline and no retries."""
    try:
        async with asyncio.timeout(2):
            response = await client.get("internal/sales-summary", params={"date": business_date.isoformat()})
            response.raise_for_status()
            # Preserve decimal money as sent by the backend, without float rounding.
            payload = json.loads(response.content, parse_float=Decimal)
            return parse_sales_summary(payload, business_date)
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        raise SalesDataUnavailable("Data omzet backend tidak tersedia") from exc


def format_rupiah(amount: Decimal) -> str:
    """Format without rounding or modifying the amount."""
    if amount == 0:
        return "Rp0"
    integer, _, fraction = format(amount, "f").partition(".")
    grouped = f"{int(integer):,}".replace(",", ".")
    fraction = fraction.rstrip("0")
    return f"Rp{grouped}" + (f",{fraction}" if fraction else "")


def build_sales_answer(summary: SalesSummary) -> str:
    return (
        f"Omzet pada tanggal {summary.business_date.isoformat()} (WIB) adalah "
        f"{format_rupiah(summary.total_omzet)} dengan {summary.jumlah_transaksi} transaksi."
    )


async def answer_sales(
    text: str,
    client: httpx.AsyncClient,
    *,
    today: date | None = None,
) -> str:
    """Resolve a supported daily aggregate sales request."""

    period = resolve_sales_period(
        text,
        today=today,
    )

    # Preserve date validation priority from IR47-12/13.
    if period.business_date is None:
        assert period.answer is not None
        return period.answer

    # Reject unsupported sales scopes before backend access.
    if not _is_supported_sales_scope(text):
        return SCOPE_UNSUPPORTED

    summary = await fetch_sales_summary(
        client,
        period.business_date,
    )

    return build_sales_answer(summary)
