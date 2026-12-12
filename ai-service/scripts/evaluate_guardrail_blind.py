"""Fresh blind evaluation core for the C2-R4B candidate.

This module currently supports synthetic evaluation preparation only.
Real blind execution requires an approved protocol, configuration lock,
dataset fingerprints, and completed prerequisite evaluation stages.
"""

import hashlib
import json
import math

from pathlib import Path
from datetime import datetime

if __package__:
    from . import evaluate_guardrail_final as final
    from . import evaluate_guardrail_validation as validation
else:
    import evaluate_guardrail_final as final
    import evaluate_guardrail_validation as validation


CANDIDATE_ID = "C2-R4B"
CONFIDENCE_THRESHOLD = 0.39

BLIND_STARTED_PATH = (
    final.RESULT_DIR / "blind_started.json"
)

BLIND_RESULT_PATH = (
    final.RESULT_DIR / "blind_results.json"
)

def read_committed_bytes(path, expected_hash, artifact_name):
    """Read and verify the exact bytes of a committed artifact."""

    final.require(
        final.is_hex_digest(expected_hash, 64),
        f"Missing or invalid {artifact_name} commitment",
    )

    try:
        content = Path(path).read_bytes()

    except OSError:
        raise RuntimeError(
            f"Unable to read committed {artifact_name} file"
        ) from None

    actual_hash = hashlib.sha256(
        content
    ).hexdigest()

    final.require(
        actual_hash == expected_hash,
        f"{artifact_name} SHA-256 mismatch",
    )

    return content


def verify_blind_protocol_commitment(path, lock):
    """Verify the committed protocol document without interpreting it."""

    content = read_committed_bytes(
        path,
        lock.get("blind_protocol_sha256"),
        "blind protocol",
    )

    final.require(
        bool(content.strip()),
        "Empty blind protocol document",
    )

    return hashlib.sha256(content).hexdigest()


def reject_duplicate_json_keys(pairs):
    """Reject ambiguous JSON objects with duplicate keys."""

    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")

        result[key] = value

    return result


def reject_json_constant(value):
    """Reject non-standard JSON numeric constants."""

    raise ValueError("Invalid JSON numeric constant")


