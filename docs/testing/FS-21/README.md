# FS-21: Transfer, Debit, dan harga ojol

Diuji 29 Des 2026 di komputer lokal. **Migrasi 0028 dan 0029 belum diterapkan ke Supabase, dan fitur ini belum dicoba di web online.**

| Yang diuji di database (Postgres lokal) | Hasil |
| --- | --- |
| Transaksi ojol berisi ayam, nasi, dan paket | Memakai harga ojol; menu tanpa harga ojol memakai harga biasa |
| Offline dan WhatsApp | Tetap harga biasa |
| Total dari layar memakai harga yang salah | Ditolak `TOTAL_MISMATCH` |
| Transfer dan Debit | Draft sampai dikonfirmasi, lalu lunas |
| Transfer gagal | Bisa diganti tunai |

Di layar 375×812 dengan server tiruan: ganti ke Ojol mengubah harga di katalog dan total keranjang, dan Transfer berjalan sampai Lunas. Debit serta kolom Harga Ojol di form Menu dan Paket belum dicoba lewat layar. Backend: 191 tes lolos.

![Harga ojol](harga-ojol-375.jpg)

![Transfer](transfer-375.jpg)
