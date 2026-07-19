import json
import redis
from app.core.redis_config import REDIS_URL, REDIS_KEYS, TTL_EVENT_STATE, TTL_RISK_SCORE


class RedisCache:
    def __init__(self):
        self.client = redis.from_url(REDIS_URL, decode_responses=True)

    def _key(self, template: str, **kwargs) -> str:
        return template.format(**kwargs)

    def set_event_state(self, event_id: int, state: dict):
        key = self._key(REDIS_KEYS["event_state"], event_id=event_id)
        self.client.setex(key, TTL_EVENT_STATE, json.dumps(state, default=str))

    def get_event_state(self, event_id: int) -> dict | None:
        key = self._key(REDIS_KEYS["event_state"], event_id=event_id)
        data = self.client.get(key)
        return json.loads(data) if data else None

    def set_risk_score(self, event_id: int, score: float, level: str, signals: dict):
        key = self._key(REDIS_KEYS["risk_score"], event_id=event_id)
        payload = {"score": score, "level": level, "signals": signals}
        self.client.setex(key, TTL_RISK_SCORE, json.dumps(payload))

    def get_risk_score(self, event_id: int) -> dict | None:
        key = self._key(REDIS_KEYS["risk_score"], event_id=event_id)
        data = self.client.get(key)
        return json.loads(data) if data else None

    def push_alert(self, alert: dict):
        self.client.lpush(REDIS_KEYS["alert_queue"], json.dumps(alert, default=str))

    def pop_alerts(self, count: int = 10) -> list[dict]:
        raw = self.client.lrange(REDIS_KEYS["alert_queue"], 0, count - 1)
        if raw:
            self.client.ltrim(REDIS_KEYS["alert_queue"], count, -1)
        return [json.loads(r) for r in raw]

    def increment_metric(self, metric_name: str, value: int = 1):
        key = self._key(REDIS_KEYS["metrics"], metric_name=metric_name)
        self.client.incrby(key, value)

    def track_recent_event(self, event_id: int, event_type: str, location: str = None):
        self.client.lpush(REDIS_KEYS["recent_events"], json.dumps({
            "event_id": event_id,
            "type": event_type,
            "location": location,
        }))
        self.client.ltrim(REDIS_KEYS["recent_events"], 0, 999)

    def update_entity_graph(self, entity_type: str, entity_name: str, event_id: int):
        key = self._key(REDIS_KEYS["entity_graph"], entity_type=entity_type, entity_name=entity_name)
        self.client.sadd(key, str(event_id))

    def get_entity_events(self, entity_type: str, entity_name: str) -> set:
        key = self._key(REDIS_KEYS["entity_graph"], entity_type=entity_type, entity_name=entity_name)
        return self.client.smembers(key)


cache = RedisCache()
