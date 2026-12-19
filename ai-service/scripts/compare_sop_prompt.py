"""Bandingkan prompt SOP tanpa dan dengan contoh few-shot (D20).

Memanggil satu penyedia secara langsung, tanpa failover, supaya jawaban
yang ditolak validator kelihatan. Butuh konfigurasi di ai-service/.env.

    python -m scripts.compare_sop_prompt
    python -m scripts.compare_sop_prompt --engine ollama --rounds 1
"""

import argparse
import asyncio
from statistics import mean
from time import perf_counter

from app.services import gemini_service, ollama_service
from app.services.failover_service import SOP_RESPONSE_JSON_SCHEMA
from app.services.sop_bm25_service import SopBM25RetrievalService
from app.services.sop_grounding_service import (
    FEW_SHOT_EXAMPLES,
    InvalidGroundedAnswer,
    build_sop_prompt,
    parse_grounded_answer,
)


# (pertanyaan, hasil yang diharapkan)
QUESTIONS = (
    ("Bagaimana prosedur membuka toko?", "answered"),
    ("cara nutup toko gimana?", "answered"),
    ("Bagaimana prosedur mencatat penggorengan ayam?", "answered"),
    ("Bagaimana prosedur stock opname?", "answered"),
    ("cara batalin transaksi gimana", "answered"),
    ("Kumaha carana muka toko?", "answered"),
    ("Siapa yang boleh mengoreksi stok?", "answered"),
    ("Berapa suhu freezer yang benar?", "unavailable"),
    ("Bagaimana cara memeriksa uang palsu?", "unavailable"),
)

VARIANTS = (("lama", ()), ("few-shot", FEW_SHOT_EXAMPLES))

ENGINES = {
    "gemini": gemini_service.generate_response_async,
    "ollama": ollama_service.generate_response_async,
}


async def run_once(generate, question, chunks, examples):
    """Return (outcome, answer text, seconds)."""

    prompt = build_sop_prompt(question, chunks, examples=examples)
    start = perf_counter()

    try:
        raw = await generate(
            prompt,
            response_json_schema=SOP_RESPONSE_JSON_SCHEMA,
        )
    except Exception as exc:
        # Pesan asli tidak dicetak karena bisa memuat detail penyedia.
        return f"gagal:{type(exc).__name__}", "", perf_counter() - start

    seconds = perf_counter() - start

    try:
        result = parse_grounded_answer(raw, chunks)
    except InvalidGroundedAnswer as exc:
        return f"ditolak:{exc}", raw, seconds

    if result is None:
        return "unavailable", "", seconds

    return "answered", result.answer, seconds


async def compare(generate, *, rounds, delay, show=print):
    """Run both variants alternately and return the summary per variant."""

    retrieval = SopBM25RetrievalService.from_documents()
    rows = {name: [] for name, _ in VARIANTS}

    for round_number in range(1, rounds + 1):
        for question, expected in QUESTIONS:
            chunks = tuple(retrieval.retrieve(question))

            for name, examples in VARIANTS:
                outcome, answer, seconds = await run_once(
                    generate, question, chunks, examples
                )
                rows[name].append((outcome, expected, seconds))
                mark = "OK" if outcome == expected else "BEDA"
                show(f"[{round_number}] {name:8} {mark:4} {outcome} | {question}")

                if round_number == 1 and answer:
                    show(f"    {answer}\n")

                await asyncio.sleep(delay)

    summary = {}

    for name, results in rows.items():
        # Gangguan penyedia tidak dihitung sebagai kesalahan prompt.
        finished = [row for row in results if not row[0].startswith("gagal")]
        summary[name] = {
            "sesuai": sum(row[0] == row[1] for row in finished),
            "ditolak": sum(row[0].startswith("ditolak") for row in finished),
            "selesai": len(finished),
            "gagal": len(results) - len(finished),
            "detik": round(mean(row[2] for row in finished), 2) if finished else None,
        }

    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=ENGINES, default="gemini")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--delay", type=float, default=4.0, help="jeda antar panggilan (detik)")
    args = parser.parse_args()

    if args.rounds < 1 or args.delay < 0:
        parser.error("rounds minimal 1 dan delay tidak boleh negatif")

    summary = asyncio.run(
        compare(ENGINES[args.engine], rounds=args.rounds, delay=args.delay)
    )

    print("\n| Prompt | Sesuai | Ditolak validator | Gagal dari penyedia | Rata-rata |")
    print("| --- | ---: | ---: | ---: | ---: |")

    for name, row in summary.items():
        print(
            f"| {name} | {row['sesuai']}/{row['selesai']} | {row['ditolak']} "
            f"| {row['gagal']} | {row['detik']} detik |"
        )


if __name__ == "__main__":
    main()
