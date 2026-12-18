# AI-09 - Pemulihan Pertanyaan yang Jelas

| Atribut | Keterangan |
|---|---|
| Penyusun | Abdur (ketua) |
| Tanggal | 18 Desember 2026 |
| Base commit | `0b01641` |
| Classifier dan guardrail | E13 dan C2-R4B, tidak berubah |
| Lingkungan | Lokal (macOS, Python 3.11), backend disimulasikan |
| Review AI | Menunggu Ulya dan Meiza |

## Masalah di web demo

Audit 18 Desember di URL publik menemukan pertanyaan wajar yang salah jalur:

| Pertanyaan | Jawaban di web demo |
|---|---|
| jumlah ayam ada berapa | di luar topik |
| hari ini laku berapa | di luar topik |
| bagaimana cara mencatat penggorengan? | di luar topik |
| jumlah ayam di freezer | dicatat sebagai keluhan |
| cara opname stok | dicatat sebagai keluhan |
| minyak diganti kapan | dicatat sebagai keluhan |
| stok yang menipis apa aja | produk belum terdaftar |

Ketujuhnya sekarang masuk jalur yang benar di pengujian lokal. Aturannya ada di [intent-definition.md](../../intent-definition.md) §6.2.1.

## Hasil

Angka adalah jumlah pesan yang masuk jalur yang benar.

| Data | Jumlah | Sebelum | Sesudah |
|---|---:|---:|---:|
| `intent_train.csv` | 560 | 551 | 551 |
| `intent_val.csv` | 135 | 122 | 125 |
| `oos_dev.csv` | 60 | 53 | 53 |
| `oos_val.csv` | 25 | 21 | 21 |
| Pertanyaan audit (dipakai menyusun aturan) | 81 | 46 | 80 |
| Pertanyaan baru (tidak dipakai menyetel aturan) | 31 | 19 | 27 |

- Tidak ada pesan di keempat dataset yang berubah dari benar menjadi salah.
- Kalimat validation tidak dipakai untuk menambah kata kunci. `intent_test.csv`, `oos_test.csv`, dan blind set tidak dibuka.
- Regresi: 1.670 tes lulus, termasuk 39 tes baru. `test_setup.py` dan `test_sop_hybrid_retrieval.py` tidak dijalankan lokal karena butuh `chromadb`.

Pertanyaan audit dan pertanyaan baru disusun penulis perubahan ini, jadi hasilnya bukan ukuran akurasi resmi.

## Keterbatasan

- Empat dari 31 pertanyaan baru masih salah jalur: "berapa banyak ayam yang siap dijual", "dada bawah masih banyak ga", "total duit hari ini berapa", dan "gimana kalau pembayaran qris gagal".
- "jualan hari ini dapat berapa" masuk jalur omzet, tetapi masih dijawab "cakupan omzet belum jelas".
- `confidence` pada pesan yang diarahkan ulang adalah nilai mentah classifier untuk tebakan awalnya.
- "Bagaimana prosedur stock opname?" yang jatuh ke jawaban cadangan di web demo (3 dari 3) tidak ditangani di perubahan ini.
- Belum diuji di URL publik. Uji ulang dilakukan setelah AI service di-deploy ulang.
