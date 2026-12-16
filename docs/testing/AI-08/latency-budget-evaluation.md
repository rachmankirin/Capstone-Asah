# AI-08 - Chat Latency Budget Evaluation

## 1. Identification

| Field | Value |
|---|---|
| Project | Madani POS |
| PIC | Ulya Sara |
| Date | 16 December 2026 |
| Task | AI-08 follow-up latency evaluation |
| Branch | ai/AI-08-latency-budget |
| Baseline commit | 6acfa2cbae02fd667956bb2b017c7dcee7bb1011 |
| Python | 3.11.9 |
| Status | Local baseline measured; budget revision proposed |
| Measurement scope | LOCAL_SIMULATED_IO |

## 2. Background

The current C1 agreement defines a 20-second SOP generation
budget, with an 8-second Gemini timeout, an 8-second Ollama
timeout, and allowance for retrieval and overhead.

The mentor recommended reducing chatbot response latency
toward 10 seconds.

Previous individual generation and warm RAG measurements
include results below 10 seconds. However, those measurements
do not establish the end-to-end latency of the integrated
chatbot.

On 16 December 2026, the project lead permitted preparation
of a pull request for further latency exploration.

This follow-up introduces a reproducible baseline benchmark
and a proposal for discussion. It does not replace C1.

## 3. Current Configuration

| Component | Current configuration |
|---|---|
| Gemini application timeout | 8 seconds |
| Ollama application timeout | 8 seconds |
| SOP provider budget | 20 seconds |
| Internal backend request deadline | 2 seconds per request |
| Backend-to-AI request timeout | 25 seconds |
| Frontend chat timeout | 35 seconds |
| Database routing target | Below 5 seconds |
| Mentor response target | 10 seconds; not yet verified |

The SOP provider budget is enforced by asyncio.timeout in
SopService.answer(). It includes the awaited RAG provider
pipeline, retrieval and generation failover.

The chatbot also fetches a stock snapshot before classification
and guardrail evaluation. This work occurs outside the SOP
provider deadline.

Consequently, a 10-second SOP provider budget alone would not
guarantee a 10-second end-to-end chatbot response.

## 4. Benchmark Methodology

Manual benchmark:

    ai-service/tests/benchmark_chat_latency.py

The benchmark reuses the existing combined runtime integration
fixture and exercises:

- Actual FastAPI application lifespan.
- Actual in-process POST /chat endpoint.
- Actual E13 classifier.
- Actual C2-R4B guardrail.
- Actual R3 BM25 retrieval and SOP corpus.
- Actual grounding validation and failover orchestration.
- Synthetic backend responses through httpx.MockTransport.
- Simulated Gemini and Ollama responses.

Each scenario uses two warm-up requests and twenty measured
requests. Warm-up samples are excluded from latency statistics.

Requests are executed sequentially.

Latency is measured with time.perf_counter(). P95 is calculated
using the nearest-rank method.

Startup latency is recorded separately.

The benchmark is manual and is not included in ordinary
pytest discovery because its filename does not start with test_.

## 5. Baseline Results

All latency values in the following table are milliseconds.

| ID | Scenario | N | Min | Mean | Median | P95 | Max | Fallback |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| LB-01 | Stock | 20 | 3.358 | 3.886 | 3.710 | 4.595 | 4.803 | 0 |
| LB-02 | Sales | 20 | 3.512 | 4.146 | 3.991 | 5.115 | 5.144 | 0 |
| LB-03 | Complaint | 20 | 3.325 | 3.586 | 3.531 | 4.083 | 4.099 | 0 |
| LB-04 | Out-of-scope | 20 | 3.284 | 3.538 | 3.456 | 4.005 | 4.672 | 0 |
| LB-05 | Gemini success | 20 | 3.774 | 4.119 | 4.001 | 4.691 | 4.950 | 0 |
| LB-06 | Ollama failover | 20 | 3.802 | 4.294 | 4.067 | 5.420 | 6.026 | 0 |
| LB-07 | Both providers fail | 20 | 3.821 | 4.109 | 4.125 | 4.357 | 4.532 | 20 |

| Metric | Result |
|---|---|
| Scenarios | 7 |
| Warm-up requests | 14 |
| Measured requests | 140 |
| Responses matching expected behavior | 140/140 |
| Expected static fallback responses | 20 |
| Startup latency | 1806.279 ms |
| Manual benchmark test | 1 passed |
| Warnings | 1 dependency deprecation warning |

The twenty static fallback responses were expected in LB-07.
They do not represent twenty failed tests.

