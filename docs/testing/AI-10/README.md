
# QA Report — AI-10 Sentiment API Integration

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-10 |
| Component | Sentiment API Integration |
| Tester | Meiza Zafira Angraini |
| Model Developer | Ulya Sara |
| Testing Date | 9 Desember 2026 |
| Branch | `ai/AI-10-endpoint-sentiment` |
| Implementation Checkpoint | `f9984c1` |
| Testing Status | Initial API testing passed |

## 2. Tujuan Pengujian

Pengujian dilakukan untuk memastikan endpoint analisis sentimen
memenuhi kontrak API, menangani autentikasi, memvalidasi input,
menghasilkan response yang sesuai, serta menangani kegagalan model
tanpa memberikan hasil prediksi yang tidak valid.

Pengujian awal dilakukan secara independen dari pengembangan model
sentimen menggunakan mock model.

## 3. Referensi Requirement

- `docs/PRD.md` — AI-10.
- `docs/system-design.md` — POST /analyze-sentiment.
- `docs/intent-definition.md` — definisi dataset sentimen.
- `ai-service/AGENTS.md` — aturan pengembangan AI Service.

## 4. Testing Environment

| Component | Version / Configuration |
| --- | --- |
| Operating System | Windows |
| Python | 3.11.9 |
| FastAPI | 0.165.1 |
| Pydantic | 2.14.4 |
| Pytest | 9.2.0 |
| scikit-learn | 1.9.1 |
| joblib | 1.6.0 |
| HTTPX | 0.29.0 |
| Virtual Environment | `.venv` |
| Testing Environment | Local |
| Model | Mock model |
| Authentication | Dummy service token |

Versi library mengacu pada dependency proyek yang digunakan
pada tahap pengembangan dan pengujian.

## 5. API Contract

| Parameter | Specification |
| --- | --- |
| Method | POST |
| Endpoint | `/analyze-sentiment` |
| Content-Type | application/json |
| Authentication | Bearer AI_SERVICE_TOKEN |
| Request Field | `text` |
| Text Length | 1–2000 karakter setelah trim |
| Response Label | `positif` atau `negatif` |
| Confidence | Float 0–1 |

### Example Request

```json
{
  "text": "Ayamnya enak dan pelayanan ramah"
}
```

### Example Response

```json
{
  "label": "positif",
  "confidence": 0.97
}
```

Response di atas merupakan ilustrasi kontrak API, bukan hasil
prediksi model sentimen asli.

## 6. Automated Testing

### 6.1. Test Files

| File | Test Coverage |
| --- | --- |
| `test_sentiment_schema.py` | Request dan response validation |
| `test_sentiment_service.py` | Inference dan model output validation |
| `test_security.py` | Bearer token authentication |
| `test_sentiment_model_loader.py` | Model loading, caching, dan failure handling |
| `test_sentiment_endpoint.py` | HTTP endpoint dan OpenAPI |

Seluruh file pengujian tersedia pada `ai-service/tests/`.

### 6.2. Sentiment Schema Testing

| Test Group | Total | Passed |
| --- | ---: | ---: |
| Request validation | 15 | 15 |
| Response label validation | 6 | 6 |
| Confidence validation | 9 | 9 |
| Total | 30 | 30 |

### 6.3. Sentiment Service Testing

| Test Group | Total | Passed |
| --- | ---: | ---: |
| Positive and negative prediction | 2 | 2 |
| Reversed class order | 1 | 1 |
| Confidence matches predicted label | 1 | 1 |
| Text trimming | 1 | 1 |
| Invalid input | 6 | 6 |
| Invalid model classes | 4 | 4 |
| Invalid model interface | 2 | 2 |
| Invalid prediction | 3 | 3 |
| Invalid probability rows | 2 | 2 |
| Invalid probability values | 8 | 8 |
| Total | 30 | 30 |

### 6.4. Authentication Testing

| Test Group | Total | Passed |
| --- | ---: | ---: |
| Valid token | 1 | 1 |
| Invalid or missing request token | 4 | 4 |
| Missing server token configuration | 2 | 2 |
| Total | 7 | 7 |


### 6.5. Model Loader Testing

| Scenario | Status |
| --- | --- |
| Load and cache model | PASS |
| Missing model file | PASS |
| Corrupted model file | PASS |
| Incompatible model | PASS |
| Retry after model becomes available | PASS |
| Real joblib pipeline serialization | PASS |

Total: 6 passed in 5.01s.

Pengujian tambahan menggunakan pipeline TF-IDF dan Logistic
Regression dengan empat contoh teks buatan khusus pengujian.

