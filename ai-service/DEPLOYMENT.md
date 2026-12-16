# Madani POS - Render Deployment Preparation

Status: DRAFT - awaiting team coordination
Date: 16 December 2026

## Scope

- Support H-12 and AI-11 acceptance.
- Deploy FastAPI with R3 BM25 retrieval.
- Preserve E13, sentiment model and C2-R4B guardrail.
- Preserve existing API contracts and timeout configuration.
- No retraining or official evaluation rerun.

## Deployment configuration candidate

Repository: tungtungmei/Capstone-Asah
Branch: deploy/ai-render
Validated base: 4e2373019e4ac9933dcb3cbd5f89e6e08806d1dd

Service name: madani-pos-ai
Runtime: Python
Python version: 3.11.9
Region: Singapore, if available
Instance: Free
Root directory: repository root
Health check path: /
Auto-deploy: Off

Build command:

    pip install -r ai-service/requirements-prod.txt

Start command:

    cd ai-service && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1

## AI service environment variables

| Variable | Configuration |
|---|---|
| PYTHON_VERSION | 3.11.9 |
| SOP_RETRIEVER_MODE | R3 |
| BACKEND_URL | Obtain from Fawwaz |
| AI_SERVICE_TOKEN | Shared securely with backend |
| INTERNAL_SERVICE_TOKEN | Shared securely with backend |
| INTERNAL_REQUEST_TIMEOUT_MS | 2000 |
| GEMINI_API_KEY | Configure securely |
| GEMINI_MODEL | Confirm approved model |
| GEMINI_TIMEOUT_SECONDS | 8 |
| OLLAMA_URL | Confirm secure reachable endpoint |
| OLLAMA_MODEL | Confirm with Ulya |
| SLM_TIMEOUT_SECONDS | 8 |

CHROMA_PATH is not required for the R3 retrieval path.

No actual credentials belong in this document,
repository, frontend, or PR description.

## Backend coordination

Fawwaz configures AI_SERVICE_URL and matching service tokens.
Preserve AI_REQUEST_TIMEOUT_MS=25000 under current C1.

The AI service reads stock and sales through internal
backend endpoints, not directly through Supabase.

## Local validation evidence

- Fresh minimal installation: PASS.
- Twelve direct dependency pins match requirements.txt.
- Dependency integrity: PASS.
- FastAPI startup: 18.385 seconds.
- Endpoint smoke tests: 8/8 PASS.
- Peak Windows working set: 183.3 MiB.
- R3 initialization: PASS.
- Guardrail threshold: 0.39.
- Heavy module isolation: PASS.
- Lifecycle cleanup: PASS.

## Remaining validation

- Linux hosting build and startup.
- Actual hosted memory consumption.
- Authenticated health check and Gemini status.
- Actual Ollama reachability and failover.
- Grounded SOP answer with actual providers.
- Backend integration with demo database.
- Website chatbot and chat history acceptance.
- Online response latency and cold start.
- Target 10 seconds is not yet verified.

## Team coordination

Ulya: deployment and actual provider validation.
Meiza: deployment preparation and AI-11 acceptance.
Fawwaz: backend configuration.
Raditya: website chatbot and chat history.
Ketua: approval, task code confirmation and merge.

Deployment must not begin before team confirmation.
