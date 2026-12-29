# FS-22: DP, Lunas, dan pemisahan eceran dengan pesanan

Diuji 29 Des 2026 di komputer lokal. **Migrasi 0030 dan 0031 belum diterapkan ke Supabase, dan fitur ini belum dicoba di web online.**

| Yang diuji di database (Postgres lokal) | Hasil |
| --- | --- |
| DP terkirim dua kali | Tercatat sekali |
| DP nominal 0, atau dicatat staf dapur | Ditolak |
| DP sudah masuk, pesanan belum diambil | Belum dihitung omzet |
| DP Rp30.000, sisanya QRIS | Draft, lalu lunas setelah dikonfirmasi |
| Sudah lunas sebelum hari pengambilan | Langsung selesai tanpa menerima uang lagi |
| Pesanan dikurangi sampai totalnya di bawah DP | Bisa diproses, kelebihan bayar tetap terlihat |
| Eceran Rp10.000 + pesanan Rp200.000 | Omzet terpisah, jumlahnya Rp210.000 |
| Batal setelah dua kali bayar (QRIS Rp30.000 dan transfer Rp20.000) | Kembali Rp50.000; siapa, kapan, cara, dan alasannya tercatat |
| Jumlah kembali berbeda, cara kosong atau QRIS, atau oleh staf dapur | Ditolak, pesanan tidak berubah |
| Dibatalkan dua kali, atau dibayar dan diproses setelah batal | Ditolak |
| Omzet dan stok setelah pembatalan | Tidak berubah |

Di layar 375×812 dengan server tiruan: catat DP, pelunasan, proses sisa bayar, saring Eceran/Pesanan, dan buka nota. Pembatalan dicoba dengan dan tanpa DP, termasuk catatan pengembaliannya. Hasil cetak nota ke printer, tombol **Serahkan pesanan**, dan nota eceran belum dicoba. Backend: 207 tes lolos.

![DP dan Lunas](dp-lunas-375.jpg)

![Nota pesanan](nota-pesanan-375.jpg)

![Kembalikan DP saat batal](kembalikan-dp-375.jpg)

![Catatan pengembalian DP](riwayat-pengembalian-375.jpg)
