
# QA Report — AI-06 Routing Intent

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-06 |
| Priority | Wajib |
| AI Engineer | Meiza Zafira Angraini |
| Collaborator | Ulya |
| Testing Date | 10 Desember 2026 |
| Branch | `ai/AI-06-routing-intent` |
| Base Commit | `4d01c52` |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Overall Status | In Progress |

## 2. Tujuan

AI-06 bertujuan mengintegrasikan klasifikasi intent,
guardrail, dan routing chatbot Madani Fried Chicken.

Routing mencakup empat intent resmi:

- cek_stok_potongan
- cek_omzet
- tanya_sop
- keluhan

Pesan di luar cakupan ditangani melalui guardrail
sebagai out_of_scope, bukan sebagai kelas kelima
pada model classifier.

Dokumentasi tahap ini berfokus pada implementasi
Classification Service dan SOP Connector oleh Meiza.

## 3. Referensi

- [PRD](../../PRD.md)
- [System Design](../../system-design.md)
- [Intent Definition](../../intent-definition.md)
- [API Contract](../../api-contract.md)
- [Open Questions](../../open-questions.md)
- [AI Service README](../../../ai-service/README.md)

## 4. Pembagian Pekerjaan

| Component | PIC |
| --- | --- |
| Classification Service | Meiza |
| E13 classifier integration | Meiza |
| Guardrail dependency injection | Meiza |
| Out-of-scope routing decision | Meiza |
| Confidence validation | Meiza |
| SOP Connector | Meiza |
| Endpoint POST /chat | Ulya |
| Chat request and response schema | Ulya |
| Stock routing | Ulya |
| Revenue routing | Ulya |
| Complaint routing | Ulya |
| Final routing integration | Meiza dan Ulya |

Integrasi chatbot ke website melalui AI-11 dan
FS-10 dilakukan oleh Meiza bersama Raditya.

## 5. Implementation Scope

### 5.1. New Production Files

| File | Function |
| --- | --- |
| `app/services/classification_service.py` | Integrasi classifier dan guardrail |
| `app/services/sop_service.py` | Penghubung routing SOP ke RAG |

### 5.2. New Test Files

| File | Total Tests |
| --- | ---: |
| `tests/test_classification_integration.py` | 40 |
| `tests/test_sop_integration.py` | 22 |
| Total | 62 |

## 6. Classification Service

Classification Service menggunakan IntentService
E13 yang telah tersedia dari AI-05.

Model tidak dimuat ulang oleh Classification Service.

Classifier dan guardrail diberikan melalui
dependency injection.

Interface:

```python
service = ClassificationService(
    intent_service=intent_service,
    guardrail_service=guardrail_service,
)

result = service.classify(
    text=text,
    product_names=product_names,
)
```

### 6.1. Classification Result

| Field | Type | Description |
| --- | --- | --- |
| predicted_intent | str | Original E13 prediction |
| confidence | float | Original classifier confidence |
| accepted | bool or None | Guardrail decision |
| routing_intent | str or None | Intent for routing |
| reason | str | Guardrail decision reason |

Field tersebut merupakan interface internal
antarservice, bukan tambahan field kontrak HTTP.

### 6.2. Classification Validation

- Input wajib berupa string.
- Input di-trim sebelum diproses.
- Panjang input 1-2000 karakter.
- Prediksi wajib termasuk empat label resmi.
- Confidence wajib numerik dan finite.
- Confidence berada pada rentang 0 sampai 1.
- Confidence tidak dibulatkan sebelum guardrail.
- Tidak ada threshold tambahan pada Classification Service.

Pembulatan confidence dilakukan pada response API
dengan maksimal empat angka desimal.

### 6.3. Guardrail Decision Handling

| Accepted | Routing Intent | Behavior |
| --- | --- | --- |
| True | Original predicted intent | Continue routing |
| False | out_of_scope | Polite rejection handler |
| None | None | Service unavailable handling |

Kondisi accepted None tidak dianggap sebagai
out_of_scope.

Bentuk response HTTP untuk kondisi tersebut
mengikuti kontrak error handling Chat Service.

### 6.4. Product Context

| Product Names | Meaning |
| --- | --- |
| Non-empty list | Available product catalog |
| Empty list | Available but empty catalog |
| None | Product catalog unavailable |

Classification Service meneruskan konteks produk
ke guardrail tanpa mengganti None menjadi
empty list.

Pengambilan katalog produk dilakukan melalui
komponen backend integration.

### 6.5. Guardrail Integration Status

Interface telah diselaraskan bersama Ulya.

Guardrail aktual AI-09 belum diintegrasikan
pada tahap pengujian ini.

Kandidat C2-R3B masih menunggu proses validasi,
review, dan configuration lock.

Tidak dilakukan perubahan threshold, domain rules,
atau model training melalui AI-06.

Mock guardrail hanya digunakan dalam automated
testing dan bukan sebagai production guardrail.

## 7. SOP Connector

SopService menyediakan interface penghubung antara
Chat Service AI-06 dan RAG provider AI-07.

Interface:

```python
service = SopService(
    rag_provider=None,
)

result = await service.answer(text)
```

### 7.1. SOP Result

| Field | Type |
| --- | --- |
| answer | str |
| source | rag or fallback |
| fallback | bool |

### 7.2. Response Behavior

| Scenario | Source | Fallback |
| --- | --- | --- |
| RAG provider unavailable | rag | false |
| Information not found | rag | false |
| Grounded RAG response | rag | false |
| Ollama succeeds after Gemini failure | rag | false |
| Both engines fail and fallback returned | fallback | true |

