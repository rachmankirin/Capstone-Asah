# Data Science (DS) — Madani Fried Chicken

Dokumentasi dan artefak Data Science untuk web app Madani Fried Chicken.

## Struktur Direktori
- `datasets/`: Data bersih tanpa identitas (`transactions_20261122.csv`, `stock_movements_20261122.csv`, intent, dan sentimen). Data mentah dari UMKM tidak masuk ke repositori.
- `scripts/`: Generator data seed (`generate_seed_20261122.py`), script pipeline, dan job prediksi stok.
- `notebooks/`: Data wrangling, EDA (`DS-07`), dan model prediksi (`DS-08`).
- `dashboard/`: Dasbor analitik Streamlit (`DS-09`).

---

## Data Seed Transaksi & Mutasi Stok (DS-03)

Dataset seed disimulasikan untuk tanggal **22 November 2026 (Minggu)** sesuai ketentuan di `docs/data-dictionary.md` dan `docs/database-schema.md`.

### 1. File Dataset
- `datasets/transactions_20261122.csv`: 1.899 baris item transaksi dari 370 transaksi (`confirmed`, `tunai`/`qr`, `offline`/`whatsapp`/`ojol`).
- `datasets/stock_movements_20261122.csv`: 1.410 baris mutasi stok kronologis (`masuk`, `goreng`, `jual`, `alokasi_perkedel`, `sisa_ke_perkedel`, `produksi_perkedel`).

### 2. Cara Pembuatan
Data dibuat menggunakan script generator deterministik di `scripts/generate_seed_20261122.py`:
- Pola transaksi mengikuti kurva jam operasional 08:00–20:25 WIB dengan dua puncak jam sibuk (makan siang 11:30–13:30 dan makan malam 17:30–19:30).
- Mutasi goreng (`freezer` → `etalase`) dijadwalkan dalam 5 kloter (07:45, 10:45, 12:45, 16:15, 18:15 WIB).
- Alokasi perkedel dari potongan dada bawah mentah dicatat saat pemotongan pagi (07:30 WIB), dan sisa etalase saat tutup toko dialihkan ke perkedel (20:30 WIB).

### 3. Validasi & Rekonsiliasi (100% Lolos)
- **Rekonsiliasi Penjualan:**
  - Tepat 796 potong ayam terjual (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218).
  - Tepat 51 minuman terjual (Es Teh 20, Es Rasa 10, Thai Tea 6, Lemon Tea 5, Prima Cup 5, TBL Pet 5).
- **Saldo Non-Negatif:** Saldo di freezer, etalase, dan gudang tidak pernah `< 0` di setiap titik waktu.
- **Konsistensi Ledger (`v_stock_reconciliation = 0`):** Selisih antara saldo akhir dengan akumulasi `total_movement_in - total_movement_out` adalah 0 untuk seluruh produk dan lokasi.

### 4. Label dan Keterbatasan Data Dummy
- Semua baris memiliki kolom `is_dummy = TRUE`.
- **Keterbatasan:** Data ini disimulasikan untuk 1 hari operasional normal tanpa anomali cuaca ekstrem, tanpa transaksi void/dibatalkan (seed hanya transaksi sah/confirmed), dan distribusi menu paket vs satuan menggunakan estimasi proporsional (~55% paket, ~45% satuan).
