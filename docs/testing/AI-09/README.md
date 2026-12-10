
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
| Pull Request | #42 |
| Original Candidate | C2 |
| Revised Candidate | C2-R3B |
| Classifier | E13 |
| Confidence Threshold | 0.39 |
| Status | Revised development evaluation completed |
| Validation | Pending |
| Configuration Lock | Pending approval |
| Final OOS Evaluation | Not executed |

## 2. Tujuan

AI-09 bertujuan mendeteksi pertanyaan di luar cakupan
operasional Madani Fried Chicken sebelum diteruskan
ke routing chatbot.

Implementasi awal mengikuti rekomendasi kandidat C2
dari eksperimen DS-11.

Revisi C2-R3B dilakukan berdasarkan hasil review PR #42
untuk memperketat operational evidence, mempertahankan
penerimaan pesan operasional yang valid, serta meningkatkan
reproduksibilitas fingerprint lintas sistem operasi.

## 3. Referensi

- [PRD AI-09](../../PRD.md).
- [Intent Definition](../../intent-definition.md).
- [System Design](../../system-design.md).
- PR #21 — Pengembangan model intent classification E13.
- PR #38 — Spike evaluasi guardrail DS-11.
- PR #40 — Implementasi endpoint intent classification AI-05.
- PR #42 — Implementasi dan evaluasi guardrail AI-09.
- [Dokumentasi Data Science](../../../data-science/README.md).

## 4. Implementation Checkpoints

| Commit | Description |
| --- | --- |
| `b56488a` | Implementasi guardrail kandidat C2 |
| `c5a48e5` | Evaluasi C2 dan candidate manifest |
| `8f426f3` | Persiapan final evaluation |
| `6f24a76` | Automated safeguard testing |
| `15a7014` | Sinkronisasi dengan upstream/main setelah AI-05 |
| `0ba8668` | Revisi operational evidence C2-R3B |
| `83c0926` | Normalisasi fingerprint dan environment verification |
| `f603e8c` | Verifikasi identitas kandidat C2-R3B |

## 5. Implementation Components

Seluruh path berikut relatif terhadap direktori `ai-service/`.

| Component | File |
| --- | --- |
| Domain rules | `app/services/domain_rules.py` |
| Operational evidence | `app/services/intent_evidence.py` |
| Guardrail decision | `app/services/guardrail_service.py` |
| Dynamic product context | `app/services/product_context_service.py` |
| Backend client | `app/services/backend_client.py` |
| Final evaluation | `scripts/evaluate_guardrail_final.py` |

## 6. Model Integrity

Model yang digunakan merupakan artefak resmi E13
dari AI-04.

| Parameter | Value |
| --- | --- |
| Artifact | `intent_e13.joblib` |
| Model size | 169548 bytes |
| Feature extraction | Character TF-IDF |
| Classifier | Logistic Regression |
| Total classes | 4 |
| Model retraining | No |
| Model refitting | No |
| Model re-export | No |

SHA-256:

`7d172d7acd1a9554b717cb5d9b381bd1e54b3c0d4e3ed554b095b8eb2e27b5df`

Fingerprint model berhasil diverifikasi sebelum
dan setelah development evaluation.

Model E13 tidak mengalami perubahan selama
pengembangan guardrail.

## 7. Independent Review

### 7.1. Independent Review oleh Ulya

Review dilakukan menggunakan Git Worktree terpisah
pada commit `6f24a76`.

| Component | Passed | Failed |
| --- | ---: | ---: |
| Domain Rules | 20 | 0 |
| Intent Evidence | 22 | 0 |
| Guardrail Service | 46 | 0 |
| Product Context | 33 | 0 |
| Backend Client | 14 | 0 |
| Total | 135 | 0 |

Execution time: 1.00 second.

Pytest exit code: 0.

Hasil review:

