import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_user, require_write_role
from app.models.user import User
from app.services.sitrep_service import generate_sitrep
from app.models.sitrep import (
    Source, SourceReliability, Watchlist, AlertRule, OperatorAction, SituationReport,
)
from app.schemas.sitrep import (
    SourceCreate, SourceOut, SourceReliabilityCreate, SourceReliabilityOut,
    WatchlistCreate, WatchlistOut, AlertRuleCreate, AlertRuleOut,
    OperatorActionCreate, OperatorActionOut, SitrepCreate, SitrepOut,
)

logger = logging.getLogger(__name__)

# PR-02/PR-07: autenticación obligatoria; las escrituras exigen rol analyst.
router = APIRouter(
    prefix="/sitrep",
    tags=["Situation Report"],
    dependencies=[Depends(require_write_role("analyst"))],
)

@router.get(
    "/reports",
    response_model=list[SitrepOut],
    summary="Listar los reportes de situación (SITREP) generados",
    description="""Lista los Situation Reports (SITREP) ya generados, ordenados del más reciente
al más antiguo, filtrables opcionalmente por tipo de reporte.

Este router no exige autenticación en general (solo el endpoint `/generate` la requiere).""",
)
def list_reports(
    report_type: Optional[str] = Query(None, description="Filtra por tipo de reporte exacto"),
    limit: int = Query(20, le=100, description="Cantidad máxima de reportes a devolver (máx. 100)"),
    db: Session = Depends(get_db),
):
    query = db.query(SituationReport)
    if report_type:
        query = query.filter(SituationReport.report_type == report_type)
    return query.order_by(SituationReport.created_at.desc()).limit(limit).all()

@router.get(
    "/reports/{report_id}",
    response_model=SitrepOut,
    summary="Obtener un SITREP por id",
    description="Devuelve el detalle de un Situation Report puntual.",
    responses={404: {"description": "No existe un reporte con ese id"}},
)
def get_report(report_id: str, db: Session = Depends(get_db)):
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    return report

@router.post(
    "/reports",
    response_model=SitrepOut,
    summary="Generar un SITREP (flujo básico)",
    description="""Genera un nuevo Situation Report a partir de un incidente y/o una lista de
eventos (`app.services.sitrep_service.generate_sitrep`). Para el flujo de generación más
completo (por alcance/región/tipo de amenaza), ver `POST /sitrep/generate`.""",
)
def create_report(data: SitrepCreate, db: Session = Depends(get_db)):
    report = generate_sitrep(db, incident_id=data.incident_id, event_ids=data.event_ids,
                             scope=data.scope, operator_id=data.operator_id)
    return report

@router.get(
    "/reports/{report_id}/text",
    summary="Obtener el texto plano de un SITREP",
    description="Devuelve la versión en texto plano (`report.to_text()`) de un Situation Report.",
    responses={404: {"description": "No existe un reporte con ese id"}},
)
def get_report_text(report_id: str, db: Session = Depends(get_db)):
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    return {"text": report.to_text(), "id": report.id, "title": report.title}

@router.get(
    "/reports/{report_id}/pdf",
    summary="Descargar un SITREP como archivo de texto adjunto",
    description="""Genera y devuelve el contenido del Situation Report como un archivo de texto
plano descargable (`Content-Disposition: attachment`), vía
`app.services.sitrep_enhanced.generate_pdf_text`. Pese al nombre del endpoint, el contenido real
es texto plano (`text/plain`), no un PDF binario.""",
    responses={404: {"description": "No existe un reporte con ese id"}},
)
def get_report_pdf(report_id: str, db: Session = Depends(get_db)):
    from fastapi.responses import PlainTextResponse
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    from app.services.sitrep_enhanced import generate_pdf_text
    text = generate_pdf_text(report)
    return PlainTextResponse(
        content=text,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="sitrep_{report.id}.txt"',
        },
    )

