import hashlib

import pytest

from src.self_play.sealed_dataset import (
    SealIdentity,
    SealedDatasetError,
    SealedDatasetGuard,
)


def identity(dataset="dataset", skill="skill", prompt="prompt", schema="schema"):
    return SealIdentity(
        dataset_id="TEST-HO",
        dataset_version="1.0.0",
        dataset_sha256=hashlib.sha256(dataset.encode()).hexdigest(),
        candidate_id="CAND-TEST",
        candidate_version="0.1.0",
        skill_sha256=hashlib.sha256(skill.encode()).hexdigest(),
        prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
        schema_sha256=hashlib.sha256(schema.encode()).hexdigest(),
    )


def test_second_access_is_blocked_before_client_initialization(tmp_path):
    guard = SealedDatasetGuard(tmp_path / "state.json", tmp_path / "events.jsonl")
    ident = identity()
    guard.register(ident, "test")
    guard.begin_access(ident, "run-1")
    initialized = False
    with pytest.raises(SealedDatasetError):
        guard.begin_access(ident, "run-2")
        initialized = True
    assert initialized is False
    assert guard.read()["access_attempt_count"] == 1


def test_api_error_does_not_reset_seal(tmp_path):
    guard = SealedDatasetGuard(tmp_path / "state.json", tmp_path / "events.jsonl")
    ident = identity()
    guard.register(ident, "test")
    guard.begin_access(ident, "run-1")
    guard.mark_engineering_error(ident, "run-1", "transport failed")
    assert guard.read()["access_state"] == "access_started"
    with pytest.raises(SealedDatasetError):
        guard.begin_access(ident, "run-2")


@pytest.mark.parametrize(
    "changed",
    [
        identity(dataset="changed"),
        identity(skill="changed"),
        identity(prompt="changed"),
        identity(schema="changed"),
    ],
)
def test_frozen_hash_changes_are_rejected(tmp_path, changed):
    guard = SealedDatasetGuard(tmp_path / "state.json", tmp_path / "events.jsonl")
    guard.register(identity(), "test")
    with pytest.raises(SealedDatasetError, match="mismatch"):
        guard.begin_access(changed, "run-1")


def test_resume_requires_original_active_run(tmp_path):
    guard = SealedDatasetGuard(tmp_path / "state.json", tmp_path / "events.jsonl")
    ident = identity()
    guard.register(ident, "test")
    guard.begin_access(ident, "run-1")
    assert guard.begin_access(ident, "run-1", resume=True)["run_id"] == "run-1"
    with pytest.raises(SealedDatasetError):
        guard.begin_access(ident, "different-run", resume=True)
