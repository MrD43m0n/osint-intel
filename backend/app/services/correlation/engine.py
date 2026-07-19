from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from app.services.correlation.signals import SIGNAL_FUNCTIONS, text_hash


@dataclass
class CorrelationConfig:
    name: str = "default"
    signal_weights: dict[str, float] = field(default_factory=dict)
    signal_thresholds: dict[str, float] = field(default_factory=dict)
    combine_mode: str = "weighted_sum"
    default_max_minutes: int = 120
    default_max_km: float = 10.0
    default_min_similarity: float = 0.45
    default_dup_threshold: float = 0.85

    @classmethod
    def v1_style(cls) -> "CorrelationConfig":
        return cls(
            name="v1",
            signal_weights={
                "semantic": 0.35, "temporal": 0.15, "spatial": 0.20,
                "entities": 0.10, "narrative": 0.10, "source": 0.10,
            },
            signal_thresholds={
                "semantic": 0.78, "entity_overlap": 0.3, "source_match": 0.5,
                "temporal_minutes": 60, "distance_km": 10,
            },
            combine_mode="threshold_gated",
            default_max_minutes=60,
            default_max_km=10,
            default_min_similarity=0.45,
            default_dup_threshold=0.85,
        )

    @classmethod
    def v2_style(cls) -> "CorrelationConfig":
        return cls(
            name="v2",
            signal_weights={
                "semantic": 0.25, "temporal": 0.15, "spatial": 0.20,
                "entities": 0.10, "narrative": 0.10, "source": 0.05,
                "event_type": 0.05, "infrastructure": 0.05, "route": 0.05,
            },
            combine_mode="weighted_sum",
            default_max_minutes=120,
            default_max_km=10,
            default_min_similarity=0.45,
            default_dup_threshold=0.85,
        )


class CorrelationEngine:
    def __init__(self, config: CorrelationConfig):
        self.config = config

    def _compute_signals(self, event_a, event_b) -> dict[str, float]:
        signals = {}
        for name, func in SIGNAL_FUNCTIONS.items():
            if name not in self.config.signal_weights:
                continue
            if name == "temporal":
                signals[name] = func(event_a, event_b, self.config.default_max_minutes)
            elif name == "spatial":
                signals[name] = func(event_a, event_b, self.config.default_max_km)
            else:
                signals[name] = func(event_a, event_b)
        return signals

    def correlate_pair(self, event_a, event_b) -> tuple[float, dict[str, float]]:
        signals = self._compute_signals(event_a, event_b)
        weights = self.config.signal_weights
        thresholds = self.config.signal_thresholds

        if self.config.combine_mode == "threshold_gated":
            combined = 0.0
            for name, value in signals.items():
                if name == "semantic" and value >= thresholds.get("semantic", 0):
                    combined += value * weights.get(name, 0)
                elif name == "entities" and value >= thresholds.get("entity_overlap", 0):
                    combined += value * weights.get(name, 0)
                elif name == "source" and value >= thresholds.get("source_match", 0):
                    combined += value * weights.get(name, 0)
                elif name in ("temporal", "spatial", "narrative") and value > 0:
                    combined += value * weights.get(name, 0)
            return round(combined, 3), signals

        combined = sum(signals.get(k, 0.0) * weights.get(k, 0) for k in weights)
        return round(combined, 3), signals

    def cluster(self, events: list, min_similarity: Optional[float] = None) -> list[list]:
        threshold = min_similarity if min_similarity is not None else self.config.default_min_similarity
        adjacency = defaultdict(set)
        for i in range(len(events)):
            for j in range(i + 1, len(events)):
                score, _ = self.correlate_pair(events[i], events[j])
                if score >= threshold:
                    adjacency[i].add(j)
                    adjacency[j].add(i)

        visited = set()
        clusters = []
        for i in range(len(events)):
            if i in visited:
                continue
            cluster = []
            stack = [i]
            while stack:
                node = stack.pop()
                if node in visited:
                    continue
                visited.add(node)
                cluster.append(events[node])
                stack.extend(adjacency.get(node, set()) - visited)
            if len(cluster) > 1:
                clusters.append(cluster)
        return clusters

    def find_duplicates(self, events: list, threshold: Optional[float] = None) -> list[dict]:
        thr = threshold if threshold is not None else self.config.default_dup_threshold
        duplicates = []
        seen_hashes = {}

        for event in events:
            text = f"{getattr(event, 'title', '') or ''} {getattr(event, 'summary', '') or ''} {getattr(event, 'location', '') or ''}"
            h = text_hash(text)
            if h in seen_hashes:
                duplicates.append({
                    "source": seen_hashes[h], "target": event,
                    "method": "hash", "score": 1.0,
                })
            else:
                seen_hashes[h] = event

        for i in range(len(events)):
            for j in range(i + 1, len(events)):
                score, signals = self.correlate_pair(events[i], events[j])
                if score >= thr and signals.get("semantic", 0) > 0.8:
                    duplicates.append({
                        "source": events[i], "target": events[j],
                        "method": "semantic", "score": score, "signals": signals,
                    })

        return duplicates

    def detect_campaigns(self, events: list, time_window_minutes: int = 120) -> list[dict]:
        campaigns = []
        clusters = self.cluster(events)

        for cluster in clusters:
            if len(cluster) < 3:
                continue

            times = [e.created_at for e in cluster if getattr(e, "created_at", None)]
            if len(times) < 3:
                continue

            time_span = (max(times) - min(times)).total_seconds() / 60
            if time_span > time_window_minutes:
                continue

            sources = set()
            texts = []
            for e in cluster:
                src = getattr(e, "source", "") or ""
                if src:
                    sources.add(src.lower())
                texts.append(f"{getattr(e, 'title', '') or ''} {getattr(e, 'summary', '') or ''}".lower())

            similarity_scores = []
            for i in range(len(texts)):
                for j in range(i + 1, len(texts)):
                    tokens_i = set(texts[i].split())
                    tokens_j = set(texts[j].split())
                    if tokens_i and tokens_j:
                        inter = tokens_i & tokens_j
                        union = tokens_i | tokens_j
                        similarity_scores.append(len(inter) / len(union))

            avg_text_similarity = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0

            density = len(cluster) / max(time_span, 1)
            source_ratio = len(sources) / len(cluster) if cluster else 1

            coordinated_score = 0
            coordinated_score += min(density * 10, 30)
            coordinated_score += (1 - source_ratio) * 20
            coordinated_score += avg_text_similarity * 30
            coordinated_score += (1 if time_span < 30 else 0) * 20

            campaign_risk = "low"
            if coordinated_score > 60:
                campaign_risk = "high"
            elif coordinated_score > 35:
                campaign_risk = "medium"

            campaigns.append({
                "events": [str(e.id) for e in cluster if getattr(e, "id", None)] or cluster,
                "size": len(cluster),
                "time_span_minutes": round(time_span, 1),
                "source_count": len(sources),
                "source_ratio": round(source_ratio, 2),
                "avg_text_similarity": round(avg_text_similarity, 2),
                "coordinated_score": round(coordinated_score, 1),
                "campaign_risk": campaign_risk,
                "types": list(set(e.type for e in cluster if getattr(e, "type", None))),
                "locations": list(set(e.location for e in cluster if getattr(e, "location", None))),
            })

        return campaigns


v1_engine = CorrelationEngine(CorrelationConfig.v1_style())
v2_engine = CorrelationEngine(CorrelationConfig.v2_style())