Pipeline diserialisasi menggunakan joblib dan dimuat kembali
melalui model loader AI-10.

Hasil prediksi label dan confidence setelah deserialisasi
konsisten dengan pipeline sebelum diserialisasi.

Pengujian menggunakan direktori sementara pytest dan tidak
menghasilkan artefak permanen di folder models/.

Pengujian ini bukan evaluasi performa model sentimen asli
dan tidak menggunakan dataset resmi AI-10.


### 6.6. Endpoint Testing

| Test Group | Total | Passed |
| --- | ---: | ---: |
| Positive and negative sentiment | 2 | 2 |
| Text trimming | 1 | 1 |
| Valid text length | 3 | 3 |
| Invalid request | 10 | 10 |
| Unauthorized request | 4 | 4 |
| Missing server token | 1 | 1 |
| Model unavailable | 1 | 1 |
| Inference failure | 1 | 1 |
| Invalid model output | 1 | 1 |
| OpenAPI verification | 1 | 1 |
| Swagger availability | 1 | 1 |
| Root endpoint availability | 1 | 1 |
| Total | 27 | 27 |

### 6.7. Full Regression Testing

Jalankan dari direktori `ai-service/` dengan virtual
environment aktif:

```powershell
python -m pytest tests/ -q
```

| Test Suite | Total | Passed | Failed |
| --- | ---: | ---: | ---: |
| Existing AI Service | 59 | 59 | 0 |
| Sentiment Schema | 30 | 30 | 0 |
| Sentiment Service | 30 | 30 | 0 |
| Authentication | 7 | 7 | 0 |
| Model Loader | 6 | 6 | 0 |
| Sentiment Endpoint | 27 | 27 | 0 |
| Total | 159 | 159 | 0 |

Initial regression testing:

```text
158 passed, 1 warning in 4.70s
```

Regression testing setelah penambahan real joblib pipeline test:

```text
159 passed, 1 warning in 11.46s
```

Warning berasal dari DeprecationWarning OpenTelemetry dan tidak
menyebabkan kegagalan pengujian.

Durasi tersebut merupakan waktu eksekusi test suite,
bukan latency inference model.

## 7. Manual Swagger Testing

Swagger UI:

`http://127.0.0.1:8000/docs`

| ID | Scenario | Expected | Actual | Status |
| --- | --- | --- | --- | --- |
| SW-01 | Endpoint availability | Available | Available | PASS |
| SW-02 | Request without token | 401 | 401 | PASS |
| SW-03 | Bearer authorization | Authorized | Authorized | PASS |
| SW-04 | Empty string | 422 | 422 | PASS |
| SW-05 | Whitespace-only input | 422 | 422 | PASS |
| SW-06 | Numeric input | 422 | 422 | PASS |
| SW-07 | Valid request with unavailable model | 503 | 503 | PASS |

Result: 7/7 checks passed.

HTTP 503 pada SW-07 merupakan hasil yang diharapkan karena
artefak model sentimen asli belum tersedia pada saat pengujian.

Endpoint tidak memberikan label atau confidence palsu ketika
model belum tersedia.

## 8. Error Handling Verification

| HTTP Status | Expected Behavior | Verification |
| --- | --- | --- |
| 200 | Valid classification response | PASS using mock model |
| 401 | Reject invalid or missing request token | PASS |
| 422 | Reject invalid request | PASS |
| 500 | Handle inference failure or invalid output | PASS using mock model |
| 503 | Handle unavailable model or authentication configuration | PASS |

Pemetaan HTTP 500 dan 503 merupakan implementasi yang masih
memerlukan penyelarasan dengan kontrak backend.

## 9. OpenAPI Verification

Snapshot OpenAPI sementara dihasilkan langsung dari
aplikasi FastAPI.

Verification result:

```text
OPENAPI EXPORT: PASSED
OPENAPI VERIFICATION: PASSED
```

Endpoint `/analyze-sentiment` dan deklarasi autentikasi HTTP
Bearer tersedia dalam snapshot OpenAPI.

Export resmi ke `docs/openapi-ai-service.json` akan dilakukan
setelah sinkronisasi router AI-05 dan AI-10.

## 10. Model Integration Verification

| Verification | Status |
| --- | --- |
| Official model artifact | PENDING |
| SHA-256 verification | PENDING |
| Dependency compatibility | PENDING |
| Final preprocessing verification | PENDING |
| Positive sentiment real inference | PENDING |
| Negative sentiment real inference | PENDING |
| Real model HTTP 200 response | PENDING |
| Cold and warm inference latency | PENDING |
| Model evaluation documentation | PENDING |

Bagian ini akan dilengkapi setelah artefak model asli
diserahkan oleh pengembang model sentimen.