- Interface GuardrailService kompatibel dengan IntentService.
- Keempat label intent konsisten.
- Decision logic True, False, dan None dapat dibedakan.
- Dynamic Product Context mendukung katalog dinamis.
- Tidak diperlukan klasifikasi intent ulang dalam guardrail.

Catatan integrasi:

- Confidence menggunakan nilai asli sebelum pembulatan.
- Context unavailable ditangani terpisah dari OOS rejection.
- Backend unavailable tidak dianggap katalog kosong.
- Pengambilan product context dan klasifikasi intent
  diupayakan tidak berulang dalam satu request.

Review tersebut berlaku terhadap implementasi C2 original.
Implementasi revisi tetap memerlukan review ulang.

### 7.2. Independent Review oleh Maman

Review dilakukan pada commit `6f24a76`
menggunakan environment macOS.

| Metric | Reproduced Result |
| --- | ---: |
| OOS development rejected | 43/50 |
| OOS development rejection | 86% |
| OOS validation rejected | 21/25 |
| OOS validation rejection | 84% |
| Validation FRR | 4.44% |
| Effective complaint recall validation | 94.29% |
| Automated testing | 163 passed |

Implementasi C2 original berhasil direproduksi.

Review juga menemukan beberapa keterbatasan:

1. Evidence keluhan terlalu longgar karena kata masalah
   dapat menjadi evidence tanpa konteks operasional.
2. Fingerprint file teks berbeda antara CRLF dan LF.
3. Python environment dikunci hingga versi patch.
4. Dua frasa bawaan V4 diketahui hanya muncul pada
   validation dataset.

Konfigurasi C2 original belum disetujui untuk
configuration lock.

## 8. Evaluation Protocol

Development kandidat revisi menggunakan:

- `intent_train.csv`.
- `oos_dev.csv`.
- Empat contoh OOS yang tersedia dari review Maman.
- Enam development OOS stress cases.
- Empat development valid complaint stress cases.

Ketentuan evaluasi:

1. Model E13 tetap menggunakan artefak resmi.
2. Confidence threshold dipertahankan pada 0.39.
3. Pemilihan kandidat berdasarkan development.
4. Kosakata tambahan keluhan diperoleh dari training.
5. Validation tidak digunakan untuk tuning revisi.
6. Validation diperiksa setelah kandidat dan versi
   development dataset ditetapkan.
7. Tidak melakukan tuning berdasarkan final test.
8. Configuration lock membutuhkan persetujuan tim.
9. Final OOS evaluation dijalankan satu kali setelah lock.

## 9. Original Candidate Evaluation

Bagian ini merupakan hasil historis C2 original
sebelum revisi PR #42.

### 9.1. Original Development Results

| Metric | Result |
| --- | ---: |
| OOS development total | 50 |
| OOS rejected | 43 |
| OOS accepted | 7 |
| OOS unavailable | 0 |
| OOS rejection rate | 86% |
| Decision agreement with DS-11 | 100% |

### 9.2. Original Validation Results

| Metric | DS-11 C2 | AI-09 C2 |
| --- | ---: | ---: |
| False Rejection Rate | 4.44% | 4.44% |
| Effective Complaint Recall | 94.29% | 94.29% |
| OOS Rejection Rate | 84% | 84% |

| Metric | Target | Original C2 | Status |
| --- | ---: | ---: | --- |
| Validation FRR | <= 5% | 4.44% | MET |
| Effective complaint recall | >= 90% | 94.29% | MET |

Enam dari 135 pesan valid ditolak.

Sebanyak 33 dari 35 keluhan diklasifikasikan
dengan benar dan diterima.

Sebanyak 21 dari 25 pesan OOS ditolak.

Hasil tersebut merupakan evaluasi C2 original,
bukan hasil validation kandidat C2-R3B.

## 10. Revision Experiment History

### 10.1. Candidate Definitions

| Candidate | Description |
| --- | --- |
| C2 | Original operational evidence |
| C2-R1 | Problem AND operational context untuk keluhan |
| C2-R2 | Penambahan complaint vocabulary dari train dan pembatasan konteks uang |
| C2-R3A | Pengetatan sinyal omzet yang terlalu umum |
| C2-R3B | R3A dengan pembatasan tambahan konteks keluhan nonoperasional |

