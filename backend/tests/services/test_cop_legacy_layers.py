"""PR-15: capas del COP sembradas con valores que no se podían dibujar."""
from app.models.cop import OperationalLayer
from app.services import cop_service


def _layer(**kw):
    base = dict(name="x", category="c", icon="i", enabled_by_default=True, order=1, style_config={})
    base.update(kw)
    return OperationalLayer(**base)


def test_legacy_values_are_fixed(db_session):
    db_session.add_all([
        _layer(id="vias_sutran", source_endpoint="/api/sutran/alertas", render_type="polyline"),
        _layer(id="noticias", source_endpoint="/api/noticias", render_type="marker"),
    ])
    db_session.flush()

    cop_service._fix_legacy_layer_defaults(db_session)

    sutran = db_session.get(OperationalLayer, "vias_sutran")
    assert sutran.render_type == "circle_marker"
    assert db_session.get(OperationalLayer, "noticias").source_endpoint is None


def test_operator_customizations_are_kept(db_session):
    db_session.add(_layer(id="vias_sutran", source_endpoint="/api/sutran/alertas", render_type="heatmap"))
    db_session.flush()

    cop_service._fix_legacy_layer_defaults(db_session)

    assert db_session.get(OperationalLayer, "vias_sutran").render_type == "heatmap"