## 11. Integration Readiness

| Component | Status |
| --- | --- |
| Request and response schema | Completed |
| Sentiment service | Implemented |
| Authentication | Implemented |
| Model loader | Implemented |
| Sentiment router | Implemented |
| Automated testing | Passed |
| Initial manual Swagger testing | Passed |
| Initial OpenAPI verification | Passed |
| Shared authentication alignment with AI-05 | Pending |
| Combined model lifecycle verification | Pending |
| Original model integration | Pending |
| Final OpenAPI export | Pending |
| Backend integration | Pending |
| Owner dashboard integration | Pending |
| Decision C5 | Pending |
| CI and Pull Request review | Pending |

## 12. Limitations

- Pengujian dilakukan pada environment lokal.
- Automated testing sentimen menggunakan mock model.
- Pengujian belum membuktikan accuracy atau F1-score
  model sentimen asli.
- Kompatibilitas artefak asli belum diverifikasi.
- Latency inference model asli belum diukur.
- Concurrent request testing belum dilakukan.
- Pengujian deployment belum dilakukan.
- Integrasi backend dan dashboard owner belum diverifikasi.
- Sinkronisasi autentikasi dan lifecycle AI-05 masih diperlukan.
- Keputusan C5 masih menunggu konfirmasi tim.

## 13. Conclusion

Implementasi awal Sentiment API Integration berhasil melewati
158 automated test tanpa kegagalan dan 7 pemeriksaan manual
Swagger sesuai skenario yang direncanakan.

Hasil pengujian membuktikan fungsi validasi, autentikasi,
inference menggunakan mock model, dan penanganan error pada
environment lokal.

Penyelesaian AI-10 secara keseluruhan masih memerlukan integrasi
model asli, verifikasi inference, finalisasi kontrak, integrasi
backend dan dashboard, serta review tim.


---

## 14. T09 Model Integration Preparation

### 14.1. Model Artifact

Model sentimen T09 dikembangkan oleh Ulya melalui PR #41.

| Parameter | Specification |
| --- | --- |
| Model version | T09 |
| Artifact | `sentiment_model.joblib` |
| Feature extraction | Character TF-IDF |
| Analyzer | `char_wb` |
| N-gram range | (3, 5) |
| Classifier | Logistic Regression |
| Hyperparameter C | 5.0 |
| Total features | 6.787 |
| Artifact size | 67.610 bytes |
| Classes | `negatif`, `positif` |
| External preprocessing | Not required |
| Probability calibration | Not calibrated |

Official model SHA-256:

`41bf560c13aec6f4c2188207f60bb93f9f4fa83d2d1ea6abe28c48febe15be3d`

### 14.2. Model Evaluation

Hasil evaluasi berikut mengacu pada model manifest T09.

| Metric | Training | Validation | Testing |
| --- | ---: | ---: | ---: |
| Accuracy | 100,00% | 91,67% | 87,50% |
| Macro-F1 | 100,00% | 91,65% | 87,48% |

| Final Test Metric | Result |
| --- | ---: |
| Negative recall | 83,33% |
| Positive recall | 91,67% |
| Correct predictions | 42/48 |
| Incorrect predictions | 6/48 |

Final test tidak dijalankan ulang selama integrasi endpoint.

### 14.3. Independent Model Review

Independent review dilakukan pada commit model T09
`c84f1ba` menggunakan worktree terpisah.

| Verification | Result |
| --- | --- |
| Model fingerprint | MATCH |
| Configuration lock fingerprint | MATCH |
| Environment compatibility | MATCH |
| Independent model loading | PASS |
| Pipeline parameters | MATCH |
| Valid class labels | PASS |
| Probability shape | PASS |
| Probability range | PASS |
| Probability sum | PASS |
| Artifact fingerprint unchanged | PASS |

### 14.4. Manual Inference Testing

| Metric | Result |
| --- | ---: |
| Total samples | 10 |
| Correct predictions | 7 |
| Incorrect predictions | 3 |
| Positive samples correctly predicted | 4/4 |
| Negative samples correctly predicted | 3/6 |

Observed misclassifications:

| Review | Expected | Predicted | Confidence |
| --- | --- | --- | ---: |
| ga enak, pelayanannya lama bgt | negatif | positif | 70,96% |
| Ayamnya tidak enak sama sekali | negatif | positif | 80,15% |
| Harganya murah tapi ayamnya kurang matang | negatif | positif | 56,93% |

Temuan menunjukkan keterbatasan model dalam memahami negasi,
bahasa informal, dan ulasan dengan sentimen campuran.

