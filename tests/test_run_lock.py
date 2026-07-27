import json

import pytest

from src.self_play.run_lock import SingleRunLock


def test_lock_rejects_live_process(tmp_path):
    lock = tmp_path / "run.lock"
    with SingleRunLock(lock, "x"):
        assert json.loads(lock.read_text())["experiment_id"] == "x"
        with pytest.raises(RuntimeError, match="stage_3_3_1_already_running"):
            with SingleRunLock(lock, "x"):
                pass
    assert not lock.exists()


def test_stale_lock_is_replaced(tmp_path):
    lock = tmp_path / "run.lock"
    lock.write_text('{"pid":99999999}')
    with SingleRunLock(lock, "x"):
        assert lock.exists()
