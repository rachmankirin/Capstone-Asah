"""Tes script pembanding prompt SOP dengan penyedia tiruan."""

import asyncio
import json

from scripts.compare_sop_prompt import QUESTIONS, compare


def run(generate):
    return asyncio.run(
        compare(generate, rounds=1, delay=0, show=lambda *_: None)
    )


def test_counts_expected_rejected_and_failed():
    async def generate(prompt, *, response_json_schema):
        data = json.loads(prompt.split("INPUT DATA JSON:\n")[1])

        if "CONTOH:" in prompt:
            # Meniru model yang menyalin contoh: harus tercatat ditolak.
            return json.dumps({
                "status": "answered",
                "answer": "Siram tanaman.",
                "evidence": [{"chunk_id": "CONTOH-1", "quote": "Isi"}],
            })

        if "suhu" in data["question"]:
            raise TimeoutError

        chunk = data["context"][0]
        return json.dumps({
            "status": "answered",
            "answer": "Jawaban",
            "evidence": [{
                "chunk_id": chunk["chunk_id"],
                "quote": chunk["text"].splitlines()[0],
            }],
        })

    summary = run(generate)
    total = len(QUESTIONS)

    assert summary["few-shot"]["ditolak"] == total
    assert summary["few-shot"]["sesuai"] == 0
    assert summary["lama"]["gagal"] == 1
    assert summary["lama"]["selesai"] == total - 1
    # Satu pertanyaan "unavailable" tersisa dijawab penyedia tiruan.
    assert summary["lama"]["sesuai"] == total - 2


def test_all_providers_down_does_not_crash():
    async def generate(prompt, *, response_json_schema):
        raise ConnectionError

    summary = run(generate)

    assert summary["lama"]["detik"] is None
    assert summary["few-shot"]["gagal"] == len(QUESTIONS)