Pengujian manual bukan pengganti final test dan tidak digunakan
untuk tuning ulang model.

### 14.5. Model Loader Enhancement

Model loader diperbarui untuk menggunakan nama artefak resmi T09.

| Component | Previous | Updated |
| --- | --- | --- |
| Artifact filename | `sentiment_classifier.joblib` | `sentiment_model.joblib` |
| SHA-256 verification | Not implemented | Implemented |
| Deserialization | File path | Verified bytes via `BytesIO` |
| Lazy loading | Available | Retained |
| Model caching | Available | Retained |
| Error handling | Available | Retained |

Model loader melakukan pemeriksaan SHA-256 sebelum deserialisasi.

Checksum mismatch menyebabkan loading dibatalkan dan endpoint
mengembalikan HTTP 503.

Verifikasi checksum memastikan integritas artefak, tetapi tidak
menggantikan kebutuhan untuk menggunakan sumber tepercaya.

### 14.6. Real Model Compatibility Testing

Pengujian dilakukan menggunakan artefak T09 asli dari worktree
review dengan penyesuaian path sementara.

| Verification | Result | Status |
| --- | --- | --- |
| Service label agreement | 10/10 | PASS |
| Service confidence agreement | 10/10 | PASS |
| Successful HTTP requests | 10/10 | PASS |
| HTTP label agreement | 10/10 | PASS |
| HTTP confidence agreement | 10/10 | PASS |
| Whitespace trimming | Identical | PASS |
| Invalid input validation | HTTP 422 | PASS |
| Missing or invalid token | HTTP 401 | PASS |
| Model unavailable | HTTP 503 | PASS |
| OpenAPI contract | Valid | PASS |
| Swagger accessibility | HTTP 200 | PASS |

Label agreement menunjukkan kesesuaian antara output model dan
endpoint, bukan akurasi klasifikasi sentimen.

### 14.7. Artifact Integrity Testing

| Test Scenario | Expected Result | Status |
| --- | --- | --- |
| Official model filename | Match | PASS |
| Official SHA-256 | Match | PASS |
| Valid model loading | Successful | PASS |
| Model cache reuse | Same service instance | PASS |
| Single sequential model loading | One cache miss | PASS |
| Modified artifact | Rejected | PASS |
| Invalid artifact deserialization | Prevented | PASS |
| Checksum mismatch | HTTP 503 | PASS |
| Valid artifact recovery | HTTP 200 | PASS |
| Original artifact fingerprint | Unchanged | PASS |

Modified artifact testing menggunakan salinan sementara.

Artefak resmi T09 tidak diubah, tidak dilatih ulang, dan tidak
diekspor ulang.

### 14.8. Regression Testing

| Test Suite | Passed | Failed |
| --- | ---: | ---: |
| Existing AI Service | 59 | 0 |
| Sentiment Schema | 26 | 0 |
| Sentiment Service | 34 | 0 |
| Sentiment Model Loader | 10 | 0 |
| Sentiment Endpoint | 26 | 0 |
| Security | 8 | 0 |
| **Total** | **163** | **0** |

Pengujian dilakukan pada branch `ai/AI-10-endpoint-sentiment`.

Pengujian ini belum mencakup seluruh perubahan dari AI-05
dan model development AI-10 setelah merge ke main.

### 14.9. Remaining Integration Tasks

- [x] Independent review model T09.
- [x] Verifikasi kompatibilitas SentimentService.
- [x] Verifikasi kompatibilitas HTTP endpoint.
- [x] Penyesuaian filename artefak T09.
- [x] Implementasi SHA-256 verification.
- [x] Pengujian model loader.
- [x] Pengujian penolakan artefak yang dimodifikasi.
- [x] Local regression testing.
- [ ] Sinkronisasi perubahan AI-05 setelah merge.
- [ ] Integrasi resmi artefak T09 setelah PR #41 di-merge.
- [ ] Regression testing pada hasil integrasi.
- [ ] Final Swagger testing.
- [ ] Penyelesaian keputusan C5 bersama Full Stack.
- [ ] End-to-end testing bersama backend dan dashboard owner.
- [ ] Final review dan merge.

### 14.10. Conclusion

Model T09 telah diverifikasi kompatibel dengan SentimentService
dan endpoint `/analyze-sentiment` pada pengujian lokal.

Model loader telah disesuaikan dengan nama artefak resmi T09
dan dilengkapi pemeriksaan SHA-256 sebelum deserialisasi.

Integrasi resmi masih memerlukan sinkronisasi dengan perubahan
AI-05, merge artefak model T09, penyelesaian C5, serta pengujian
end-to-end bersama Full Stack.

Status AI-10: In Progress.