Pada kondisi RAG provider belum tersedia atau
informasi tidak ditemukan, service mengembalikan:

> Maaf, informasi SOP yang Anda tanyakan belum
> tersedia dalam dokumen SOP toko.

Intent tetap tanya_sop dan tidak diubah menjadi
out_of_scope karena dokumen SOP belum tersedia.

Source rag pada kondisi tersebut menunjukkan
jalur pemrosesan SOP, bukan bukti keberhasilan
retrieval dokumen.

### 7.3. SOP Provider Validation

Service memverifikasi:

- Response berupa SopResult.
- Answer berupa string yang tidak kosong.
- Source termasuk rag atau fallback.
- Fallback menggunakan tipe boolean.
- Source dan fallback flag konsisten.

Exception dari RAG provider diteruskan ke pemanggil.

### 7.4. SOP Integration Limitation

Dokumen SOP resmi Madani belum tersedia.

RAG provider aktual belum diintegrasikan.

Tidak dilakukan retrieval ChromaDB maupun
generation menggunakan Gemini atau Ollama
dalam pengujian tahap ini.

Seluruh jawaban RAG yang digunakan dalam
automated testing merupakan fixture simulasi.

## 8. Classification Integration Testing

Test file:

`ai-service/tests/test_classification_integration.py`

| Scenario Group | Tests | Result |
| --- | ---: | --- |
| Accepted intent routing | 4 | PASS |
| Out-of-scope decision | 1 | PASS |
| Product context unavailable | 1 | PASS |
| Empty product catalog | 1 | PASS |
| Text trimming | 1 | PASS |
| Invalid input | 5 | PASS |
| Invalid classifier intent | 3 | PASS |
| Invalid confidence | 8 | PASS |
| Valid confidence forwarding | 4 | PASS |
| Invalid guardrail decision | 3 | PASS |
| Invalid guardrail reason | 3 | PASS |
| Classifier failure | 1 | PASS |
| Guardrail failure | 1 | PASS |
| Real E13 integration | 4 | PASS |
| Total | 40 | PASS |

Real E13 integration menggunakan artefak model
resmi dengan guardrail yang disimulasikan.

Pengujian memverifikasi konsistensi output
classifier dan Classification Service.

Pengujian tidak digunakan untuk mengukur
akurasi independen model atau guardrail.

## 9. SOP Integration Testing

Test file:

`ai-service/tests/test_sop_integration.py`

| Scenario Group | Tests | Result |
| --- | ---: | --- |
| SOP without RAG provider | 1 | PASS |
| Information not found | 1 | PASS |
| Successful RAG response | 1 | PASS |
| Generation fallback response | 1 | PASS |
| Question whitespace trimming | 1 | PASS |
| Answer whitespace trimming | 1 | PASS |
| Invalid SOP input | 5 | PASS |
| Maximum input length | 1 | PASS |
| Invalid RAG response | 9 | PASS |
| RAG provider failure | 1 | PASS |
| Total | 22 | PASS |

Focused test result:

```text
22 passed in 0.40s
```

## 10. Combined Integration Testing

Combined test files:

- `tests/test_classification_integration.py`
- `tests/test_sop_integration.py`

Result:

```text
62 passed in 5.26s
```

Seluruh automated tests tambahan AI-06 berhasil
pada environment pengujian lokal.

## 11. Full Regression Testing

| Component | Tests |
| --- | ---: |
| Existing AI Service tests | 111 |
| Classification integration | 40 |
| SOP integration | 22 |
| Total | 173 |

Final regression result:

```text
173 passed, 1 warning in 11.79s
```

Tidak terdapat failed test.

Warning berasal dari deprecation pada dependency
OpenTelemetry yang digunakan FastAPI.

Durasi automated test suite bukan pengukuran
latency endpoint chatbot aktual.

## 12. E13 Model Integrity

| Parameter | Result |
| --- | --- |
| Artifact | `models/intent_e13.joblib` |
| Model | E13 |
| SHA-256 verification | MATCH |
| Model retraining | No |
| Model artifact modification | No |
| Final dataset evaluation | Not performed |

Expected and verified SHA-256:

```text
7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df
```

Tidak dilakukan fitting ulang atau perubahan
artefak model selama implementasi AI-06.

## 13. Interface Coordination

Classification Service telah diselaraskan bersama
Ulya untuk digunakan dalam Chat Service.

Kesepakatan:

- Routing menggunakan ClassificationResult.
- Accepted True diteruskan ke routing intent.
- Accepted False diarahkan ke out_of_scope.
- Accepted None ditangani sebagai service unavailable.
- Confidence dibulatkan pada response API.
- Guardrail menggunakan dependency injection.

Interface SopService disiapkan untuk dikonsumsi
oleh routing tanya_sop.

Integrasi aktual kedua service pada POST /chat
masih memerlukan sinkronisasi dengan pekerjaan Ulya.

## 14. Planned Deployment

Tim AI menyepakati Render Free Tier sebagai
platform staging dan integration testing awal.

| Configuration | Planned Value |
| --- | --- |
| Platform | Render Web Service |
| Runtime | Python |
| Python Version | 3.11.9 |
| Root Directory | ai-service |
| Workers | 1 |
| Health Probe | GET / |
| AI authentication | AI_SERVICE_TOKEN |
| Backend internal authentication | INTERNAL_SERVICE_TOKEN |

AI_SERVICE_TOKEN dan INTERNAL_SERVICE_TOKEN
merupakan dua token berbeda.

Token asli disimpan melalui environment dan
tidak dimasukkan ke repository.

Deployment aktual belum dilakukan dalam
checkpoint pengujian ini.

