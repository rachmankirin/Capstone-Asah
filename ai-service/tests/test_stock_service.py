"""Stock routing tests using synthetic backend responses only."""

import asyncio
from copy import deepcopy

import httpx
import pytest

from app.services.backend_client import create_backend_client
from app.services.stock_service import (
    StockDataUnavailable,
    build_stock_answer,
    fetch_stock_summary,
    parse_stock_summary,
)


def stock_item(product_id, name, category, location, qty, unit, tracked=True):
    return {
        "product_id": product_id, "product_name": name, "kategori": category,
        "location": location, "qty": qty, "unit": unit, "min_stock": None,
        "is_below_min": False, "track_stock": tracked,
    }


@pytest.fixture
def payload():
    return {
        "success": True,
        "data": {
            "as_of": "2026-12-10T03:00:00Z",
            "business_date": "2026-12-10",
            "items": [
                stock_item("a", "Paha Atas", "potongan_ayam", "freezer", 12, "potong"),
                stock_item("a", "Paha Atas", "potongan_ayam", "etalase", 0, "potong"),
                stock_item("b", "Es Teh", "minuman", None, None, "gelas", False),
                stock_item("c", "Nugget", "lainnya", "gudang", 7, "porsi"),
                stock_item("d", "Produk Baru", "lainnya", "gudang", 9, "buah"),
            ],
            "paket_availability": [
                {"paket_product_id": "p1", "paket_nama": "Paket Besar Paha Atas", "available": 3, "komponen_penghambat": "Nasi"},
                {"paket_product_id": "p2", "paket_nama": "Paket Bebas", "available": None, "komponen_penghambat": None},
                {"paket_product_id": "p3", "paket_nama": "Paket Kosong", "available": 0, "komponen_penghambat": "Nasi"},
            ],
        },
    }


@pytest.fixture
def snapshot(payload):
    return parse_stock_summary(payload)


@pytest.mark.parametrize("question", [
    "Paha atas di freezer sisa berapa?", "stok pahas di freezer", "stok paha ats di frezer",
    "stok paha luhur di freezer", "CEK STOK PAHA ATAS DI FREEZER",
])
def test_stock_freezer_and_aliases(snapshot, question):
    assert build_stock_answer(question, snapshot) == "Paha Atas di freezer tersisa 12 potong."


def test_all_product_locations(snapshot):
    answer = build_stock_answer("stok paha atas berapa?", snapshot)
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0 potong" in answer
    assert "Paket" not in answer


def test_explicit_zero(snapshot):
    assert build_stock_answer("stok paha atas di etalase", snapshot) == "Paha Atas di etalase tersisa 0 potong."


def test_impossible_location(snapshot):
    answer = build_stock_answer("stok paha atas di gudang", snapshot)
    assert "tidak memiliki lokasi stok gudang" in answer
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0 potong" in answer
    assert "gudang tersisa 0" not in answer


def test_missing_valid_location(payload):
    payload["data"]["items"].pop(1)
    answer = build_stock_answer("stok paha atas di etalase", parse_stock_summary(payload))
    assert "Data saldo Paha Atas di etalase tidak tersedia" in answer
    assert "freezer tersisa 12 potong" in answer
    assert "etalase tersisa 0" not in answer


def test_untracked(snapshot):
    answer = build_stock_answer("stok es teh di gudang", snapshot)
    assert "Stok produk ini tidak dicatat di sistem" in answer
    assert "belum terdaftar" not in answer


@pytest.mark.parametrize("question", ["stok minyak goreng?", "stok ayam geprek?"])
def test_unknown_product(snapshot, question):
    assert "Produk itu belum terdaftar di sistem" in build_stock_answer(question, snapshot)


def test_dynamic_product(snapshot):
    assert build_stock_answer("stok produk baru?", snapshot) == "Produk Baru di gudang tersisa 9 buah."


def test_package_longest_match(snapshot):
    answer = build_stock_answer("stok paket besar paha atas?", snapshot)
    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Komponen penghambat: Nasi" in answer
    assert "freezer tersisa" not in answer


def test_package_unlimited(snapshot):
    answer = build_stock_answer("stok paket bebas?", snapshot)
    assert "tidak dibatasi stok komponen" in answer
    assert "0 paket" not in answer


def test_package_zero(snapshot):
    assert "tersedia 0 paket" in build_stock_answer("stok paket kosong?", snapshot)


def test_package_location(snapshot):
    answer = build_stock_answer("stok paket besar paha atas di freezer", snapshot)
    assert "tidak memiliki saldo per lokasi" in answer
    assert "tersedia 3 paket" in answer


def test_general_stock(snapshot):
    answer = build_stock_answer("berapa stok semua produk sekarang?", snapshot)
    for name in ("Paha Atas", "Es Teh", "Nugget", "Produk Baru", "Paket Bebas"):
        assert name in answer


