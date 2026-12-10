
import argparse
import hashlib
import json
import subprocess
import sys

from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
AI_SERVICE_DIR = ROOT_DIR / "ai-service"

CANDIDATE_PATH = (
    ROOT_DIR
    / "docs/testing/AI-09/guardrail_candidate.json"
)

LOCK_PATH = (
    AI_SERVICE_DIR
    / "models/guardrail_lock.json"
)

MODEL_PATH = (
    AI_SERVICE_DIR
    / "models/intent_e13.joblib"
)

RESULT_DIR = (
    Path.home()
    / "AI09-Backup"
    / "final-evaluation"
)

STARTED_PATH = RESULT_DIR / "started.json"
RESULT_PATH = RESULT_DIR / "final_oos_results.json"

EXPECTED_MODEL_SHA256 = (
    "7d172d7acd1a9554b717cb5d9b381bd1e"
    "54b3c0d4e3ed554b095b8eb2e27b5df"
)

EXPECTED_CLASSES = {
    "cek_stok_potongan",
    "cek_omzet",
    "tanya_sop",
    "keluhan",
}

DATASET_RELATIVE_PATH = (
    "data-science/datasets/oos_test.csv"
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256_file(path):
    data = path.read_bytes()

    if path.suffix.lower() in {
        ".py",
        ".csv",
        ".json",
    }:
        data = data.replace(
            b"\r\n",
            b"\n",
        )

    return hashlib.sha256(
        data
    ).hexdigest()


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def git_output(*args):
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT_DIR,
        text=True,
    ).strip()


def verify_candidate():
    require(
        CANDIDATE_PATH.is_file(),
        "Candidate manifest not found",
    )

    manifest = read_json(CANDIDATE_PATH)

    require(
        manifest["task"] == "AI-09",
        "Invalid task",
    )

    require(
        manifest["configuration"]["confidence_threshold"]
        == 0.39,
        "Confidence threshold mismatch",
    )

    require(
        manifest["configuration"]["evidence_mode"]
        == "C2",
        "Evidence mode mismatch",
    )

    require(
        manifest["configuration"].get("candidate_id")
        == "C2-R4B",
        "Candidate ID mismatch",
    )

    require(
        manifest["protocol"]["model_retrained"] is False,
        "Model retraining is not permitted",
    )

    require(
        manifest["protocol"]["validation_tuning"] is False,
        "Validation tuning is not permitted",
    )

    require(
        sha256_file(MODEL_PATH)
        == manifest["model"]["sha256"]
        == EXPECTED_MODEL_SHA256,
        "Model fingerprint mismatch",
    )

    for filename, expected in (
        manifest["implementation_sha256"].items()
    ):
        actual = sha256_file(ROOT_DIR / filename)

        require(
            actual == expected,
            f"Implementation mismatch: {filename}",
        )

    catalog = manifest["evaluation_catalog"]["products"]

    require(
        len(catalog) == len(set(catalog)) == 44,
        "Evaluation catalog mismatch",
    )

    catalog_hash = hashlib.sha256(
        "\n".join(catalog).encode("utf-8")
    ).hexdigest()

    require(
        catalog_hash
        == manifest["evaluation_catalog"]["sha256"],
        "Catalog fingerprint mismatch",
    )


    environment = {
        "Python": (
            f"{sys.version_info.major}."
            f"{sys.version_info.minor}"
        ),
        "scikit-learn": version("scikit-learn"),
        "numpy": version("numpy"),
        "pandas": version("pandas"),
        "joblib": version("joblib"),
    }


    for name, actual in environment.items():
        require(
            actual == manifest["environment"][name],
            f"Environment mismatch: {name}",
        )

    print("Model fingerprint: MATCH")
    print("Implementation fingerprints: MATCH")
    print("Evaluation catalog: MATCH")
    print("Environment: MATCH")
    print("Confidence threshold: 0.39")
    print("CANDIDATE PREFLIGHT: PASSED")

    return manifest


def verify_lock():
    require(
        LOCK_PATH.is_file(),
        "Configuration lock not found",
    )

    lock = read_json(LOCK_PATH)

    require(
        lock["status"] == "locked",
        "Configuration has not been locked",
    )

    require(
        bool(lock.get("approved_by")),
        "Configuration approval is missing",
    )

    require(
        bool(lock.get("approved_at")),
        "Approval timestamp is missing",
    )

    require(
        sha256_file(CANDIDATE_PATH)
        == lock["candidate_sha256"],
        "Candidate manifest fingerprint mismatch",
    )

    require(
        sha256_file(Path(__file__))
        == lock["evaluation_script_sha256"],
        "Evaluation script fingerprint mismatch",
    )

    expected_blob = git_output(
        "rev-parse",
        f"{lock['dataset_commit']}:{DATASET_RELATIVE_PATH}",
    )

    require(
        expected_blob == lock["oos_test_git_blob"],
        "Final dataset reference mismatch",
    )

    return lock


def register_execution(lock):
    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    require(
        not RESULT_PATH.exists(),
        "Final evaluation results already exist",
    )

    record = {
        "task": "AI-09",
        "started_at": utc_now(),
        "configuration_lock_sha256": (
            sha256_file(LOCK_PATH)
        ),
        "candidate_sha256": (
            lock["candidate_sha256"]
        ),
        "status": "started",
    }

    try:
        with STARTED_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:
            json.dump(
                record,
                file,
                indent=2,
            )

    except FileExistsError as error:
        raise RuntimeError(
            "Final evaluation was already started. "
            "Do not rerun without team review."
        ) from error


