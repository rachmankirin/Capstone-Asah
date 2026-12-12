"""Read-only stock routing and templates for AI-06."""

import asyncio
import logging
import re
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field, StrictBool, StringConstraints, model_validator

from app.services.product_context_service import (
    extract_dynamic_product_context,
    match_dynamic_product_context,
    normalize_product_context,
)


logger = logging.getLogger(__name__)


class StockDataUnavailable(RuntimeError):
    """Stock snapshot could not be obtained or validated."""


NonEmpty = Annotated[str, StringConstraints(strict=True, min_length=1, strip_whitespace=True)]
Quantity = Annotated[int, Field(strict=True, ge=0)]
Location = Literal["freezer", "etalase", "gudang"]


def _allowed_locations(category: str) -> set[str]:
    """Return permitted stock locations for a regular product."""
    if category == "potongan_ayam":
        return {"freezer", "etalase"}
    return {"gudang"}


class _StockRow(BaseModel):
    """Validate raw stock data before category-location isolation."""

    product_id: NonEmpty
    product_name: NonEmpty
    kategori: NonEmpty
    location: Location | None
    qty: Quantity | None
    unit: NonEmpty
    min_stock: Quantity | None
    is_below_min: StrictBool
    track_stock: StrictBool

    @model_validator(mode="after")
    def validate_stock(self):
        if self.kategori == "paket":
            raise ValueError("Paket tidak boleh berada di items")
        if not self.track_stock:
            if any(v is not None for v in (self.location, self.qty, self.min_stock)) or self.is_below_min:
                raise ValueError("Data produk tanpa pelacakan stok tidak valid")
        else:
            if self.location is None or self.qty is None:
                raise ValueError("Saldo atau lokasi stok tidak valid")
            if self.min_stock is None and self.is_below_min:
                raise ValueError("Status stok minimum tidak valid")
        return self


class StockItem(_StockRow):
    """A structurally valid stock row with a compatible location."""

    @model_validator(mode="after")
    def validate_category_location(self):
        if (
            self.track_stock
            and self.location not in _allowed_locations(self.kategori)
        ):
            raise ValueError("Saldo atau lokasi stok tidak valid")
        return self


class UnavailableStockProduct(BaseModel):
    """Catalog identity of an isolated product, without balances."""

    product_id: NonEmpty
    product_name: NonEmpty
    kategori: NonEmpty
    observed_locations: set[Location]


class PackageStock(BaseModel):
    paket_product_id: NonEmpty
    paket_nama: NonEmpty
    available: Quantity | None
    komponen_penghambat: NonEmpty | None


class StockSnapshot(BaseModel):
    as_of: NonEmpty
    business_date: NonEmpty
    items: list[StockItem]
    paket_availability: list[PackageStock]
    product_names: list[str]
    unavailable_products: list[UnavailableStockProduct] = Field(
        default_factory=list
    )


def parse_stock_summary(payload: dict) -> StockSnapshot:
    """Validate backend data and isolate category-location mismatches.

    All raw rows must pass structural validation before isolation.
    Only known locations incompatible with the product category
    are eligible for product-level isolation.

    Every balance belonging to an affected product is withheld.
    Catalog identities remain available to classification and
    guardrail services.
    """
    try:
        names = extract_dynamic_product_context(payload)
        data = payload["data"]

        raw_rows = [
            _StockRow.model_validate(row)
            for row in data["items"]
        ]

        seen = set()
        groups: dict[str, list[_StockRow]] = {}

        # Validate every row before isolating any product.
        for row in raw_rows:
            key = (row.product_id, row.location)
            if key in seen:
                raise ValueError("Baris stok duplikat")
            seen.add(key)

            groups.setdefault(row.product_id, []).append(row)

        affected_ids: set[str] = set()
        unavailable_products: list[UnavailableStockProduct] = []

        for product_id, rows in groups.items():
            first = rows[0]

            # Rows for one product must describe the same
            # product identity and stock configuration.
            identity = (
                first.product_name,
                first.kategori,
                first.unit,
                first.track_stock,
            )

            if any(
                (
                    row.product_name,
                    row.kategori,
                    row.unit,
                    row.track_stock,
                ) != identity
                for row in rows
            ):
                raise ValueError("Identitas produk tidak konsisten")

            mismatch = any(
                row.track_stock
                and row.location not in _allowed_locations(row.kategori)
                for row in rows
            )

            if not mismatch:
                continue

            affected_ids.add(product_id)

            unavailable_products.append(
                UnavailableStockProduct(
                    product_id=product_id,
                    product_name=first.product_name,
                    kategori=first.kategori,
                    observed_locations={
                        row.location
                        for row in rows
                        if row.location is not None
                    },
                )
            )

        valid_rows = [
            row.model_dump()
            for row in raw_rows
            if row.product_id not in affected_ids
        ]

        # Envelope, package data, and remaining stock items
        # must still pass normal strict snapshot validation.
        snapshot = StockSnapshot.model_validate({
            **data,
            "items": valid_rows,
            "product_names": names,
            "unavailable_products": unavailable_products,
        })

        if unavailable_products:
            logger.warning(
                "Stock data isolated due to category-location mismatch "
                "for %d product(s)",
                len(unavailable_products),
            )

        return snapshot

    except (ValueError, TypeError, KeyError) as exc:
        raise StockDataUnavailable("Data stok backend tidak valid") from exc