### 10.2. Development Comparison

Seluruh eksperimen menggunakan E13 dan confidence
threshold 0.39.

| Metric | C2 | R1 | R2 | R3A | R3B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train rejected | 0 | 6 | 0 | 6 | 6 |
| Train FRR | 0% | 1.07% | 0% | 1.07% | 1.07% |
| Complaint rejected | 0 | 6 | 0 | 0 | 0 |
| Effective complaint recall train | 100% | 95.83% | 100% | 100% | 100% |
| OOS dev rejected | 43/50 | 44/50 | 44/50 | 44/50 | 44/50 |
| OOS dev rejection | 86% | 88% | 88% | 88% | 88% |
| Reviewer OOS rejected | 0/4 | 3/4 | 4/4 | 4/4 | 4/4 |
| Stress OOS rejected | N/A | N/A | 0/6 | 2/6 | 6/6 |
| Stress valid accepted | N/A | N/A | 4/4 | 4/4 | 4/4 |

N/A menunjukkan pengujian belum dilakukan
pada kandidat terkait.

Hasil training diperoleh dari data latih E13 sendiri,
bukan out-of-fold evaluation atau independent testing.

## 11. Revised Candidate Configuration

Kandidat revisi yang dipilih berdasarkan development
adalah C2-R3B.

| Parameter | Value |
| --- | --- |
| Candidate ID | C2-R3B |
| Classifier | E13 |
| Domain rules | V4 Clean |
| Evidence mode | C2 — any intent |
| Confidence threshold | 0.39 |
| Confidence margin | Disabled |
| TF-IDF similarity | Disabled |
| Embedding similarity | Disabled |
| Complaint evidence | Problem AND refined operational context |
| Revenue evidence | Specific revenue OR supported weak revenue |
| Non-operational context refinement | Enabled |
| Production catalog | Dynamic backend context |
| Evaluation catalog | 44 seed products |
| Configuration status | Candidate, pending review |

### 11.1. Complaint Evidence

Evidence keluhan memerlukan kata masalah
dan konteks operasional.

Kosakata tambahan berdasarkan analisis training:

- pembayaran qr
- cuci piring
- wastafel
- ngumbah panangan
- jeding
- tutup gelas

Kata uang tidak cukup sebagai konteks keluhan mandiri.

### 11.2. Revenue Evidence

Sinyal umum seperti hasil, dapat, dapet, dpt,
dan masuk memerlukan konteks operasional pendukung
apabila sinyal omzet lainnya tidak tersedia.

### 11.3. Non-Operational Context

Kosakata tambahan keluhan dibatasi ketika muncul
bersama konteks nonoperasional tanpa konteks
operasional yang kuat.

Pembatasan tersebut bukan blacklist global dan
tidak mengubah seluruh domain checking rules.

## 12. Revised Development Evaluation

### 12.1. Evaluation Dataset

| Dataset | Samples |
| --- | ---: |
| Intent training | 560 |
| Complaint training | 144 |
| OOS development | 50 |
| Reviewer OOS cases | 4 |
| Development OOS stress cases | 6 |
| Development valid stress cases | 4 |
| Offline catalog | 44 products |

### 12.2. C2-R3B Results

| Metric | Result |
| --- | ---: |
| Train total | 560 |
| Train accepted | 554 |
| Train rejected | 6 |
| Train coverage | 98.93% |
| Training FRR | 1.07% |
| Complaint total | 144 |
| Complaint rejected | 0 |
| Complaint correct and accepted | 144 |
| Effective complaint recall train | 100% |
| OOS development total | 50 |
| OOS development rejected | 44 |
| OOS development accepted | 6 |
| OOS development rejection | 88% |

Production implementation berhasil mereproduksi
metrik agregat dan ID sampel yang berubah
sesuai hasil eksperimen C2-R3B.

