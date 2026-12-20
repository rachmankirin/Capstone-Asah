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

## Uji endpoint produksi

Dijalankan Fawwaz pada 19 Desember 2026 dengan payload dan header secret seperti kiriman Telegram, ke `https://madani-backend-madanipos.vercel.app/api/v1/telegram/webhook`. Kode yang di-deploy: PR #102 digabung `main`, dari fork `faizkacu/Capstone-Asah` (`0d48619`). Sumber hasil: [komentar Fawwaz di PR #102](https://github.com/rachmankirin/Capstone-Asah/pull/102).

| Pesan | Hasil |
| --- | --- |
| `/start` | Dibalas petunjuk pemakaian |
| `Berapa stok dada atas?` | Freezer 22 dan etalase 0, sama dengan `GET /stock` |
| `berapa omzet tanggal 22 november` | Omzet dan jumlah transaksi sama dengan `GET /reports/daily` |
| `Bagaimana prosedur membuka toko?` | Dijawab dari SOP |
| `Berapa stoknya?` | 5 tombol pilihan |
| Chat yang tidak terdaftar | Ditolak |
| Riwayat | Semua pertanyaan muncul di `GET /chat-logs` |

`getWebhookInfo` menunjukkan webhook terpasang tanpa error. Permintaan tanpa secret dicek terpisah pada hari yang sama dan ditolak 401.

Setelah PR ini masuk, backend perlu di-deploy ulang dari `main`.

## Uji langsung di aplikasi Telegram

Belum dijalankan. Uji di atas memakai pesan buatan, bukan pesan dari aplikasi Telegram.

- [ ] Akun owner: `Berapa stok dada ayam?` sama dengan halaman Persediaan.
- [ ] Akun owner: `berapa omzet tanggal 22 november` sama dengan halaman Laporan.
- [ ] Akun owner: `Bagaimana prosedur membuka toko?` dijawab dari SOP.
- [ ] Akun owner: `Berapa stoknya?` memunculkan tombol, dan salah satunya bisa ditekan.
- [ ] Akun Telegram lain ditolak.
- [ ] Percakapan muncul di Riwayat Asisten di web.

## Batasan

- Pembatas 30 pesan disimpan di memori tiap instance, sama seperti `/chat`.
- Kalau AI service di Render sedang tidur, pertanyaan pertama bisa dibalas pesan maaf. Kirim ulang setelah beberapa saat.
