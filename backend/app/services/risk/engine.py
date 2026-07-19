from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class RiskConfig:
    name: str = "default"
    signal_weights: dict[str, float] = field(default_factory=dict)
    severity_ranges: list[tuple[str, float, float]] = field(default_factory=list)
    scale_max: float = 1.0
    classify_fn: Optional[Callable[[float], str]] = None

    @classmethod
    def event_level(cls) -> "RiskConfig":
        return cls(
            name="event_level",
            signal_weights={},
            severity_ranges=[
                ("critico", 0.8, 1.0),
                ("alto", 0.6, 0.8),
                ("medio", 0.3, 0.6),
                ("bajo", 0.0, 0.3),
            ],
            scale_max=1.0,
        )

    @classmethod
    def incident_level(cls) -> "RiskConfig":
        return cls(
            name="incident_level",
            signal_weights={
                "signal_population_exposure": 0.14,
                "signal_critical_infrastructure": 0.13,
                "signal_route_disruption": 0.16,
                "signal_operational_impact": 0.12,
                "signal_confidence_score": 0.14,
                "signal_duplicate_probability": 0.07,
                "signal_misinformation_risk": 0.06,
                "signal_escalation_probability": 0.10,
                "signal_resource_distance": 0.04,
                "signal_response_time": 0.04,
            },
            severity_ranges=[
                ("critico", 90, 100),
                ("alto", 75, 89),
                ("medio", 50, 74),
                ("bajo", 25, 49),
                ("informativo", 0, 24),
            ],
            scale_max=100.0,
        )


class RiskEngine:
    def __init__(self, config: RiskConfig):
        self.config = config

    def classify(self, score: float) -> str:
        for level, lo, hi in self.config.severity_ranges:
            if lo <= score <= hi:
                return level
        return self.config.severity_ranges[-1][0] if self.config.severity_ranges else "unknown"

    def aggregate_weighted(self, signals: dict[str, float]) -> float:
        weights = self.config.signal_weights
        if not weights:
            total = sum(signals.values())
            count = len(signals)
            return (total / count) if count > 0 else 0.0
        raw = sum(signals.get(k, 0.0) * w for k, w in weights.items())
        return min(raw, self.config.scale_max)


event_engine = RiskEngine(RiskConfig.event_level())
incident_engine = RiskEngine(RiskConfig.incident_level())
