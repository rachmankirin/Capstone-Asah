
import hashlib
import importlib.util
import json
import sys

from pathlib import Path
from unittest.mock import Mock

import joblib
import numpy as np
import pytest


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "evaluate_guardrail_final.py"
)

SPEC = importlib.util.spec_from_file_location(
    "evaluate_guardrail_final",
    SCRIPT_PATH,
)

evaluation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evaluation)


def write_json(path, data):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )


def sha256(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


@pytest.fixture
def setup_evaluation(tmp_path, monkeypatch):
    candidate_path = tmp_path / "candidate.json"
    lock_path = tmp_path / "guardrail_lock.json"
    model_path = tmp_path / "model.joblib"

    implementation_path = (
        tmp_path / "implementation.py"
    )

    result_dir = tmp_path / "results"
    started_path = result_dir / "started.json"
    result_path = result_dir / "final_oos_results.json"

    dataset_relative_path = "fixture_oos.csv"

    dataset_path = (
        tmp_path / dataset_relative_path
    )

    model_path.write_bytes(b"temporary model fixture")

    implementation_path.write_text(
        "fixture = True\n",
        encoding="utf-8",
    )

    dataset_path.write_text(
        "id,text\n"
        "1,Belajar astronomi\n"
        "2,Berapa stok planet Mars?\n",
        encoding="utf-8",
    )

    model_hash = sha256(model_path)

    catalog = [
        f"Produk Fixture {index}"
        for index in range(44)
    ]

    catalog_hash = hashlib.sha256(
        "\n".join(catalog).encode("utf-8")
    ).hexdigest()

    environment = {
        "Python": sys.version.split()[0],
        "scikit-learn": evaluation.version("scikit-learn"),
        "numpy": evaluation.version("numpy"),
        "pandas": evaluation.version("pandas"),
        "joblib": evaluation.version("joblib"),
    }

    manifest = {
        "task": "AI-09",
        "status": "pending_review",
        "configuration": {
            "confidence_threshold": 0.39,
            "evidence_mode": "C2",
        },
        "protocol": {
            "model_retrained": False,
            "validation_tuning": False,
            "configuration_locked": False,
            "final_test_executed": False,
        },
        "model": {
            "sha256": model_hash,
        },
        "implementation_sha256": {
            "implementation.py": sha256(
                implementation_path
            ),
        },
        "evaluation_catalog": {
            "products": catalog,
            "sha256": catalog_hash,
        },
        "environment": environment,
    }

    write_json(candidate_path, manifest)

    monkeypatch.setattr(
        evaluation, "ROOT_DIR", tmp_path
    )

    monkeypatch.setattr(
        evaluation, "CANDIDATE_PATH", candidate_path
    )

    monkeypatch.setattr(
        evaluation, "LOCK_PATH", lock_path
    )

    monkeypatch.setattr(
        evaluation, "MODEL_PATH", model_path
    )

    monkeypatch.setattr(
        evaluation, "EXPECTED_MODEL_SHA256", model_hash
    )

    monkeypatch.setattr(
        evaluation, "RESULT_DIR", result_dir
    )

    monkeypatch.setattr(
        evaluation, "STARTED_PATH", started_path
    )

    monkeypatch.setattr(
        evaluation, "RESULT_PATH", result_path
    )

    monkeypatch.setattr(
        evaluation,
        "DATASET_RELATIVE_PATH",
        dataset_relative_path,
    )

    monkeypatch.setattr(
        evaluation,
        "git_output",
        Mock(return_value="fixture-dataset-blob"),
    )

    monkeypatch.setattr(
        sys,
        "path",
        sys.path.copy(),
    )

    lock = {
        "status": "locked",
        "approved_by": "fixture-reviewer",
        "approved_at": "fixture-timestamp",
        "candidate_sha256": sha256(candidate_path),
        "evaluation_script_sha256": sha256(SCRIPT_PATH),
        "dataset_commit": "fixture-commit",
        "oos_test_git_blob": "fixture-dataset-blob",
    }

    return manifest, lock


def test_preflight_only(
    setup_evaluation,
    monkeypatch,
    capsys,
):
    verify_lock = Mock()
    register_execution = Mock()
    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation, "verify_lock", verify_lock
    )

    monkeypatch.setattr(
        evaluation,
        "register_execution",
        register_execution,
    )

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys, "argv", ["evaluate_guardrail_final.py"]
    )

    evaluation.main()

    output = capsys.readouterr().out

    assert "CANDIDATE PREFLIGHT: PASSED" in output
    assert "PREFLIGHT ONLY: COMPLETED" in output
    assert "Final test accessed: NO" in output

    verify_lock.assert_not_called()
    register_execution.assert_not_called()
    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()


def test_missing_configuration_lock(
    setup_evaluation,
    monkeypatch,
):
    evaluate_final = Mock()

    monkeypatch.setattr(
        evaluation,
        "evaluate_final_oos",
        evaluate_final,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        ["evaluate_guardrail_final.py", "--run-final"],
    )

    with pytest.raises(
        RuntimeError,
        match="Configuration lock not found",
    ):
        evaluation.main()

    evaluate_final.assert_not_called()

    assert not evaluation.STARTED_PATH.exists()