def evaluate_final_oos(manifest, lock):
    import joblib
    import numpy as np
    import pandas as pd

    sys.path.insert(
        0,
        str(AI_SERVICE_DIR),
    )

    from app.services.intent_service import (
        preprocess_text,
    )

    from app.services.guardrail_service import (
        GuardrailService,
    )

    dataset_path = (
        ROOT_DIR / DATASET_RELATIVE_PATH
    )

    require(
        dataset_path.is_file(),
        "Final OOS dataset not found",
    )

    actual_blob = git_output(
        "hash-object",
        DATASET_RELATIVE_PATH,
    )

    require(
        actual_blob == lock["oos_test_git_blob"],
        "Final dataset content mismatch",
    )

    dataframe = pd.read_csv(
        dataset_path,
        encoding="utf-8",
        keep_default_na=False,
    )

    require(
        len(dataframe) > 0,
        "Final OOS dataset is empty",
    )

    require(
        {"id", "text"}.issubset(dataframe.columns),
        "Invalid dataset columns",
    )

    require(
        dataframe["id"].is_unique,
        "Duplicate dataset IDs",
    )

    require(
        dataframe["text"].str.strip().ne("").all(),
        "Empty dataset messages",
    )

    model = joblib.load(MODEL_PATH)

    classes = [
        str(label)
        for label in model.classes_
    ]

    require(
        len(classes) == 4
        and set(classes) == EXPECTED_CLASSES,
        "Model class mismatch",
    )

    guardrail = GuardrailService(
        confidence_threshold=0.39
    )

    catalog = manifest[
        "evaluation_catalog"
    ]["products"]

    raw_texts = dataframe["text"].tolist()

    texts = [
        preprocess_text(text)
        for text in raw_texts
    ]

    predictions = model.predict(texts)
    probabilities = model.predict_proba(texts)

    require(
        len(predictions) == len(texts),
        "Prediction count mismatch",
    )

    require(
        probabilities.shape
        == (len(texts), len(classes)),
        "Invalid probability shape",
    )

    require(
        np.isfinite(probabilities).all(),
        "Invalid model probability",
    )

    require(
        (
            (probabilities >= 0)
            & (probabilities <= 1)
        ).all(),
        "Probability out of range",
    )

    require(
        np.allclose(
            probabilities.sum(axis=1),
            1.0,
        ),
        "Invalid probability sum",
    )

    records = []

    for index, text in enumerate(raw_texts):
        predicted_intent = str(
            predictions[index]
        )

        class_index = classes.index(
            predicted_intent
        )

        confidence = float(
            probabilities[index, class_index]
        )

        decision = guardrail.evaluate(
            text=text,
            predicted_intent=predicted_intent,
            confidence=confidence,
            product_names=catalog,
        )

        records.append({
            "id": str(
                dataframe.iloc[index]["id"]
            ),
            "predicted_intent": predicted_intent,
            "confidence": confidence,
            "accepted": decision.accepted,
            "reason": decision.reason,
        })

    total = len(records)

    rejected = sum(
        record["accepted"] is False
        for record in records
    )

    accepted = sum(
        record["accepted"] is True
        for record in records
    )

    unavailable = sum(
        record["accepted"] is None
        for record in records
    )

    require(
        rejected + accepted + unavailable == total,
        "Invalid evaluation counts",
    )

    require(
        unavailable == 0,
        "Unexpected unavailable evaluation context",
    )

    result = {
        "task": "AI-09",
        "completed_at": utc_now(),
        "configuration": manifest["configuration"]["candidate_id"],
        "confidence_threshold": 0.39,
        "model_sha256": EXPECTED_MODEL_SHA256,
        "configuration_lock_sha256": (
            sha256_file(LOCK_PATH)
        ),
        "dataset": dataset_path.name,
        "dataset_sha256": sha256_file(
            dataset_path
        ),
        "total": total,
        "rejected": rejected,
        "accepted": accepted,
        "unavailable": unavailable,
        "oos_rejection_rate": rejected / total,
        "evaluation_catalog": "offline_seed_fixture",
        "predictions": records,
    }

    with RESULT_PATH.open(
        "x",
        encoding="utf-8",
    ) as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

    print("Total OOS:", total)
    print("Rejected:", rejected)
    print("Accepted:", accepted)
    print("Unavailable:", unavailable)

    print(
        f"OOS rejection rate: "
        f"{rejected / total:.2%}"
    )

    print("Results:", RESULT_PATH)
    print("FINAL OOS EVALUATION: COMPLETED")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-final",
        action="store_true",
    )

    args = parser.parse_args()

    manifest = verify_candidate()

    if not args.run_final:
        print("Configuration lock exists:", LOCK_PATH.exists())
        print("Final test accessed: NO")
        print("Final evaluation executed: NO")
        print("PREFLIGHT ONLY: COMPLETED")
        return

    lock = verify_lock()

    require(
        manifest["protocol"].get(
            "evaluation_protocol_agreed"
        ) is True,
        "Evaluation protocol agreement is missing",
    )

    register_execution(lock)

    evaluate_final_oos(
        manifest,
        lock,
    )


if __name__ == "__main__":
    main()