## 6. Interpretation

The integrated local pipeline has low warm-request overhead
when external I/O is simulated.

These measurements are useful as a baseline for the internal
chatbot pipeline. They do not establish actual Gemini or Ollama
generation performance.

Provider failures in the benchmark are simulated immediately.
The benchmark does not wait for the configured eight-second
provider timeouts.

A successful simulated response within the reference target
is not evidence of production compliance with the target.

## 7. Proposed Latency Exploration

The current timeout defaults remain unchanged.

The following alternatives are candidates for evaluation,
not approved production configurations.

| Candidate | Gemini | Ollama | SOP provider budget |
|---|---:|---:|---:|
| A - Current C1 baseline | 8 s | 8 s | 20 s |
| B - Reduced shared SOP budget | 8 s | 8 s | 10 s |
| C - Reduced provider limits | 5 s | 3 s | 10 s |

Candidate B may leave insufficient time for Ollama if Gemini
consumes most of the shared budget.

Candidate C may increase fallback frequency or reject
otherwise successful generation responses.

The two-second residual allowance in Candidate C applies to
work inside the SOP provider budget. It does not account for
stock snapshot retrieval before SOP processing, backend proxy
overhead, or frontend network latency.

An alternative is a request-level deadline that accounts for
elapsed preprocessing time and passes the remaining budget
to the SOP pipeline.

Any request-level deadline must preserve database routing,
guardrail behavior, grounding validation, cancellation and
structured error handling.

No candidate has been implemented or measured in this PR.

## 8. Proposed Acceptance Testing

Evaluate the existing configuration before selecting new
timeout limits.

| Scenario | Verification |
|---|---|
| Actual Gemini success | Record response latency and grounded answer quality |
| Gemini failure and Ollama success | Record elapsed failover time |
| Both providers fail | Preserve HTTP 200 static fallback |
| Slow provider and deadline exhaustion | Verify bounded execution and cancellation |
| Stock and sales | Preserve database routing and existing latency target |
| Cold and warm startup | Report separately |
| Backend proxy | Measure actual backend-to-AI duration |
| Website end-to-end | Measure user-visible response duration |

Record sample count, minimum, mean, median, P95, maximum,
HTTP errors, successful grounded responses and static fallback
frequency.

Agree on the exact acceptance metric for the mentor's
10-second target before changing the documented C1 agreement.

A fast static fallback must not be treated as equivalent to
a successful grounded answer.

Use isolated test or staging configuration for provider
failure experiments. Do not modify production credentials
or disrupt production services.

Coordinate any C1 revision with the AI and Full-Stack owners.

## 9. Reproduction

From the ai-service directory, using the project's virtual
environment and non-production configuration:

    python -m pytest tests/benchmark_chat_latency.py -s -q

To export the JSON report in PowerShell:

    $env:LATENCY_BENCHMARK_OUTPUT = "$HOME\chat-latency-baseline.json"
    python -m pytest tests/benchmark_chat_latency.py -s -q
    Remove-Item Env:LATENCY_BENCHMARK_OUTPUT

For the baseline configuration, use Gemini and Ollama timeout
environment values of 8 seconds.

The benchmark prints the effective provider timeout values
and the current SOP provider budget.

No actual generation provider or production backend calls
are required for this manual benchmark.

## 10. Limitations

- In-process HTTP client, not deployed network requests.
- Simulated backend and provider I/O.
- No actual model generation latency measurement.
- No provider timeout exhaustion measurement.
- No concurrent request load.
- Fixed synthetic questions, not a model evaluation dataset.
- No new human semantic evaluation.
- No production end-to-end acceptance.
- The 10-second online latency target remains unverified.

## 11. Integrity and Scope

This change adds a manual benchmark and documentation.

It does not modify:

- Production runtime source code.
- Gemini or Ollama timeout defaults.
- The 20-second SOP provider budget.
- Backend or frontend timeout configuration.
- E13 model artifacts.
- C2-R4B guardrail rules, threshold or configuration lock.
- Retrieval configuration or SOP corpus.
- API request or response contracts.

No retraining, threshold tuning or official AI-09 evaluation
was performed.

## 12. Conclusion

The local simulated-I/O benchmark completed 140/140 expected
responses across seven scenarios.

The current C1 configuration is retained pending further
measurement and team agreement.

The proposed next step is actual provider and end-to-end
latency exploration with the project lead and relevant
AI and Full-Stack owners.

This report does not claim that production latency already
meets the mentor's 10-second target.
