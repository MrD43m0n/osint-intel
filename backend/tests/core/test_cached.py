import pytest
from unittest.mock import patch, MagicMock


class TestCachedDecorator:
    def test_cache_hit(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.return_value = '{"result": "cached_value"}'

        call_count = 0

        @cached(ttl=10)
        def my_func(arg):
            nonlocal call_count
            call_count += 1
            return {"result": "fresh_value", "arg": arg}

        with patch("app.core.cached._get_client", return_value=mock_client):
            result = my_func("test")

        assert result == {"result": "cached_value"}
        assert call_count == 0

    def test_cache_miss(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.return_value = None

        call_count = 0

        @cached(ttl=10)
        def my_func(arg):
            nonlocal call_count
            call_count += 1
            return {"result": "fresh_value", "arg": arg}

        with patch("app.core.cached._get_client", return_value=mock_client):
            result = my_func("test")

        assert result == {"result": "fresh_value", "arg": "test"}
        assert call_count == 1
        mock_client.setex.assert_called_once()

    def test_cache_redis_down(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.side_effect = Exception("Redis connection refused")

        call_count = 0

        @cached(ttl=10)
        def my_func(arg):
            nonlocal call_count
            call_count += 1
            return {"result": "ok", "arg": arg}

        with patch("app.core.cached._get_client", return_value=mock_client):
            result = my_func("test")

        assert result == {"result": "ok", "arg": "test"}
        assert call_count == 1

    def test_cache_key_differs_by_args(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.return_value = None

        calls = []

        @cached(ttl=10)
        def my_func(arg):
            calls.append(arg)
            return {"arg": arg}

        with patch("app.core.cached._get_client", return_value=mock_client):
            r1 = my_func("a")
            r2 = my_func("b")

        assert r1["arg"] == "a"
        assert r2["arg"] == "b"
        assert calls == ["a", "b"]
        assert mock_client.setex.call_count == 2

    def test_cache_setex_failure(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.return_value = None
        mock_client.setex.side_effect = Exception("Redis write error")

        @cached(ttl=10)
        def my_func():
            return {"status": "ok"}

        with patch("app.core.cached._get_client", return_value=mock_client):
            result = my_func()

        assert result == {"status": "ok"}

    def test_custom_key_prefix(self):
        from app.core.cached import cached

        mock_client = MagicMock()
        mock_client.get.return_value = None

        @cached(ttl=10, key_prefix="custom_prefix")
        def my_func():
            return {"result": 42}

        with patch("app.core.cached._get_client", return_value=mock_client) as mock_get:
            my_func()
            stored_key = mock_client.setex.call_args[0][0]
            assert stored_key.startswith("cache:custom_prefix:")

    def test_preserves_function_metadata(self):
        from app.core.cached import cached

        @cached(ttl=60)
        def my_test_func(a, b=2):
            """docstring"""
            return a + b

        assert my_test_func.__name__ == "my_test_func"
        assert my_test_func.__doc__ == "docstring"


class TestCachedWithDbSession:
    """PR-31: el decorador va encima de la función (no encima de @router.get) y debe
    ignorar la sesión `db` en la clave y serializar modelos Pydantic/fechas."""

    def test_db_session_not_in_key_and_key_stable(self):
        from app.core.cached import cached
        from datetime import datetime

        mock_client = MagicMock()
        mock_client.get.return_value = None

        @cached(ttl=10)
        def handler(db=None):
            return {"ts": datetime(2026, 1, 1)}

        with patch("app.core.cached._get_client", return_value=mock_client):
            handler(db=object())   # objeto no serializable como kwarg
            handler(db=object())   # otra sesión: misma clave

        keys = [c.args[0] for c in mock_client.setex.call_args_list]
        assert len(keys) == 2 and keys[0] == keys[1]

    def test_result_is_json_serializable_via_jsonable_encoder(self):
        import json
        from app.core.cached import cached
        from pydantic import BaseModel

        class Out(BaseModel):
            n: int

        mock_client = MagicMock()
        mock_client.get.return_value = None

        @cached(ttl=10)
        def handler():
            return Out(n=3)

        with patch("app.core.cached._get_client", return_value=mock_client):
            assert handler() == Out(n=3)

        payload = mock_client.setex.call_args.args[2]
        assert json.loads(payload) == {"n": 3}