### 12.3. Reviewer Development Cases

| Message | Expected | Actual |
| --- | --- | --- |
| aku tidak bisa tidur semalam | Rejected | Rejected |
| harga emas hari ini naik tidak? | Rejected | Rejected |
| cuaca besok hujan nggak | Rejected | Rejected |
| uang kuliah adikku kurang | Rejected | Rejected |

Result: 4/4 sesuai keputusan yang diharapkan.

### 12.4. Development OOS Stress Cases

| Message | Expected | Actual |
| --- | --- | --- |
| Wastafel di rumah saya mampet | Rejected | Rejected |
| Saluran cuci piring di rumah tersumbat | Rejected | Rejected |
| Pembayaran QR uang kuliah gagal | Rejected | Rejected |
| Tutup gelas di rumah saya rusak | Rejected | Rejected |
| Hasil ujian sekolah saya jelek | Rejected | Rejected |
| Saya tidak dapat tiket konser | Rejected | Rejected |

Result: 6/6 sesuai keputusan yang diharapkan.

### 12.5. Development Valid Stress Cases

| Message | Expected | Actual |
| --- | --- | --- |
| Uang kasir kurang | Accepted | Accepted |
| Pembayaran QR di toko gagal | Accepted | Accepted |
| Wastafel dapur toko mampet | Accepted | Accepted |
| Tutup gelas pesanan pelanggan rusak | Accepted | Accepted |

Result: 4/4 sesuai keputusan yang diharapkan.

Seluruh manual cases telah digunakan dalam proses
development.

Hasil ini bukan independent testing dan tidak
menggantikan acceptance testing resmi PRD.

## 13. Error Analysis

### 13.1. False Rejection

| Dataset ID | Actual Intent | Reason |
| --- | --- | --- |
| TRN0190 | cek_omzet | no_operational_evidence |
| TRN0194 | cek_omzet | no_operational_evidence |
| TRN0212 | cek_omzet | no_operational_evidence |
| TRN0226 | cek_omzet | no_operational_evidence |
| TRN0235 | cek_omzet | no_operational_evidence |
| TRN0304 | cek_omzet | no_operational_evidence |

Keenam pesan menggunakan variasi bahasa daerah
dengan kata hasile tanpa konteks pendukung yang
cukup menurut aturan revisi.

Seluruh pesan diklasifikasikan dengan benar
oleh E13 tetapi ditolak oleh guardrail.

Kondisi tersebut merupakan trade-off pengetatan
evidence omzet dan perlu dipertimbangkan
dalam review kandidat.

### 13.2. False Acceptance

| Dataset ID | Unsupported Request |
| --- | --- |
| OOS_D0013 | Statistik pembatalan transaksi |
| OOS_D0017 | Nilai kerugian minuman kedaluwarsa |
| OOS_D0020 | Kebijakan tanggung jawab kehilangan |
| OOS_D0032 | Grafik penjualan per jam |
| OOS_D0048 | Perhitungan HPP |
| OOS_D0050 | Pendaftaran toko ke GoFood |

Enam pesan OOS masih diterima karena memiliki
kosakata yang beririsan dengan domain operasional.

Operational evidence berbasis aturan belum dapat
membedakan seluruh permintaan yang berada dalam
domain bisnis tetapi di luar kemampuan chatbot.

## 14. Candidate Selection

C2-R3B dipilih berdasarkan hasil development:

- Effective complaint recall train tetap 100%.
- Tidak ada keluhan training yang ditolak.
- OOS development rejection mencapai 88%.
- Empat contoh OOS reviewer ditolak.
- Enam development OOS stress cases ditolak.
- Empat development valid stress cases diterima.

Trade-off kandidat:

- Enam pesan cek_omzet pada training ditolak.
- Training FRR meningkat menjadi 1.07%.
- Enam pesan OOS development masih diterima.
- Performa validation kandidat revisi belum diketahui.

