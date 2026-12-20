# AI-09 - Guardrail Enhancement

**PIC:** Meiza Zafira

**Tanggal pengujian:** 19 Desember 2026

**Baseline commit:** `a35f23589ab6901bae38f6c705cad10a1aa9398c`

## 1. Tujuan

Enhancement ini meningkatkan kemampuan guardrail chatbot Madani POS
dalam mengenali keluhan operasional, menangani variasi penulisan,
dan menyaring pertanyaan di luar cakupan operasional toko.

Implementasi mempertahankan classifier intent E13, confidence
threshold, dataset, dan mekanisme routing yang sudah tersedia.

## 2. Cakupan Perubahan

### 2.1. QRIS Domain Protection

- Mengenali konteks pembayaran QRIS dan variasi penyebutannya.
- Menolak sementara pertanyaan prosedur QRIS berdasarkan keputusan ketua pada 19 Desember 2026, meskipun prosedur QRIS tersedia dalam korpus SOP. Dukungan chatbot untuk prosedur tersebut ditunda hingga setelah submission.
- Menolak pembayaran QRIS dengan konteks eksternal yang dikenali.
- Mempertahankan keluhan pembayaran operasional yang relevan.

### 2.2. Complaint Evidence

- Menambahkan evidence gangguan aplikasi kasir.
- Menambahkan evidence masalah pencatatan pembayaran tunai.
- Memperluas pengenalan keluhan kualitas makanan.
- Mendukung sejumlah ungkapan keluhan bahasa Sunda dan Jawa.

### 2.3. Context-Aware Typo Handling

- Mengenali variasi penulisan seperti `prnter`, `transksi`,
  `gk`, dan `blm` dalam konteks operasional tertentu.
- Mendukung sapaan, keterangan waktu, dan lokasi sistem.
- Mempertahankan teks asli sebagai input classifier E13.
- Menghindari normalisasi global yang berpotensi meningkatkan
  false acceptance.

### 2.4. External Context Protection

Menambahkan pemeriksaan terhadap konteks eksternal yang dikenali,
termasuk printer pribadi, printer sekolah atau kampus, biaya
pendidikan, dan tagihan pribadi.

### 2.5. Neutral Statement Protection

Mencegah sejumlah pernyataan kondisi normal atau transaksi berhasil
diterima sebagai keluhan ketika classifier memprediksi `keluhan`.

Pemeriksaan dilakukan setelah validasi domain, confidence,
dan ketersediaan operational evidence.

Kontrak `product_context_unavailable` tetap dipertahankan ketika
evidence yang diperlukan tidak tersedia.

## 3. Komponen yang Diubah

| File | Perubahan |
|---|---|
| `domain_rules.py` | Perlindungan QRIS dan konteks eksternal |
| `intent_evidence.py` | Evidence keluhan dan typo kontekstual |
| `guardrail_service.py` | Perlindungan pernyataan netral |
| `test_guardrail_service.py` | Penyesuaian assertion penolakan QRIS |
| `test_qris_domain_enhancement.py` | Pengujian QRIS |
| `test_complaint_scope_enhancement.py` | Pengujian keluhan |
| `test_typo_context_enhancement.py` | Pengujian typo kontekstual |
| `test_external_neutral_protection.py` | Pengujian konteks eksternal dan netral |

## 4. Metode Evaluasi

Pengujian lokal menggunakan classifier E13 aktual melalui
ClassificationService dan GuardrailService.

Setiap pertanyaan dievaluasi dalam tiga kondisi katalog.

| Kondisi | Deskripsi |
|---|---|
| SYNTHETIC | Katalog sintetis Paha Atas, Dada Atas, dan Sayap |
| EMPTY | Katalog tersedia dengan daftar produk kosong |
| UNAVAILABLE | Katalog tidak tersedia |

Evaluasi pengembangan menggunakan dua kelompok skenario.

