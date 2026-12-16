"""Manual AI-08 chat latency benchmark.

Measures warm, in-process HTTP requests using the actual FastAPI
lifespan, E13 classifier, C2-R4B guardrail and R3 SOP retrieval.

External backend and generation I/O are simulated.

This is not a production latency measurement or an official
AI-09 evaluation. Runtime timeout defaults remain unchanged.

Run explicitly with:

    python -m pytest tests/benchmark_chat_latency.py -s -q
"""

import json
import math
import os
import statistics
import time

from pathlib import Path

from fastapi.testclient import TestClient

from app.services import (
    gemini_service,
    ollama_service,
    sop_service,
)

from test_combined_rag_guardrail_integration import (
    combined_setup,
    main,
    post_chat,
    assert_grounded,
    assert_fallback,
    STOCK_QUESTION,
    SALES_QUESTION,
    COMPLAINT_QUESTION,
    OOS_QUESTION,
    SOP_QUESTION,
)


WARMUP_REQUESTS = 2
MEASURED_REQUESTS = 20

DATABASE_TARGET_MS = 5000
MENTOR_TARGET_MS = 10000


def percentile_95(values):
    """Calculate P95 using the nearest-rank method."""

    ordered = sorted(values)

    rank = math.ceil(0.95 * len(ordered))

    return ordered[max(0, rank - 1)]


def summarize(values):

    return {
        "minimum_ms": round(min(values), 3),
        "mean_ms": round(statistics.mean(values), 3),
        "median_ms": round(statistics.median(values), 3),
        "p95_ms": round(percentile_95(values), 3),
        "maximum_ms": round(max(values), 3),
    }


def verify_response(
    result,
    expected_intent,
    expected_source,
    expected_fallback,
):

    assert result["intent"] == expected_intent
    assert result["source"] == expected_source
    assert result["fallback"] is expected_fallback

    if expected_intent == "out_of_scope":
        assert result["confidence"] is None

    if expected_intent == "cek_stok_potongan":
        assert "Paha Atas" in result["answer"]
        assert "12" in result["answer"]

    if expected_intent == "cek_omzet":
        assert "1.250.000" in result["answer"]

    if expected_source == "rag":
        assert_grounded(result)

    if expected_source == "fallback":
        assert_fallback(result)


def configure_providers(env, mode):

    gemini = env["gemini"]
    ollama = env["ollama"]

    gemini.reset_mock()
    ollama.reset_mock()

    if mode == "gemini_success":

        gemini.side_effect = env["valid_generation"]

        ollama.side_effect = RuntimeError(
            "Unexpected secondary provider"
        )

    elif mode == "ollama_failover":

        gemini.side_effect = TimeoutError(
            "Simulated primary failure"
        )

        ollama.side_effect = env["valid_generation"]

    elif mode == "both_fail":

        gemini.side_effect = RuntimeError(
            "Simulated primary failure"
        )

        ollama.side_effect = RuntimeError(
            "Simulated secondary failure"
        )

    elif mode == "no_generation":

        gemini.side_effect = RuntimeError(
            "Unexpected primary generation"
        )

        ollama.side_effect = RuntimeError(
            "Unexpected secondary generation"
        )

    else:
        raise ValueError("Unknown benchmark mode")


def measure_scenario(client, env, scenario):

    configure_providers(
        env,
        scenario["mode"],
    )

    for _ in range(WARMUP_REQUESTS):

        result = post_chat(
            client,
            scenario["question"],
        )

        verify_response(
            result,
            scenario["intent"],
            scenario["source"],
            scenario["fallback"],
        )

    # Exclude warm-up provider and backend counters.

    env["gemini"].reset_mock()
    env["ollama"].reset_mock()
    env["backend_calls"].clear()

    durations = []

    successful = 0
    fallback_count = 0

    for _ in range(MEASURED_REQUESTS):

        started = time.perf_counter()

        result = post_chat(
            client,
            scenario["question"],
        )

        elapsed_ms = (
            time.perf_counter() - started
        ) * 1000

        verify_response(
            result,
            scenario["intent"],
            scenario["source"],
            scenario["fallback"],
        )

        durations.append(elapsed_ms)

        successful += 1

        if result["fallback"]:
            fallback_count += 1

    gemini_calls = env["gemini"].await_count
    ollama_calls = env["ollama"].await_count

    expected_provider_calls = {
        "no_generation": (0, 0),
        "gemini_success": (MEASURED_REQUESTS, 0),
        "ollama_failover": (
            MEASURED_REQUESTS,
            MEASURED_REQUESTS,
        ),
        "both_fail": (
            MEASURED_REQUESTS,
            MEASURED_REQUESTS,
        ),
    }

    assert (
        gemini_calls,
        ollama_calls,
    ) == expected_provider_calls[scenario["mode"]]

    target_ms = (
        DATABASE_TARGET_MS
        if scenario["source"] == "database"
        else MENTOR_TARGET_MS
    )

    under_target = sum(
        duration < target_ms
        for duration in durations
    )

    return {
        "id": scenario["id"],
        "name": scenario["name"],
        "mode": scenario["mode"],
        "intent": scenario["intent"],
        "source": scenario["source"],
        "warmup_requests": WARMUP_REQUESTS,
        "measured_requests": MEASURED_REQUESTS,
        "successful_responses": successful,
        "fallback_responses": fallback_count,
        "gemini_calls_simulated": gemini_calls,
        "ollama_calls_simulated": ollama_calls,
        "backend_calls_simulated": len(
            env["backend_calls"]
        ),
        "reference_target_ms": target_ms,
        "requests_under_reference_target": under_target,
        **summarize(durations),
        "samples_ms": [
            round(value, 3)
            for value in durations
        ],
    }