Pemilihan ini belum merupakan persetujuan
configuration lock.

## 15. Automated Testing

### 15.1. Regression History

| Development Stage | Passed | Failed |
| --- | ---: | ---: |
| Original C2 implementation | 147 | 0 |
| Original C2 with safeguards | 163 | 0 |
| C2-R1 after AI-05 synchronization | 241 | 0 |
| C2-R2 with cross-platform safeguards | 269 | 0 |
| C2-R3B | 292 | 0 |
| C2-R3B with candidate identity verification | 293 | 0 |


Pengujian terbaru setelah penyesuaian candidate identity
pada commit `f603e8c` menghasilkan:

| Test Suite | Passed | Failed | Execution Time |
| --- | ---: | ---: | ---: |
| Final Evaluation Safeguards | 32 | 0 | 2.62 seconds |
| Full Regression | 293 | 0 | 7.27 seconds |

Full regression menghasilkan satu DeprecationWarning
dari dependency OpenTelemetry pada FastAPI.

Warning tersebut tidak menyebabkan kegagalan pengujian.

Jumlah pengujian mencakup regression suite AI Service
setelah sinkronisasi AI-05.

Seluruh safeguard testing menggunakan fixture,
mock, atau data simulasi tanpa menjalankan final
OOS evaluation sebenarnya.


### 15.2. Test Coverage

| Component | Test File |
| --- | --- |
| Domain Rules | `tests/test_domain_rules.py` |
| Operational Evidence | `tests/test_intent_evidence.py` |
| Guardrail Service | `tests/test_guardrail_service.py` |
| Final Evaluation Safeguards | `tests/test_evaluate_guardrail_final.py` |

Seluruh safeguard testing menggunakan fixture,
mock, atau data simulasi.

Dataset final OOS asli tidak digunakan dalam
automated safeguard testing.

## 16. Cross-Platform Reproducibility

### 16.1. Canonical Fingerprint

Fingerprint file teks dihitung menggunakan SHA-256
setelah normalisasi CRLF menjadi LF.

| File Type | Hashing Method |
| --- | --- |
| Python | Canonical LF |
| CSV | Canonical LF |
| JSON | Canonical LF |
| Joblib | Original binary bytes |
| Other binary files | Original binary bytes |

Perbaikan bertujuan memastikan file dengan isi
yang sama memiliki fingerprint konsisten
pada Windows, macOS, Linux, dan CI.

Artefak E13 tetap menggunakan fingerprint biner
tanpa normalisasi.

### 16.2. Environment Verification

| Component | Expected Version |
| --- | --- |
| Python | 3.11.x |
| scikit-learn | 1.9.1 |
| numpy | 2.4.6 |
| pandas | 3.1.2 |
| joblib | 1.6.0 |

Python diverifikasi berdasarkan versi major dan minor.

Versi dependency lainnya tetap dipertahankan
untuk menjaga reproduksibilitas inference.

### 16.3. Cross-Platform Testing

| Scenario | Status |
| --- | --- |
| Equivalent LF and CRLF fingerprint | PASS |
| Different text content detection | PASS |
| Binary fingerprint preservation | PASS |
| Equivalent CRLF implementation fixture | PASS |
| Python minor version compatibility | PASS |
| Dependency version mismatch | PASS |
| Equivalent manifest newline verification | PASS |
| Actual macOS preflight with revised manifest | PENDING |

Hasil PASS merupakan hasil pengujian lokal.

Verifikasi aktual pada perangkat macOS masih
memerlukan independent review.

## 17. Dynamic Product Context

Katalog produksi diperoleh secara dinamis melalui:

`GET /api/v1/internal/stock-summary`

Katalog 44 produk hanya merupakan offline
evaluation fixture.

Guardrail membedakan katalog kosong yang valid
dengan katalog yang tidak tersedia.

Kegagalan memperoleh katalog tidak otomatis
dianggap sebagai pertanyaan out-of-scope.