def test_general_location(snapshot):
    answer = build_stock_answer("cek stok di gudang", snapshot)
    assert "Nugget di gudang tersisa 7 porsi" in answer
    assert "Produk Baru di gudang tersisa 9 buah" in answer
    assert "Paha Atas" not in answer and "Paket" not in answer


def test_category(snapshot):
    answer = build_stock_answer("cek stok ayam di freezer", snapshot)
    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Nugget" not in answer


def test_empty_catalog(payload):
    payload["data"]["items"] = []
    payload["data"]["paket_availability"] = []
    snapshot = parse_stock_summary(payload)
    assert snapshot.product_names == []
    assert "Tidak ada data stok" in build_stock_answer("cek semua stok", snapshot)


@pytest.mark.parametrize("field,value", [
    ("qty", -1), ("qty", None), ("qty", True), ("qty", "12"),
    ("location", "gudang"), ("unit", ""), ("track_stock", "true"),
    ("product_name", ""), ("kategori", "paket"), ("is_below_min", True),
])
def test_invalid_stock_data(payload, field, value):
    payload["data"]["items"][0][field] = value
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


@pytest.mark.parametrize("value", [-1, True, "3"])
def test_invalid_package_quantity(payload, value):
    payload["data"]["paket_availability"][0]["available"] = value
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


def test_duplicate_stock_row(payload):
    payload["data"]["items"].append(deepcopy(payload["data"]["items"][0]))
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


@pytest.mark.parametrize("payload", [{}, {"success": False}, {"success": True, "data": None}])
def test_invalid_envelope(payload):
    with pytest.raises(StockDataUnavailable):
        parse_stock_summary(payload)


def test_single_http_request(payload):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=payload)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            snapshot = await fetch_stock_summary(client)
            assert "paha atas" in snapshot.product_names
            assert "12 potong" in build_stock_answer("stok paha atas di freezer", snapshot)
    asyncio.run(run())
    assert len(calls) == 1
    assert calls[0].url.path == "/api/v1/internal/stock-summary"
    assert calls[0].headers["Authorization"] == "Bearer dummy-token"


@pytest.mark.parametrize("status", [401, 403, 404, 500, 503])
def test_http_errors_no_retry(status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable):
                await fetch_stock_summary(client)
    asyncio.run(run())
    assert len(calls) == 1


@pytest.mark.parametrize("mode", ["timeout", "connection", "invalid_json", "invalid_payload"])
def test_backend_failures_no_retry(mode):
    calls = []
    def handler(request):
        calls.append(request)
        if mode == "timeout":
            raise httpx.ReadTimeout("simulated", request=request)
        if mode == "connection":
            raise httpx.ConnectError("simulated", request=request)
        if mode == "invalid_json":
            return httpx.Response(200, text="not-json")
        return httpx.Response(200, json={"success": False})
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable):
                await fetch_stock_summary(client)
    asyncio.run(run())
    assert len(calls) == 1


def test_application_deadline():
    calls = []
    async def handler(request):
        calls.append(request)
        await asyncio.sleep(10)
        return httpx.Response(200)
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(StockDataUnavailable) as exc:
                await fetch_stock_summary(client)
            assert isinstance(exc.value.__cause__, TimeoutError)
    asyncio.run(run())
    assert len(calls) == 1


def test_cancellation_propagates():
    async def handler(request):
        raise asyncio.CancelledError
    async def run():
        async with create_backend_client("https://backend.example", "dummy-token", transport=httpx.MockTransport(handler)) as client:
            with pytest.raises(asyncio.CancelledError):
                await fetch_stock_summary(client)
    asyncio.run(run())

# ============================================================
# AI-06 — F47-01: Partial Product Matching Regression Tests
# ============================================================

@pytest.fixture
def partial_product_snapshot(payload):
    """Synthetic catalog with ambiguous and dynamic product names."""

    payload["data"]["items"].extend([
        stock_item(
            "e",
            "Paha Bawah",
            "potongan_ayam",
            "freezer",
            8,
            "potong",
        ),
        stock_item(
            "e",
            "Paha Bawah",
            "potongan_ayam",
            "etalase",
            4,
            "potong",
        ),
        stock_item(
            "f",
            "Dada Atas",
            "potongan_ayam",
            "freezer",
            10,
            "potong",
        ),
        stock_item(
            "f",
            "Dada Atas",
            "potongan_ayam",
            "etalase",
            3,
            "potong",
        ),
        stock_item(
            "g",
            "Dada Bawah",
            "potongan_ayam",
            "freezer",
            6,
            "potong",
        ),
        stock_item(
            "g",
            "Dada Bawah",
            "potongan_ayam",
            "etalase",
            2,
            "potong",
        ),
        stock_item(
            "h",
            "Sirup Melon",
            "minuman",
            "gudang",
            15,
            "botol",
        ),
        stock_item(
            "i",
            "Sirup Jeruk",
            "minuman",
            "gudang",
            11,
            "botol",
        ),
        stock_item(
            "j",
            "Kopi Susu",
            "minuman",
            None,
            None,
            "gelas",
            False,
        ),
    ])

    return parse_stock_summary(payload)


