# AI service (AI)

AI service Madani Fried Chicken menggunakan FastAPI untuk
mendukung klasifikasi intent, routing chatbot, RAG dokumen SOP,
dan sentiment analysis.

## Status pengembangan

Tahap AI-03 mencakup setup environment, FastAPI, Gemini API,
eksplorasi Ollama SLM cadangan, dan ChromaDB.

Komponen dasar telah diuji secara lokal.

Implementasi classifier intent, routing chatbot, RAG lengkap,
guardrails, failover otomatis, dan deployment dilakukan pada
tahap pengembangan berikutnya.

## Tech Stack

| Komponen | Teknologi |
| --- | --- |
| Bahasa pemrograman | Python 3.11.9 |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Validasi data | Pydantic |
| HTTP client | HTTPX |
| Environment configuration | python-dotenv |
| Generation utama | Gemini API |
| SLM cadangan | Ollama |
| Vector database | ChromaDB |
| Automated testing | Pytest |

Versi dependencies tersedia di `requirements.txt`.

## Struktur folder

```text
ai-service/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── main.py
│   ├── routers/
│   │   └── __init__.py
│   └── services/
│       ├── __init__.py
│       ├── gemini_service.py
│       └── ollama_service.py
├── models/
├── sop_docs/
├── tests/
│   ├── check_chroma.py
│   └── test_setup.py
├── .env.example
├── requirements.txt
├── AGENTS.md
└── README.md
```

- `models/`: artefak model kecil; model besar lewat
  GitHub Releases.
- `sop_docs/`: dokumen SOP sumber RAG.
- `chroma_db/`: database lokal yang dapat dibangun ulang
  dari dokumen SOP setelah pipeline ingestion tersedia.
- `tests/`: pengujian dasar dan automated testing.
- `.env`, `.venv/`, dan `chroma_db/` tidak di-commit.

## Prasyarat

- Python 3.11 (versi yang diuji: 3.11.9).
- Git.
- Gemini API key untuk pengujian Gemini secara langsung.
- Ollama untuk pengujian SLM secara lokal.

## Instalasi

Jalankan perintah berikut dari root repository
menggunakan Windows PowerShell.

```powershell
cd ai-service

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

python -m pip check
```

## Konfigurasi Environment

Salin template environment jika `.env` belum tersedia.

```powershell
Copy-Item .env.example .env
```

Isi konfigurasi sesuai environment pengembangan:

```dotenv
BACKEND_URL=
AI_SERVICE_TOKEN=
INTERNAL_SERVICE_TOKEN=
INTERNAL_REQUEST_TIMEOUT_MS=2000

GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=8

OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b-instruct
SLM_TIMEOUT_SECONDS=8

CHROMA_PATH=./chroma_db
```

Isi `GEMINI_API_KEY` dengan API key pribadi yang valid.

Konfigurasi backend dan service token dilengkapi saat
integrasi dengan backend dilakukan.

Jangan menyimpan API key atau token ke source code
maupun repository Git.

## Setup Ollama

Download dan instal Ollama dari:

https://ollama.com/download/windows

Verifikasi instalasi dan download model:

```powershell
ollama --version

ollama pull qwen3:4b-instruct

ollama list
```

Pastikan API Ollama dapat diakses:

```powershell
Invoke-RestMethod http://localhost:11434/api/tags
```

Model Ollama disimpan secara lokal dan tidak perlu
diunggah ke repository GitHub.

## Cara Menjalankan

Dari folder `ai-service` dengan virtual environment aktif:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Alamat service:

- Root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

Root endpoint digunakan sebagai pemeriksaan dasar
bahwa aplikasi berjalan.

Endpoint pengujian sementara Gemini dan Ollama telah
dihapus setelah integrasi berhasil diverifikasi.

## Model AI

### Gemini API

- Model: `gemini-3.5-flash-lite`.
- Peran: engine generation utama.
- Lokasi inferensi: cloud.
- Membutuhkan API key dan koneksi internet.

### Ollama SLM

- Model: `qwen3:4b-instruct`.
- Peran: kandidat engine generation cadangan.
- Lokasi inferensi: lokal.
- Dapat berjalan tanpa koneksi internet setelah model
  selesai diunduh.

Qwen3 4B Instruct dipilih berdasarkan pengujian awal
kecepatan respons, penggunaan memori, dan kemampuan
menghasilkan jawaban dalam bahasa Indonesia.

Perbandingan model klasifikasi intent dengan split
dan metrik yang sama dilakukan pada AI-04.

## Benchmark AI-03

Tanggal pengujian: 7 Desember 2026.

### Environment Pengujian