@router.post(
    "/generate",
    response_model=SitrepOut,
    summary="Generar un SITREP (flujo completo, por alcance/región/amenaza)",
    description="""Genera un Situation Report usando el generador de texto enriquecido
(`app.services.sitrep_enhanced.generate_sitrep_text`), con alcance configurable: general,
críticos, por región, por tipo de amenaza, o últimas 24h (`scope="24h"` se trata internamente
como `"general"`). Registra al usuario autenticado como operador que generó el reporte.

A diferencia del resto de este router, este endpoint sí requiere estar autenticado.""",
    responses={401: {"description": "No autenticado"}},
)
def generate_sitrep_enhanced(
    scope: str = Query("general", pattern="^(general|criticos|region|threat|24h)$", description='Alcance del reporte: "general", "criticos", "region", "threat" o "24h" (equivalente a "general")'),
    region: Optional[str] = Query(None, description='Región a usar cuando scope="region"'),
    threat_type: Optional[str] = Query(None, description='Tipo de amenaza a usar cuando scope="threat"'),
    incident_id: Optional[str] = Query(None, description="Incidente puntual a incluir en el reporte, si aplica"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.sitrep_enhanced import generate_sitrep_text
    if scope == "24h":
        scope_use = "general"
    else:
        scope_use = scope
    report = generate_sitrep_text(
        db, scope=scope_use,
        incident_id=incident_id,
        region=region,
        threat_type=threat_type,
        operator_id=current_user.username,
    )
    return report

# -- Sources --
@router.get(
    "/sources",
    response_model=list[SourceOut],
    summary="Listar fuentes de información registradas",
    description="Lista las fuentes de información (hasta 200) usadas para alimentar SITREP/COP, ordenadas por nombre.",
)
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).order_by(Source.name).limit(200).all()

@router.post(
    "/sources",
    response_model=SourceOut,
    summary="Registrar una fuente de información",
    description="Crea una nueva fuente de información.",
)
def create_source(data: SourceCreate, db: Session = Depends(get_db)):
    source = Source(**data.model_dump())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source

# -- Source Reliability --
@router.get(
    "/reliability",
    response_model=list[SourceReliabilityOut],
    summary="Listar evaluaciones de confiabilidad de fuentes",
    description="Lista las evaluaciones de confiabilidad registradas (hasta 100), de la más reciente a la más antigua.",
)
def list_reliability(db: Session = Depends(get_db)):
    return db.query(SourceReliability).order_by(SourceReliability.created_at.desc()).limit(100).all()

@router.post(
    "/reliability",
    response_model=SourceReliabilityOut,
    summary="Registrar una evaluación de confiabilidad de fuente",
    description="Crea una nueva evaluación de confiabilidad para una fuente.",
)
def create_reliability(data: SourceReliabilityCreate, db: Session = Depends(get_db)):
    entry = SourceReliability(**data.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

# -- Watchlists --
@router.get(
    "/watchlists",
    response_model=list[WatchlistOut],
    summary="Listar watchlists",
    description="Lista las watchlists (hasta 200) ordenadas por nombre.",
)
def list_watchlists(db: Session = Depends(get_db)):
    return db.query(Watchlist).order_by(Watchlist.name).limit(200).all()

@router.post(
    "/watchlists",
    response_model=WatchlistOut,
    summary="Crear una watchlist",
    description="Crea una nueva watchlist.",
)
def create_watchlist(data: WatchlistCreate, db: Session = Depends(get_db)):
    wl = Watchlist(**data.model_dump())
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return wl

@router.delete(
    "/watchlists/{watchlist_id}",
    summary="Eliminar una watchlist",
    description="Elimina permanentemente una watchlist.",
    responses={404: {"description": "No existe una watchlist con ese id"}},
)
def delete_watchlist(watchlist_id: str, db: Session = Depends(get_db)):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id).first()
    if not wl:
        raise HTTPException(404, "Watchlist no encontrada")
    db.delete(wl)
    db.commit()
    return {"ok": True}

# -- Alert Rules --
@router.get(
    "/alert-rules",
    response_model=list[AlertRuleOut],
    summary="Listar reglas de alerta",
    description="Lista las reglas de alerta (hasta 200) ordenadas por nombre.",
)
def list_alert_rules(db: Session = Depends(get_db)):
    return db.query(AlertRule).order_by(AlertRule.name).limit(200).all()

@router.post(
    "/alert-rules",
    response_model=AlertRuleOut,
    summary="Crear una regla de alerta",
    description="Crea una nueva regla de alerta.",
)
def create_alert_rule(data: AlertRuleCreate, db: Session = Depends(get_db)):
    rule = AlertRule(**data.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule

@router.patch(
    "/alert-rules/{rule_id}/toggle",
    summary="Activar/desactivar una regla de alerta",
    description="Invierte el estado `is_active` de una regla de alerta existente.",
    responses={404: {"description": "No existe una regla con ese id"}},
)
def toggle_alert_rule(rule_id: str, db: Session = Depends(get_db)):
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(404, "Regla no encontrada")
    rule.is_active = not rule.is_active
    db.commit()
    return {"id": rule.id, "is_active": rule.is_active}

# -- Operator Actions --
@router.get(
    "/actions",
    response_model=list[OperatorActionOut],
    summary="Listar acciones de operador registradas",
    description="""Lista las acciones tomadas por operadores, de la más reciente a la más
antigua, filtrables opcionalmente por incidente.""",
)
def list_actions(
    incident_id: Optional[str] = Query(None, description="Si se indica, limita las acciones a ese incidente"),
    limit: int = Query(50, le=200, description="Cantidad máxima de acciones a devolver (máx. 200)"),
    db: Session = Depends(get_db),
):
    query = db.query(OperatorAction)
    if incident_id:
        query = query.filter(OperatorAction.incident_id == incident_id)
    return query.order_by(OperatorAction.created_at.desc()).limit(limit).all()

@router.post(
    "/actions",
    response_model=OperatorActionOut,
    summary="Registrar una acción de operador",
    description="Registra una nueva acción tomada por un operador (p. ej. sobre un incidente).",
)
def create_action(data: OperatorActionCreate, db: Session = Depends(get_db)):
    action = OperatorAction(**data.model_dump())
    db.add(action)
    db.commit()
    db.refresh(action)
    return action
