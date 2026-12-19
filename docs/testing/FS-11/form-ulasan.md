# Form tambah ulasan di tab Ulasan — 19 Desember 2026

Diuji di 375×812 dengan API tiruan. Belum diuji dengan AI service dan database demo.

| Skenario | Hasil |
| --- | --- |
| Kolom kosong atau hanya spasi | Tombol nonaktif |
| Ulasan positif dan negatif | Tersimpan, label dan keyakinan tampil, daftar diperbarui |
| AI service gagal memberi label | Pesan "tersimpan, tetapi sentimennya belum bisa dianalisis", kolom dikosongkan |
| Batas kirim terlampaui (429) | Pesan dari backend tampil, teks tidak hilang |
| Koneksi putus setelah ulasan tersimpan | Daftar dimuat ulang, owner diminta memeriksa sebelum mengirim lagi |
| Tombol ditekan dua kali cepat | Hanya satu ulasan terkirim |
| Tampilan HP | Tombol 129×44 px, tidak ada geser ke samping |

`npx tsc -b`, `npx eslint src`, dan `npx vite build` lulus.

![Form ulasan di HP](screenshots/form-ulasan-375.jpg)

## Uji langsung di web demo

- [ ] Ulasan positif dan negatif mendapat label dari AI service.
- [ ] Label tampil di daftar dan ringkasan setelah halaman dimuat ulang.
