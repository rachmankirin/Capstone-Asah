# AI-13 — Chatbot bertanya balik

Diuji 13 Desember 2026 di macOS, Python 3.11, di atas AI-06 (#47 `c0e3391`) dan FS-10 (#51 `7596293`).

## Uji otomatis

| Bagian | Perintah | Hasil |
| --- | --- | --- |
| AI service | `python -m pytest` | 694 lulus (637 sebelumnya + 57 baru) |
| Backend | `npm run typecheck && npm test` | 66 lulus |
| Frontend | `npx tsc -b && npx eslint src && npx vite build` | Lulus |

`test_every_option_leads_to_an_answer` mengirim ulang teks setiap pilihan ke classifier E13 dan penyusun jawaban. Semua pilihan terjawab dan tidak ada yang ditanya balik lagi.

## Uji dengan guardrail C2-R4B

Dijalankan di salinan lokal bersama guardrail #42 (`00a1a7c`), dengan katalog 44 produk dari manifest #42 serta jumlah stok dan kategori contoh. Val dan test set tidak dipakai.

| Data | Hasil |
| --- | --- |
| `intent_train.csv` (560) | Bertanya balik pada 16 pertanyaan omzet dan 0 pertanyaan stok; semua pilihannya diterima guardrail dan terjawab |
| `oos_dev.csv` (60) | 53 ditolak, sama seperti sebelum AI-13; dari 7 yang lolos, 1 ditanya balik |

## Uji tampilan 375 px

Panel dijalankan dengan `ChatService`, E13, dan guardrail asli, tetapi backend dan datanya tiruan. Tombol yang diklik dua kali hanya mengirim satu pertanyaan.

![Pilihan jawaban di layar 375 px](pilihan-375px.jpg)

## Belum diuji

End-to-end dengan backend, Supabase, dan AI service yang sudah di-deploy. Ini menunggu AI-06, AI-09, dan FS-10 di-merge.
