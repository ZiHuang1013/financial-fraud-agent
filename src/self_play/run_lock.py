from __future__ import annotations

import json
import os
import time
from pathlib import Path


class SingleRunLock:
    def __init__(self, path: Path, experiment_id: str):
        self.path, self.experiment_id = path, experiment_id

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            try:
                os.kill(int(data["pid"]), 0)
            except (OSError, KeyError, ValueError):
                self.path.unlink()
            else:
                raise RuntimeError("stage_3_3_1_already_running")
        payload = {"pid": os.getpid(), "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "experiment_id": self.experiment_id}
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return self

    def __exit__(self, *_):
        if self.path.exists():
            self.path.unlink()
