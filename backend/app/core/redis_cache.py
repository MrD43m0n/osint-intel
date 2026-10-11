import json
import logging
import redis
from app.core.redis_config import REDIS_URL, REDIS_KEYS, TTL_EVENT_STATE, TTL_RISK_SCORE

logger = logging.getLogger(__name__)


class RedisCache:
    def __init__(self):
        try:
            self.client = redis.from_url(
                REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )
            self._available = True
        except Exception as e:
            logger.error("Redis connection failed: %s", e)
            self._available = False
            self.client = None

    def _key(self, template: str, **kwargs) -> str:
        return template.format(**kwargs)

    def set_event_state(self, event_id: int, state: dict):
        if not self._available:
            return
        try:
            key = self._key(REDIS_KEYS["event_state"], event_id=event_id)
            self.client.setex(key, TTL_EVENT_STATE, json.dumps(state, default=str))
        except Exception as e:
            logger.warning("Redis set_event_state failed: %s", e)

    def get_event_state(self, event_id: int) -> dict | None:
        if not self._available:
            return None
        try:
            key = self._key(REDIS_KEYS["event_state"], event_id=event_id)
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.warning("Redis get_event_state failed: %s", e)
            return None

    def set_risk_score(self, event_id: int, score: float, level: str, signals: dict):
        if not self._available:
            return
        try:
            key = self._key(REDIS_KEYS["risk_score"], event_id=event_id)
            payload = {"score": score, "level": level, "signals": signals}
            self.client.setex(key, TTL_RISK_SCORE, json.dumps(payload))
        except Exception as e:
            logger.warning("Redis set_risk_score failed: %s", e)

    def get_risk_score(self, event_id: int) -> dict | None:
        if not self._available:
            return None
        try:
            key = self._key(REDIS_KEYS["risk_score"], event_id=event_id)
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.warning("Redis get_risk_score failed: %s", e)
            return None

    def push_alert(self, alert: dict):
        if not self._available:
            return
        try:
            self.client.lpush(REDIS_KEYS["alert_queue"], json.dumps(alert, default=str))
        except Exception as e:
            logger.warning("Redis push_alert failed: %s", e)

    def pop_alerts(self, count: int = 10) -> list[dict]:
        if not self._available:
            return []
        try:
            raw = self.client.lrange(REDIS_KEYS["alert_queue"], 0, count - 1)
            if raw:
                self.client.ltrim(REDIS_KEYS["alert_queue"], count, -1)
            return [json.loads(r) for r in raw]
        except Exception as e:
            logger.warning("Redis pop_alerts failed: %s", e)
            return []

    def increment_metric(self, metric_name: str, value: int = 1):
        if not self._available:
            return
        try:
            key = self._key(REDIS_KEYS["metrics"], metric_name=metric_name)
            self.client.incrby(key, value)
        except Exception as e:
            logger.warning("Redis increment_metric failed: %s", e)

    def track_recent_event(self, event_id: int, event_type: str, location: str = None):
        if not self._available:
            return
        try:
            self.client.lpush(REDIS_KEYS["recent_events"], json.dumps({
                "event_id": event_id,
                "type": event_type,
                "location": location,
            }))
            self.client.ltrim(REDIS_KEYS["recent_events"], 0, 999)
        except Exception as e:
            logger.warning("Redis track_recent_event failed: %s", e)

    def update_entity_graph(self, entity_type: str, entity_name: str, event_id: int):
        if not self._available:
            return
        try:
            key = self._key(REDIS_KEYS["entity_graph"], entity_type=entity_type, entity_name=entity_name)
            self.client.sadd(key, str(event_id))
        except Exception as e:
            logger.warning("Redis update_entity_graph failed: %s", e)

    def get_entity_events(self, entity_type: str, entity_name: str) -> set:
        if not self._available:
            return set()
        try:
            key = self._key(REDIS_KEYS["entity_graph"], entity_type=entity_type, entity_name=entity_name)
            return self.client.smembers(key)
        except Exception as e:
            logger.warning("Redis get_entity_events failed: %s", e)
            return set()

    def get_json(self, key: str):
        if not self._available:
            return None
        try:
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.warning("Redis get_json failed for %s: %s", key, e)
            return None

    def set_json(self, key: str, value, ttl: int = 300):
        if not self._available:
            return
        try:
            self.client.setex(key, ttl, json.dumps(value, default=str))
        except Exception as e:
            logger.warning("Redis set_json failed for %s: %s", key, e)

    def cached_json(self, key: str, ttl: int, producer, force: bool = False):
        """Return cached JSON, else build it via producer() and store it.

        Uses a lock so concurrent misses don't all hit the slow upstream.
        """
        if not force:
            hit = self.get_json(key)
            if hit is not None:
                return hit, True

        lock_key = f"{key}:lock"
        lock_acquired = False
        if self._available:
            try:
                lock_acquired = self.client.set(lock_key, "1", nx=True, ex=60) is True
            except Exception as e:
                logger.warning("Redis lock failed for %s: %s", key, e)

        if not lock_acquired:
            hit = self.get_json(key)
            if hit is not None:
                return hit, True

        value = producer()
        self.set_json(key, value, ttl)
        if lock_acquired and self._available:
            try:
                self.client.delete(lock_key)
            except Exception:
                pass
        return value, False


cache = RedisCache()
