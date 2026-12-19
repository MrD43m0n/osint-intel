import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from app.core import source_cache as sc


@pytest.fixture(autouse=True)
def _isolate():
    """Cada test arranca con la caché vacía y Redis simulado como caído (solo memoria)."""
    sc._clear()
    broken = MagicMock()
    broken.get.side_effect = Exception("redis down")
    broken.setex.side_effect = Exception("redis down")
    with patch("app.core.source_cache._get_client", return_value=broken):
        yield
    sc._clear()


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


@pytest.fixture
def clock():
    c = FakeClock()
    with patch("app.core.source_cache._now", c):
        yield c


class TestGetOrFetch:
    def test_miss_then_hit(self, clock):
        calls = []

        def loader():
            calls.append(1)
            return [{"a": 1}]

        v1, fresh1 = sc.get_or_fetch("ns", ["k"], 120, loader)
        v2, fresh2 = sc.get_or_fetch("ns", ["k"], 120, loader)

        assert v1 == v2 == [{"a": 1}]
        assert (fresh1, fresh2) == (True, False)
        assert len(calls) == 1

    def test_expires_after_ttl(self, clock):
        calls = []

        def loader():
            calls.append(1)
            return [len(calls)]

        sc.get_or_fetch("ns", ["k"], 120, loader)
        clock.advance(121)
        value, fresh = sc.get_or_fetch("ns", ["k"], 120, loader)

        assert fresh is True
        assert value == [2]

    def test_keys_are_independent(self, clock):
        sc.get_or_fetch("ns", ["a"], 120, lambda: [1])
        value, fresh = sc.get_or_fetch("ns", ["b"], 120, lambda: [2])
        assert (value, fresh) == ([2], True)

    def test_each_caller_gets_its_own_copy(self, clock):
        sc.get_or_fetch("ns", ["k"], 120, lambda: [{"a": 1}])
        v1, _ = sc.get_or_fetch("ns", ["k"], 120, list)
        v1.append("mutado")
        v2, _ = sc.get_or_fetch("ns", ["k"], 120, list)
        assert v2 == [{"a": 1}]

    def test_stale_served_when_loader_raises(self, clock):
        sc.get_or_fetch("ns", ["k"], 120, lambda: ["bueno"])
        clock.advance(200)  # fresh vencido, stale (120*5) vigente

        def boom():
            raise RuntimeError("fuente caída")

        value, fresh = sc.get_or_fetch("ns", ["k"], 120, boom)
        assert value == ["bueno"]
        assert fresh is False

    def test_raises_when_loader_fails_and_no_stale(self, clock):
        def boom():
            raise RuntimeError("fuente caída")

        with pytest.raises(RuntimeError):
            sc.get_or_fetch("ns", ["k"], 120, boom)

    def test_failure_is_remembered_briefly_to_avoid_hammering_a_dead_source(self, clock):
        calls = []

        def boom():
            calls.append(1)
            raise RuntimeError("timeout")

        with pytest.raises(RuntimeError):
            sc.get_or_fetch("ns", ["k"], 120, boom)
        with pytest.raises(sc.SourceUnavailable):
            sc.get_or_fetch("ns", ["k"], 120, boom)
        assert len(calls) == 1

        clock.advance(sc.NEGATIVE_TTL + 1)
        with pytest.raises(RuntimeError):
            sc.get_or_fetch("ns", ["k"], 120, boom)
        assert len(calls) == 2

    def test_recent_failure_serves_stale_if_available(self, clock):
        sc.get_or_fetch("ns", ["k"], 120, lambda: ["bueno"])
        clock.advance(200)

        def boom():
            raise RuntimeError("timeout")

        sc.get_or_fetch("ns", ["k"], 120, boom)  # primer fallo: sirve stale
        value, fresh = sc.get_or_fetch("ns", ["k"], 120, boom)  # fallo reciente: sin reintento
        assert (value, fresh) == (["bueno"], False)

    def test_stale_served_when_loader_returns_empty(self, clock):
        sc.get_or_fetch("ns", ["k"], 120, lambda: ["bueno"])
        clock.advance(200)
        value, fresh = sc.get_or_fetch("ns", ["k"], 120, list)
        assert value == ["bueno"]
        assert fresh is False

    def test_empty_result_is_not_cached_as_fresh_but_skips_refetch_briefly(self, clock):
        calls = []

        def loader():
            calls.append(1)
            return []

        sc.get_or_fetch("ns", ["k"], 120, loader)
        sc.get_or_fetch("ns", ["k"], 120, loader)  # dentro de NEGATIVE_TTL: no reintenta
        assert len(calls) == 1

        clock.advance(sc.NEGATIVE_TTL + 1)
        sc.get_or_fetch("ns", ["k"], 120, loader)
        assert len(calls) == 2

    def test_dict_with_all_empty_values_counts_as_empty(self, clock):
        empty = {"normal": [], "restringido": [], "total": 0, "numeros": {}}
        sc.get_or_fetch("ns", ["k"], 120, lambda: {"normal": [1], "total": 1})
        clock.advance(200)
        value, _ = sc.get_or_fetch("ns", ["k"], 120, lambda: empty)
        assert value == {"normal": [1], "total": 1}

    def test_single_flight_for_concurrent_identical_requests(self):
        calls = []
        gate = threading.Event()

        def slow_loader():
            calls.append(1)
            gate.wait(timeout=2)
            return ["datos"]

        results = []

        def worker():
            results.append(sc.get_or_fetch("ns", ["k"], 120, slow_loader))

        threads = [threading.Thread(target=worker) for _ in range(5)]
        for t in threads:
            t.start()
        time.sleep(0.1)
        gate.set()
        for t in threads:
            t.join(timeout=3)

        assert len(calls) == 1
        assert len(results) == 5
        assert sum(1 for _, fresh in results if fresh) == 1

    def test_memory_is_bounded(self, clock):
        with patch.object(sc, "MAX_MEM_KEYS", 20):
            for i in range(60):
                sc.get_or_fetch("ns", [i], 120, lambda i=i: [i])
        assert len(sc._mem) <= 40  # fresh+stale por clave, con poda activa


