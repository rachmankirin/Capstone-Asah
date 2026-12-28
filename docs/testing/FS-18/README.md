# FS-18: pesanan untuk tanggal lain

Diuji 29 Des 2026 di komputer lokal. **Migrasi 0027 belum diterapkan ke Supabase dan fitur ini belum dicoba di web online.**

Database (migrasi 0001–0027 di Postgres lokal, PGlite):

| Yang diuji | Hasil |
| --- | --- |
| Simpan pesanan 300 potong saat stok 20 | Tersimpan; stok dan omzet tidak berubah |
| Diproses saat stok kurang | Ditolak, pesanan tetap menunggu |
| Diubah jadi 250, lalu diproses saat stok 260 | Transaksi dibuat, stok jadi 10 |
| Diproses dua kali | Tidak jadi transaksi dobel |
| Total di layar sudah tidak cocok, atau pelakunya staf dapur | Ditolak |
| Batal tanpa alasan, atau memproses pesanan yang sudah batal | Ditolak |
| Akses langsung tanpa login | Tertutup |

Backend: 191 tes lolos, termasuk 10 tes baru. Di layar 375×812 dengan server tiruan: catat, ubah, batal, dan proses tunai berjalan. Proses QRIS belum dicoba lewat layar.

![Daftar](terjadwal-375.jpg)

![Form](form-375.jpg)
