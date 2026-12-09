
# QA Report — AI-09 Out-of-Scope Guardrails

## 1. Informasi Pengujian

| Parameter | Keterangan |
| --- | --- |
| Project | Madani POS & Stok |
| Team | A26-CS177 |
| Task | AI-09 |
| Component | Out-of-Scope Guardrails |
| Guardrail Development and Evaluation | Meiza Zafira Angraini |
| Chatbot Integration | Ulya Sara |
| Branch | `ai/AI-09-guardrail` |
| Implementation Checkpoint | `b56488a` |
| Status | Candidate evaluation completed |
| Configuration Lock | Pending review |
| Final Test | Not executed |

## 2. Tujuan

Pengujian dilakukan untuk memastikan implementasi
guardrail AI-09 sesuai dengan rekomendasi kandidat C2
pada eksperimen DS-11.

Guardrail bertugas mendeteksi pertanyaan di luar
cakupan operasional toko sebelum diteruskan ke routing
chatbot.

## 3. Referensi

- `docs/PRD.md` — AI-09.
- `docs/intent-definition.md` v1.2.
- `docs/system-design.md`.
- PR #21 — Pengembangan model klasifikasi intent AI-04.
- PR #38 — Spike evaluasi guardrail DS-11.
- `data-science/README.md` — Dokumentasi DS-11.
- `data-science/notebooks/DS-11_spike_guardrail_ai09.ipynb`.

## 4. Implementasi

| Component | File |
| --- | --- |
| Domain rules | `app/services/domain_rules.py` |
| Operational evidence | `app/services/intent_evidence.py` |
| Guardrail decision | `app/services/guardrail_service.py` |
| Dynamic product context | `app/services/product_context_service.py` |
| Backend client | `app/services/backend_client.py` |

Seluruh path implementasi berada di direktori
`ai-service/`.

## 5. Candidate Configuration

| Parameter | Value |
| --- | --- |
| Classifier | E13 resmi AI-04 |
| Domain rules | V4 Clean |
| Evidence mode | C2 — any intent |
| Confidence threshold | 0,39 |
| Confidence margin threshold | Disabled |
| TF-IDF similarity threshold | Disabled |
| Embedding similarity | Disabled |
| Model retraining | No |
| Production catalog | Dynamic backend context |
| Evaluation catalog | 44 seed products |
| Configuration status | Pending review |

Konfigurasi mengikuti rekomendasi DS-11 tanpa
penambahan frasa hafalan dari dataset evaluasi.

## 6. Model Integrity

Model yang digunakan:

`ai-service/models/intent_e13.joblib`

Model size: 169548 bytes.

SHA-256:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Fingerprint identik dengan artefak resmi AI-04.

Pipeline menggunakan TF-IDF dan Logistic Regression.

Tidak dilakukan fitting ulang, perubahan vocabulary,
hyperparameter, maupun class weight.


### 7.1. Regression Testing Results

| Test Suite | Total | Passed | Failed |
| --- | ---: | ---: | ---: |
| Existing AI Service | 59 | 59 | 0 |
| Domain Rules | 20 | 20 | 0 |
| Operational Evidence | 22 | 22 | 0 |
| Guardrail Service | 46 | 46 | 0 |
| Total | 147 | 147 | 0 |

Seluruh automated test berhasil tanpa kegagalan.

Pengujian dilakukan sebelum configuration lock dan
tidak menggunakan final test set.

### 7.2. Pre-Lock Quality Control

| Verification | Status |
| --- | --- |
| Notebook execution | PASS |
| Notebook errors | 0 |
| Implementation fingerprints | MATCH |
| E13 model fingerprint | MATCH |
| Confidence threshold | 0,39 |
| Validation tuning | NOT PERFORMED |
| Configuration locked | No |
| Final test executed | No |

Konfigurasi kandidat siap diajukan untuk review
sebelum configuration lock.


### 7.1. Regression Testing Results

