import pytest
from unittest.mock import patch, MagicMock
import time


class TestInMemoryRateLimiter:
    def test_allows_within_limit(self):
        from app.core.rate_limiter import InMemoryRateLimiter
        limiter = InMemoryRateLimiter()
        assert limiter.check("test:key", 5, 10) is True

    def test_blocks_exceeding_limit(self):
        from app.core.rate_limiter import InMemoryRateLimiter
        limiter = InMemoryRateLimiter()
        key = "test:burst"
        for _ in range(5):
            limiter.check(key, 5, 10)
        assert limiter.check(key, 5, 10) is False

    def test_expires_after_window(self):
        from app.core.rate_limiter import InMemoryRateLimiter
        limiter = InMemoryRateLimiter()
        key = "test:expire"

        with patch.object(time, "time", return_value=1000.0):
            for _ in range(5):
                limiter.check(key, 5, 10)

        with patch.object(time, "time", return_value=1011.0):
            assert limiter.check(key, 5, 10) is True

    def test_get_remaining(self):
        from app.core.rate_limiter import InMemoryRateLimiter
        limiter = InMemoryRateLimiter()
        key = "test:remaining"
        assert limiter.get_remaining(key, 10, 60) == 10
        limiter.check(key, 10, 60)
        assert limiter.get_remaining(key, 10, 60) == 9

    def test_multiple_keys_independent(self):
        from app.core.rate_limiter import InMemoryRateLimiter
        limiter = InMemoryRateLimiter()
        for _ in range(3):
            limiter.check("key_a", 3, 10)
        assert limiter.check("key_a", 3, 10) is False
        assert limiter.check("key_b", 3, 10) is True


class TestRedisRateLimiter:
    def test_check_allows_within_limit(self):
        from app.core.rate_limiter import RedisRateLimiter

        mock_client = MagicMock()
        mock_client.incr.return_value = 1
        mock_client.ping.return_value = True

        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=mock_client):
            assert limiter.check("test:redis", 10, 60) is True

    def test_check_blocks_over_limit(self):
        from app.core.rate_limiter import RedisRateLimiter

        mock_client = MagicMock()
        mock_client.incr.return_value = 11
        mock_client.ping.return_value = True

        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=mock_client):
            assert limiter.check("test:over", 10, 60) is False

    def test_check_returns_true_on_redis_error(self):
        from app.core.rate_limiter import RedisRateLimiter

        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=None):
            assert limiter.check("test:err", 10, 60) is True

    def test_get_remaining(self):
        from app.core.rate_limiter import RedisRateLimiter

        mock_client = MagicMock()
        mock_client.get.return_value = "3"
        mock_client.ping.return_value = True

        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=mock_client):
            remaining = limiter.get_remaining("test:rem", 10, 60)
            assert remaining == 7

    def test_get_remaining_no_key(self):
        from app.core.rate_limiter import RedisRateLimiter

        mock_client = MagicMock()
        mock_client.get.return_value = None
        mock_client.ping.return_value = True

        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=mock_client):
            remaining = limiter.get_remaining("test:nokey", 10, 60)
            assert remaining == 10

    def test_get_remaining_redis_error(self):
        from app.core.rate_limiter import RedisRateLimiter

        limiter = RedisRateLimiter()
        # Clave propia: el respaldo en memoria es compartido entre tests.
        with patch.object(limiter, "_get_client", return_value=None):
            remaining = limiter.get_remaining("test:err-remaining-unico", 10, 60)
            assert remaining == 10


class TestLoginLockoutWindow:
    """PR-56: el bloqueo dura una ventana desde el primer fallo, no hasta el final de un bloque fijo."""

    def test_redis_failure_window_starts_at_first_failure(self):
        from app.core.rate_limiter import RedisRateLimiter

        client = MagicMock()
        client.incr.side_effect = [1, 2]
        limiter = RedisRateLimiter()
        with patch.object(limiter, "_get_client", return_value=client):
            limiter.record_failure("login_failed:u:ip", 900)
            limiter.record_failure("login_failed:u:ip", 900)
        client.expire.assert_called_once_with("rlf:login_failed:u:ip", 900)

    def test_lockout_is_not_released_by_clock_bucket(self):
        from app.core import rate_limiter as rl

        clock = {"t": 1_000_000.0}
        with patch.object(rl.time, "time", lambda: clock["t"]), \
             patch.object(rl.rate_limiter, "_get_client", return_value=None):
            rl.rate_limiter.reset_failures("lf-test")
            for _ in range(3):
                rl.rate_limiter.record_failure("lf-test", 900)
            # Antes: el bloque fijo de 15 min se reiniciaba al cambiar de bloque y el bloqueo desaparecía.
            clock["t"] += 899
            assert rl.rate_limiter.failures_in_window("lf-test", 900) == 3
            clock["t"] += 2
            assert rl.rate_limiter.failures_in_window("lf-test", 900) == 0
            rl.rate_limiter.reset_failures("lf-test")
