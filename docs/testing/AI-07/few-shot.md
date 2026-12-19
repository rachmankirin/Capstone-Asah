# AI-07: Uji contoh few-shot pada prompt SOP (D20)

Status: **menunggu uji dengan Gemini asli.** Belum boleh di-merge sebelum tabel hasil diisi.

## Yang dibandingkan

Prompt lama (tanpa contoh) dan prompt baru (dengan dua contoh fiktif), memakai retriever R3, schema JSON, dan grounding validator yang sama. Pertanyaannya sembilan: tujuh ada di SOP, dua tidak ada (suhu freezer dan uang palsu).

Dari folder `ai-service`, dengan `GEMINI_API_KEY` di `.env`:

    python -m scripts.compare_sop_prompt

Script ini melakukan 54 panggilan Gemini (9 pertanyaan, 2 prompt, 3 putaran) dan tidak memakai failover, jadi jawaban yang ditolak validator kelihatan.

## Hasil

| Prompt | Sesuai | Ditolak validator | Gagal dari penyedia | Rata-rata |
| --- | ---: | ---: | ---: | ---: |
| lama | | | | |
| few-shot | | | | |

Tanggal, model, dan penguji:

## Syarat dipakai

- Jumlah sesuai pada few-shot minimal sama dengan prompt lama.
- Jumlah ditolak tidak bertambah.
- Jawaban dibaca manual: isinya benar dan bahasanya lebih mudah dipahami.
- Rata-rata waktu tidak mendekati batas waktu Gemini.

Kalau salah satu tidak terpenuhi, PR ditutup dan prompt lama tetap dipakai.

## Tes otomatis

1.937 tes lulus di lokal. `test_setup.py` dan `test_sop_hybrid_retrieval.py` tidak dijalankan di lokal karena membutuhkan ChromaDB; keduanya dijalankan CI.