Pengujian RAM, cold start, latency, dan strategi
persistensi ChromaDB masih diperlukan.

## 15. Limitations

- Guardrail integration testing menggunakan mock.
- Konfigurasi final AI-09 belum dikunci.
- SOP resmi belum tersedia.
- RAG provider aktual belum diintegrasikan.
- Gemini dan Ollama failover belum diuji
  melalui SOP Connector aktual.
- Endpoint POST /chat belum diuji secara terintegrasi.
- Routing stok dan omzet belum diuji bersama
  kedua service pada tahap ini.
- Data backend aktual belum diverifikasi.
- Deployment belum dilakukan.
- Pengujian latency aktual belum dilakukan.
- End-to-end testing AI-11 belum dilakukan.
- Keputusan kontrak API yang masih terbuka
  mengikuti hasil koordinasi tim AI dan FS.

## 16. Integration Readiness

| Component | Status |
| --- | --- |
| E13 Intent Service | Available |
| Classification Service | Implemented |
| Classifier validation | PASS |
| Guardrail interface | Implemented |
| Out-of-scope decision handling | Implemented |
| Product context unavailable handling | Implemented |
| Classification interface coordination | Agreed |
| SOP Connector | Implemented |
| SOP unavailable response | PASS |
| Classification integration tests | 40 passed |
| SOP integration tests | 22 passed |
| Combined integration tests | 62 passed |
| Full regression | 173 passed |
| Model fingerprint | MATCH |
| Actual AI-09 integration | PENDING |
| Actual AI-07 RAG integration | PENDING |
| SOP interface coordination | Pending confirmation |
| Chat Service synchronization | PENDING |
| Real backend routing tests | PENDING |
| Staging deployment | PENDING |
| Latency verification | PENDING |
| PRD acceptance testing | PENDING |
| Final review and merge | PENDING |

## 17. Conclusion

Classification Service dan SOP Connector AI-06
berhasil diimplementasikan dan diuji pada
environment lokal.

Model E13 digunakan kembali tanpa retraining
dan tanpa perubahan artefak.

Classification Service menyediakan interface
untuk integrasi guardrail serta penanganan
keputusan accepted True, False, dan None.

SOP Connector menyediakan penghubung ke
RAG provider serta respons informasi belum
tersedia ketika dokumen SOP belum tersedia.

Sebanyak 62 automated tests tambahan berhasil.

Full regression menghasilkan 173 passed,
0 failed, dan 1 warning.

Hasil tersebut menunjukkan kesiapan komponen
Classification Service dan SOP Connector
untuk integrasi tahap berikutnya.

AI-06 belum dinyatakan selesai karena integrasi
POST /chat, guardrail aktual, routing backend,
dan acceptance testing masih diperlukan.

Status AI-06: In Progress.

## 18. Checkpoint Integrasi Routing dan Endpoint — Ulya

Bagian ini melengkapi laporan awal Meiza pada bagian 1–17 (10 Desember 2026). Status dan hasil pada bagian sebelumnya merupakan bukti historis checkpoint tersebut, bukan hasil pengujian terbaru. Status AI-06 secara keseluruhan tetap **In Progress**.

### 18.1. Informasi checkpoint