def test_manual_chat_latency_benchmark(combined_setup):

    scenarios = [
        {
            "id": "LB-01",
            "name": "Stock",
            "question": STOCK_QUESTION,
            "intent": "cek_stok_potongan",
            "source": "database",
            "fallback": False,
            "mode": "no_generation",
        },
        {
            "id": "LB-02",
            "name": "Sales",
            "question": SALES_QUESTION,
            "intent": "cek_omzet",
            "source": "database",
            "fallback": False,
            "mode": "no_generation",
        },
        {
            "id": "LB-03",
            "name": "Complaint",
            "question": COMPLAINT_QUESTION,
            "intent": "keluhan",
            "source": "keluhan",
            "fallback": False,
            "mode": "no_generation",
        },
        {
            "id": "LB-04",
            "name": "Out-of-scope",
            "question": OOS_QUESTION,
            "intent": "out_of_scope",
            "source": "out_of_scope",
            "fallback": False,
            "mode": "no_generation",
        },
        {
            "id": "LB-05",
            "name": "Gemini success",
            "question": SOP_QUESTION,
            "intent": "tanya_sop",
            "source": "rag",
            "fallback": False,
            "mode": "gemini_success",
        },
        {
            "id": "LB-06",
            "name": "Ollama failover",
            "question": SOP_QUESTION,
            "intent": "tanya_sop",
            "source": "rag",
            "fallback": False,
            "mode": "ollama_failover",
        },
        {
            "id": "LB-07",
            "name": "Both providers fail",
            "question": SOP_QUESTION,
            "intent": "tanya_sop",
            "source": "fallback",
            "fallback": True,
            "mode": "both_fail",
        },
    ]

    env = combined_setup

    runtime_configuration = {
        "gemini_timeout_seconds": (
            gemini_service.GEMINI_TIMEOUT_SECONDS
        ),
        "ollama_timeout_seconds": (
            ollama_service.SLM_TIMEOUT_SECONDS
        ),
        "sop_generation_budget_seconds": (
            sop_service.SOP_GENERATION_BUDGET_SECONDS
        ),
    }

    results = []

    print("\n=== CHAT LATENCY BENCHMARK ===")
    print("Mode: LOCAL_SIMULATED_IO")
    print("Actual provider calls: NO")
    print("Actual backend calls: NO")

    startup_started = time.perf_counter()

    with TestClient(main.app) as client:

        startup_ms = (
            time.perf_counter() - startup_started
        ) * 1000

        for scenario in scenarios:

            result = measure_scenario(
                client,
                env,
                scenario,
            )

            results.append(result)

            print(
                f"{result['id']} "
                f"{result['name']} | "
                f"n={result['measured_requests']} | "
                f"mean={result['mean_ms']:.3f} ms | "
                f"p95={result['p95_ms']:.3f} ms | "
                f"max={result['maximum_ms']:.3f} ms | "
                f"fallback={result['fallback_responses']}"
            )

    assert len(env["factory_calls"]) == 1

    assert all(
        client.is_closed
        for client in env["backend_clients"]
    )

    report = {
        "benchmark": "AI-08 chat latency baseline",
        "measurement_scope": "LOCAL_SIMULATED_IO",
        "actual_classifier": "E13",
        "actual_guardrail": "C2-R4B",
        "retriever": "R3",
        "actual_backend_io": False,
        "actual_generation_io": False,
        "production_latency_verified": False,
        "mentor_target_verified_online": False,
        "official_ai09_evaluation": False,
        "runtime_configuration": runtime_configuration,
        "startup_ms": round(startup_ms, 3),
        "scenario_count": len(results),
        "total_warmup_requests": (
            len(results) * WARMUP_REQUESTS
        ),
        "total_measured_requests": sum(
            result["measured_requests"]
            for result in results
        ),
        "successful_responses": sum(
            result["successful_responses"]
            for result in results
        ),
        "fallback_responses": sum(
            result["fallback_responses"]
            for result in results
        ),
        "scenarios": results,
        "limitations": [
            "In-process TestClient, not deployed HTTP.",
            "External backend uses MockTransport.",
            "Gemini and Ollama use simulated responses.",
            "Simulated provider failures occur immediately.",
            "Real network and generation latency excluded.",
            "Startup measured separately from warm requests.",
            "No concurrent request load.",
            "Fixed synthetic questions, not an evaluation dataset.",
            "Configured provider timeout limits are not exercised.",
            "Reference targets are observational, not CI assertions.",
        ],
    }

    output_path = os.getenv(
        "LATENCY_BENCHMARK_OUTPUT"
    )

    if output_path:

        path = Path(output_path).expanduser()

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    print("\n=== BENCHMARK SUMMARY ===")

    print(
        "Startup latency: "
        f"{report['startup_ms']:.3f} ms"
    )

    print(
        "Scenarios: "
        f"{report['scenario_count']}"
    )

    print(
        "Warm-up requests: "
        f"{report['total_warmup_requests']}"
    )

    print(
        "Measured requests: "
        f"{report['total_measured_requests']}"
    )

    print(
        "Successful responses: "
        f"{report['successful_responses']}"
    )

    print(
        "Expected fallback responses: "
        f"{report['fallback_responses']}"
    )

    print(
        "SOP generation budget: "
        f"{runtime_configuration['sop_generation_budget_seconds']} s"
    )

    print("Production latency verified: NO")
    print("Online 10-second target verified: NO")
    print("Official AI-09 evaluation: NO")

    if output_path:
        print(f"JSON report: {output_path}")

    assert report["total_measured_requests"] == 140
    assert report["successful_responses"] == 140
    assert report["fallback_responses"] == 20
