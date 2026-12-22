"""Latido del worker para el healthcheck (decisión 8-B)."""
import threading
import time

from app import worker


def test_heartbeat_is_fresh_after_write(tmp_path):
    path = tmp_path / "hb"
    worker.write_heartbeat(str(path))
    assert worker.heartbeat_is_fresh(str(path), max_age=5)


def test_missing_heartbeat_is_not_fresh(tmp_path):
    assert not worker.heartbeat_is_fresh(str(tmp_path / "no-existe"))


def test_stale_heartbeat_is_not_fresh(tmp_path):
    path = tmp_path / "hb"
    path.write_text(str(time.time() - 120))
    assert not worker.heartbeat_is_fresh(str(path), max_age=30)


def test_corrupt_heartbeat_is_not_fresh(tmp_path):
    path = tmp_path / "hb"
    path.write_text("no es una hora")
    assert not worker.heartbeat_is_fresh(str(path))


def test_heartbeat_loop_writes_until_stopped(tmp_path):
    path = tmp_path / "hb"
    stop = threading.Event()
    thread = threading.Thread(target=worker._heartbeat_loop, args=(stop, str(path), 0.05), daemon=True)
    thread.start()
    time.sleep(0.2)
    stop.set()
    thread.join(timeout=2)
    assert path.exists()
    assert worker.heartbeat_is_fresh(str(path), max_age=5)