def load_committed_blind_rows(path, lock):
    """Load verified blind rows using the proposed JSON format.

    Callers must complete prerequisite checks and register
    exclusive execution before invoking this function.
    """

    content = read_committed_bytes(
        path,
        lock.get("blind_dataset_sha256"),
        "blind dataset",
    )

    try:
        payload = json.loads(
            content.decode("utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
            parse_constant=reject_json_constant,
        )

    except (ValueError, UnicodeError, RecursionError):
        raise RuntimeError(
            "Invalid blind dataset JSON"
        ) from None

    final.require(
        isinstance(payload, dict)
        and set(payload) == {"valid", "oos"},
        "Invalid blind dataset structure",
    )

    valid_rows = payload["valid"]
    oos_rows = payload["oos"]

    validate_blind_rows(
        valid_rows,
        oos_rows,
    )

    dataset_hash = hashlib.sha256(
        content
    ).hexdigest()

    return valid_rows, oos_rows, dataset_hash


def normalize_duplicate_key(text):
    """Normalize only for duplicate detection, not inference."""
    return " ".join(text.casefold().split())


def validate_blind_rows(valid_rows, oos_rows):
    """Validate the proposed internal blind evaluation format."""

    final.require(
        isinstance(valid_rows, list)
        and isinstance(oos_rows, list),
        "Blind rows must be lists",
    )

    final.require(
        bool(valid_rows) and bool(oos_rows),
        "Both valid and OOS samples are required",
    )

    seen_ids = set()
    seen_texts = set()
    valid_classes = set()

    for rows, is_oos in (
        (valid_rows, False),
        (oos_rows, True),
    ):
        for row in rows:
            final.require(
                isinstance(row, dict),
                "Invalid blind sample structure",
            )

            sample_id = row.get("id")
            text = row.get("text")
            expected_intent = row.get("intent")

            final.require(
                isinstance(sample_id, str)
                and bool(sample_id.strip()),
                "Invalid blind sample ID",
            )

            final.require(
                sample_id == sample_id.strip(),
                "Blind sample ID contains whitespace",
            )

            final.require(
                isinstance(text, str)
                and bool(text.strip())
                and len(text.strip()) <= 2000,
                "Invalid blind sample text",
            )

            final.require(
                sample_id not in seen_ids,
                "Duplicate blind sample ID",
            )

            duplicate_key = normalize_duplicate_key(text)

            final.require(
                duplicate_key not in seen_texts,
                "Duplicate blind sample text",
            )

            if is_oos:
                final.require(
                    expected_intent == "out_of_scope",
                    "Invalid OOS ground-truth label",
                )
            else:
                final.require(
                    isinstance(expected_intent, str)
                    and expected_intent in final.EXPECTED_CLASSES,
                    "Unsupported valid ground-truth intent",
                )

                valid_classes.add(expected_intent)

            seen_ids.add(sample_id)
            seen_texts.add(duplicate_key)

    final.require(
        valid_classes == final.EXPECTED_CLASSES,
        "Missing valid intent classes",
    )


def validate_prediction_records(records):
    """Reject invalid classifier or guardrail outputs."""

    for record in records:
        final.require(
            record["predicted_intent"]
            in final.EXPECTED_CLASSES,
            "Unsupported predicted intent",
        )

        confidence = record["confidence"]

        final.require(
            math.isfinite(confidence)
            and 0.0 <= confidence <= 1.0,
            "Invalid prediction confidence",
        )

        final.require(
            record["accepted"] is True
            or record["accepted"] is False,
            "Unavailable guardrail decision",
        )


def sanitize_records(records):
    """Keep evaluation evidence without copying raw text."""

    return [
        {
            "id": record["id"],
            "expected_intent": record["expected_intent"],
            "predicted_intent": record["predicted_intent"],
            "confidence": record["confidence"],
            "accepted": record["accepted"],
        }
        for record in records
    ]


def evaluate_blind_rows(
    valid_rows,
    oos_rows,
    classifier,
    guardrail,
    catalog,
):
    """Evaluate supplied rows using the existing evaluation pipeline.

    This function does not read datasets, create lock files,
    or register execution markers.
    """

    validate_blind_rows(
        valid_rows,
        oos_rows,
    )

    valid_records = validation.evaluate_rows(
        valid_rows,
        classifier,
        guardrail,
        catalog,
        is_oos=False,
    )

    oos_records = validation.evaluate_rows(
        oos_rows,
        classifier,
        guardrail,
        catalog,
        is_oos=True,
    )

    validate_prediction_records(valid_records)
    validate_prediction_records(oos_records)

    metrics = validation.summarize(
        valid_records,
        oos_records,
    )

    return {
        "task": "AI-09",
        "candidate_id": CANDIDATE_ID,
        "stage": "fresh_blind",
        "status": "core_evaluation_completed",
        "metrics": metrics,
        "valid_predictions": sanitize_records(
            valid_records
        ),
        "oos_predictions": sanitize_records(
            oos_records
        ),
    }

def parse_execution_timestamp(value):
    """Parse a timezone-aware evaluation timestamp."""

    try:
        timestamp = datetime.fromisoformat(value)

    except (TypeError, ValueError):
        raise RuntimeError(
            "Invalid evaluation timestamp"
        ) from None

    final.require(
        timestamp.utcoffset() is not None,
        "Evaluation timestamp must be timezone-aware",
    )

    return timestamp


def verify_stage_order(
    validation_result,
    historical_result,
):
    """Verify chronological ordering of completed stages."""

    validation_started = final.read_json(
        final.RESULT_DIR / "validation_started.json"
    )

    historical_started = final.read_json(
        final.STARTED_PATH
    )

    validation_start = parse_execution_timestamp(
        validation_started.get("started_at")
    )

    validation_end = parse_execution_timestamp(
        validation_result.get("completed_at")
    )

    historical_start = parse_execution_timestamp(
        historical_started.get("started_at")
    )

    historical_end = parse_execution_timestamp(
        historical_result.get("completed_at")
    )

    current_time = parse_execution_timestamp(
        final.utc_now()
    )

    final.require(
        validation_start
        <= validation_end
        <= historical_start
        <= historical_end
        <= current_time,
        "Invalid evaluation stage order",
    )


def require_blind_not_started():
    """Block repeated blind evaluation attempts."""

    final.require(
        not BLIND_RESULT_PATH.exists(),
        "Fresh blind results already exist",
    )

    final.require(
        not BLIND_STARTED_PATH.exists(),
        "Fresh blind evaluation already started",
    )


def register_blind_execution(
    lock,
    lock_hash,
):
    """Create an exclusive fresh blind execution marker."""

    require_blind_not_started()

    final.RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    record = {
        "task": "AI-09",
        "stage": "fresh_blind",
        "status": "started",
        "candidate_id": CANDIDATE_ID,
        "started_at": final.utc_now(),
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_hash,
        "blind_dataset_sha256": lock[
            "blind_dataset_sha256"
        ],
        "blind_protocol_sha256": lock[
            "blind_protocol_sha256"
        ],
        "execution_mode": "synthetic_preparation",
    }

    try:
        with BLIND_STARTED_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:
            json.dump(
                record,
                file,
                indent=2,
                allow_nan=False,
            )

    except FileExistsError:
        raise RuntimeError(
            "Fresh blind evaluation already started"
        ) from None

def verify_synthetic_workspace(
    synthetic_root,
    dataset_path,
    protocol_path,
):
    """Restrict synthetic execution to an isolated workspace."""

    root = Path(synthetic_root).resolve()

    actual_repository = (
        Path(__file__).resolve().parents[2]
    )

    actual_result_dir = (
        Path.home()
        / "AI09-Backup"
        / "final-evaluation"
    ).resolve()

    final.require(
        root.is_dir(),
        "Synthetic workspace not found",
    )

    for protected_root in (
        actual_repository,
        actual_result_dir,
    ):
        final.require(
            not root.is_relative_to(protected_root)
            and not protected_root.is_relative_to(root),
            "Synthetic workspace overlaps actual evaluation",
        )

    final.require(
        final.ROOT_DIR.resolve() == root,
        "Synthetic repository root mismatch",
    )

    artifact_paths = (
        final.CANDIDATE_PATH,
        final.LOCK_PATH,
        final.RESULT_DIR,
        final.STARTED_PATH,
        final.RESULT_PATH,
        final.RESULT_DIR / "validation_started.json",
        final.RESULT_DIR / "validation_results.json",
        BLIND_STARTED_PATH,
        BLIND_RESULT_PATH,
        Path(dataset_path),
        Path(protocol_path),
    )

    for path in artifact_paths:
        final.require(
            Path(path).resolve().is_relative_to(root),
            "Synthetic artifact outside isolated workspace",
        )

    result_dir = final.RESULT_DIR.resolve()

    final.require(
        BLIND_STARTED_PATH.resolve()
        == result_dir / "blind_started.json"
        and BLIND_RESULT_PATH.resolve()
        == result_dir / "blind_results.json",
        "Synthetic blind result paths mismatch",
    )

    print("Synthetic workspace isolation: PASSED")


def run_blind_synthetic(
    manifest,
    lock,
    dataset_path,
    protocol_path,
    *,
    synthetic_root,
    classifier_factory,
    guardrail_factory,
):
    """Exercise blind orchestration with synthetic dependencies.

    This preparation wrapper is not an approved production
    evaluation entry point. Actual E13 execution and protocol
    approval require additional verification.
    """

    verify_synthetic_workspace(
        synthetic_root,
        dataset_path,
        protocol_path,
    )
    final.verify_extended_lock(
        manifest,
        lock,
    )

    require_blind_not_started()

    lock_hash = final.sha256_file(
        final.LOCK_PATH
    )

    validation_result = (
        final.verify_validation_completed(lock)
    )

    historical_result = (
        final.verify_historical_oos_completed(lock)
    )

    verify_stage_order(
        validation_result,
        historical_result,
    )

    protocol_hash = (
        verify_blind_protocol_commitment(
            protocol_path,
            lock,
        )
    )

    register_blind_execution(
        lock,
        lock_hash,
    )

    valid_rows, oos_rows, dataset_hash = (
        load_committed_blind_rows(
            dataset_path,
            lock,
        )
    )

    classifier = classifier_factory()
    guardrail = guardrail_factory()

    catalog = manifest[
        "evaluation_catalog"
    ]["products"]

    result = evaluate_blind_rows(
        valid_rows,
        oos_rows,
        classifier,
        guardrail,
        catalog,
    )

    final.require(
        final.sha256_file(final.LOCK_PATH)
        == lock_hash,
        "Configuration lock changed during evaluation",
    )

    result.update({
        "status": "completed",
        "completed_at": final.utc_now(),
        "execution_mode": "synthetic_preparation",
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "candidate_sha256": lock["candidate_sha256"],
        "configuration_lock_sha256": lock_hash,
        "blind_dataset_sha256": dataset_hash,
        "blind_protocol_sha256": protocol_hash,
        "validation_prerequisite_verified": True,
        "historical_oos_prerequisite_verified": True,
        "validation_tuning": False,
    })

    final.publish_result_exclusive(
        BLIND_RESULT_PATH,
        result,
        existing_error="Fresh blind results already exist",
    )

    return result


def main():
    """Prevent premature execution of the real blind evaluation."""

    raise SystemExit(
        "Fresh blind evaluator execution is disabled. "
        "Complete protocol approval, sequencing safeguards, "
        "and configuration lock verification first."
    )


if __name__ == "__main__":
    main()