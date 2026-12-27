"""Módulo «Indicadores del estudio» (tesis): rutas bajo /study.

Etapa 1: solo la bandera y el estado. El resto de rutas (catálogo, sesiones, resultados) se
agregan en las etapas siguientes dentro de `register_study_routes`, detrás de `enabled`.

Con STUDY_MODULE_ENABLED=false el módulo queda apagado: solo responde /study/status
(con enabled=false) para que el frontend oculte su menú.
"""
from fastapi import APIRouter, Depends, FastAPI

from app.core.auth import get_current_user

STUDY_MODULE_VERSION = "1.0.0"


def register_study_routes(app: FastAPI, enabled: bool) -> None:
    """Registra las rutas del módulo en `app`. Con enabled=False solo se registra el estado."""
    router = APIRouter(
        prefix="/study",
        tags=["Indicadores del estudio"],
        dependencies=[Depends(get_current_user)],
    )

    @router.get("/status", summary="Estado del módulo de indicadores del estudio")
    def study_status() -> dict:
        return {"enabled": enabled, "version": STUDY_MODULE_VERSION}

    app.include_router(router)

    if not enabled:
        return

    from app.routes.study_catalog import router as catalog_router
    from app.routes.study_sessions import router as sessions_router

    app.include_router(catalog_router)
    from app.routes.study_results import router as results_router

    app.include_router(sessions_router)
    app.include_router(results_router)

    # Capa más interna (append, no add_middleware): ve las respuestas sin comprimir y deja que las demás
    # (CORS, límites, cabeceras) sigan aplicándose a lo que responde.
    from starlette.middleware import Middleware

    from app.services.study_capture import StudyMiddleware

    app.user_middleware.append(Middleware(StudyMiddleware))