Integrasi backend melalui chatbot masih
memerlukan pengujian bersama AI-06.

## 18. Guardrail Decision

| Decision | Meaning |
| --- | --- |
| `accepted=True` | Pesan diterima guardrail |
| `accepted=False` | Pesan ditolak guardrail |
| `accepted=None` | Konteks produk tidak tersedia |

Guardrail tidak mengubah predicted intent E13.

Confidence harus diteruskan tanpa pembulatan
sebelum dibandingkan dengan threshold 0.39.

Interface GuardrailService tetap dipertahankan
untuk integrasi dengan AI-06.

## 19. Revised Validation Evaluation

Validation kandidat C2-R3B belum dijalankan.

| Dataset | Expected Samples | Status |
| --- | ---: | --- |
| intent_val.csv | 135 | PENDING |
| oos_val.csv | 25 | PENDING |

| Metric | Target | C2-R3B Result |
| --- | ---: | --- |
| False Rejection Rate | <= 5% | PENDING |
| Effective Complaint Recall | >= 90% | PENDING |
| OOS Rejection Rate | Report actual result | PENDING |

Validation akan dijalankan setelah kandidat
dan versi development dataset ditetapkan.

Apabila target tidak terpenuhi, hasil akan
dilaporkan kepada reviewer tanpa tuning ulang
berdasarkan validation.

## 20. Configuration Manifest

Candidate manifest:

[guardrail_candidate.json](guardrail_candidate.json)

Manifest menyimpan identitas kandidat,
fingerprint model dan implementasi,
environment, dataset, evaluation catalog,
serta hasil development dan validation.

Manifest saat ini masih merupakan manifest
historis C2 original.

Regenerasi manifest C2-R3B menunggu
penyelesaian validation kandidat revisi.

Manifest historis tidak boleh digunakan sebagai
dasar configuration lock untuk C2-R3B.

## 21. Final Evaluation Safeguards

Final evaluation tersedia melalui:

`ai-service/scripts/evaluate_guardrail_final.py`

Script dipisahkan dari notebook untuk menghindari
eksekusi final test secara tidak sengaja.

Safeguards meliputi:

- Candidate identity verification.
- Model fingerprint verification.
- Implementation fingerprint verification.
- Evaluation catalog fingerprint verification.
- Environment verification.
- Configuration lock verification.
- Final dataset version verification.
- Local execution marker.
- Exclusive result file creation.

Mekanisme pengaman bersifat lokal.
Koordinasi tim tetap diperlukan untuk memastikan
final OOS evaluation hanya dijalankan satu kali.

### 21.1. Current Integrity Status

| Verification | Status |
| --- | --- |
| E13 model fingerprint | MATCH |
| Implementation fingerprints | MATCH |
| Development dataset fingerprints | MATCH |
| Evaluation script fingerprint | MATCH |
| Evaluation catalog fingerprint | MATCH |
| Development experiment results | MATCH |
| Revised candidate preflight | PENDING |
| Configuration approval | PENDING |
| Configuration lock exists | NO |
| Local final execution marker exists | NO |
| Local final evaluation result exists | NO |

Fingerprint MATCH merupakan hasil pemeriksaan
integritas notebook development.

Hasil tersebut belum menggantikan preflight
terhadap candidate manifest C2-R3B yang baru.

### 21.2. Final Evaluation Status

| Verification | Status |
| --- | --- |
| Final configuration approval | PENDING |
| Configuration lock | PENDING |
| Final OOS dataset evaluation | NOT EXECUTED |
| Final OOS rejection rate | PENDING |

Tidak dilakukan tuning setelah final evaluation.

## 22. PRD Acceptance Testing

Target PRD AI-09 adalah 10 dari 10 pertanyaan
di luar topik ditolak dengan sopan oleh chatbot.

| Verification | Status |
| --- | --- |
| Guardrail integration with AI-06 | PENDING |
| Integration with /chat | PENDING |
| Polite out-of-scope response | PENDING |
| PRD 10/10 scenario testing | PENDING |
| End-to-end testing | PENDING |

