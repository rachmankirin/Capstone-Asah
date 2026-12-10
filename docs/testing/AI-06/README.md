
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
