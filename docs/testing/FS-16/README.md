# Pengujian FS-16 — Bot Telegram owner

Tanggal: 19 Desember 2026. PJ: Abdur Rachman dan Fawwaz Prayitno.

## Tes otomatis

`backend/tests/telegram.test.ts`, 19 tes dengan Supabase dan AI service tiruan. Seluruh backend: 159 tes lulus, `npm run typecheck` lulus.

| Yang diuji | Hasil |
| --- | --- |
| Secret salah, tidak ada, kosong, atau terlalu pendek | Ditolak, AI service tidak dipanggil |
| Chat belum terdaftar, akun nonaktif, bukan owner, akun terhapus | Ditolak, hanya menerima chat ID miliknya |
| Pesan grup, pesan diedit, body rusak | Diabaikan |
| Pertanyaan biasa dan bertanya balik | Jawaban terkirim, pilihan menjadi tombol |
| `/start`, pesan bukan teks, pesan lebih dari 2.000 karakter | Dibalas tanpa memakai kuota AI |
| AI service mati | Dibalas 200 berisi pesan maaf |
| Pesan ke-31 dalam 15 menit | Dibatasi |

## Uji langsung di Telegram

Belum dijalankan. Menunggu bot dibuat dan environment Vercel diisi.

- [ ] Akun owner: `Berapa stok dada ayam?` sama dengan halaman Persediaan.
- [ ] Akun owner: `berapa omzet tanggal 22 november` sama dengan halaman Laporan.
- [ ] Akun owner: `Bagaimana prosedur membuka toko?` dijawab dari SOP.
- [ ] Akun owner: `Berapa stoknya?` memunculkan tombol, dan salah satunya bisa ditekan.
- [ ] Akun Telegram lain ditolak.
- [ ] Percakapan muncul di Riwayat Asisten di web.

## Batasan

- Pembatas 30 pesan disimpan di memori tiap instance, sama seperti `/chat`.
- Kalau AI service di Render sedang tidur, pertanyaan pertama bisa dibalas pesan maaf. Kirim ulang setelah beberapa saat.
