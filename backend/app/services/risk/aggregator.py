WEIGHTS_V1 = {
    "mentions": 0.10, "type": 0.15, "velocity": 0.10, "source": 0.10,
    "location": 0.05, "spike": 0.10, "sentiment": 0.10, "geo_risk": 0.10,
    "source_rep": 0.05, "temporal": 0.05, "entity_network": 0.10,
}

OPERATIONAL_COMPONENTS = {
    "threat": ["type", "geo_risk", "sentiment", "escalation_probability"],
    "vulnerability": ["critical_infrastructure", "route_disruption", "population_exposure"],
    "exposure": ["population_exposure", "resource_distance", "operational_impact"],
    "velocity": ["velocity", "spike", "escalation_probability"],
    "confidence": ["confidence_score", "source_rep", "misinformation_risk"],
}

COMPONENT_WEIGHTS = {
    "threat": 0.30,
    "vulnerability": 0.20,
    "exposure": 0.15,
    "velocity": 0.20,
    "confidence": 0.15,
}


def aggregate_v1(signals: dict) -> float:
    total = 0.0
    for name, weight in WEIGHTS_V1.items():
        total += signals.get(name, 0.0) * weight
    return round(total, 3)


def aggregate_operational(signals: dict) -> tuple[float, dict]:
    components = {}
    for comp_name, signal_names in OPERATIONAL_COMPONENTS.items():
        values = [signals.get(s, 0.0) for s in signal_names]
        components[comp_name] = sum(values) / len(values) if values else 0.0

    final_score = 0.0
    for comp_name, weight in COMPONENT_WEIGHTS.items():
        final_score += components.get(comp_name, 0.0) * weight

    return round(final_score, 3), components


def aggregate(signals: dict, use_operational: bool = True) -> float:
    if use_operational:
        score, _ = aggregate_operational(signals)
        return score
    return aggregate_v1(signals)


def get_components(signals: dict) -> dict:
    _, components = aggregate_operational(signals)
    return components