async def fetch_stock_summary(client: httpx.AsyncClient) -> StockSnapshot:
    """Fetch once, with a total 2-second deadline and no retry."""
    try:
        async with asyncio.timeout(2):
            response = await client.get("internal/stock-summary")
            response.raise_for_status()
            return parse_stock_summary(response.json())
    except (httpx.HTTPError, TimeoutError, ValueError) as exc:
        raise StockDataUnavailable("Data stok backend tidak tersedia") from exc


LOCATION_ALIASES = {
    "freezer": ("freezer", "frezer"),
    "etalase": ("etalase", "etalase matang"),
    "gudang": ("gudang",),
}
CATEGORY_ALIASES = {
    "potongan_ayam": ("ayam", "potongan ayam"),
    "minuman": ("minuman",),
    "nasi": ("nasi",),
    "perkedel": ("perkedel",),
    "es_krim": ("es krim",),
    "lainnya": ("lauk", "lainnya"),
    "paket": ("paket",),
}
GENERAL_WORDS = set((
    "cek lihat tampilkan tunjukkan tolong mohon coba stok stock persediaan saldo jumlah "
    "berapa brp bagaimana kondisi apakah ada masih sisa tersisa habis tersedia "
    "semua seluruh total produk barang menu di dari pada untuk yang dan atau "
    "sekarang hari ini dong ya nih kah punya kita toko saya datanya stoknya aja "
    "freezer frezer etalase matang gudang"
).split())