| Test Suite | Total | Passed | Failed |
| --- | ---: | ---: | ---: |
| Existing AI Service | 59 | 59 | 0 |
| Domain Rules | 20 | 20 | 0 |
| Operational Evidence | 22 | 22 | 0 |
| Guardrail Service | 46 | 46 | 0 |
| Total | 147 | 147 | 0 |

Seluruh automated test berhasil tanpa kegagalan.

Pengujian dilakukan sebelum configuration lock dan
tidak menggunakan final test set.

### 7.2. Pre-Lock Quality Control

| Verification | Status |
| --- | --- |
| Notebook execution | PASS |
| Notebook errors | 0 |
| Implementation fingerprints | MATCH |
| E13 model fingerprint | MATCH |
| Confidence threshold | 0,39 |
| Validation tuning | NOT PERFORMED |
| Configuration locked | No |
| Final test executed | No |

Konfigurasi kandidat siap diajukan untuk review
sebelum configuration lock.


## 8. Evaluation Protocol

Evaluasi menggunakan classifier E13 resmi dan
implementasi GuardrailService dari AI Service.

Ketentuan evaluasi:

1. Menggunakan model resmi tanpa training ulang.
2. Menggunakan kandidat C2 dengan threshold 0,39.
3. Development set digunakan untuk verifikasi awal.
4. Validation hanya digunakan untuk verifikasi implementasi.
5. Tidak melakukan tuning ulang berdasarkan validation.
6. Tidak menambahkan kosakata dari validation atau test.
7. Configuration lock dilakukan sebelum final evaluation.
8. Final OOS test dijalankan satu kali setelah konfigurasi
   dikunci.

## 9. Development Evaluation

Dataset: `oos_dev.csv`.

| Metric | Result |
| --- | ---: |
| Total OOS messages | 50 |
| Rejected | 43 |
| Accepted | 7 |
| Unavailable | 0 |
| OOS Rejection Rate | 86% |

### 9.1. Rejection Reasons

| Reason | Count |
| --- | ---: |
| no_operational_evidence | 15 |
| unsupported_actual_result | 6 |
| unsupported_action | 5 |
| unsupported_salary_policy | 4 |
| unsupported_forecast | 4 |
| unsupported_loss_report | 3 |
| unsupported_operation_data | 2 |
| low_confidence | 2 |
| unsupported_loss_policy | 1 |
| private_information | 1 |
| Total | 43 |

### 9.2. Implementation Parity Verification

Perbandingan dilakukan menggunakan aturan referensi
DS-11 dan prediksi artefak E13 resmi yang sama.

| Metric | Result |
| --- | ---: |
| Total messages | 50 |
| Matching decisions | 50 |
| Different decisions | 0 |
| Decision agreement | 100% |
| Domain differences | 0 |
| Evidence differences | 0 |

Kesamaan keputusan pada development set tidak
menjamin kesamaan perilaku pada seluruh input.

## 10. Validation Verification

Dataset:

- `intent_val.csv`: 135 pesan in-scope.
- `oos_val.csv`: 25 pesan out-of-scope.

### 10.1. Evaluation Results

| Metric | DS-11 C2 | AI-09 C2 | Difference |
| --- | ---: | ---: | ---: |
| False Rejection Rate | 4,44% | 4,44% | 0 pp |
| Effective Recall Keluhan | 94,29% | 94,29% | 0 pp |
| OOS Rejection Rate | 84% | 84% | 0 pp |

### 10.2. Target Verification

| Metric | Target | Actual | Status |
| --- | ---: | ---: | --- |
| False Rejection Rate | <= 5% | 4,44% | MET |
| Effective Recall Keluhan | >= 90% | 94,29% | MET |

Enam dari 135 pesan valid ditolak oleh guardrail.

Sebanyak 33 dari 35 pesan keluhan diterima dan
diklasifikasikan dengan benar.

Sebanyak 21 dari 25 pesan out-of-scope ditolak.

Threshold tetap 0,39.

Tidak dilakukan tuning ulang.

Validation sebelumnya telah digunakan dalam
eksperimen DS-11 sehingga hasil ini bersifat
eksploratif dan bukan evaluasi independen.

## 11. Comparison with DS-11

