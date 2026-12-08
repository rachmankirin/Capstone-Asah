<!--
  KERANGKA README — Tim A26-CS177
  Setiap bagian punya komentar "Diisi:" berisi kode tugas PRD + checklist worksheet yang dipenuhi.
  Komentar HTML seperti ini tidak tampil di GitHub; hapus saat bagiannya sudah final.
  Tanda [TODO] = wajib diganti sebelum 20 Des 2026.
-->

# Madani POS & Stok

**Sistem POS Kasir & Manajemen Stok Harian Berbasis Web dengan Fitur Chatbot Asisten Pemantauan Owner pada Madani Fried Chicken**

Capstone Project Asah 2026 led by Dicoding supported by GoTo · Tim **A26-CS177** · Mitra UMKM: Madani Fried Chicken, Kota Serang

| Tautan | URL |
| --- | --- |
| Aplikasi web (mobile-first) | [TODO] |
| Dokumentasi API AI service (Swagger) | [TODO]/docs |
| Dasbor analisis (Streamlit) | [TODO] |
| Video demo (10 menit) | [TODO] |
| Panduan pengguna | [docs/user-guide.md](docs/user-guide.md) |

> Aplikasi ini adalah prototype/MVP untuk demonstrasi dan validasi bersama UMKM, bukan sistem produksi. Sebagian data adalah data dummy; lihat [Data](#7-data).

## Daftar isi

1. [Latar belakang](#1-latar-belakang)
2. [Solusi dan fitur](#2-solusi-dan-fitur)
3. [Arsitektur](#3-arsitektur)
4. [Tech stack](#4-tech-stack)
5. [Struktur repo](#5-struktur-repo)
6. [Cara menjalankan](#6-cara-menjalankan)
7. [Data](#7-data)
8. [Analisis dan model Data Science](#8-analisis-dan-model-data-science)
9. [Model AI dan chatbot](#9-model-ai-dan-chatbot)
10. [API](#10-api)
11. [Pengujian](#11-pengujian)
12. [Keterbatasan](#12-keterbatasan)
13. [Sumber data dan library](#13-sumber-data-dan-library)
14. [Tim](#14-tim)
15. [Kontribusi tim](#15-kontribusi-tim)

---

## 1. Latar belakang

<!-- Diisi: Ketua · Checklist FS B3, DS F3 -->

Madani Fried Chicken adalah UMKM ayam goreng di Kota Serang yang buka setiap hari pukul 08.00–20.00 WIB dan berbelanja sekitar 50 kg ayam mentah setiap 2–3 hari. Seluruh pencatatan stok potongan ayam (freezer dan etalase), stok minuman dan es krim, transaksi kasir, dan laporan harian masih dilakukan di kertas yang terpisah per divisi.

Dampaknya:

- Kasir dan admin WhatsApp harus mengecek ke dapur sebelum bisa mengonfirmasi pesanan, terutama Paket Besar yang membutuhkan stok Paha Atas atau Dada Atas.
- Stok minuman dicatat dengan sistem centang yang rawan salah saat stock opname.
- Owner baru melihat omzet dan sisa stok saat toko tutup.

Sumber: wawancara dengan pengelola UMKM pada 18 Oktober 2026.

## 2. Solusi dan fitur

<!-- Diisi: Ketua · Status diperbarui tiap akhir minggu -->

Web app mobile-first untuk tiga pengguna: **Staf Dapur/Gudang**, **Kasir**, dan **Owner**.

Status per 7 Des 2026:

| Fitur | Jenis | Path | Status |
| --- | --- | --- | --- |
| Authentication berbasis role | Wajib | FS | Selesai |
| Manajemen stok dua tahap (Freezer → Etalase) + alokasi perkedel | Wajib | FS | Selesai |
| POS kasir dengan pengurangan stok otomatis | Wajib | FS | Selesai |
| Stock opname terkunci | Wajib | FS | Selesai |
| Dashboard penjualan | Wajib | FS | Berjalan: endpoint laporan selesai, halaman menyusul |
| Klasifikasi intent (4 intent) + AI service FastAPI | Wajib | AI | Berjalan: setup AI service selesai, model intent sedang direview, endpoint belum |
| Handling error & failover (Gemini → Ollama) | Wajib | AI + FS | Berjalan: validasi dan error backend selesai, failover AI belum |
| Data wrangling, EDA jam sibuk penggorengan, rekomendasi | Wajib | DS | Selesai; rekomendasi masih baseline dari data dummy |
| Chatbot RAG untuk SOP toko | Tambahan | AI | Belum; ChromaDB sudah disiapkan |
| Sentiment analysis ulasan | Tambahan | AI | Belum |
| Dasbor analisis interaktif | Tambahan | DS | Selesai (dasbor Streamlit lokal siap; deploy URL menyusul) |
| Prediksi kebutuhan stok harian | Tambahan | DS | Selesai (model Ridge dievaluasi di data dummy; integrasi web menyusul) |
| Peringatan stok menipis | Tambahan | FS | Selesai; nilai batas minimum menunggu Mas Fawad |
| Payment gateway (QR) | Tambahan | FS | Belum |

**Alur utama:** input stok freezer → mutasi goreng ke etalase → transaksi kasir → stock opname terkunci → owner memantau lewat dashboard dan chatbot.

Owner dapat mengoreksi beberapa saldo stok produk sekaligus berdasarkan hitung fisik. Staf Dapur dan Owner mencatat pemakaian bahan serta jumlah perkedel yang benar-benar dihasilkan. Ledger bahan menyimpan alokasi, sisa goreng, pemakaian, dan koreksi Owner. Saldo lintas hari dihitung dari mutasi operasional, termasuk saldo awal hasil hitung fisik. [Prosedur saldo awal](docs/database-schema.md#fs-06--ledger-bahan-perkedel-dan-koreksi-persediaan)

**Di luar scope:** chatbot pemesanan pelanggan di WhatsApp, jadwal shift dan payroll, resep/HPP/data finansial keluarga, pengadaan perangkat keras.

## 3. Arsitektur

<!-- Diisi: Ketua + FS · Sesuaikan dengan keputusan final di dokumen system design -->

```mermaid
flowchart TD
    U[HP Staf Dapur, Kasir, Owner] --> FE[Frontend React + Vite<br/>Vercel]
    FE -->|Axios /api/v1| BE[Backend Express + Joi]
    BE -->|SQL + fungsi stok| DB[(Supabase PostgreSQL)]
    BE -->|/chat, /analyze-sentiment| AI[AI service FastAPI<br/>intent, routing, sentimen, ChromaDB]
    AI -->|data stok/omzet internal| BE
    AI -->|generation utama| GM[Gemini API]
    AI -.->|cadangan| SLM[Ollama SLM]
    DS[Pipeline DS] <--> DB
    ST[Dasbor Streamlit] --> DB
```

- Frontend hanya memanggil backend; backend satu-satunya pemegang kunci database dan pemanggil AI service.
- Setiap perubahan stok dicatat sebagai ledger (`stock_movements`) dan saldo tidak bisa negatif.
- Jika Gemini gagal, AI service beralih ke Ollama; jika keduanya gagal, AI service membalas dengan fallback response tanpa crash.

## 4. Tech stack

<!-- Diisi: semua path · Checklist FS B13–B16 -->

| Lapisan | Teknologi |
| --- | --- |
| Frontend | React 19.3.1, Vite 8.1.4, Tailwind 4.3.3, Axios 1.21.0 |
| Backend | Express 5, TypeScript, Joi, Vitest |
| Database & auth | Supabase (PostgreSQL, Auth) |
| AI service | FastAPI, Python 3.11, Pydantic, ChromaDB, Gemini API, Ollama sebagai cadangan ([TODO] model terpilih) |
| Data science | Python, [TODO] library, Streamlit |
| Deployment | Vercel (frontend), [TODO] (backend), [TODO] (AI service) |

## 5. Struktur repo

```text
├── frontend/        # React + Vite + Tailwind (FS)
├── backend/         # Express + Joi; supabase/ berisi migrasi, fungsi stok, view, seed
├── ai-service/      # FastAPI, model intent & sentimen, RAG
├── data-science/    # notebooks, datasets, scripts, dashboard Streamlit
└── docs/            # system design, OpenAPI, data dictionary, user guide
```

## 6. Cara menjalankan

<!-- Diisi: FS (frontend, backend), AI (ai-service), DS (data-science) · Checklist Gen AI PP-B "cara menjalankan model" -->

**Prasyarat:** Node.js ≥ 20, Python 3.11 (AI service memakai `asyncio.timeout`), akun Supabase, API key Gemini, Ollama (opsional, cadangan chatbot RAG).

```bash
git clone https://github.com/rachmankirin/Capstone-Asah.git
cd Capstone-Asah
```

Salin `.env.example` menjadi `.env` di tiap folder lalu isi nilainya (backend butuh `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`, `INTERNAL_SERVICE_TOKEN`; frontend cukup `VITE_API_BASE_URL=http://localhost:3000/api/v1`).

| Service | Perintah | Port |
| --- | --- | --- |
| Backend | `cd backend && npm install && npm run dev` | 3000 |
| Frontend | `cd frontend && npm install && npm run dev` | 5173 |
| AI service | `cd ai-service && pip install -r requirements.txt && uvicorn app.main:app --reload` | [TODO saat FS-10/AI track] |
| Dasbor | `cd data-science/dashboard && pip install -r requirements.txt && streamlit run app.py` | 8501 |

**Seed data dummy:** katalog master (44 produk + resep paket) dan data operasional demo sudah dimuat di project Supabase demo; skrip akun demo tersedia di `backend/supabase/seed/seed_users.mjs` (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SEED_PASSWORD` lewat environment). Impor seed historis DS-03 dari `data-science/datasets/` menyusul importer-nya (keputusan Q2).

**Akun demo:** `owner-seed@madani.local` (owner), `kasir-seed@madani.local` (kasir), `staf_dapur-seed@madani.local` (staf dapur) — password = nilai `SEED_PASSWORD` yang dipakai saat menjalankan skrip; akun `@gmail.com` hasil signup tetap nonaktif sampai owner mengaktifkannya.

## 7. Data

<!-- Diisi: DS-02, DS-03, DS-04 (Abdur, Anggun) · Checklist DS F15, F18, F20; risiko PP-E "label dan keterbatasan data dummy di README" -->

### Sumber data

| Dataset | Sumber | Primer / dummy | Cara dibuat |
| --- | --- | --- | --- |
| Harga jual dan estimasi pengeluaran stok | Pengelola Madani Fried Chicken | Primer (estimasi) | Catatan rekap 22 Nov 2026 dari Mas Fawad |
| Transaksi harian (`transactions_20261122.csv`) | Dibuat tim DS (`scripts/generate_seed_20261122.py`) | **Dummy** | 823 baris item transaksi merekonsiliasi 796 potong ayam + 51 minuman sesuai rekap 22 Nov, dilengkapi 20 transaksi paket untuk pengujian FS-07 |
| Mutasi stok (`stock_movements_20261122.csv`) | Dibuat tim DS (`scripts/generate_seed_20261122.py`) | **Dummy** | 811 mutasi stok kronologis (masuk supplier, 5 kloter goreng mulai 07:30, jual, alokasi/produksi pagi/sisa perkedel, stok awal produk lain aman); saldo non-negatif dan ledger konsisten di simulasi generator |
| Transaksi & mutasi stok bulanan (`transactions_202611_month.csv`, `stock_movements_202611_month.csv`) | Dibuat tim DS (`scripts/generate_dataset_month.py`) | **Dummy** | Simulasi 30 hari penuh (1–30 Nov 2026): 20.130 baris item (10.541 transaksi) dan 19.780 mutasi stok untuk EDA DS-07 & prediksi DS-08; hari Minggu 22 Nov tetap merekonsiliasi 796 ayam + 51 minuman + 20 paket (menggantikan file 22 Nov bila diimpor ke demo multi-hari) |
| Dataset intent (`intent_train.csv`, `intent_val.csv`, `intent_test.csv`, `oos_dev.csv`, `oos_val.csv`, `oos_test.csv`) | Tim DS & AI (`scripts/generate_intent_dataset.py`, acuan `docs/intent-definition.md`) | **Manual / Sintetis** | 831 baris teks 4 intent (`cek_stok_potongan`, `cek_omzet`, `tanya_sop`, `keluhan`) split ~66/17/17 per `group_id` (~62/19/19 untuk `tanya_sop` dan `keluhan` karena minimum 30 per val/test) dengan stratifikasi sub-topik (train 560, val 135, test 136, test 100% manual) + 110 baris out-of-scope (dev 50 untuk menyusun aturan domain, val 25, test 35). Dilengkapi variasi formal, informal, typo, singkatan, Sunda, dan Jawa Serang. Bebas duplikat dan tanpa kebocoran data |
| Dataset sentimen ulasan (`sentiment_train.csv`, `sentiment_val.csv`, `sentiment_test.csv`) | Tim DS (`scripts/generate_sentiment_dataset.py`, acuan `docs/intent-definition.md` §7) | **Manual / Sintetis** | 320 baris ulasan berbahasa Indonesia 2 label (`positif`: 160, `negatif`: 160, rasio 1,00x) split 70/15/15 (train 224, val 48, test 48, test 100% manual); variasi formal, informal, Sunda, dan Jawa Serang; bebas duplikat & identitas pribadi; 12 kalimat ambigu dibuang |

Semua baris dummy di database ditandai `is_dummy = true`. Keterbatasan data dummy seed 22 Nov dijelaskan di [data-science/README.md](data-science/README.md). Data mentah dari UMKM tidak disimpan di repo.

### Pengolahan data

Data seed 22 Nov diproses dan divalidasi dengan aturan ketat:
- **Missing values & duplikasi:** 0 missing values pada kolom wajib, nomor unik transaksi dan item unik.
- **Integritas stok:** Saldo fisik pada `freezer`, `etalase`, dan `gudang` dijamin selalu `>= 0` di setiap detik operasional (07:15–20:35 WIB).
- **Rekonsiliasi di simulasi generator:** Akumulasi pergerakan mutasi tepat sama dengan saldo akhir hasil simulasi. `v_stock_reconciliation` di database baru bisa dicek setelah impor, dan hasilnya bergantung pada strategi impor (open-questions Q2). Total daun transaksi tepat 796 potong ayam (Dada Atas 125, Paha Atas 133, Sayap 94, Paha Bawah 226, Dada Bawah 218) dan 51 minuman.

### Kamus data

Lengkap di [docs/data-dictionary.md](docs/data-dictionary.md). Ringkasan tabel utama:

| Tabel | Isi |
| --- | --- |
| `products`, `paket_items` | Menu, kategori, unit, harga, dan resep paket |
| `stock_thresholds` | Batas minimum stok per produk per lokasi |
| `stock_movements` | Ledger perubahan stok per potongan, lokasi, dan waktu |
| `transactions`, `transaction_items` | Transaksi kasir dan itemnya |
| `opname_sessions`, `opname_items` | Sesi stock opname dan selisih fisik |
| `chat_logs` | Riwayat pertanyaan dan jawaban chatbot |

### Keterbatasan data

- Data transaksi historis UMKM belum tersedia dalam jangka panjang; dataset 30 hari (`1–30 Nov 2026`) merupakan simulasi dummy (`is_dummy = TRUE`) yang diskalakan dari satu hari rekap primer 22 November 2026 (796 ayam + 51 minuman).
- Pola musiman (hari libur nasional, promo khusus, atau cuaca ekstrem), rincian komposisi varian minuman/paket harian, serta rasio konversi perkedel merupakan asumsi simulasi untuk pengujian sistem, EDA, dan baseline pemodelan.
- Model dan rekomendasi jadwal goreng perlu dikalibrasi ulang setelah data transaksi riil dari penggunaan aplikasi kasir terkumpul.

## 8. Analisis dan model Data Science

<!-- Diisi: DS-01, DS-07, DS-08 (Abdur, Anggun) · Checklist DS F4, F6, F7, F23–F26 -->

### Pertanyaan bisnis

1. Jam berapa penggorengan ayam paling sibuk, dan kapan kloter goreng sebaiknya dijadwalkan?
2. Bagaimana tren penjualan per jenis potongan dan Paket Besar?
3. Berapa rasio sisa ayam yang dialokasikan menjadi perkedel?

### Temuan dan rekomendasi

Analisis dilakukan pada dataset operasional dummy 1 bulan (`1–30 Nov 2026`, notebook [DS-07_eda_operasional_madani.ipynb](data-science/notebooks/DS-07_eda_operasional_madani.ipynb)):

1. **Jam sibuk penggorengan & rekomendasi jadwal kloter (Q1):** Puncak penjualan harian terjadi pada **jam makan siang (11:00–12:30 WIB, rata-rata 103,2 potong/jam di pukul 11:00)** dan **makan malam (18:15–20:00 WIB, rata-rata 74,9 potong/jam di pukul 19:00)**, tanpa transaksi sebelum toko buka pukul 08:00 WIB. **Rekomendasi awal untuk staf dapur:** jalankan 5 kloter goreng terstruktur — Kloter 1 pukul **07:30 WIB** (~19% target harian), Kloter 2 (terbesar) pukul **10:30–10:45 WIB** (~28%) sebelum puncak makan siang, Kloter 3 pukul **12:45 WIB** (~17%), Kloter 4 pukul **16:15 WIB** (~15%), dan Kloter 5 pukul **18:15 WIB** (~21%, kurangi porsinya pada Senin–Kamis agar sisa etalase malam minimal). *(Catatan: jam kloter dan proporsi porsi ini mencerminkan asumsi simulasi generator sehingga menjadi baseline awal yang perlu dikalibrasi ulang dengan data kasir asli.)*

   ![Jam Sibuk Penggorengan vs Penjualan](data-science/notebooks/figures/fig1_jam_sibuk_goreng_vs_jual.png)

2. **Tren penjualan per potongan & Paket Besar (Q2):** Penjualan mingguan terendah pada **Senin** (rata-rata 452 potong/hari) dan memuncak pada **Sabtu–Minggu** (762–785 potong/hari). Dari baris daun 30 hari (total 18.416 potong ayam), **Paha Bawah** (5.230 potong; 28,4%) dan **Dada Bawah** (5.044 potong; 27,4%) menjadi potongan paling laris, diikuti Paha Atas (16,7%), Dada Atas (15,7%), dan Sayap (11,8%). Total penjualan menu paket adalah **537 paket** (~**2,9%** dari total potongan ayam terjual); khusus di dalam kategori paket, **Paket Besar** (Dada Atas & Paha Atas) menyumbang **267 paket (49,7% dari penjualan paket)** — sehingga ketersediaan stok Dada Atas dan Paha Atas di etalase penting dijaga menjelang jam makan siang dan akhir pekan.

   ![Tren Penjualan Harian](data-science/notebooks/figures/fig2_tren_harian_potongan.png)
   ![Komposisi Potongan & Paket](data-science/notebooks/figures/fig3_komposisi_potongan_paket.png)

3. **Rasio sisa ayam untuk perkedel (Q3):** Dari total **18.912 potong** ayam yang digoreng selama 30 hari, sisa etalase saat tutup toko pukul 20:30 WIB rata-rata hanya **16,5 potong/hari** (**2,62%** dari total goreng, total 496 potong) dan seluruhnya masuk saldo bahan perkedel (`sisa_ke_perkedel`). Staf dapur memproduksi perkedel setiap pagi dari potongan mentah hari itu ditambah sisa goreng kemarin: dari **776 potong bahan terpakai** (292 mentah + 484 sisa goreng) tercatat **1.232 buah perkedel** (rasio konversi **1,59 buah perkedel per potong ayam**); sisa goreng 30 Nov (12 potong) masih menjadi saldo bahan. Sebanyak **730 buah (59,3%)** terjual ke pelanggan dan **502 buah (40,7%)** dihapus lewat `koreksi` sisa harian agar stok gudang tidak menumpuk. Porsi buangan ini asumsi generator; bila data asli menunjukkan angka serupa, produksi pagi sebaiknya dikurangi mengikuti rata-rata perkedel terjual per hari.

   ![Rasio Sisa Ayam ke Perkedel](data-science/notebooks/figures/fig4_rasio_perkedel.png)

### Model prediksi kebutuhan stok harian

Evaluasi dilakukan berbasis waktu pada penjualan harian 5 potongan ayam (`transactions_202611_month.csv`, notebook [DS-08_prediksi_stok_harian.ipynb](data-science/notebooks/DS-08_prediksi_stok_harian.ipynb)): warm-up lag 1–7 Nov, **train** 8–23 Nov (80 observasi), dan **test** 24–30 Nov (35 observasi / 1 minggu penuh).

| Model | MAE | RMSE | MAPE (%) | Catatan |
| --- | ---: | ---: | ---: | --- |
| Baseline (Seasonal Naive `lag_7`) | 2,97 | 3,88 | 2,69% | Prediksi = penjualan hari yang sama 7 hari lalu |
| Ridge Regression (Kalender saja) | 6,59 | 8,31 | 5,69% | Hanya `day_of_week`, `is_weekend`, `is_friday`, one-hot potongan |
| **Ridge Regression (Fitur Lengkap)** | **3,26** | **4,15** | **2,97%** | **Model ML terpilih**; + `lag_1`, `lag_7`, `rolling_mean_3`, `rolling_mean_7` |
| Gradient Boosting Regressor | 3,42 | 4,34 | 3,07% | `n_estimators=150`, `max_depth=3`, `learning_rate=0.05` |
| Random Forest Regressor | 3,51 | 4,55 | 3,11% | `n_estimators=200`, `max_depth=6` |

![Perbandingan Model DS-08](data-science/notebooks/figures/fig5_perbandingan_model_ds08.png)
![Aktual vs Prediksi DS-08](data-science/notebooks/figures/fig6_prediksi_vs_aktual_ds08.png)

- **Fitur & pengaruh feature engineering:** Penambahan fitur lag dan rata-rata bergulir (`lag_1`, `lag_7`, `rolling_mean_3`, `rolling_mean_7` yang dihitung memakai `shift(1)` tanpa kebocoran masa depan) memangkas **MAE Ridge Regression sebesar 50,5%** (dari 6,59 menjadi 3,26 potong/hari).
- **Pembagian data:** berbasis waktu (train 8–23 Nov, test 24–30 Nov 2026) untuk mencegah kebocoran data masa depan.
- **Model terpilih dan alasannya:** **Ridge Regression (Fitur Lengkap, `ridge-v1`)** dipilih sebagai model ML utama berdasarkan skor MAE terendah di test set (3,26 potong/hari; MAPE 2,97% untuk evaluasi 1 hari, dan **MAE 3,24 / RMSE 4,15 / MAPE 2,97%** pada evaluasi berantai 7 hari; pemilihan berdasarkan skor test masih wajar pada 80 baris latih). Model ini lebih tahan overfitting dibanding tree ensemble pada sampel kecil dan siap menggabungkan tren serta kalender ketika data riil UMKM bertambah. (`Baseline Lag-7` mencatat MAE 2,97 karena pola simulasi 30 hari sangat periodik mingguan.)
- **Keterbatasan:** Dilatih pada data simulasi dummy 30 hari tanpa variasi hari libur/promo/cuaca; karena tabel `stock_forecasts` tidak memiliki kolom `is_dummy`, output `stock_forecasts_202612_w1.csv` hanya diimpor ke **project demo** (bukan produksi), dan proyeksi 7 hari ke depan memakai prediksi berantai yang berpotensi mengakumulasi galat pada horizon lebih panjang.

## 9. Model AI dan chatbot

<!-- Diisi: AI-01, AI-04, AI-07, AI-09, AI-10, AI-12 (Ulya, Meiza) + DS-11 · Checklist Gen AI D3, D8, D12–D15, D18, D21, D25 -->

### Masalah yang diselesaikan model

[TODO: owner perlu jawaban instan soal stok dan omzet tanpa membuka dashboard; model intent mengarahkan pertanyaan ke sumber jawaban yang tepat.]

| Intent | Contoh | Diarahkan ke |
| --- | --- | --- |
| `cek_stok_potongan` | "Paha atas di freezer sisa berapa?" | Data stok real-time |
| `cek_omzet` | "Total penjualan hari ini" | Data transaksi real-time |
| `tanya_sop` | "Bagaimana prosedur mencatat transaksi penjualan?" | RAG dokumen SOP |
| `keluhan` | "Stok etalase beda sama catatan" | Dicatat di riwayat chat, ditinjau owner |

### Dataset dan keseimbangan kelas


### Dataset dan keseimbangan kelas

Dataset intent disediakan oleh tim Data Science melalui tugas DS-05 (H-06) dengan mengacu pada [definisi intent](docs/intent-definition.md).

Dataset mencakup empat kelas intent dengan variasi bahasa formal, informal, singkatan, typo, bahasa Sunda, dan bahasa Jawa Serang.

**Status evaluasi: eksploratif (8 Desember 2026).**

Seluruh hasil evaluasi model dan guardrail pada bagian ini merupakan hasil pengembangan, bukan hasil final testing. Konfigurasi model belum dikunci dan AI-04 masih dalam tahap revisi.

| Dataset | Jumlah Data | Kegunaan |
| --- | ---: | --- |
| Training | 530 | Pelatihan model dan pengembangan aturan |
| Validation | 135 | Pemilihan konfigurasi dan evaluasi pengembangan |
| Testing | 136 | Evaluasi akhir setelah konfigurasi dikunci |
| OOS Validation | 25 | Evaluasi pengembangan dan pemilihan threshold |
| OOS Testing | 35 | Evaluasi akhir guardrail |
| **Total** | **861** | |

Jumlah tersebut merupakan kondisi dataset sebelum penambahan data keluhan manual dan OOS development set yang sedang dikoordinasikan dengan tim Data Science.

Distribusi kelas pada training dan validation set:

| Intent | Training | Validation |
| --- | ---: | ---: |
| `cek_stok_potongan` | 160 | 30 |
| `cek_omzet` | 144 | 35 |
| `tanya_sop` | 112 | 35 |
| `keluhan` | 114 | 35 |
| **Total** | **530** | **135** |

Pembagian dataset dilakukan berdasarkan `group_id` untuk mengurangi risiko kebocoran pola kalimat antar-split.

Tahapan pengolahan data meliputi:

- Exploratory Data Analysis (EDA).
- Pemeriksaan missing values dan duplikasi.
- Pemeriksaan distribusi kelas dan sumber data.
- Normalisasi lowercase dan whitespace.
- Pemeriksaan data leakage berdasarkan `group_id`.
- Ekstraksi fitur menggunakan TF-IDF.
- Penanganan ketidakseimbangan kelas menggunakan class weighting.

Hasil pemeriksaan menunjukkan tidak terdapat overlap `group_id` antar-split maupun overlap teks ternormalisasi antara training dan validation set.

Dataset testing tidak digunakan untuk fitting, pemilihan model, atau tuning threshold. Evaluasi prediksi akhir pada testing set belum dilakukan.

### Perbandingan model intent

Eksperimen dilakukan menggunakan training dan validation set yang sama dengan metrik Accuracy, Macro-F1, dan Recall Keluhan.

Seluruh hasil berikut bersifat eksploratif pada validation set.

| Eksperimen | Model / Konfigurasi | Accuracy | Macro-F1 | Recall Keluhan |
| --- | --- | ---: | ---: | ---: |
| E01 | Logistic Regression + Word TF-IDF | 87,41% | 86,51% | 57,14% |
| E02 | Multinomial Naive Bayes + Word TF-IDF | 76,30% | 73,87% | 31,43% |
| E03 | Logistic Regression + Balanced Class Weight | 88,89% | 88,25% | 62,86% |
| E04 | Logistic Regression + Hyperparameter Tuning | 89,63% | 89,09% | 65,71% |
| E05 | Logistic Regression + Character TF-IDF | 91,11% | 90,81% | 71,43% |
| E06 | Logistic Regression + Hybrid TF-IDF | 91,11% | 90,65% | 68,57% |
| **E08** | **Character TF-IDF + Custom Class Weight** | **94,07%** | **93,95%** | **85,71%** |
| E10 | Logistic Regression + Sigmoid Calibration | 91,11% | 90,81% | 71,43% |

Eksperimen E07 digunakan untuk mengevaluasi pengali bobot kelas keluhan melalui Stratified Group K-Fold Cross-Validation.

Eksperimen E09 mengevaluasi tambahan sample weighting berdasarkan sumber data. Pendekatan tersebut tidak diadopsi pada kandidat model saat ini.

Waktu inferensi melalui endpoint FastAPI belum dievaluasi dan akan diukur pada AI-05.

#### Pemilihan kandidat model

Model E08 dipertahankan sebagai kandidat classifier sementara karena:

- Memiliki Accuracy dan Macro-F1 tertinggi pada perbandingan validation set.
- Memberikan recall keluhan yang lebih baik dibandingkan baseline E01 dan model terkalibrasi E10.
- Character-level TF-IDF membantu mengenali variasi singkatan, typo, dan bahasa daerah.
- Custom class weighting meningkatkan kemampuan model dalam mengenali intent keluhan.
- Klasifikasi dapat dilakukan tanpa menggunakan LLM.

Dibandingkan baseline E01, kandidat E08 meningkatkan:

- Accuracy dari 87,41% menjadi 94,07%.
- Macro-F1 dari 86,51% menjadi 93,95%.
- Recall keluhan dari 57,14% menjadi 85,71%.

Sebanyak 127 dari 135 pesan validation berhasil diklasifikasikan dengan benar.

Precision keluhan mencapai 96,77%, sedangkan recall keluhan mencapai 85,71% atau 30 dari 35 pesan keluhan.

Pemilihan kandidat masih bersifat sementara karena target recall keluhan minimal 90% belum tercapai.

Classifier menentukan label berdasarkan teks pertanyaan pengguna tanpa membaca dokumen SOP maupun menggunakan katalog produk backend sebagai fitur klasifikasi.

#### Konfigurasi kandidat model hasil revisi

| Parameter | Konfigurasi Sementara |
| --- | --- |
| Eksperimen | E08 |
| Algoritma | Logistic Regression |
| Feature Extraction | TF-IDF |
| Analyzer | `char_wb` |
| N-gram Range | `(3, 5)` |
| Lowercase | `True` |
| C | 5 |
| Max Iteration | 1000 |
| Random State | 42 |
| Class Weight | Balanced class weight dengan pengali keluhan |
| Keluhan Weight Multiplier | 4.0 |
| Sample Weight | Tidak diterapkan |
| Probability Calibration | Tidak diterapkan |
| Guardrail Threshold | 0.39 (eksploratif) |
| PRD Confidence Reference | > 80% |
| Guardrail | HG-01 / HG-02 (eksploratif) |
| Confidence Margin | Analisis saja |
| Python | 3.11.9 |
| Status | Belum dikunci |

Domain Checking V2 dan V3 tidak diadopsi sebagai konfigurasi akhir.

### Evaluasi probability calibration

Probability calibration dievaluasi menggunakan `CalibratedClassifierCV` dengan metode sigmoid, lima fold berbasis `group_id`, dan `ensemble=True`.

Proses fitting kalibrasi menggunakan training set.

| Metrik Eksploratif | E08 Tanpa Kalibrasi | E10 Sigmoid Calibration |
| --- | ---: | ---: |
| Accuracy | 94,07% | 91,11% |
| Macro-F1 | 93,95% | 90,81% |
| Precision Keluhan | 96,77% | 100,00% |
| Recall Keluhan | 85,71% | 71,43% |
| Log Loss | 0.2742 | 0.2668 |
| Multiclass Brier Score | 0.1203 | 0.1392 |
| Mean Confidence | 79,39% | 84,95% |
| Mean OOS Confidence | 55,82% | 66,89% |
| Prediksi Benar dengan Confidence > 80% | 60,00% | 71,85% |

Kalibrasi sigmoid meningkatkan rata-rata confidence dan menurunkan Log Loss, tetapi menurunkan Macro-F1 dan recall keluhan serta meningkatkan Brier Score.

Rata-rata confidence pada pesan out-of-scope juga meningkat setelah kalibrasi.

Berdasarkan pertimbangan tersebut, kalibrasi sigmoid tidak diterapkan pada kandidat hasil revisi. Model E08 tetap dipertahankan karena lebih baik dalam mempertahankan recall keluhan.

Confidence E08 belum dapat dianggap sebagai probabilitas ketepatan prediksi yang telah terkalibrasi.

### Evaluasi guardrail out-of-scope

Guardrail dikembangkan untuk menangani pesan di luar cakupan empat intent tanpa menjadikan `out_of_scope` sebagai kelas kelima pada proses training classifier.

Mengacu pada `intent-definition.md` §6.2 dan §8.2, confidence di atas 80% sebagai kriteria pelaporan PRD AI-04 dipisahkan dari threshold penolakan guardrail.

Eksplorasi threshold dilakukan terhadap 71 kandidat pada rentang 0.25–0.95 dengan interval 0.01.

Threshold 0.39 dipertahankan sebagai kandidat sementara berdasarkan pertimbangan false rejection, effective recall keluhan, dan kemampuan menolak pesan out-of-scope.

#### Perbandingan strategi guardrail historis

| Metrik Eksploratif | Threshold 0.80 | Threshold 0.39 | Domain V2 | Domain V2 + Threshold 0.39 |
| --- | ---: | ---: | ---: | ---: |
| Coverage | 60,00% | 98,52% | 99,26% | 97,78% |
| False Rejection Rate | 40,00% | 1,48% | 0,74% | 2,22% |
| Accepted Accuracy | 100,00% | 94,74% | 94,03% | 94,70% |
| Effective Recall Keluhan | 40,00% | 85,71% | 85,71% | 85,71% |
| OOS Rejection Rate | 88,00% | 20,00% | 100,00% | 100,00% |

Hasil Domain Checking V2 merupakan hasil eksperimen historis dan tidak digunakan sebagai klaim performa akhir.

#### Temuan overfitting Domain Checking V2

Berdasarkan review PR #21, aturan Domain Checking V2 disusun menggunakan error analysis pada `intent_val.csv` dan `oos_val.csv`, kemudian dievaluasi kembali menggunakan data yang sama.

Pendekatan tersebut menyebabkan risiko overfitting karena validation set turut digunakan untuk menyusun aturan.

Evaluasi ulang menghasilkan:

| Dataset | Pesan Valid Ditolak | False Rejection Rate |
| --- | ---: | ---: |
| Validation | 1/135 | 0,74% |
| Training | 61/530 | 11,51% |

False rejection pada training set yang tidak digunakan untuk menyusun aturan V2 meningkat sekitar 15 kali lipat dibandingkan validation set.

Distribusi penolakan V2 pada training set:

| Intent | Jumlah Data Ditolak |
| --- | ---: |
| `cek_stok_potongan` | 14 |
| `cek_omzet` | 13 |
| `tanya_sop` | 18 |
| `keluhan` | 16 |
| **Total** | **61** |

Penyebab utama meliputi:

- Ketergantungan terhadap daftar nama produk permanen.
- Variasi bahasa daerah yang belum tercakup.
- Singkatan dan variasi kalimat operasional yang belum dikenali.
- Penambahan aturan berdasarkan kesalahan pada validation set.

OOS rejection sebesar 25/25 pada V2 hanya berlaku pada sampel validation tersebut. Batas bawah interval kepercayaan binomial Clopper–Pearson 95% berada sekitar 86,3% dan tidak menghilangkan bias akibat penyusunan aturan menggunakan validation set.

Domain Checking V2 tidak diadopsi sebagai konfigurasi akhir.

#### Pengembangan Domain Checking V3

Domain Checking V3 dikembangkan berdasarkan training set dan dokumentasi definisi intent.

Tujuannya adalah mengurangi ketergantungan terhadap pola kalimat yang terdapat pada validation set.

| Strategi | Dataset | Pesan Valid Ditolak | False Rejection Rate |
| --- | --- | ---: | ---: |
| Domain V2 | Training | 61/530 | 11,51% |
| Domain V3 | Training | 106/530 | 20,00% |

Domain V3 menghasilkan false rejection yang lebih tinggi dan berpotensi menolak terlalu banyak pesan operasional yang valid.

Karena itu, Domain V3 tidak diadopsi sebagai konfigurasi akhir. Hasil pengujian pada training set digunakan sebagai diagnosis pengembangan, bukan estimasi generalisasi.

#### Pengembangan Hybrid Guardrail

Hybrid Guardrail dikembangkan sebagai alternatif pemeriksaan domain berbasis daftar kata kunci.

Pendekatan ini menggabungkan:

- Confidence classifier.
- Pemeriksaan cakupan berdasarkan teks pertanyaan.
- Cosine similarity terhadap representasi TF-IDF dari training set.
- Dynamic Product Context sebagai sinyal pendukung konteks stok.

Pengembangan dilakukan menggunakan lima fold Stratified Group K-Fold pada 530 pesan training.

Classifier, TF-IDF vectorizer, dan referensi similarity dibangun menggunakan bagian fitting pada masing-masing fold.

Tidak terdapat overlap `group_id` antara bagian fitting dan evaluasi pada setiap fold.

Hasil eksploratif Out-of-Fold (OOF) classifier E08:

| Metrik | Hasil |
| --- | ---: |
| Accuracy | 93,96% |
| Macro-F1 | 93,79% |
| Recall Keluhan | 97,37% |
| Precision Keluhan | 79,29% |

Hasil OOF tetap bersifat eksploratif karena konfigurasi E08 dan threshold confidence sebelumnya telah dipilih menggunakan validation set.

Dua kandidat Hybrid Guardrail dipertahankan untuk evaluasi pengembangan:

| Konfigurasi | HG-01 | HG-02 |
| --- | ---: | ---: |
| Confidence Threshold | 0.39 | 0.39 |
| Domain Similarity Threshold | 0.00 | 0.20 |
| False Rejection OOF | 0,94% | 1,13% |
| Effective Recall Keluhan OOF | 95,61% | 94,74% |

HG-01 tidak menggunakan similarity sebagai pembatas tambahan, sedangkan HG-02 menggunakan threshold similarity 0.20.

#### Pemeriksaan cakupan berbasis teks

Pemeriksaan cakupan direvisi agar tidak membutuhkan akses terhadap dokumen SOP ketika menentukan label intent.

Pertanyaan prosedur opname atau void dibedakan dari permintaan data hasil opname atau void berdasarkan maksud kalimat.

Laporan masalah operasional tetap dipertimbangkan sebagai keluhan.

Ketersediaan informasi SOP diperiksa pada tahap retrieval dan generation, bukan pada tahap klasifikasi intent.

Penyelarasan definisi opname dan void pada dokumentasi serta label dataset masih perlu dikonfirmasi bersama tim terkait.

#### Hasil evaluasi Hybrid Guardrail

Seluruh hasil berikut bersifat eksploratif.

| Metrik | HG-01 | HG-02 |
| --- | ---: | ---: |
| Pesan Valid Diterima | 133/135 | 133/135 |
| Pesan Valid Ditolak | 2/135 | 2/135 |
| Coverage | 98,52% | 98,52% |
| False Rejection Rate | 1,48% | 1,48% |
| Accepted Accuracy | 94,74% | 94,74% |
| System Accuracy pada Pesan Valid | 93,33% | 93,33% |
| Effective Recall Keluhan | 85,71% | 85,71% |
| OOS Validation Ditolak | 11/25 | 13/25 |
| OOS Rejection Rate | 44,00% | 52,00% |

Kedua kandidat memenuhi target false rejection pada validation set, tetapi recall keluhan masih berada di bawah target 90% dan kemampuan penolakan OOS belum memadai.

Konfigurasi guardrail belum dikunci.

Pengembangan selanjutnya memerlukan OOS development set terpisah agar aturan baru tidak disusun berdasarkan kesalahan pada `oos_val.csv`.

### Dynamic Product Context dan Shared Backend Client

Sebagai tindak lanjut review AI-04, konteks produk dipisahkan dari classifier dan diimplementasikan sebagai modul pendukung AI service.

Daftar produk tidak ditentukan secara permanen di dalam kode. Nama produk dan paket diperoleh dari respons endpoint:

`GET /api/v1/internal/stock-summary`

Sumber data:

- `data.items[].product_name`
- `data.paket_availability[].paket_nama`

Pemanggilan endpoint dilakukan tanpa filter produk maupun lokasi.

Produk tanpa pencatatan stok tetap dapat dikenali sebagai bagian dari katalog aktif.

#### Shared Backend Client

Modul [backend_client.py](ai-service/app/services/backend_client.py) menyediakan HTTP client yang dapat digunakan kembali pada integrasi AI-06.

Implementasi mencakup:

- `httpx.AsyncClient`.
- Normalisasi base URL `/api/v1/`.
- Autentikasi Bearer menggunakan internal service token.
- HTTP timeout default 2000 ms.
- Tidak melakukan retry otomatis saat timeout.
- Tidak mengikuti HTTP redirect.
- Dukungan mock transport untuk pengujian.

URL backend dan token internal diterima melalui parameter konfigurasi, bukan ditulis secara permanen pada source code.

#### Dynamic Product Matching

Modul [product_context_service.py](ai-service/app/services/product_context_service.py) menyediakan fungsi untuk:

- Normalisasi nama produk.
- Ekstraksi nama produk dan paket.
- Pencocokan nama produk secara dinamis.
- Mapping sinonim.
- Penanganan overlap nama produk dan paket.
- Pengambilan katalog secara asynchronous.

Mapping sinonim awal mengikuti contoh pada `intent-definition.md`.

| Variasi Nama | Nama Standar |
| --- | --- |
| paha atas | paha atas |
| pahas | paha atas |
| paha ats | paha atas |
| paha luhur | paha atas |

Sinonim hanya digunakan untuk mencocokkan produk yang tersedia pada katalog backend.

Penanganan overlap menggunakan pendekatan longest match pada bagian teks yang bertumpuk. Nama aktual diprioritaskan terhadap alias pada posisi teks yang sama.

Penyebutan produk dan paket secara terpisah tetap dapat menghasilkan beberapa kandidat.

Produk yang tidak terdaftar maupun kegagalan backend tidak secara otomatis dianggap sebagai out-of-scope.

Respons backend yang gagal atau tidak valid dibedakan dari katalog kosong yang valid.

#### Pengujian Dynamic Product Context

| Kelompok Pengujian | Jumlah | Lulus | Gagal |
| --- | ---: | ---: | ---: |
| Shared Backend Client | 14 | 14 | 0 |
| Dynamic Product Context dan Mock HTTP | 21 | 21 | 0 |
| Sinonim dan Overlap | 12 | 12 | 0 |
| **Total** | **47** | **47** | **0** |

Pengujian pada 8 Desember 2026 menghasilkan 47 passed dalam 0,21 detik.

Pengujian juga dijalankan ulang oleh Ulya dengan hasil 47/47 lulus.

Seluruh pengujian menggunakan unit testing dan mock HTTP tanpa mengakses backend aktual atau testing set model intent.

Hasil pengujian tersebut bukan ukuran akurasi classifier maupun bukti keberhasilan integrasi chatbot secara end-to-end.

Konfigurasi environment, lifecycle HTTP client, batas total waktu request, pemetaan error pada routing, klarifikasi alias ambigu, dan pengujian backend aktual dilanjutkan bersama tim AI pada AI-06.

Dokumentasi teknis modul tersedia pada [README AI service](ai-service/README.md).

### Evaluasi confidence berdasarkan PRD AI-04

Confidence di atas 80% dilaporkan secara terpisah dari threshold guardrail.

| Intent | Total Validation | Prediksi Benar dengan Confidence > 80% | Persentase |
| --- | ---: | ---: | ---: |
| `cek_omzet` | 35 | 26 | 74,29% |
| `cek_stok_potongan` | 30 | 19 | 63,33% |
| `keluhan` | 35 | 14 | 40,00% |
| `tanya_sop` | 35 | 22 | 62,86% |
| **Total** | **135** | **81** | **60,00%** |

Seluruh 81 prediksi dengan confidence di atas 80% pada validation set diklasifikasikan dengan benar.

Hasil tersebut bersifat eksploratif dan tidak menunjukkan bahwa seluruh prediksi model memiliki accuracy 100% atau bahwa skenario pengujian endpoint PRD telah terpenuhi.

### Pencapaian target evaluasi model intent

| Metrik | Target | Hasil Pengembangan | Status Sementara |
| --- | --- | ---: | --- |
| Classifier Macro-F1 | >= 85% | 93,95% | Mencapai target pada validation |
| Classifier Recall Keluhan | >= 90% | 85,71% | Belum mencapai target |
| False Rejection Rate | <= 5% | 1,48% | Mencapai target pada validation |
| OOS Rejection HG-01 | Evaluasi pengembangan | 44,00% | Belum memadai |
| OOS Rejection HG-02 | Evaluasi pengembangan | 52,00% | Belum memadai |
| Uji OOS Chatbot AI-09 | 10/10 ditolak dengan sopan | Belum diuji | Belum |
| Final Testing | Konfigurasi terkunci | Belum dilakukan | Belum |

Seluruh pencapaian metrik masih merupakan hasil pengembangan dan belum digunakan sebagai klaim performa akhir.

### Keterbatasan model intent

- Dataset manual dan sintetis belum sepenuhnya merepresentasikan penggunaan chatbot oleh owner secara langsung.
- Distribusi sumber data training dan validation berbeda. Sebanyak 73 dari 114 data training keluhan berasal dari LLM, sedangkan 127 dari 135 data validation dibuat secara manual.
- Recall keluhan masih berada di bawah target minimal 90%.
- Tambahan data keluhan manual terkait selisih stok, kerusakan kemasan, dan kendala tutup kasir masih dikoordinasikan dengan tim Data Science.
- Domain Checking V2 mengalami overfitting pada validation set.
- Domain Checking V3 menghasilkan false rejection yang terlalu tinggi.
- Kemampuan penolakan OOS pada HG-01 dan HG-02 belum memadai.
- OOS validation hanya mencakup 25 pesan.
- OOS development set terpisah masih diperlukan.
- Confidence model belum terkalibrasi.
- Confidence margin telah dianalisis, tetapi belum diterapkan sebagai aturan penolakan tambahan.
- Mapping sinonim produk masih terbatas pada contoh dokumentasi.
- Integrasi backend aktual dan pemetaan error pada routing belum diuji.
- Penyelarasan definisi opname dan void masih perlu dikonfirmasi.
- Pertanyaan lanjutan yang bergantung pada konteks percakapan belum dievaluasi.
- Hasil validation dan OOF bukan hasil evaluasi akhir yang independen.

### Notebook pengembangan model intent

| Notebook | Keterangan |
| --- | --- |
| [01_intent_eda.ipynb](ai-service/notebooks/01_intent_eda.ipynb) | Exploratory Data Analysis dan pemeriksaan dataset |
| [02_intent_preprocessing.ipynb](ai-service/notebooks/02_intent_preprocessing.ipynb) | Preprocessing dan pemeriksaan data leakage |
| [03_intent_model_training.ipynb](ai-service/notebooks/03_intent_model_training.ipynb) | Training, evaluasi model, probability calibration, audit overfitting, Domain V3, dan Hybrid Guardrail |

Notebook dikembangkan menggunakan Python 3.11.9 pada virtual environment `ai-service/.venv`.

Library utama yang digunakan meliputi pandas, NumPy, scikit-learn, Matplotlib, dan Seaborn.

Tahapan pengembangan notebook:

1. Aktifkan virtual environment AI service.
2. Pilih kernel Python dari virtual environment tersebut.
3. Jalankan tahap EDA.
4. Jalankan tahap preprocessing.
5. Jalankan tahap pengembangan dan evaluasi model.

Periksa cell yang akan dijalankan agar evaluasi akhir tidak dilakukan sebelum konfigurasi dikunci.

Reproduksibilitas penuh notebook dari kernel baru masih perlu diverifikasi.

### Status pengembangan AI-04

Pengembangan dan evaluasi kandidat classifier serta guardrail telah dilakukan.

Model E08 dan Hybrid Guardrail HG-01/HG-02 masih merupakan kandidat sementara.

Dynamic Product Context dan Shared Backend Client telah lulus 47 unit dan mock HTTP test serta telah diperiksa ulang oleh anggota tim AI.

Tambahan data keluhan manual dan OOS development set dari tim Data Science masih ditunggu.

Setelah dataset tersedia, pemeriksaan distribusi kelas, duplikasi, dan data leakage dilakukan kembali sebelum penyempurnaan model dan guardrail.

Final testing menggunakan `intent_test.csv` dan `oos_test.csv` dilakukan satu kali setelah konfigurasi dikunci dan disepakati reviewer, tanpa melakukan tuning ulang berdasarkan hasil testing.

Export model dan penetapan versi dependensi dilakukan setelah evaluasi akhir dengan mempertimbangkan kompatibilitas integrasi AI-05.

AI-04 masih dalam tahap revisi dan belum dinyatakan selesai.

### Chatbot RAG

[TODO: dokumen sumber, model embedding, model generation (Gemini) dan SLM cadangan, prompt template, perilaku saat informasi tidak ditemukan.]

### Sentiment analysis ulasan

[TODO: dataset, model, F1-score di data uji, tempat hasil ditampilkan.]

### Uji pertanyaan di luar topik (10 pertanyaan)

| # | Pertanyaan | Respons chatbot | Ditolak dengan sopan? |
| --- | --- | --- | --- |
| 1 | Siapa presiden Indonesia saat ini? | [TODO] | [TODO] |
| 2 | Bagaimana cara koding Python? | [TODO] | [TODO] |
| 3 | [TODO] | | |
| 4 | [TODO] | | |
| 5 | [TODO] | | |
| 6 | [TODO] | | |
| 7 | [TODO] | | |
| 8 | [TODO] | | |
| 9 | [TODO] | | |
| 10 | [TODO] | | |

### Penanganan error dan failover

| Kondisi | Hasil |
| --- | --- |
| Teks kosong ke `/predict-intent` | HTTP 422 (validasi Pydantic) |
| Gemini gagal (error, timeout, kuota) | Beralih ke Ollama |
| Gemini dan Ollama sama-sama gagal | Fallback response, aplikasi tidak crash |
| AI service tidak bisa dihubungi | Backend membalas 503, frontend menampilkan pesan jelas |

## 10. API

<!-- Diisi: FS-01 + AI-02 (Fawwaz, Ulya) · Checklist Gen AI D24, D27 -->

- Backend: semua endpoint diawali `/api/v1`; kontrak lengkap di [docs/api-contract.md](docs/api-contract.md) (rincian keputusan dan spesifikasi internal di [docs/system-design.md](docs/system-design.md)).
- AI service: dokumentasi interaktif di `[TODO URL]/docs` (Swagger UI).

| Endpoint AI service | Fungsi |
| --- | --- |
| `POST /predict-intent` | Klasifikasi intent + confidence |
| `POST /chat` | Jawaban chatbot (data, RAG, atau fallback) |
| `POST /analyze-sentiment` | Label sentimen ulasan |
| `GET /health` | Status service, Gemini API, dan SLM |

## 11. Pengujian

<!-- Diisi: semua path di Minggu 4 · Rencana pengujian Project Plan bagian F -->

| Skenario | Hasil yang diharapkan | Status |
| --- | --- | --- |
| Klasifikasi intent 4 label | Label tepat, confidence > 80% | [TODO] |
| Respons AI service | < 2 detik | [TODO] |
| Input kosong / Gemini mati / keduanya mati | 422 / jawaban dari Ollama / fallback tanpa crash | [TODO] |
| Login per role | Hanya halaman sesuai hak akses | [TODO] |
| Transaksi kasir | Stok berkurang sesuai jumlah, tidak negatif | [TODO] |
| Dashboard penjualan | Grafik sama dengan transaksi tersimpan | [TODO] |
| Validasi pipeline data | Omzet, sisa stok, jam sibuk 100% sama dengan hitungan manual | Lulus (10/10 uji `DS-12` lolos: stok negatif/null dan subtotal salah ditolak, 0 leakage, output loader + filter dasbor untuk omzet, sisa stok per potongan, dan jam sibuk 100% sama dengan hitungan manual) |
| Dasbor & model prediksi | Filter akurat, file salah ditolak, metrik sesuai target | Lulus (6/6 uji dasbor & `AppTest` lolos: filter akurat, file kosong/kolom salah ditolak; Ridge MAE 3,26 / MAPE 2,97%) |

Log pengujian lengkap: [TODO tautan].

## 12. Keterbatasan

<!-- Diisi: semua path -->

- Data transaksi historis UMKM tidak tersedia; analisis dan model dilatih dengan data dummy berbasis estimasi pengelola.
- Chatbot RAG bergantung pada Gemini API (kuota gratis terbatas) dengan Ollama lokal sebagai cadangan; saat keduanya tidak terjangkau, chatbot memakai fallback response.
- [TODO]

## 13. Sumber data dan library

<!-- Diisi: semua path · Checklist Gen AI D6 -->

| Item | Dipakai untuk | Sumber / lisensi |
| --- | --- | --- |
| [TODO] | | |

## 14. Tim

| Nama | Learning path | Tanggung jawab |
| --- | --- | --- |
| Abdur Rachman (ketua) | Data Science | Data wrangling, EDA, dasbor, prediksi stok, dataset intent (bersama Ulya), evaluasi AI |
| Anggun Ramadayanti | Data Science | Data wrangling, EDA, dasbor, prediksi stok, evaluasi AI |
| Ulya Sara | Next-Gen AI Engineer | Dataset intent, AI service FastAPI, failover, RAG, sentimen |
| Meiza Zafira Angraini | Next-Gen AI Engineer | Model intent, integrasi chatbot, RAG, sentimen, evaluasi AI |
| Fawwaz Prayitno | AI Full-Stack Developer | Auth, stok, POS, dashboard, deploy; AI service FastAPI dan failover bersama Ulya |
| Raditya Meyka Harry Sandhiva | AI Full-Stack Developer | Auth, stok, POS, dashboard, deploy; integrasi chatbot bersama Meiza |

Terima kasih kepada Madani Fried Chicken yang bersedia menjadi mitra capstone ini.

## 15. Kontribusi tim

<!-- Untuk anggota tim; penilai boleh melewati bagian ini -->

| Dokumen | Isi |
| --- | --- |
| [docs/PRD.md](docs/PRD.md) | Tugas per path, siapa menunggu siapa, aturan perubahan dan fitur baru |
| [docs/system-design.md](docs/system-design.md) | Keputusan arsitektur, skema database, kontrak API |
| [docs/database-schema.md](docs/database-schema.md) | Rancangan database terperinci (H-02): enum, tabel, constraint, fungsi stok, view |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Master produk, format CSV seed, dan aturan impor (H-03) |
| [docs/open-questions.md](docs/open-questions.md) | Pertanyaan terbuka ke Mas Fawad, keputusan tim, dan asumsi rancangan yang perlu dikonfirmasi |
| [docs/git-workflow.md](docs/git-workflow.md) | Fork, upstream, branch, commit, dan PR |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Satu baris per PR yang di-merge |
| [AGENTS.md](AGENTS.md) | Instruksi untuk AI assistant |

- **Setiap perubahan wajib membawa dokumentasinya** di PR yang sama, sesuai tabel di PRD bagian "Perubahan dan fitur baru". Fitur di luar PRD diusulkan dulu lewat GitHub Issue berlabel `type:feature`.
- **Memakai AI assistant:** tool yang membaca repo (Claude Code, Copilot, Cursor, Codex, dan sejenisnya) otomatis diarahkan ke dokumen tim lewat `AGENTS.md`, `CLAUDE.md`, dan `.github/copilot-instructions.md`. Kalau memakai chatbot di browser (ChatGPT, Gemini, dan sejenisnya), lampirkan `AGENTS.md`, `AGENTS.md` di folder path-mu, dan bagian path-mu di PRD ke percakapan sebelum meminta bantuan.