- Diagnostic utama terdiri atas 50 pertanyaan dan 150 evaluasi.
- Kontrol tambahan terdiri atas 24 pertanyaan dan 72 evaluasi.

Skenario ini digunakan selama pengembangan enhancement.
Hasilnya tidak menggantikan evaluasi independen maupun blind test
resmi AI-09.

## 5. Hasil Diagnostic Utama

| Metrik | Baseline | Setelah enhancement |
|---|---:|---:|
| Total evaluasi | 150 | 150 |
| PASS | 65 | 145 |
| False rejection | 28 | 0 |
| False acceptance | 33 | 0 |
| Indeterminate | 24 | 5 |
| Persentase PASS | 43,33% | 96,67% |

Persentase PASS meningkat sebesar 53,33 poin persentase,
dihitung menggunakan jumlah evaluasi sebelum pembulatan.

Lima evaluasi indeterminate yang tersisa merupakan kontrol
pernyataan netral ketika katalog tidak tersedia.

## 6. Hasil Kontrol Tambahan

| Metrik | Sebelum generalisasi typo | Setelah generalisasi typo |
|---|---:|---:|
| Total evaluasi | 72 | 72 |
| PASS | 48 | 63 |
| False rejection | 10 | 0 |
| False acceptance | 3 | 3 |
| Indeterminate | 11 | 6 |

Tidak ditemukan tambahan false acceptance maupun regresi
pada kasus yang sebelumnya lulus dalam kontrol tambahan.

Tiga false acceptance berasal dari satu pertanyaan yang diuji
dalam tiga kondisi katalog.

> Transaksi pelanggan sudah selesai.

Pernyataan tersebut masih dapat diterima sebagai keluhan.
Perilaku ini sudah ditemukan sebelum generalisasi typo terakhir.

## 7. Automated Regression Tests

Lingkungan pengujian lokal menggunakan Python 3.11.9 dan pytest 9.2.0.

| Pengujian | Hasil |
|---|---:|
| QRIS domain enhancement | 137 passed |
| Complaint scope enhancement | 158 passed |
| Typo context enhancement | 102 passed |
| External and neutral protection | 48 passed |
| Total empat file test enhancement | 445 passed |
| Full AI service regression | 2.284 passed |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |

Sebanyak 222 hasil evaluasi aktual sesuai dengan perilaku kandidat
yang telah disimulasikan, mencakup 150 evaluasi utama dan 72
evaluasi kontrol tambahan.

Kesesuaian replay mencakup hasil yang masih memiliki keterbatasan.

## 8. Cara Menjalankan Pengujian

Jalankan perintah berikut dari direktori `ai-service` menggunakan
virtual environment proyek yang memiliki dependency dan artefak
model yang diperlukan.

### Targeted Regression

    python -m pytest tests/test_guardrail_service.py tests/test_domain_rules.py tests/test_qris_domain_enhancement.py tests/test_complaint_scope_enhancement.py tests/test_typo_context_enhancement.py tests/test_external_neutral_protection.py -q

### Full Regression

    python -m pytest tests -q

## 9. Contoh Perilaku yang Diharapkan

| Pertanyaan | Perilaku |
|---|---|
| Prnter kasir gk berfungsi sejak tadi. | Keluhan operasional |
| Kak, transksi pelanggan blm tercatat. | Keluhan operasional |
| Pembayaran QRIS pelanggan masih blm tercatat. | Keluhan operasional |
| Transaksi biaya sekolah anak saya belum tercatat. | Di luar cakupan |
| Printer kampus saya rusak. | Di luar cakupan |
| Printer kasir tidak mengalami masalah. | Tidak diterima sebagai keluhan |
| Transaksi pelanggan berhasil tercatat. | Tidak diterima sebagai keluhan |
| Bagaimana tata cara pembayaran QRIS? | Prosedur di luar cakupan |

### Dampak terhadap Intent Validation