| Komponen | Spesifikasi |
| --- | --- |
| Sistem operasi | Windows |
| Processor | Intel Core i5-12450H |
| RAM sistem | 23.71 GB |
| GPU | NVIDIA GeForce RTX 4050 Laptop |
| VRAM | 6141 MiB |
| Ollama | 0.40.21 |
| Python | 3.11.9 |

### Hasil Latency

| Pengujian | Latency |
| --- | --- |
| Gemini API awal | 1.04 detik |
| Gemini Python Service | 3.65 detik |
| Ollama Cold Start | 7.57 detik |
| Ollama Warm Start pertama | 4.00 detik |
| Ollama Warm Start kedua | 1.93 detik |
| Ollama Python Service | 4.50 detik |

### Penggunaan Memori Ollama

| Metrik | Hasil |
| --- | --- |
| RAM sebelum model dimuat | 15.86 GB |
| RAM setelah model dimuat | 16.47 GB |
| Selisih RAM sistem | 0.61 GB |
| Penggunaan VRAM saat dimuat | 3125 MiB |
| Akselerasi model | 100% GPU |
| Context window aktif | 4096 token |

Seluruh pengukuran latency awal Ollama berada di bawah
target rancangan 8 detik.

Cold start mendekati batas timeout sehingga perlu
dievaluasi kembali saat implementasi failover.

Selisih RAM merupakan perkiraan berdasarkan penggunaan
RAM keseluruhan sistem, bukan pengukuran eksklusif
proses Ollama.

Hasil benchmark belum membuktikan performa pada perangkat
dengan RAM 12 GB atau environment deployment.

Benchmark Gemini dan Ollama menggunakan kondisi dan metode
pengujian yang berbeda, sehingga bukan perbandingan
performa terkontrol.

## ChromaDB

ChromaDB menggunakan PersistentClient dengan lokasi
penyimpanan berdasarkan `CHROMA_PATH`.

Model embedding awal:

`all-MiniLM-L6-v2`

Pengujian dasar mencakup:

- Inisialisasi database.
- Penyimpanan dokumen.
- Pembuatan embedding.
- Similarity search.
- Pembacaan metadata.
- Penyimpanan persisten.
- Pengujian berulang tanpa duplikasi ID.

Hasil pengujian retrieval:

| Topik | Hasil |
| --- | --- |
| Penyimpanan | Berhasil |
| Pencatatan stok | Berhasil |
| Kebersihan | Berhasil |

Sebanyak 3 dari 3 skenario dummy berhasil menemukan
dokumen yang sesuai.

Hasil ini bukan akurasi keseluruhan sistem RAG.

Collection percobaan telah dibersihkan agar data dummy
tidak tercampur dengan dokumen SOP asli.

Pengujian manual dapat dijalankan kembali dengan:

```powershell
python -m tests.check_chroma
```

Script tersebut membuat collection `demo_sop`.
Bersihkan collection dummy setelah pengujian selesai.

## Automated Testing

Jalankan:

```powershell
python -m pytest tests/test_setup.py -v
```

Hasil pengujian pada 7 Desember 2026:

| Test | Status |
| --- | --- |
| test_root | PASSED |
| test_swagger | PASSED |
| test_temporary_routes_removed | PASSED |
| test_gemini_service | PASSED |
| test_ollama_service | PASSED |
| test_chromadb | PASSED |

Ringkasan:

```text
6 passed, 1 warning in 2.85s
```

Pengujian Gemini dan Ollama menggunakan mock sehingga
tidak melakukan panggilan generation API secara langsung.

Pengujian ChromaDB menggunakan direktori sementara
dan embedding buatan.

Warning yang muncul merupakan DeprecationWarning
OpenTelemetry dari dependency FastAPI.

## Keterbatasan

- Pengujian masih dilakukan secara lokal.
- Failover otomatis Gemini ke Ollama belum diterapkan.
- Anggaran waktu generation keseluruhan belum diterapkan.
- Timeout SDK Gemini saat ini menggunakan minimum 10 detik,
  sedangkan rancangan tim menargetkan 8 detik.
- Timeout HTTPX bukan batas total eksekusi request.
- Model embedding belum dievaluasi menggunakan SOP asli.
- Model klasifikasi intent belum diintegrasikan.
- Endpoint chatbot sesuai kontrak API belum tersedia.
- Konektivitas Ollama dari AI service online belum diuji.

## Referensi

- FastAPI: https://fastapi.tiangolo.com/
- Gemini API: https://ai.google.dev/gemini-api/docs
- Ollama: https://ollama.com/
- Qwen3: https://ollama.com/library/qwen3
- ChromaDB: https://docs.trychroma.com/
- Pytest: https://docs.pytest.org/