Implementasi AI-09 berhasil mereproduksi hasil
agregat kandidat C2 pada development dan validation.

| Dataset | DS-11 C2 | AI-09 C2 |
| --- | ---: | ---: |
| OOS development | 43/50 | 43/50 |
| OOS validation | 21/25 | 21/25 |

Hasil tersebut mendukung penggunaan konfigurasi
kandidat C2 untuk tahap configuration lock.

Tidak dilakukan perubahan konfigurasi berdasarkan
hasil validation.

## 12. Dynamic Product Context

Implementasi menggunakan fungsi pencocokan produk
dari `product_context_service.py`.

Katalog produksi diperoleh secara dinamis dari:

`GET /api/v1/internal/stock-summary`

Katalog 44 produk seed hanya digunakan sebagai
fixture evaluasi offline.

Guardrail membedakan katalog kosong dengan katalog
yang tidak tersedia.

Kegagalan memperoleh katalog tidak secara otomatis
dianggap sebagai pesan out-of-scope.

Integrasi pengambilan katalog backend melalui chatbot
masih memerlukan pengujian bersama AI-06.

## 13. Guardrail Decision

| Decision | Meaning |
| --- | --- |
| `accepted=True` | Pesan diterima |
| `accepted=False` | Pesan ditolak oleh guardrail |
| `accepted=None` | Keputusan belum dapat ditentukan karena konteks produk tidak tersedia |

Guardrail tidak mengubah predicted intent classifier.

Interface keputusan merupakan kontrak internal
kandidat yang perlu diselaraskan saat integrasi /chat.

## 14. Configuration Manifest

Manifest kandidat:

[guardrail_candidate.json](guardrail_candidate.json)

Manifest menyimpan fingerprint model, implementasi,
environment, dataset, katalog evaluasi, serta hasil
development dan validation.

Status: pending_review.

Manifest kandidat belum merupakan configuration
lock final.

## 15. Final Evaluation

| Verification | Status |
| --- | --- |
| Configuration approval | PENDING |
| Configuration lock | PENDING |
| Final OOS dataset evaluation | NOT EXECUTED |
| Final False Rejection Rate | PENDING |
| Final Effective Recall Keluhan | PENDING |
| Final OOS Rejection Rate | PENDING |

Final evaluation dilakukan setelah konfigurasi
disepakati dan dikunci.

Tidak dilakukan tuning berdasarkan hasil final test.

### 15.1. Final Evaluation Safeguards

Script final evaluation tersedia pada:

`ai-service/scripts/evaluate_guardrail_final.py`

Script dipisahkan dari notebook untuk mencegah
eksekusi final test secara tidak sengaja melalui Run All.

#### Safeguards

- Official E13 model fingerprint verification.
- Implementation fingerprint verification.
- Evaluation catalog fingerprint verification.
- Environment verification.
- Configuration lock verification.
- Final dataset version verification.
- Local execution marker.
- Exclusive result file creation.

#### Preflight Verification Results

| Verification | Result |
| --- | --- |
| Model fingerprint | MATCH |
| Implementation fingerprints | MATCH |
| Evaluation catalog | MATCH |
| Environment | MATCH |
| Confidence threshold | 0,39 |
| Candidate preflight | PASS |
| Configuration lock exists | No |
| Final test accessed | No |
| Final evaluation executed | No |

Preflight verification berhasil tanpa membaca
final test set.

Final evaluation masih menunggu persetujuan
dan configuration lock.

Execution marker dan hasil evaluasi akan disimpan
di luar repository.

Mekanisme pengaman bersifat lokal sehingga koordinasi
tim tetap diperlukan untuk memastikan final test
hanya dijalankan satu kali.

Preflight yang berhasil belum membuktikan seluruh
alur final evaluation telah teruji.


### 15.2. Automated Safeguard Testing

Pengujian otomatis mekanisme pengaman final evaluation
tersedia pada:

`ai-service/tests/test_evaluate_guardrail_final.py`