def _contains(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None


def _category_words(
    categories: set[str],
) -> set[str]:
    """Return recognized words for the requested categories."""

    return {
        word
        for category in categories
        for alias in CATEGORY_ALIASES[category]
        for word in alias.split()
    }


def _match_partial_stock_names(
    text: str,
    snapshot: StockSnapshot,
    categories: set[str],
) -> set[str]:
    """Resolve partial product names for stock answers only.

    Exact product and alias matching must be attempted first.

    Partial matching uses complete words from the dynamic stock
    snapshot, without changing the shared Product Context matcher
    or guardrail behavior.

    Regular product queries do not implicitly include packages.
    Package partial matching requires an explicit package query.

    Unknown qualifiers are retained to avoid matching unrelated
    products based on only one recognized word.
    """

    tokens = re.findall(r"\w+", text)

    requested_words = [
        token
        for token in tokens
        if token not in GENERAL_WORDS
    ]

    if not requested_words:
        return set()

    category_words = _category_words(categories)

    # Category-only queries must continue using category routing.
    if not set(requested_words) - category_words:
        return set()

    requested_phrase = " ".join(requested_words)

    candidate_names: set[str] = set()

    if "paket" in categories:
        # Explicit package query: match package names only.
        candidate_names.update(
            normalize_product_context(row.paket_nama)
            for row in snapshot.paket_availability
        )

    else:
        # Regular partial queries must not match package names.
        candidate_names.update(
            normalize_product_context(row.product_name)
            for row in snapshot.items
            if not categories or row.kategori in categories
        )

        # F47-04: isolated products remain valid catalog identities.
        candidate_names.update(
            normalize_product_context(row.product_name)
            for row in snapshot.unavailable_products
            if not categories or row.kategori in categories
        )

    matched_names: set[str] = set()

    for name in candidate_names:
        normalized_name = " ".join(
            re.findall(r"\w+", name)
        )

        if _contains(
            normalized_name,
            requested_phrase,
        ):
            matched_names.add(name)

    return matched_names


def _stock_line(row: StockItem) -> str:
    if not row.track_stock:
        return f"{row.product_name}: Stok produk ini tidak dicatat di sistem."
    return f"{row.product_name} di {row.location} tersisa {row.qty} {row.unit}."


def _package_line(row: PackageStock) -> str:
    if row.available is None:
        return f"{row.paket_nama} tersedia, tidak dibatasi stok komponen."
    answer = f"{row.paket_nama} tersedia {row.available} paket."
    if row.komponen_penghambat:
        answer += f" Komponen penghambat: {row.komponen_penghambat}."
    return answer


def _unavailable_stock_line(row: UnavailableStockProduct) -> str:
    """Explain unavailable stock without inventing a balance."""
    return (
        f"Data stok {row.product_name} belum tersedia karena "
        "terdapat ketidaksesuaian data stok. "
        "Silakan periksa data persediaan di sistem."
    )


def _unavailable_package_line(row: PackageStock) -> str:
    """Withhold package availability when component integrity is uncertain."""
    return (
        f"Data ketersediaan {row.paket_nama} belum tersedia karena "
        "terdapat ketidaksesuaian data stok pada sistem. "
        "Silakan periksa data persediaan."
    )


def build_stock_answer(text: str, snapshot: StockSnapshot) -> str:
    """Build a factual answer from the same snapshot used by the guardrail."""
    normalized = normalize_product_context(text)
    matched = set(match_dynamic_product_context(normalized, snapshot.product_names))
    locations = {loc for loc, aliases in LOCATION_ALIASES.items() if any(_contains(normalized, alias) for alias in aliases)}
    categories = {cat for cat, aliases in CATEGORY_ALIASES.items() if any(_contains(normalized, alias) for alias in aliases)} if not matched else set()

    # Resolve partial names only when exact and alias matching fail.
    if not matched:
        matched = _match_partial_stock_names(
            normalized,
            snapshot,
            categories,
        )

    if matched:
        categories = set()

    # A general query has no explicit product name. Unknown names must not
    # silently turn into a full catalog answer.
    if not matched:
        category_words = _category_words(categories)
        if set(re.findall(r"\w+", normalized)) - GENERAL_WORDS - category_words:
            return "Produk itu belum terdaftar di sistem berdasarkan pencocokan nama. Coba gunakan nama produk sesuai katalog."

    groups: dict[str, list[StockItem]] = {}
    for row in snapshot.items:
        if matched and normalize_product_context(row.product_name) not in matched:
            continue
        if categories and row.kategori not in categories:
            continue
        groups.setdefault(row.product_id, []).append(row)

    lines: list[str] = []
    incomplete = False

    for rows in groups.values():
        if not rows[0].track_stock:
            if matched or categories or not locations:
                lines.append(_stock_line(rows[0]))
            continue
        selected = [row for row in rows if not locations or row.location in locations]
        if matched or categories:
            missing = locations - {row.location for row in rows}
            if missing:
                valid = _allowed_locations(rows[0].kategori)
                impossible = missing - valid
                absent = missing & valid
                if impossible:
                    lines.append(f"{rows[0].product_name} tidak memiliki lokasi stok {', '.join(sorted(impossible))} sesuai kategorinya.")
                if absent:
                    lines.append(f"Data saldo {rows[0].product_name} di {', '.join(sorted(absent))} tidak tersedia pada respons backend.")
                # Show existing balances rather than inventing a zero.
                selected = rows
        lines.extend(_stock_line(row) for row in selected)

    # F47-04: isolated products keep their catalog identities,
    # but no balances from these products may be displayed.
    for row in snapshot.unavailable_products:
        if matched and normalize_product_context(row.product_name) not in matched:
            continue

        if categories and row.kategori not in categories:
            continue

        if locations and not matched:
            relevant_locations = (
                _allowed_locations(row.kategori)
                | row.observed_locations
            )

            if not locations.intersection(relevant_locations):
                continue

        lines.append(_unavailable_stock_line(row))
        incomplete = True

    for row in snapshot.paket_availability:
        if matched and normalize_product_context(row.paket_nama) not in matched:
            continue
        if categories and "paket" not in categories:
            continue
        if locations and not (matched or "paket" in categories):
            continue
        if locations:
            lines.append(f"{row.paket_nama} tidak memiliki saldo per lokasi; ketersediaannya dihitung dari komponen.")

        # The current endpoint does not expose complete package
        # composition. Affected packages cannot be identified reliably.
        if snapshot.unavailable_products:
            lines.append(_unavailable_package_line(row))
            incomplete = True
        else:
            lines.append(_package_line(row))

    if not lines:
        return "Tidak ada data stok dalam cakupan yang diminta pada respons backend."

    if incomplete and (not matched or len(matched) > 1):
        lines.append(
            "Catatan: sebagian data stok belum dapat ditampilkan."
        )

    return "\n".join(lines)