class TestRedis:
    def test_value_is_written_to_redis(self, clock):
        client = MagicMock()
        client.get.return_value = None
        with patch("app.core.source_cache._get_client", return_value=client):
            sc.get_or_fetch("ns", ["k"], 120, lambda: ["x"])
        keys = [c.args[0] for c in client.setex.call_args_list]
        assert any(":fresh:" in k for k in keys)
        assert any(":stale:" in k for k in keys)

    def test_redis_hit_is_used_when_memory_is_empty(self, clock):
        client = MagicMock()
        client.get.return_value = '["desde_redis"]'
        with patch("app.core.source_cache._get_client", return_value=client):
            value, fresh = sc.get_or_fetch("ns", ["k"], 120, lambda: ["no_debe_llamarse"])
        assert value == ["desde_redis"]
        assert fresh is False

    def test_redis_failure_falls_back_to_memory_and_is_not_retried_immediately(self, clock):
        client = MagicMock()
        client.get.side_effect = Exception("redis down")
        client.setex.side_effect = Exception("redis down")
        with patch("app.core.source_cache._get_client", return_value=client):
            sc.get_or_fetch("ns", ["a"], 120, lambda: [1])
            sc.get_or_fetch("ns", ["b"], 120, lambda: [2])
            value, fresh = sc.get_or_fetch("ns", ["a"], 120, lambda: ["otra"])
        assert (value, fresh) == ([1], False)
        # Tras el primer fallo se deja de intentar Redis durante REDIS_RETRY_SECONDS.
        assert client.get.call_count == 1


class TestSourceCachedDecorator:
    def test_caches_by_arguments(self, clock):
        calls = []

        @sc.source_cached("deco", ttl=60)
        def fetch(year, extra=""):
            calls.append((year, extra))
            return [year]

        assert fetch(2026) == [2026]
        assert fetch(2026) == [2026]
        assert fetch(2025) == [2025]
        assert fetch(2026, extra="x") == [2026]
        assert calls == [(2026, ""), (2025, ""), (2026, "x")]

    def test_preserves_metadata(self):
        @sc.source_cached("deco", ttl=60)
        def my_fetch():
            """doc"""
            return [1]

        assert my_fetch.__name__ == "my_fetch"
        assert my_fetch.__doc__ == "doc"


class TestChangeTracking:
    def test_changed_until_marked_done(self, clock):
        data = [{"a": 1}]
        assert sc.changed("up", ["k"], data) is True
        sc.mark_done("up", ["k"], data)
        assert sc.changed("up", ["k"], data) is False
        assert sc.changed("up", ["k"], [{"a": 2}]) is True

    def test_not_marked_means_still_changed(self, clock):
        data = [1]
        sc.changed("up", ["k"], data)  # solo consultar no cuenta como persistido
        assert sc.changed("up", ["k"], data) is True