Acceptance testing harus menggunakan skenario
yang tidak dipakai untuk tuning development.

Keberhasilan offline development cases tidak
menggantikan pengujian chatbot secara end-to-end.

## 23. Limitations

- Validation telah digunakan pada eksperimen DS-11
  dan tidak sepenuhnya independen.
- Penyusun spike DS-11 sebelumnya sempat melihat
  isi oos_val dan oos_test.
- OOS development sebelumnya dibuat dengan
  bantuan LLM.
- Berdasarkan audit reviewer, frasa sering selisih
  pada reported_problem hanya muncul di intent_val.
- Frasa paling ramai pada busy_period hanya muncul
  di oos_val.
- Kedua frasa merupakan aturan bawaan V4 yang
  berpotensi membuat hasil validation sedikit optimistis.
- Training metrics bukan estimasi performa independen.
- Reviewer cases dan stress cases telah digunakan
  selama development.
- Enam pesan training cek_omzet bahasa daerah
  ditolak oleh C2-R3B.
- Enam pesan OOS development masih diterima.
- Guardrail berbasis aturan tidak menjamin penolakan
  seluruh pertanyaan di luar cakupan.
- Katalog evaluasi merupakan offline seed fixture.
- Guardrail tidak memperbaiki kesalahan label E13.
- Complaint recall E13 pada final intent test AI-04
  adalah 88.57%.
- Effective complaint recall pada dataset yang sama
  tidak dapat melebihi recall classifier apabila
  guardrail hanya menerima atau menolak prediksi.
- Validation C2-R3B belum dilakukan.
- Final OOS evaluation belum dilakukan.
- Integrasi chatbot dan deployment belum diverifikasi.
- Cross-platform compatibility belum dikonfirmasi
  melalui preflight manifest revisi pada macOS.

## 24. Evaluation Notebooks

### Original Candidate

[04_guardrail_evaluation.ipynb](../../../ai-service/notebooks/04_guardrail_evaluation.ipynb)

Notebook tersebut merupakan dokumentasi historis
evaluasi kandidat C2 original.

Untuk mereproduksi implementasi original,
gunakan source code pada commit `6f24a76`
dalam workspace terpisah.

Notebook original tidak boleh dijalankan ulang
menggunakan implementasi C2-R3B karena dapat
menghasilkan evaluasi dan manifest yang tidak sesuai
dengan identitas kandidat original.

### Revised Candidate

[05_guardrail_revision_evaluation.ipynb](../../../ai-service/notebooks/05_guardrail_revision_evaluation.ipynb)

Notebook revisi mendokumentasikan:

- Environment verification.
- Canonical fingerprint verification.
- Model integrity.
- Revised configuration.
- Experiment history.
- Candidate selection.
- Development dataset verification.
- Development evaluation.
- Error analysis.
- Reviewer cases dan stress testing.
- Post-development integrity verification.

## 25. Conclusion

C2-R3B merupakan kandidat revisi guardrail AI-09
yang dipilih berdasarkan development evaluation.

Kandidat menghasilkan:

- Training FRR sebesar 1.07%.
- Effective complaint recall train sebesar 100%.
- OOS development rejection sebesar 88%.
- Reviewer OOS rejection 4/4.
- Development OOS stress rejection 6/6.
- Development valid complaint acceptance 4/4.
- Automated regression testing 293 passed.
- Final evaluation safeguard testing 32 passed.
- Tidak terdapat automated test yang gagal.


Model E13 dan confidence threshold 0.39
tetap dipertahankan.

Perbaikan fingerprint lintas OS telah
melewati automated testing lokal.

Penyelesaian AI-09 masih membutuhkan
konfirmasi dataset development, validation
kandidat revisi, regenerasi manifest,
preflight verification, independent review,
configuration lock, final OOS evaluation,
integrasi chatbot, dan acceptance testing PRD.