def test_model_fingerprint_mismatch(
    setup_evaluation,
):
    evaluation.MODEL_PATH.write_bytes(
        b"modified fixture model"
    )

    with pytest.raises(
        RuntimeError,
        match="Model fingerprint mismatch",
    ):
        evaluation.verify_candidate()


def test_implementation_fingerprint_mismatch(
    setup_evaluation,
):
    path = (
        evaluation.ROOT_DIR / "implementation.py"
    )

    path.write_text(
        "fixture = False\n",
        encoding="utf-8",
    )

    with pytest.raises(
        RuntimeError,
        match="Implementation mismatch",
    ):
        evaluation.verify_candidate()


def test_catalog_fingerprint_mismatch(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["evaluation_catalog"]["products"][0] = (
        "Modified Fixture"
    )

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Catalog fingerprint mismatch",
    ):
        evaluation.verify_candidate()


def test_environment_mismatch(
    setup_evaluation,
):
    manifest, _ = setup_evaluation

    manifest["environment"]["Python"] = "0.0.0"

    write_json(
        evaluation.CANDIDATE_PATH,
        manifest,
    )

    with pytest.raises(
        RuntimeError,
        match="Environment mismatch",
    ):
        evaluation.verify_candidate()


@pytest.mark.parametrize(
    "field, invalid_value, expected_error",
    [
        (
            "status",
            "pending_review",
            "Configuration has not been locked",
        ),
        (
            "approved_by",
            "",
            "Configuration approval is missing",
        ),
        (
            "approved_at",
            "",
            "Approval timestamp is missing",
        ),
        (
            "candidate_sha256",
            "invalid",
            "Candidate manifest fingerprint mismatch",
        ),
        (
            "evaluation_script_sha256",
            "invalid",
            "Evaluation script fingerprint mismatch",
        ),
        (
            "oos_test_git_blob",
            "invalid",
            "Final dataset reference mismatch",
        ),
    ],
)
def test_invalid_configuration_lock(
    setup_evaluation,
    field,
    invalid_value,
    expected_error,
):
    _, lock = setup_evaluation

    lock[field] = invalid_value

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    with pytest.raises(
        RuntimeError,
        match=expected_error,
    ):
        evaluation.verify_lock()

    assert not evaluation.STARTED_PATH.exists()
    assert not evaluation.RESULT_PATH.exists()


def test_execution_marker_blocks_rerun(
    setup_evaluation,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    evaluation.register_execution(lock)

    original_marker = (
        evaluation.STARTED_PATH.read_bytes()
    )

    with pytest.raises(
        RuntimeError,
        match="Final evaluation was already started",
    ):
        evaluation.register_execution(lock)

    assert (
        evaluation.STARTED_PATH.read_bytes()
        == original_marker
    )


def test_existing_results_block_rerun(
    setup_evaluation,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.RESULT_PATH,
        {"status": "completed"},
    )

    original_result = (
        evaluation.RESULT_PATH.read_bytes()
    )

    with pytest.raises(
        RuntimeError,
        match="Final evaluation results already exist",
    ):
        evaluation.register_execution(lock)

    assert (
        evaluation.RESULT_PATH.read_bytes()
        == original_result
    )


def test_dataset_fingerprint_mismatch(
    setup_evaluation,
    monkeypatch,
):
    manifest, lock = setup_evaluation

    monkeypatch.setattr(
        evaluation,
        "git_output",
        Mock(return_value="incorrect-blob"),
    )

    with pytest.raises(
        RuntimeError,
        match="Final dataset content mismatch",
    ):
        evaluation.evaluate_final_oos(
            manifest,
            lock,
        )

    assert not evaluation.RESULT_PATH.exists()


def test_successful_simulated_final_evaluation(
    setup_evaluation,
    monkeypatch,
):
    _, lock = setup_evaluation

    write_json(
        evaluation.LOCK_PATH,
        lock,
    )

    model = Mock()

    model.classes_ = [
        "cek_stok_potongan",
        "cek_omzet",
        "keluhan",
        "tanya_sop",
    ]

    model.predict.return_value = np.array([
        "tanya_sop",
        "cek_stok_potongan",
    ])

    model.predict_proba.return_value = np.array([
        [0.05, 0.05, 0.05, 0.85],
        [0.80, 0.10, 0.05, 0.05],
    ])

    monkeypatch.setattr(
        joblib,
        "load",
        Mock(return_value=model),
    )

    monkeypatch.setattr(
        sys,
        "argv",
        ["evaluate_guardrail_final.py", "--run-final"],
    )

    evaluation.main()

    assert evaluation.STARTED_PATH.is_file()
    assert evaluation.RESULT_PATH.is_file()

    result = evaluation.read_json(
        evaluation.RESULT_PATH
    )

    assert result["total"] == 2
    assert result["rejected"] == 1
    assert result["accepted"] == 1
    assert result["unavailable"] == 0
    assert result["oos_rejection_rate"] == 0.5
    assert result["confidence_threshold"] == 0.39

    model.predict.assert_called_once()
    model.predict_proba.assert_called_once()

    assert model.fit.call_count == 0

    with pytest.raises(
        RuntimeError,
        match="Final evaluation results already exist",
    ):
        evaluation.main()

    assert model.predict.call_count == 1