Perbandingan diagnostik lokal dilakukan terhadap 135 sampel
`intent_val.csv` menggunakan artefak E13 yang sama, threshold
0.39, dan evaluation catalog berisi 44 produk.

Checkpoint pembanding:

- Baseline sebelum enhancement: `5af3c95`.
- Enhancement PR #97: `7a1c419`.

Seluruh prediksi intent dan confidence classifier tetap identik
(135/135). Tiga perubahan keputusan guardrail dan routing
ditemukan pada kelompok SOP QRIS (`GRP112`).

| ID | Pertanyaan | Baseline | Enhancement |
|---|---|---|---|
| VAL0086 | Bagaimana tata cara memproses pembayaran lewat QRIS? | `tanya_sop` | `out_of_scope` |
| VAL0087 | Apa prosedur verifikasi pembayaran QRIS berhasil di kasir? | `tanya_sop` | `out_of_scope` |
| VAL0088 | sop bayar qris di kasir gmn | `tanya_sop` | `out_of_scope` |

Ketiga sampel tetap diprediksi sebagai `tanya_sop` oleh E13,
tetapi ditolak oleh guardrail dengan alasan
`unsupported_qris_procedure`.

| Metrik diagnostik | Baseline | Enhancement |
|---|---:|---:|
| Guardrail accepted | 126/135 | 123/135 |
| Guardrail rejected | 9/135 | 12/135 |
| False rejection berdasarkan label historis | 6,67% | 8,89% |
| Routing accuracy berdasarkan label historis | 92,59% | 90,37% |

False rejection berdasarkan label historis meningkat sebesar
2,22 poin persentase, sedangkan routing accuracy turun sebesar
2,22 poin persentase. Perubahan ini merupakan konsekuensi
pembatasan sementara prosedur QRIS, bukan perubahan prediksi
classifier E13.

Tidak ditemukan perubahan keputusan pada sampel non-QRIS.
Kelima sampel omzet QRIS juga mempertahankan keputusan sebelumnya.

Label dataset historis tidak diubah. Pengujian ini merupakan
diagnostic replay lokal, bukan pengulangan official validation,
historical OOS test, maupun fresh blind evaluation.

Hasil blind resmi 19/30 OOS rejection dan 4/30 valid false
rejection tetap merujuk pada checkpoint C2-R4B `d37b57b`.
Hasil tersebut tidak digunakan sebagai pengukuran performa
enhancement PR #97.

## 10. Keterbatasan

- Pembatasan prosedur QRIS belum mencakup seluruh variasi bahasa.
  VAL0089 tetap ditolak dengan alasan `no_operational_evidence`,
  sedangkan VAL0090 tetap diterima sebagai `tanya_sop`.
- Tidak dilakukan perubahan aturan tambahan berdasarkan hasil
  diagnostic replay tersebut.

- Dukungan typo masih berbasis pola kontekstual yang terbatas.
- Bahasa informal dan bahasa daerah belum mencakup seluruh variasi.
- Beberapa pernyataan netral masih berpotensi diterima sebagai keluhan.
- Penanganan pertanyaan multi-intent memerlukan evaluasi terpisah.
- Katalog tidak tersedia dapat menghasilkan keputusan indeterminate.
- Pengujian lokal belum menjadi bukti deployment production.

## 11. Batas Perubahan

Enhancement ini mempertahankan komponen berikut.

- Model dan artefak classifier intent E13.
- Dataset training, validation, test, dan blind test resmi.
- Confidence threshold.
- Routing recovery.
- Model analisis sentimen.
- RAG SOP dan corpus SOP.
- Kontrak API chatbot.
- Backend, frontend, dan skema database.

## 12. Referensi

- [Dokumentasi AI-09](README.md)
- [Blind evaluation protocol](blind_protocol.md)
- [Guardrail integration](guardrail-integration.md)
- [Routing recovery](routing-recovery.md)