| Parameter | Keterangan |
| --- | --- |
| AI Engineer | Ulya Sara |
| Collaborator | Meiza Zafira Angraini |
| Tanggal pengujian | 11 Desember 2026 |
| Branch | `ai/AI-06-chat-routing` |
| Base setelah rebase | `bc240cd` (PR #46) |
| Implementation commit | `ef4596b` |
| Checkpoint sebelum rebase | `96e6e1a` |
| Environment | Windows, Python 3.11.9, pytest 9.2.0 |

### 18.2. Implementation scope

| File (relatif terhadap `ai-service/`) | Fungsi |
| --- | --- |
| `app/schemas/chat.py` | Validasi request dan response chatbot |
| `app/services/stock_service.py` | Validasi snapshot dan jawaban stok deterministik |
| `app/services/sales_service.py` | Resolusi tanggal WIB dan jawaban omzet deterministik |
| `app/services/static_response_service.py` | Respons keluhan dan OOS |
| `app/services/chat_service.py` | Orkestrasi Classification Service, routing stok, omzet, SOP, keluhan, OOS |
| `app/routers/chat.py` | Endpoint POST /chat dan pemetaan error sementara |
| `app/services/chat_runtime.py` | Dependency injection dan lifecycle HTTP client backend |
| `app/main.py` | Registrasi router dan lifecycle chatbot dengan E13 yang telah tersedia |

Classification Service dan SOP Connector milik Meiza dipertahankan. Keputusan penolakan OOS tetap berasal dari guardrail, bukan dari template respons Ulya atau kelas kelima pada classifier.

### 18.3. Kontrak HTTP yang diimplementasikan

- `POST /chat` menggunakan shared Bearer authentication (`AI_SERVICE_TOKEN`).
- Request: `text` (1–2000 karakter setelah trim) dan `user_role` (`owner`).
- Response: `intent`, `confidence`, `answer`, `source`, `fallback`.
- Confidence classifier diteruskan ke guardrail sebelum pembulatan pada response.
- Katalog stok diambil maksimal sekali per request dan digunakan kembali untuk jawaban stok. Katalog kosong dibedakan dari katalog unavailable.
- Stok dan omzet tidak menggunakan LLM. SOP didelegasikan kepada SOP Connector; keluhan dan OOS menggunakan template statis.
- Keluhan tidak mengklaim bahwa penyimpanan ke database telah berhasil. Penyimpanan chat log merupakan tanggung jawab backend.

| Kondisi | Status HTTP | Perilaku |
| --- | --- | --- |
| Routing berhasil atau penolakan eksplisit guardrail | 200 | `ChatResponse` |
| Token request hilang/tidak valid | 401 | Shared authentication |
| Request tidak valid, termasuk role selain owner | 422 | Validasi request |
| Konfigurasi autentikasi server tidak tersedia | 503 | Shared authentication |
| Stock/sales service unavailable | 503 | `detail.code = BACKEND_UNAVAILABLE` (sementara) |
| Chat runtime belum tersedia atau guardrail tidak dapat memutuskan | 503 | `detail.code = CHAT_UNAVAILABLE` (sementara) |
| Internal error tidak terduga | 500 | Error default FastAPI; detail internal tidak dikembalikan dalam pengujian |

Pemetaan C4 di atas masih bersifat sementara; bentuk error FastAPI untuk autentikasi/validasi tidak diseragamkan menjadi envelope C4. Spesifikasi OpenAPI dihasilkan dari aplikasi, bukan pengganti kesepakatan API dengan Full Stack.

C2 (lokasi guardrail) telah disetujui Raditya (FS) pada 9 Desember 2026 melalui review [PR #40](https://github.com/rachmankirin/Capstone-Asah/pull/40), poin 3: `/predict-intent` tetap classifier-only dan guardrail `out_of_scope` diterapkan pada `/chat`. Finalisasi C2 masih menunggu konfirmasi Fawwaz.

C3 (confidence pada keluhan/OOS) dan C4 (error backend) masih memerlukan konfirmasi Full Stack. Implementasi C3 saat ini mempertahankan confidence classifier untuk keluhan/OOS.

### 18.4. Automated testing

| Test suite | Passed |
| --- | ---: |
| `tests/test_chat_schema.py` | 84 |
| `tests/test_stock_service.py` | 50 |
| `tests/test_sales_service.py` | 79 |
| `tests/test_static_response_service.py` | 28 |
| `tests/test_chat_service.py` | 28 |
| `tests/test_chat_endpoint.py` | 27 |
| `tests/test_chat_runtime.py` | 17 |
| `tests/test_chat_integration.py` | 9 |
| Total tambahan Ulya | 322 |
| Tambahan Meiza (Classification 40 + SOP 22) | 62 |
| Baseline AI Service | 111 |
| Full regression | 495 |

Jalankan dari direktori `ai-service/` dengan virtual environment aktif:

```powershell
python -m pytest tests -q
```

Hasil lokal sebelum rebase:

```text
495 passed, 1 warning in 11.95s
```

Focused E13 integration: 9 passed, 1 warning in 3.42s. Combined focused testing (6 test suites Classification, SOP, Chat Service, Endpoint, Runtime, Integration): 143 passed, 1 warning in 4.32s.

Hasil lokal setelah rebase:

```text
495 passed, 1 warning in 14.02s
```

Tidak ada failed tests. Warning berasal dari deprecation OpenTelemetry pada dependency FastAPI. Durasi suite bukan ukuran latency request produksi.

### 18.5. Integritas model dan perubahan Git

SHA-256 aktual `models/intent_e13.joblib` setelah rebase:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

Fingerprint MATCH dengan artefak resmi AI-04. Tidak ada retraining atau perubahan artefak dalam checkpoint ini. Rebase ke `bc240cd` berhasil tanpa konflik; `git range-diff` menunjukkan keempat patch tetap setara. Perbandingan dengan upstream pada checkpoint: 4 ahead, 0 behind; working tree clean.

### 18.6. Integration readiness dan batasan

| Komponen | Status pada checkpoint |
| --- | --- |
| Routing, schema, endpoint, authentication dan lifecycle | Implemented; automated tests PASS |
| Integrasi E13 aktual melalui HTTP TestClient | PASS (smoke/integration cases) |
| Combined local testing Ulya + Meiza | PASS, dijalankan oleh Ulya |
| Guardrail final AI-09 | PENDING; keputusan simulasi digunakan dalam tests |
| SOP AI-07 | Draf SOP v0 tersedia melalui PR #46; RAG provider aktual belum terintegrasi |
| Failover AI-08 melalui pipeline SOP | PENDING |
| Backend Full Stack dan penyimpanan chat logs aktual | PENDING; mock backend digunakan |
| C2 - Guardrail placement | Disetujui Raditya (FS), 9 Desember 2026, PR #40; menunggu Fawwaz |
| C3 - Confidence pada keluhan/OOS | PENDING confirmation |
| C4 - Backend error handling | PENDING confirmation |
| Budget generation 20 detik dan latency aktual | Belum diverifikasi |
| Independent review Meiza dan Full Stack | PENDING |
| Deployment, AI-11 dan acceptance PRD | PENDING |

Runtime secara sengaja tidak mengaktifkan Chat Service tanpa dependency guardrail aktual dan konfigurasi backend valid. Tanpa guardrail, endpoint dengan token valid dan request valid mengembalikan HTTP 503. RAG provider opsional memakai respons informasi belum tersedia dari SOP Connector. Tidak ada accept-all guardrail atau mock provider yang digunakan sebagai default produksi.

### 18.7. Kesimpulan checkpoint

Implementasi routing chatbot Ulya telah terintegrasi secara lokal dengan Classification Service dan SOP Connector Meiza. Full regression 495/495 dan combined focused testing 143/143 lulus pada lingkungan pengujian yang dijelaskan di atas. Hasil ini mendukung review Draft PR, bukan klaim kelulusan acceptance atau kesiapan produksi. Status AI-06 tetap In Progress sampai dependency aktual, kontrak, dan pengujian bersama selesai.


## 19. Follow-up Independent Review — F47-01

### 19.1. Review Finding

- Related PR: #47.
- Reviewed commit: `1404ea3`.
- Finding: F47-01 — Partial Product Matching.
- Reviewer: Abdur Rachman (Ketua/DS).
- Implementation and testing: Ulya Sara (AI).
- Testing date: 11 December 2026.

Stock Service sebelumnya hanya mendukung pencocokan nama produk lengkap dan alias yang tersedia melalui Product Context Service.

Pertanyaan menggunakan nama produk sebagian, seperti "paha sisa berapa?" dan "stok dada", dapat menghasilkan respons bahwa produk belum terdaftar, meskipun produk terkait tersedia dalam katalog backend.

### 19.2. Implementation

Perbaikan dilakukan pada:

- `ai-service/app/services/stock_service.py`
- `ai-service/tests/test_stock_service.py`

Perubahan implementasi:

- Menambahkan fungsi `_category_words()`.
- Menambahkan fungsi `_match_partial_stock_names()`.
- Menggunakan partial matching berbasis kata utuh dari katalog dinamis.
- Memprioritaskan exact product matching dan alias yang sudah tersedia.
- Menjalankan partial matching hanya ketika exact matching tidak menghasilkan produk.
- Memisahkan pencocokan produk reguler dan paket.
- Mempertahankan filter lokasi stok.
- Mempertahankan qualifier pada partial matching untuk menghindari pencocokan produk yang tidak sesuai.
- Mempertahankan respons produk tidak terdaftar apabila pencocokan tidak ditemukan.
- Mempertahankan penanganan produk tanpa stock tracking.
- Mempertahankan validasi snapshot dan mekanisme backend request yang sudah tersedia.

Partial matching diimplementasikan pada Stock Service tanpa mengubah shared Product Context matcher.

### 19.3. Matching Behavior

| Priority | Matching Strategy | Behavior |
| ---: | --- | --- |
| 1 | Exact product name | Menggunakan nama produk lengkap |
| 2 | Existing alias | Menggunakan alias yang sudah tersedia |
| 3 | Partial product name | Mencocokkan kata utuh dari katalog dinamis |
| 4 | Category or general query | Mempertahankan routing kategori dan stok umum |
| 5 | Unknown product | Menampilkan informasi bahwa produk belum terdaftar berdasarkan pencocokan |

Partial matching tidak menggunakan fuzzy matching, substring karakter yang tidak lengkap, maupun daftar nama produk tambahan yang di-hardcode.

### 19.4. Test Environment

| Component | Environment |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `1404ea3` |
| Test data | Synthetic backend responses |
| Tester | Ulya Sara |

Tidak digunakan dataset validation maupun final test intent classification untuk menyusun regression tests F47-01.

### 19.5. Baseline Testing

Sebelum implementasi:

```powershell
python -m pytest tests/test_stock_service.py -q
```

Result:

```text
50 passed in 2.93s
```

Baseline Stock Service berhasil diverifikasi sebelum perubahan source code.

### 19.6. RED Testing

Sepuluh regression tests ditambahkan untuk mereproduksi finding F47-01 dan memastikan perilaku sebelumnya tetap dipertahankan.

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short
```

Result:

```text
6 failed, 4 passed, 50 deselected in 0.97s
```

| Test Scenario | RED Result | Expected |
| --- | :---: | :---: |
| Partial paha | FAIL | FAIL |
| Partial dada | FAIL | FAIL |
| Partial product with location | FAIL | FAIL |
| Dynamic partial product | FAIL | FAIL |
| Partial untracked product | FAIL | FAIL |
| Partial package | FAIL | FAIL |
| Exact match priority | PASS | PASS |
| Unknown product behavior | PASS | PASS |
| Word boundary | PASS | PASS |
| Category behavior | PASS | PASS |

Seluruh hasil RED testing sesuai ekspektasi.

Keenam kegagalan mereproduksi keterbatasan partial product matching sebelum implementasi.

### 19.7. GREEN Testing

Setelah implementasi partial matching:

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short
```

Result:

```text
10 passed, 50 deselected in 0.66s
```

Initial regression verification:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-01 focused | 10 | 0 | 0.66 s |
| Stock Service | 60 | 0 | 2.73 s |
| Stock and Product Context | 93 | 0 | 2.80 s |
| Full regression | 505 | 0 | 25.28 s |

Tidak terdapat kegagalan setelah implementasi.

### 19.8. Code Cleanup

Perubahan format source code yang tidak berkaitan dengan finding F47-01 dikembalikan ke format baseline.

Fungsi partial matching dan perubahan routing yang diperlukan tetap dipertahankan.

Post-cleanup verification:

```text
F47-01 cleanup: SUCCESS
Partial matching helpers: PRESERVED
Python syntax verification: PASS
```

Combined regression setelah cleanup:

```text
93 passed in 2.48s
```

### 19.9. Additional Edge-case Testing

Delapan regression cases tambahan digunakan untuk memeriksa qualifier yang tidak dikenal, suffix matching, case normalization, location alias, partial package matching, dan existing alias priority.

| No. | Test Query | Expected Behavior | Result |
| ---: | --- | --- | :---: |
| 1 | stok paha jumbo | Unknown product | PASS |
| 2 | stok dada fillet | Unknown product | PASS |
| 3 | stok paket besar jumbo | Unknown product | PASS |
| 4 | stok sirup mangga | Unknown product | PASS |
| 5 | stok melon | Match Sirup Melon | PASS |
| 6 | STOK PAHA DI FREZER | Match paha products in freezer | PASS |
| 7 | stok paket besar di gudang | Package availability with location explanation | PASS |
| 8 | stok paha luhur di freezer | Existing alias priority | PASS |

Final focused result:

```text
18 passed, 50 deselected in 0.32s
```

### 19.10. Final Regression Verification

Commands:

```powershell
python -m pytest tests/test_stock_service.py -k "f47_01" -v --tb=short

python -m pytest tests/test_stock_service.py tests/test_product_context.py -q --tb=short

python -m pytest tests -q --tb=short
```

Results:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-01 regression | 18 | 0 | 0.32 s |
| Stock and Product Context | 101 | 0 | 2.56 s |
| Full AI Service regression | 513 | 0 | 12.44 s |

Final pytest output:

```text
513 passed, 1 warning in 12.44s
```

Test count reconciliation:

| Component | Total Tests |
| --- | ---: |
| Existing AI-06 regression baseline | 495 |
| Initial F47-01 regression | 10 |
| Additional F47-01 edge cases | 8 |
| Total additional F47-01 tests | 18 |
| **Final full regression** | **513** |

The warning originates from the existing OpenTelemetry deprecation warning in the FastAPI dependency.

There were no failed automated tests.

### 19.11. Scope and Integrity Verification

| Verification | Result |
| --- | --- |
| Stock Service implementation | Updated |
| Stock Service tests | Updated |
| Product Context Service | Unchanged |
| Classification Service | Unchanged |
| SOP Connector | Unchanged |
| E13 model artifact | No file changes |
| API request and response schema | Unchanged |
| Guardrail configuration | Unchanged |
| Snapshot validation policy | Unchanged |
| Git whitespace verification | PASS |

Implementation and test diff before documentation updates:

```text
2 files changed, 400 insertions(+), 1 deletion(-)
```

The Git LF-to-CRLF notification is related to Windows newline handling and is not a whitespace verification failure.

### 19.12. Remaining Limitations

- Partial matching is implemented on the stock answer layer.
- The actual AI-09 guardrail may still reject certain partial product queries before stock routing.
- Partial matching does not support fuzzy spelling correction beyond existing aliases.
- Multiple incomplete product names in a single query are not covered by this revision.
- Unknown qualifier protection is verified for the partial matching path; this revision does not redesign the existing exact matcher.
- Invalid stock row isolation is not included and will be handled separately under F47-04.
- Actual backend integration and PRD acceptance testing remain pending.

No changes were made to the AI-09 candidate configuration or evaluation protocol.

### 19.13. Conclusion

| Acceptance Item | Status |
| --- | :---: |
| Finding reproduced through RED testing | PASS |
| Partial product matching implementation | PASS |
| Exact and existing alias priority | PASS |
| Dynamic catalog behavior | PASS |
| Stock location behavior | PASS |
| Package matching | PASS |
| Unknown qualifier regression | PASS |
| Product Context regression | PASS |
| Full automated regression | PASS |
| Independent re-review | Pending |
| Actual guardrail integration | Pending |

F47-01 implementation and local regression verification are complete.

The finding remains subject to independent re-review and actual chatbot integration testing.

PR #47 remains Draft while the remaining review findings and integration dependencies are being addressed.

## 20. Follow-up Independent Review — F47-04

### 20.1. Review Finding

- Related PR: #47.
- Original reviewed commit: `1404ea3`.
- Implementation baseline: `79fb9fe`.
- Finding: F47-04 — Stock Snapshot Validation.
- Reviewer: Abdur Rachman (Ketua/DS).
- Implementation and testing: Ulya Sara (AI).
- Testing date: 12 December 2026.

Stock Service sebelumnya menolak seluruh stock snapshot apabila terdapat satu baris saldo dengan lokasi yang tidak sesuai kategori produk.

Kondisi tersebut menyebabkan data produk lain yang sebenarnya valid tidak dapat digunakan. Katalog produk juga tidak dapat diteruskan ke guardrail karena stock snapshot gagal divalidasi.

### 20.2. Root Cause Analysis

Pemeriksaan dilakukan terhadap:

- `ai-service/app/services/stock_service.py`
- `ai-service/app/services/chat_service.py`
- `ai-service/app/services/product_context_service.py`
- `ai-service/app/services/classification_service.py`
- `backend/src/services/internal.service.ts`
- `backend/src/services/products.service.ts`
- `backend/src/routes/products.ts`
- `backend/src/routes/internal.ts`
- `backend/tests/internal.service.test.ts`

Pada backend, `updateProduct()` mendukung perubahan kategori produk melalui update pada tabel products.

Fungsi `buildStockSummaryItems()` menggunakan kategori produk saat ini dan lokasi saldo dari data stok backend.

Pada implementasi service backend yang diperiksa, belum terdapat pemeriksaan khusus terhadap ketidaksesuaian kategori baru dengan lokasi saldo lama.

Perlindungan tambahan pada database dan kebijakan perubahan kategori produk masih memerlukan konfirmasi Full Stack.

### 20.3. Coordination with Full Stack

Koordinasi awal dilakukan dengan Fawwaz mengenai penanganan defensif terhadap ketidaksesuaian kategori dan lokasi stok.

Penanganan dilakukan pada AI Service dengan tetap mempertahankan fungsi CRUD frontend dan kontrak API backend.

Produk yang mengalami ketidaksesuaian data tidak diberikan angka stok yang tidak dapat dipastikan.

Keputusan mengenai pencegahan perubahan kategori produk atau penanganan saldo lama pada backend masih menunggu konfirmasi Full Stack.

### 20.4. Implementation

Files updated:

- `ai-service/app/services/stock_service.py`
- `ai-service/tests/test_stock_service.py`
- `ai-service/tests/test_chat_service.py`

Implementation changes:

- Menambahkan `_allowed_locations()` sebagai aturan lokasi berdasarkan kategori.
- Memisahkan validasi struktur data menggunakan `_StockRow`.
- Mempertahankan validasi kategori dan lokasi pada `StockItem`.
- Menambahkan `UnavailableStockProduct` untuk metadata produk yang diisolasi.
- Menambahkan `unavailable_products` pada struktur internal `StockSnapshot`.
- Mengisolasi seluruh saldo produk berdasarkan `product_id`.
- Mempertahankan katalog produk untuk classification dan guardrail.
- Mempertahankan exact matching, existing aliases, dan partial matching F47-01.
- Menambahkan pemeriksaan konsistensi identitas produk.
- Menampilkan pesan data stok belum tersedia untuk produk terisolasi.
- Menambahkan warning logging tanpa mencatat angka saldo.
- Memastikan isolasi hanya berlaku pada snapshot yang sedang diproses.

Tidak ada perubahan pada shared Product Context matcher, Classification Service, Chat Service orchestration, model E13, maupun konfigurasi guardrail AI-09.

### 20.5. Validation Policy

| Data Condition | Handling |
| --- | --- |
| Valid stock row | Normal processing |
| Known location incompatible with product category | Product-level isolation |
| Another balance belonging to an isolated product | Withheld |
| Unaffected valid product | Normal stock answer |
| Negative quantity | Reject snapshot |
| Null quantity for tracked product | Reject snapshot |
| Invalid quantity type | Reject snapshot |
| Unknown location enum | Reject snapshot |
| Duplicate stock row | Reject snapshot |
| Inconsistent identity for the same product ID | Reject snapshot |
| Invalid minimum stock status | Reject snapshot |
| Invalid package quantity | Reject snapshot |
| Invalid backend envelope | Reject snapshot |

Seluruh raw stock rows tetap melalui validasi struktur sebelum isolasi produk dilakukan.

Isolasi tidak digunakan untuk menyembunyikan kesalahan struktur, tipe data, duplikasi, atau ketidakkonsistenan identitas.

### 20.6. Expected Answer Behavior

| Scenario | Expected Behavior |
| --- | --- |
| Query unaffected product | Menampilkan saldo valid dari backend |
| Query isolated product | Menyatakan data stok belum tersedia |
| Query partial product name | Tetap mengenali produk yang diisolasi |
| Query all stock | Menampilkan data valid disertai keterangan data tidak lengkap |
| Query by category | Mempertahankan filter kategori |
| Query by location | Mempertahankan filter lokasi |
| Corrected subsequent snapshot | Kembali memberikan respons normal |

Produk yang diisolasi tidak dianggap sebagai produk yang belum terdaftar.

AI Service tidak mengubah saldo invalid menjadi nol dan tidak menyampaikan saldo parsial untuk produk yang mengalami ketidaksesuaian.

### 20.7. Package Availability Policy

Endpoint internal stock summary mengirimkan informasi paket berupa:

- `paket_product_id`
- `paket_nama`
- `available`
- `komponen_penghambat`

Respons tersebut tidak memuat daftar lengkap komposisi setiap paket.

AI Service tidak dapat menentukan secara andal seluruh paket yang bergantung pada produk terisolasi berdasarkan snapshot tersebut saja.

Sebagai kebijakan defensif sementara, informasi ketersediaan seluruh paket ditahan apabila terdapat produk yang diisolasi pada snapshot.

Kebijakan ini juga berlaku untuk paket dengan `available: null`, sehingga chatbot tidak menyatakan paket tersedia tanpa batas ketika integritas data komponennya belum dapat dipastikan.

Konsekuensinya, paket yang sebenarnya tidak terdampak juga dapat menerima respons data ketersediaan belum tersedia.

Kebijakan ini merupakan usulan implementasi konservatif dan masih memerlukan independent review serta konfirmasi Full Stack.

Tidak dilakukan perubahan pada kontrak API maupun perhitungan paket di backend.

### 20.8. Test Environment

| Component | Environment |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| Pytest | 9.2.0 |
| Branch | `ai/AI-06-chat-routing` |
| Baseline commit | `79fb9fe` |
| Test data | Synthetic backend responses |
| HTTP backend | MockTransport |
| Classifier and guardrail in new Chat Service tests | Simulated dependencies |
| Tester | Ulya Sara |

Regression tests F47-04 tidak menggunakan dataset validation, final test, maupun blind evaluation AI-09.

### 20.9. Baseline Testing

Command:

```powershell
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q --tb=short
```

Result:

```text
169 passed in 13.27s
```

Full regression baseline setelah F47-01 adalah 513 passed.

### 20.10. RED Testing

Lima belas regression tests ditambahkan sebelum implementasi perbaikan.

Satu existing validation case diubah dari lokasi `gudang` menjadi `rak` untuk mempertahankan pengujian penolakan lokasi di luar enum.

Ketidaksesuaian kategori dan lokasi yang dikenal diuji secara terpisah melalui F47-04.

Command:

```powershell
python -m pytest tests/test_stock_service.py tests/test_chat_service.py -k "f47_04" -v --tb=short
```

Result:

```text
12 failed, 3 passed, 96 deselected in 2.57s
```

| Test Group | Passed | Failed |
| --- | ---: | ---: |
| Stock Service regression | 3 | 9 |
| Chat Service regression | 0 | 3 |
| Total | 3 | 12 |

Combined focused RED testing:

```text
12 failed, 172 passed in 12.31s
```

Seluruh kegagalan sesuai dengan ekspektasi reproduksi finding F47-04.

Tiga kontrol yang lulus mempertahankan penolakan stok negatif, baris duplikat, dan jumlah paket invalid.

### 20.11. GREEN Testing

Setelah implementasi product-level isolation:

```text
15 passed, 96 deselected in 0.74s
```

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| F47-04 regression | 15 | 0 | 0.74 s |
| F47-01 regression | 18 | 0 | 0.33 s |
| Combined focused testing | 184 | 0 | 4.55 s |
| Full AI Service regression | 528 | 0 | 12.14 s |

Seluruh regression tests awal F47-04 berhasil lulus.

Perbaikan F47-01 juga tetap lulus seluruh pengujian.

### 20.12. Additional Integrity and Recovery Testing

Sepuluh automated test cases tambahan digunakan untuk memverifikasi integritas dan pemulihan snapshot.

| No. | Scenario | Result |
| ---: | --- | :---: |
| 1 | Same product ID with different name | PASS |
| 2 | Same product ID with different category | PASS |
| 3 | Same product ID with different unit | PASS |
| 4 | Same product ID with different tracking configuration | PASS |
| 5 | Null quantity on affected product | PASS |
| 6 | Unknown location enum | PASS |
| 7 | Invalid minimum stock status | PASS |
| 8 | Isolation warning logging and metadata integrity | PASS |
| 9 | All products isolated | PASS |
| 10 | Recovery on corrected snapshot | PASS |

Pengujian recovery juga memastikan parsing tidak mengubah payload backend asli.

Seluruh kasus tambahan tercakup dalam final combined dan full regression testing.

### 20.13. Final Regression Verification

Commands:

```powershell
python -m pytest tests/test_stock_service.py tests/test_product_context.py tests/test_chat_service.py tests/test_classification_integration.py -q --tb=short

python -m pytest tests -q --tb=short
```

Results:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Combined focused testing | 194 | 0 | 4.58 s |
| Full AI Service regression | 538 | 0 | 10.77 s |

Final pytest output:

```text
538 passed, 1 warning in 10.77s
```

Hasil verifikasi setelah cleanup:

| Test Suite | Passed | Failed | Duration |
| --- | ---: | ---: | ---: |
| Final F47-04 focused regression | 25 | 0 | 0.73 s |
| Final full AI Service regression | 538 | 0 | 12.10 s |

Ketiga file Python yang diubah telah dirapikan agar memiliki newline pada akhir file.

Pemeriksaan sintaks Python dan Git whitespace berhasil tanpa error.

Peringatan LF-to-CRLF berkaitan dengan penanganan newline pada Windows dan tidak memengaruhi hasil pengujian.

Test count reconciliation:

| Component | Total Tests |
| --- | ---: |
| Original AI-06 regression baseline | 495 |
| Additional F47-01 tests | 18 |
| Initial F47-04 regression tests | 15 |
| Additional F47-04 integrity and recovery tests | 10 |
| Total additional F47-04 tests | 25 |
| Total additional review regression tests | 43 |
| Final full regression | 538 |

The existing warning originates from OpenTelemetry deprecation within the FastAPI dependency.

No automated tests failed.

Automated test suite duration is not a production request latency measurement.

### 20.14. Scope and Integrity Verification

| Verification | Result |
| --- | --- |
| Stock Service implementation | Updated |
| Stock Service tests | Updated |
| Chat Service tests | Updated |
| Chat Service orchestration | Unchanged |
| Product Context Service | Unchanged |
| Classification Service | Unchanged |
| SOP Connector | Unchanged |
| E13 model artifact | SHA-256 matched |
| API request and response schemas | Unchanged |
| AI-09 guardrail configuration | Unchanged |
| Backend source code | Unchanged |
| Frontend source code | Unchanged |

E13 artifact SHA-256:

```text
7D172D7ACD1A9554B717CB5D9B381BD1E54B3C0D4E3ED554B095B8EB2E27B5DF
```

The artifact fingerprint matches the previously verified E13 model.

### 20.15. Remaining Limitations

- Product-level isolation is limited to known stock locations that are incompatible with the product category.
- Other structural validation failures still invalidate the entire snapshot.
- Package availability withholding is conservative because complete package composition is not available in the internal stock summary.
- Package withholding policy still requires reviewer confirmation.
- Backend category-change prevention remains a separate Full Stack concern.
- Warning logging records the number of isolated products, not detailed product balances.
- Actual backend integration and production data behavior remain unverified.
- Actual guardrail acceptance remains subject to AI-09 integration.
- PRD acceptance testing and production latency verification remain pending.

### 20.16. Conclusion

| Acceptance Item | Status |
| --- | :---: |
| Finding reproduced through RED testing | PASS |
| Product-level isolation | PASS |
| Unaffected product availability | PASS |
| Protection against incomplete affected balances | PASS |
| Catalog preservation | PASS |
| Partial matching regression | PASS |
| Category and location behavior | PASS |
| Strict structural validation | PASS |
| Isolation logging | PASS |
| Snapshot recovery | PASS |
| Combined focused regression | PASS |
| Full automated regression | PASS |
| E13 artifact integrity | PASS |
| Independent re-review | Pending |
| Package withholding policy confirmation | Pending |
| Actual backend and guardrail integration | Pending |

F47-04 implementation and local automated regression verification are complete.

The defensive package availability policy and backend category-change handling remain subject to team review.

PR #47 remains Draft while the remaining review findings and integration dependencies are being addressed.
