# QA Report — AI-08 Error Handling, Failover, and Health Check

## 1. Informasi Pengujian

| Komponen | Keterangan |
| --- | --- |
| Project | Madani Fried Chicken |
| Team | A26-CS177 |
| Task PRD | AI-08 — Handling Error & Failover |
| PIC | Ulya Sara dan Fawwaz |
| Pull Request | [PR #43](https://github.com/rachmankirin/Capstone-Asah/pull/43) |
| Branch | `ai/AI-08-error-failover` |
| Tanggal pengujian | 10 Desember 2026 |
| Environment | Windows — Local Development |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| API Framework | FastAPI |
| API Testing | Swagger UI dan TestClient |
| Generation Provider | Gemini API dan Ollama SLM |

## 2. Tujuan Pengujian

Pengujian AI-08 bertujuan untuk memverifikasi:

- Penanganan kegagalan generation provider.
- Application timeout sesuai keputusan C1.
- Mekanisme failover Gemini ke Ollama.
- Static fallback ketika kedua provider gagal.
- Propagasi cancellation.
- Health check generation engine.
- Autentikasi antar-service pada endpoint `/health`.
- Kompatibilitas dengan implementasi AI-05.
- Konsistensi spesifikasi OpenAPI.
- Tidak adanya regresi pada komponen AI Service sebelumnya.

Pengujian ini mencakup komponen independen AI-08.

Integrasi chatbot, retrieval SOP, dan acceptance testing
end-to-end bersama Full Stack belum termasuk dalam
hasil pengujian ini.

## 3. Referensi Kontrak

| Kontrak | Ketentuan |
| --- | --- |
| C1 | Gemini 8 detik, Ollama 8 detik, retrieval dan overhead 4 detik |
| D4 | Gemini sebagai primary engine dan Ollama sebagai secondary engine |
| C6 | Health check dan kebijakan akses AI Service |
| Service Authentication | Bearer `AI_SERVICE_TOKEN` |

Referensi:

- [System Design](../../system-design.md)
- [Open Questions](../../open-questions.md)
- [OpenAPI AI Service](../../openapi-ai-service.json)
- [AI Service README](../../../ai-service/README.md)

## 4. Implementasi yang Diuji

| Komponen | File |
| --- | --- |
| Asynchronous Ollama | `app/services/ollama_service.py` |
| Failover Service | `app/services/failover_service.py` |
| Health Service | `app/services/health_service.py` |
| Health Router | `app/routers/health.py` |
| Health Response Schema | `app/schemas/health.py` |
| Shared Authentication | `app/security.py` |
| Application Integration | `app/main.py` |

## 5. Sinkronisasi Repository

AI-08 direbase ke upstream/main setelah implementasi
AI-05 melalui PR #40 berhasil di-merge.

| Komponen | Commit |
| --- | --- |
| AI-08 sebelum rebase | `1963990` |
| Upstream AI-05 | `4d01c52` |
| AI-08 setelah rebase | `9de7693` |

Resolusi konflik mempertahankan:

- Lifecycle model intent E13.
- Intent router AI-05.
- Health router AI-08.
- Root endpoint.
- Dokumentasi AI-05 dan AI-08.
- Kontrak API sebelumnya.

## 6. Automated Testing

### 6.1. Ringkasan Regression Testing

| Tahapan | Passed | Failed |
| --- | ---: | ---: |
| Implementasi awal AI-08 | 124 | 0 |
| Setelah rebase dengan AI-05 | 176 | 0 |
| Setelah implementasi autentikasi C6 | 183 | 0 |

### 6.2. Final Regression Testing

Perintah pengujian dari direktori `ai-service/`:

```powershell
python -m pytest tests -v
```

Hasil:

```text
183 passed, 1 warning in 5.88s
```

| Test Suite | Passed | Failed |
| --- | ---: | ---: |
| Setup Testing | 6 | 0 |
| Configuration Testing | 12 | 0 |
| Backend Client | 14 | 0 |
| Dynamic Product Context | 33 | 0 |
| Intent Service | 19 | 0 |
| Predict Intent Endpoint | 27 | 0 |
| Ollama Error Handling | 18 | 0 |
| Failover Service | 19 | 0 |
| Health Service | 18 | 0 |
| Health Endpoint | 17 | 0 |
| **Total** | **183** | **0** |

Satu warning berasal dari DeprecationWarning
OpenTelemetry pada dependency FastAPI dan tidak
menyebabkan kegagalan pengujian.

### 6.3. Targeted Health Endpoint Testing

```powershell
python -m pytest tests/test_health_endpoint.py -v
```

Hasil:

```text
17 passed, 1 warning in 1.56s
```

| Kelompok Pengujian | Passed |
| --- | ---: |
| Kombinasi status Gemini dan Ollama | 9 |
| Missing dan invalid request token | 4 |
| Server token tidak dikonfigurasi | 2 |
| Root endpoint tanpa token | 1 |
| OpenAPI dan security scheme | 1 |
| **Total** | **17** |

Request yang gagal autentikasi telah diverifikasi
tidak menjalankan provider health check.

Seluruh automated test menggunakan mock dan dummy
configuration yang sesuai dengan skenario pengujian.

## 7. Actual Failover Testing

### 7.1. Konfigurasi

| Parameter | Nilai |
| --- | --- |
| Primary Engine | Gemini |
| Secondary Engine | Ollama |
| Gemini Timeout | 8 detik |
| Ollama Timeout | 8 detik |
| Automatic Retry | Tidak diterapkan |
| Ollama Model | qwen3:4b-instruct |
| Quantization | Q4_K_M |
| Context Window | 4096 |
| Keep Alive | 5 menit |

### 7.2. Hasil Pengujian

Pengujian menggunakan konteks SOP simulasi:

- Konteks: Cuci tangan sebelum bekerja.
- Pertanyaan: Apa yang harus dilakukan sebelum bekerja?

| ID | Skenario | Engine Aktual | Fallback | Latency | Status |
| --- | --- | --- | --- | ---: | --- |
| FO-01 | Gemini normal | gemini | False | 1.115 s | PASS |
| FO-02 | Gemini API key tidak valid | None | True | 8.466 s | FAIL |
| FO-02 Retest | Gemini API key tidak valid | ollama | False | 7.472 s | PASS |
| FO-03 | Gemini API key dan model Ollama tidak valid | None | True | 0.945 s | PASS |

Percobaan awal FO-02 mengalami timeout Ollama.
Sistem tetap mengembalikan static fallback tanpa crash.

Pengujian ulang berhasil menghasilkan jawaban dari
Ollama sesuai konteks.

Kegagalan awal tetap dipertahankan sebagai bagian
dari hasil pengujian.

FO-03 menggunakan konfigurasi provider yang tidak valid.
Pengujian dengan mematikan proses Ollama secara langsung
masih diperlukan pada acceptance testing bersama FS-12.

### 7.3. Generation Response Contract

| Kondisi | Engine | Source | Fallback |
| --- | --- | --- | --- |
| Gemini berhasil | gemini | rag | False |
| Gemini gagal dan Ollama berhasil | ollama | rag | False |
| Kedua provider gagal | None | fallback | True |

Static fallback response:

> Mohon maaf, layanan AI sedang mengalami gangguan. Silakan coba kembali beberapa saat lagi.

Field `engine` digunakan secara internal dan tidak
menambah field pada response contract `/chat`.

## 8. Warm Model Performance Testing

Pengujian dilakukan ketika model Ollama telah dimuat
ke memori.

| Percobaan | Latency | Status |
| --- | ---: | --- |
| 1 | 1.491 s | PASS |
| 2 | 1.296 s | PASS |
| 3 | 1.949 s | PASS |
| 4 | 1.647 s | PASS |
| 5 | 1.842 s | PASS |

### Ringkasan

| Metrik | Hasil |
| --- | --- |
| Successful Tests | 5/5 |
| Observed Success Rate | 100% |
| Mean Latency | 1.645 s |
| Minimum Latency | 1.296 s |
| Maximum Latency | 1.949 s |
| Timeout | 0 |
| Runtime Memory | 3.2 GB |
| Processor | 100% GPU |

Hasil menunjukkan indikasi bahwa pemuatan model
memengaruhi latency generation.

Namun, pengujian masih terbatas pada lima percobaan
dengan prompt simulasi yang sama.

Cold start belum terbukti sebagai satu-satunya
penyebab timeout pada percobaan awal.

Preloading model direkomendasikan sebelum demo.
Automatic warm-up belum diimplementasikan.

## 9. Actual Health Check — Sebelum Revisi C6

Pengujian awal dilakukan melalui Swagger UI
menggunakan provider aktual.

| Pemeriksaan | Hasil |
| --- | --- |
| HTTP Status | 200 |
| AI Service | ok |
| Gemini | up |
| Ollama SLM | up |
| Gemini Model | gemini-3.5-flash-lite |
| Service Version | 0.1.0 |
| Health Check Latency | 785.9113 ms |

Bukti pengujian:

[Initial Swagger Health Check](AI-08-health-swagger-success.jpeg)

Screenshot tersebut merupakan bukti historis sebelum
implementasi autentikasi C6.

Latency tersebut merupakan satu pengukuran health check,
bukan latency generation chatbot.

## 10. Actual Authentication and Regression Testing

### 10.1. Konfigurasi Pengujian

Pengujian dilakukan melalui Uvicorn dan Swagger UI
menggunakan dummy service token.

Endpoint `/health` menggunakan dependency autentikasi
bersama `require_service_token` dari AI-05.

Endpoint root `/` tetap terbuka untuk pemeriksaan dasar
aplikasi dan deployment health probe.

### 10.2. Hasil Pengujian

| ID | Skenario | Expected HTTP | Actual HTTP | Status |
| --- | --- | ---: | ---: | --- |
| HC-01 | Root tanpa token | 200 | 200 | PASS |
| HC-02 | Health tanpa token | 401 | 401 | PASS |
| HC-03 | Health dengan token salah | 401 | 401 | PASS |
| HC-04 | Health dengan token valid | 200 | 200 | PASS |
| HC-05 | Predict intent dengan token valid | 200 | 200 | PASS |
| **Total** | **5 skenario** | | | **5/5 PASS** |

### 10.3. HC-01 — Root Public

Request:

```text
GET /
```

Actual HTTP status: `200`

Response:

```json
{
  "message": "MFC AI Service is running"
}
```

Bukti:

![HC-01 Root Public](HC-01-root-public.png)

### 10.4. HC-02 — Missing Service Token

Request:

```text
GET /health
```

Authorization header tidak disertakan.

Actual HTTP status: `401`

Response:

```json
{
  "detail": "Invalid or missing service token."
}
```

Bukti:

![HC-02 Missing Token](HC-02-health-missing-token.png)

### 10.5. HC-03 — Invalid Service Token

Request:

```text
GET /health
Authorization: Bearer wrong-token
```

Actual HTTP status: `401`

Response:

```json
{
  "detail": "Invalid or missing service token."
}
```

Bukti:

![HC-03 Invalid Token](HC-03-health-invalid-token.png)

### 10.6. HC-04 — Valid Service Token

Request:

```text
GET /health
Authorization: Bearer local-test-token
```

Actual HTTP status: `200`

Response:

```json
{
  "status": "ok",
  "gemini": "up",
  "slm": "up",
  "model": "gemini-3.5-flash-lite",
  "version": "0.1.0"
}
```

Bukti:

![HC-04 Valid Token](HC-04-health-valid-token.png)

Status `up` menunjukkan pemeriksaan akses dan
ketersediaan model berhasil.

Status tersebut tidak menjamin generation selalu
berhasil dalam budget timeout.

### 10.7. HC-05 — AI-05 Regression Smoke Test

Request:

```text
POST /predict-intent
Authorization: Bearer local-test-token
```

Request body:

```json
{
  "text": "paha atas di freezer sisa berapa?"
}
```

Actual HTTP status: `200`

Response:

```json
{
  "intent": "cek_stok_potongan",
  "confidence": 0.9801
}
```

Bukti:

![HC-05 Predict Intent Regression](HC-05-predict-intent-regression.png)

Hasil konsisten dengan smoke test AI-05 sebelumnya.

Tidak ditemukan regresi pada skenario klasifikasi
intent yang diuji.

Confidence classifier belum terkalibrasi dan tidak
menjamin ketepatan prediksi.

## 11. Authentication Contract Verification

| Skenario | Expected | Verification |
| --- | --- | --- |
| Token valid | HTTP 200 | Automated dan Swagger |
| Token tidak tersedia | HTTP 401 | Automated dan Swagger |
| Token tidak valid | HTTP 401 | Automated dan Swagger |
| Authentication scheme salah | HTTP 401 | Automated |
| Bearer tanpa isi token | HTTP 401 | Automated |
| Server token belum dikonfigurasi | HTTP 503 | Automated |
| Kedua engine down dengan token valid | HTTP 200 | Automated |
| Root tanpa token | HTTP 200 | Automated dan Swagger |
| Unauthorized provider check | Tidak dijalankan | Automated |

Seluruh token yang ditampilkan dalam laporan dan
screenshot merupakan dummy token pengujian lokal.

Tidak ada kredensial production yang diperlukan
untuk pengujian autentikasi tersebut.

## 12. OpenAPI Verification

Spesifikasi OpenAPI telah diperbarui berdasarkan
implementasi aktual FastAPI.

| Endpoint | Method | Authentication |
| --- | --- | --- |
| `/` | GET | Public |
| `/predict-intent` | POST | AIServiceBearer |
| `/health` | GET | AIServiceBearer |

| Pemeriksaan | Status |
| --- | --- |
| Health endpoint registered | PASS |
| HealthResponse schema | PASS |
| HTTP 200 response | PASS |
| HTTP 401 response | PASS |
| HTTP 503 response | PASS |
| Bearer security scheme | PASS |
| Root endpoint remains public | PASS |

Spesifikasi tersedia pada:

[OpenAPI AI Service](../../openapi-ai-service.json)

## 13. Independent Reviewer Verification

Berdasarkan review ketua pada PR #43 terhadap
commit `1963990`, implementasi awal AI-08 berhasil
diuji ulang menggunakan environment macOS.

| Pemeriksaan | Hasil |
| --- | --- |
| Automated Testing | 124 passed |
| Ollama simulasi tidak tersedia | Static fallback berhasil |
| Ollama simulasi lambat | Timeout sesuai konfigurasi pengujian |
| Ollama simulasi tersedia | Generation melalui Ollama berhasil |
| Health Check Timeout | 3 detik |
| Cancellation Propagation | Sesuai |

Pengujian reviewer menggunakan server Ollama simulasi
untuk memverifikasi perilaku koneksi dan timeout.

Hasil tersebut berlaku untuk commit sebelum rebase
dan sebelum penambahan autentikasi C6.

Re-review terhadap revisi terbaru masih diperlukan.

## 14. Acceptance Criteria AI-08

| Acceptance Criteria | Status |
| --- | --- |
| String kosong menghasilkan HTTP 422 pada `/chat` | Pending |
| Gemini gagal dan Ollama memberikan jawaban | PASS pada pengujian service dan uji ulang |
| Kedua engine gagal dan static fallback tanpa crash | PASS pada pengujian service |
| Health check dengan token valid | PASS |
| Health check menolak token tidak valid | PASS |
| Root endpoint tetap terbuka | PASS |
| Full regression testing | 183/183 PASS |
| Actual Swagger testing | 5/5 PASS |
| Integrasi failover ke `/chat` | Pending AI-06 dan AI-07 |
| Budget generation 20 detik end-to-end | Pending |
| Pengujian dengan proses Ollama dihentikan | Pending |
| Pengujian end-to-end bersama FS-12 | Pending |
| Finalisasi kontrak C6 | Pending konfirmasi FS |
| CI dan final reviewer approval | Pending |

AI-08 belum memenuhi seluruh acceptance criteria
end-to-end pada tahap ini.

## 15. Keterbatasan

- Pengujian dilakukan pada environment lokal.
- Pengujian deployment production belum dilakukan.
- Concurrent request testing belum dilakukan.
- Percobaan awal failover Ollama mengalami timeout.
- Warm model testing terbatas pada lima percobaan.
- Automatic warm-up belum diimplementasikan.
- Status health check tidak menjamin generation berhasil.
- Health check tidak memeriksa seluruh komponen AI Service.
- Total budget generation 20 detik belum divalidasi
  melalui pipeline chatbot lengkap.
- Pengujian HTTP 503 autentikasi dilakukan melalui
  automated testing.
- Integrasi backend dan frontend aktual belum diverifikasi.
- Autentikasi C6 telah diimplementasikan dan diuji
  secara lokal, tetapi masih menunggu konfirmasi FS.

## 16. Tindak Lanjut

| Pekerjaan | PIC | Status |
| --- | --- | --- |
| Konfirmasi kebijakan akses C6 | Ulya dan Fawwaz | Pending |
| Finalisasi dokumentasi C6 | Ulya | Pending konfirmasi FS |
| Integrasi Failover Service ke chatbot | Tim AI | Pending |
| Application timeout 20 detik pada pipeline chatbot | Tim AI | Pending |
| Verifikasi failover dengan Ollama dihentikan | Ulya dan Fawwaz | Pending |
| Acceptance testing bersama FS-12 | AI dan FS | Pending |
| Review AI | Meiza | Pending |
| Review FS | Fawwaz | Pending |
| Final Review | Ketua | Pending |
| Pencatatan pada monitoring QA tim | PIC terkait | Pending |

## 17. Kesimpulan

Implementasi komponen independen AI-08 telah berhasil
diverifikasi melalui automated testing, actual provider
testing, dan actual Swagger testing.

Hasil pengujian terbaru menunjukkan:

- Full regression testing: 183/183 PASS.
- Health endpoint testing: 17/17 PASS.
- Actual Swagger testing: 5/5 PASS.
- Warm model testing: 5/5 PASS.
- Shared service authentication berhasil digunakan.
- Smoke test endpoint AI-05 tetap berhasil.
- OpenAPI telah diperbarui.
- Tidak terdapat kegagalan automated testing.

Mekanisme failover Gemini ke Ollama dan static fallback
tetap dipertahankan setelah sinkronisasi dengan AI-05.

Penyelesaian resmi AI-08 masih memerlukan finalisasi
keputusan C6, integrasi chatbot, acceptance testing,
review tim, dan merge oleh ketua.