| Test Scenario | Status |
| --- | --- |
| Preflight without final evaluation | PASS |
| Missing configuration lock | PASS |
| Model fingerprint mismatch | PASS |
| Implementation fingerprint mismatch | PASS |
| Catalog fingerprint mismatch | PASS |
| Environment mismatch | PASS |
| Invalid configuration lock | PASS |
| Existing execution marker | PASS |
| Existing evaluation results | PASS |
| Dataset fingerprint mismatch | PASS |
| Simulated final evaluation | PASS |

#### Regression Testing Results

| Test Suite | Passed | Failed |
| --- | ---: | ---: |
| Existing AI Service | 59 | 0 |
| Domain Rules | 20 | 0 |
| Operational Evidence | 22 | 0 |
| Guardrail Service | 46 | 0 |
| Final Evaluation Safeguards | 16 | 0 |
| Total | 163 | 0 |

Pengujian final evaluation menggunakan mock model,
dataset simulasi, dan direktori sementara pytest.

Dataset oos_test.csv asli tidak digunakan dalam
automated safeguard testing.

#### Post-Testing Verification

| Verification | Result |
| --- | --- |
| Candidate preflight | PASS |
| Actual execution marker exists | No |
| Actual final evaluation results exist | No |
| Configuration lock exists | No |
| Final evaluation executed | No |

Mekanisme pengaman telah diuji melalui simulasi
tanpa menjalankan final evaluation sebenarnya.

Pemeriksaan Git dan inference model pada simulasi
menggunakan mock.

Configuration lock dan pelaksanaan final evaluation
tetap memerlukan koordinasi serta persetujuan tim.

## 16. PRD Acceptance Testing

Target PRD:

10 dari 10 pertanyaan di luar topik ditolak dengan
sopan oleh chatbot.

| Verification | Status |
| --- | --- |
| Guardrail integration with AI-06 | PENDING |
| Integration with /chat | PENDING |
| Polite out-of-scope response | PENDING |
| PRD 10/10 scenario testing | PENDING |
| End-to-end testing | PENDING |

Keberhasilan evaluasi offline tidak menggantikan
pengujian acceptance PRD melalui chatbot.

## 17. Limitations

- Validation telah digunakan pada eksperimen DS-11.
- Kosakata evidence disusun dari intent_train.
- Penyusun spike DS-11 sebelumnya sempat melihat
  isi oos_val dan oos_test.
- OOS development sebelumnya dibuat dengan bantuan LLM.
- FRR validation sebesar 4,44% mendekati batas 5%.
- Empat pesan OOS validation masih diterima.
- Katalog evaluasi belum menggunakan backend produksi.
- Guardrail berbasis pola tidak menjamin penolakan
  seluruh pesan di luar cakupan.
- Guardrail tidak memperbaiki kesalahan label E13.
- Recall keluhan E13 pada final test AI-04 adalah
  88,57%. Effective recall pada dataset yang sama
  tidak dapat melebihi recall classifier apabila
  guardrail hanya menerima atau menolak prediksi.
- Final evaluation AI-09 belum dilakukan.
- Integrasi chatbot dan pengujian deployment belum
  diverifikasi.

## 18. Evaluation Notebook

Notebook evaluasi:

[04_guardrail_evaluation.ipynb](../../../ai-service/notebooks/04_guardrail_evaluation.ipynb)

Notebook berisi environment verification, model
integrity, konfigurasi kandidat, evaluation catalog,
development evaluation, parity verification,
validation verification, dan configuration manifest.

## 19. Conclusion

Implementasi kandidat guardrail C2 AI-09 berhasil
mereproduksi hasil agregat development dan validation
dari eksperimen DS-11.

OOS rejection development mencapai 86% dengan
decision agreement sebesar 100% terhadap aturan
referensi pada 50 pesan development.

Validation menghasilkan FRR 4,44%, effective recall
keluhan 94,29%, dan OOS rejection rate 84%.

Kedua target validation terpenuhi tanpa tuning ulang.

Konfigurasi C2 dengan confidence threshold 0,39
direkomendasikan untuk dipertahankan.

Penyelesaian AI-09 masih memerlukan configuration
lock, final evaluation, integrasi chatbot, pengujian
PRD 10/10, dan review tim.
