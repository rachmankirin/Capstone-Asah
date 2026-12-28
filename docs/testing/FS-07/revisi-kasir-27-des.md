# FS-07: revisi layar kasir dari mitra (27 Des 2026)

Mitra mencoba aplikasi di HP dan meminta tiga hal: jumlah item terlihat waktu ditambahkan, total belanja selalu terlihat di atas, dan empat paket disederhanakan jadi dua.

| Yang diuji | Hasil |
| --- | --- |
| Paket Besar 3 | 2 Dada Atas + 1 Paha Atas |
| Paket Hemat 3 | 2 Paha Bawah + 1 Dada Bawah |
| Dada Atas sisa 1, Paket Besar 4 | 1 Dada Atas + 3 Paha Atas |
| Nasi sisa 2, Paket Besar ditekan 5 kali | Berhenti di 2 |
| Dada Atas sisa 1 dan sudah dibeli satuan, tambah Paket Besar | Memakai Paha Atas |
| Kurangi dari 3 ke 0 | Urutannya kebalikan dari penambahan, keranjang kosong lagi |
| Harga kedua varian Paket Besar dibuat berbeda | Tidak digabung, tampil dengan nama lengkap |

Logika pembagian diuji dengan 7 tes sementara (tidak ikut di-commit karena frontend belum punya test runner). Tampilan dicek di 375×812 dengan server tiruan, belum di web online.

![Katalog dengan penghitung dan total di atas](screenshots/revisi-katalog-375.jpg)

![Keranjang](screenshots/revisi-keranjang-375.jpg)