def test_f47_01_partial_paha(partial_product_snapshot):
    answer = build_stock_answer(
        "paha sisa berapa?",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "Paha Bawah di etalase tersisa 4 potong" in answer
    assert "belum terdaftar" not in answer
    assert "Dada Atas" not in answer
    assert "Paket" not in answer


def test_f47_01_partial_dada(partial_product_snapshot):
    answer = build_stock_answer(
        "stok dada",
        partial_product_snapshot,
    )

    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "belum terdaftar" not in answer
    assert "Paha Atas" not in answer
    assert "Paha Bawah" not in answer


def test_f47_01_partial_with_location(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paha di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "etalase" not in answer
    assert "Paket" not in answer


def test_f47_01_dynamic_partial_product(partial_product_snapshot):
    answer = build_stock_answer(
        "stok sirup berapa?",
        partial_product_snapshot,
    )

    assert "Sirup Melon di gudang tersisa 15 botol" in answer
    assert "Sirup Jeruk di gudang tersisa 11 botol" in answer
    assert "belum terdaftar" not in answer
    assert "Paha Atas" not in answer


def test_f47_01_partial_untracked_product(partial_product_snapshot):
    answer = build_stock_answer(
        "stok kopi",
        partial_product_snapshot,
    )

    assert "Kopi Susu" in answer
    assert "Stok produk ini tidak dicatat di sistem" in answer
    assert "belum terdaftar" not in answer
    assert "tersisa 0" not in answer


def test_f47_01_partial_package(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paket besar",
        partial_product_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "Paket Bebas" not in answer
    assert "Paket Kosong" not in answer
    assert "belum terdaftar" not in answer
    assert "freezer tersisa" not in answer


def test_f47_01_exact_match_priority(partial_product_snapshot):
    answer = build_stock_answer(
        "stok paha atas di freezer",
        partial_product_snapshot,
    )

    assert answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    assert "Paha Bawah" not in answer
    assert "Paket" not in answer


def test_f47_01_unknown_product_preserved(partial_product_snapshot):
    answer = build_stock_answer(
        "stok minyak goreng",
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "tersisa" not in answer


def test_f47_01_partial_word_boundary(partial_product_snapshot):
    answer = build_stock_answer(
        "stok pah",
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "Paha Atas" not in answer
    assert "Paha Bawah" not in answer


def test_f47_01_category_behavior_preserved(partial_product_snapshot):
    answer = build_stock_answer(
        "cek stok ayam di freezer",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer
    assert "Dada Atas di freezer tersisa 10 potong" in answer
    assert "Dada Bawah di freezer tersisa 6 potong" in answer
    assert "Sirup Melon" not in answer
    assert "Sirup Jeruk" not in answer
    assert "etalase" not in answer
    assert "Paket" not in answer

    # ============================================================
# AI-06 — F47-01: Additional Edge-case Verification
# ============================================================


@pytest.mark.parametrize(
    "question",
    [
        "stok paha jumbo",
        "stok dada fillet",
        "stok paket besar jumbo",
        "stok sirup mangga",
    ],
)
def test_f47_01_unknown_qualifier(
    partial_product_snapshot,
    question,
):
    answer = build_stock_answer(
        question,
        partial_product_snapshot,
    )

    assert "Produk itu belum terdaftar di sistem" in answer
    assert "tersisa" not in answer
    assert "tersedia 3 paket" not in answer


def test_f47_01_partial_suffix(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok melon",
        partial_product_snapshot,
    )

    assert answer == (
        "Sirup Melon di gudang tersisa 15 botol."
    )

    assert "Sirup Jeruk" not in answer


def test_f47_01_case_and_location_alias(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "STOK PAHA DI FREZER",
        partial_product_snapshot,
    )

    assert "Paha Atas di freezer tersisa 12 potong" in answer
    assert "Paha Bawah di freezer tersisa 8 potong" in answer

    assert "etalase" not in answer
    assert "Paket" not in answer
    assert "Dada Atas" not in answer


def test_f47_01_partial_package_with_location(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok paket besar di gudang",
        partial_product_snapshot,
    )

    assert "Paket Besar Paha Atas tersedia 3 paket" in answer
    assert "tidak memiliki saldo per lokasi" in answer

    assert "Paket Bebas" not in answer
    assert "Paket Kosong" not in answer
    assert "freezer tersisa" not in answer


def test_f47_01_existing_alias_priority(
    partial_product_snapshot,
):
    answer = build_stock_answer(
        "stok paha luhur di freezer",
        partial_product_snapshot,
    )

    assert answer == (
        "Paha Atas di freezer tersisa 12 potong."
    )

    assert "Paha Bawah" not in answer
    assert "Paket" not in answer