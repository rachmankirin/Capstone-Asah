# FS-07: revisi layar kasir (29 Des 2026)

Dicek di 375×812 dengan server tiruan, belum di web online. Getar dicek lewat panggilan `navigator.vibrate`, **belum dirasakan di HP asli**.

| Yang diuji | Hasil |
| --- | --- |
| Tekan Tambah pada Paket Besar | Langsung 2 |
| Ketik 7 | 4 Dada Atas + 3 Paha Atas |
| Ketik 500, stok hanya cukup 24 | Jadi 24 dan muncul pesan |
| Kotak dikosongkan | Kembali ke jumlah sebelumnya |
| 1 paket saja | Proses pesanan terkunci, muncul "minimal 2" |
| 1 Paket Besar + 1 Paket Hemat | Boleh |
| Transaksi membuat stok menipis | Bergetar sekali dan muncul nama menunya |

![Katalog](screenshots/ketik-jumlah-375.jpg)
