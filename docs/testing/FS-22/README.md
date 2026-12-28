# FS-22: DP, Lunas, dan pemisahan eceran dengan pesanan

Diuji 29 Des 2026 di komputer lokal. **Migrasi 0030 belum diterapkan ke Supabase, dan fitur ini belum dicoba di web online.**

| Yang diuji di database (Postgres lokal) | Hasil |
| --- | --- |
| DP terkirim dua kali | Tercatat sekali |
| DP nominal 0, atau dicatat staf dapur | Ditolak |
| DP sudah masuk, pesanan belum diambil | Belum dihitung omzet |
| DP Rp30.000, sisanya QRIS | Draft, lalu lunas setelah dikonfirmasi |
| Sudah lunas sebelum hari pengambilan | Langsung selesai tanpa menerima uang lagi |
| Pesanan dikurangi sampai totalnya di bawah DP | Bisa diproses, kelebihan bayar tetap terlihat |
| Eceran Rp10.000 + pesanan Rp200.000 | Omzet terpisah, jumlahnya Rp210.000 |

Di layar 375×812 dengan server tiruan: catat DP, pelunasan, proses sisa bayar, saring Eceran/Pesanan, dan buka nota. Hasil cetak nota ke printer, tombol **Serahkan pesanan**, dan nota eceran belum dicoba. Backend: 199 tes lolos.

![DP dan Lunas](dp-lunas-375.jpg)

![Nota pesanan](nota-pesanan-375.jpg)
