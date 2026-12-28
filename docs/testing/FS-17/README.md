# FS-17: pajak, surcharge, dan biaya antar

Diuji 29 Des 2026 di komputer lokal. **Migrasi 0026 belum diterapkan ke Supabase dan fitur ini belum dicoba di web online.**

Seluruh migrasi (0001–0026) dijalankan di Postgres lokal (PGlite), lalu fungsinya dipanggil langsung:

| Yang diuji (harga menu Rp14.750) | Hasil |
| --- | --- |
| Panggilan dari backend lama, tanpa parameter baru | Tersimpan, total Rp14.750 |
| Makan di tempat | Pajak Rp1.475 |
| Surcharge 5% (737,5) | Dibulatkan jadi Rp738 |
| Permintaan yang sama dikirim ulang | Tidak jadi transaksi dobel |
| Dikirim ulang dengan biaya berbeda | Ditolak |
| Biaya antar pada pesanan bukan antar, atau negatif | Ditolak |
| Total dari layar belum memuat pajak | Ditolak `TOTAL_MISMATCH` |
| Omzet di `v_daily_sales` dan saat tutup toko | Sama, tidak memuat pajak dan biaya antar |

Backend: 181 tes lolos, termasuk 8 tes baru. Tampilan dicek di 375×812 dengan server tiruan: 3 Paket Besar, makan di tempat, lewat jam 20.00, totalnya Rp56.925.

![Keranjang](keranjang-375.jpg)
