from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SealedDatasetError(RuntimeError):
    """Raised before any external client is initialized."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, path)


def _append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False) + "\n")


@dataclass(frozen=True)
class SealIdentity:
    dataset_id: str
    dataset_version: str
    dataset_sha256: str
    candidate_id: str
    candidate_version: str
    skill_sha256: str
    prompt_sha256: str
    schema_sha256: str


class SealedDatasetGuard:
    """Fail-closed state machine for a single-use evaluation dataset.

    Call ``begin_access`` before constructing an API client. Once the state
    becomes ``access_started``, failures never reset it to ``sealed``.
    """

    def __init__(self, state_path: Path, event_log: Path):
        self.state_path = state_path
        self.event_log = event_log
        self.lock_path = state_path.with_suffix(state_path.suffix + ".transition.lock")

    def register(self, identity: SealIdentity, purpose: str, created_at: str = "") -> dict:
        if self.state_path.exists():
            raise SealedDatasetError("sealed dataset is already registered")
        state = {
            **identity.__dict__,
            "purpose": purpose,
            "created_at": created_at or _now(),
            "sealed_at": _now(),
            "access_state": "sealed",
            "first_access_at": "",
            "access_attempt_count": 0,
            "successful_access_count": 0,
            "run_id": "",
            "request_ids": [],
            "result_sha256": "",
            "engineering_error": False,
            "protocol_valid": True,
            "notes": [],
        }
        _atomic_json(self.state_path, state)
        _append_jsonl(self.event_log, {"event": "registered", "at": _now(), **state})
        return state

    def read(self) -> dict:
        if not self.state_path.exists():
            raise SealedDatasetError("sealed dataset is not registered")
        return json.loads(self.state_path.read_text(encoding="utf-8-sig"))

    @staticmethod
    def _verify(state: dict, identity: SealIdentity) -> None:
        for field, expected in identity.__dict__.items():
            if state.get(field) != expected:
                raise SealedDatasetError(f"sealed identity mismatch: {field}")

    def _acquire_transition(self) -> int:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            return os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise SealedDatasetError("another sealed-dataset transition is active") from exc

    def begin_access(
        self, identity: SealIdentity, run_id: str, *, resume: bool = False
    ) -> dict:
        fd = self._acquire_transition()
        try:
            state = self.read()
            self._verify(state, identity)
            if resume:
                if state["access_state"] != "access_started" or state["run_id"] != run_id:
                    raise SealedDatasetError("resume requires the original active run_id")
                return state
            if state["access_state"] != "sealed":
                _append_jsonl(self.event_log, {
                    "event": "blocked_second_attempt",
                    "at": _now(),
                    "dataset_id": state["dataset_id"],
                    "attempted_run_id": run_id,
                    "existing_state": state["access_state"],
                })
                raise SealedDatasetError("sealed dataset has already been accessed")
            state.update({
                "access_state": "access_started",
                "first_access_at": _now(),
                "access_attempt_count": state["access_attempt_count"] + 1,
                "run_id": run_id,
            })
            _atomic_json(self.state_path, state)
            _append_jsonl(self.event_log, {
                "event": "access_started", "at": _now(),
                "dataset_id": state["dataset_id"], "run_id": run_id,
            })
            return state
        finally:
            os.close(fd)
            self.lock_path.unlink(missing_ok=True)

    def complete(
        self, identity: SealIdentity, run_id: str, request_ids: list[str],
        result_sha256: str,
    ) -> dict:
        state = self.read()
        self._verify(state, identity)
        if state["access_state"] != "access_started" or state["run_id"] != run_id:
            raise SealedDatasetError("only the active run may complete access")
        state.update({
            "access_state": "access_completed",
            "successful_access_count": 1,
            "request_ids": list(request_ids),
            "result_sha256": result_sha256,
        })
        _atomic_json(self.state_path, state)
        _append_jsonl(self.event_log, {
            "event": "access_completed", "at": _now(),
            "dataset_id": state["dataset_id"], "run_id": run_id,
            "request_ids": list(request_ids), "result_sha256": result_sha256,
        })
        return state

    def mark_engineering_error(self, identity: SealIdentity, run_id: str, note: str) -> dict:
        state = self.read()
        self._verify(state, identity)
        if state.get("run_id") != run_id:
            raise SealedDatasetError("engineering error run_id mismatch")
        state["engineering_error"] = True
        state["notes"] = list(state.get("notes", [])) + [note]
        _atomic_json(self.state_path, state)
        _append_jsonl(self.event_log, {
            "event": "engineering_error", "at": _now(),
            "dataset_id": state["dataset_id"], "run_id": run_id, "note": note,
        })
        return state
