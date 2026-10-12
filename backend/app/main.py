import os
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from jose import JWTError
from app.core.database import Base, engine
from app.core.config import settings
from app.core.logging_config import setup_logging, get_logger, request_id_var

setup_logging(settings.ENV)
logger = get_logger(__name__)

from app.models import raw_item, event, alert, user, audit_log, cop, sitrep  # noqa: F401, E402

from app.routes import raw_items, health, nlp, events, alerts, kpis, activity, event_types, sources, entities, auth, users, audit, datacrim, bomberos, sutran, sismos, cnat, noticias, militares, dashboard, mapa, cop as cop_router, sitrep as sitrep_router, c2_enhanced, ml, files, admin, ai, tiles  # noqa: E402
from app.services.websocket_manager import ws_manager  # noqa: E402
from app.core.auth import decode_token  # noqa: E402
from app.core.ws_auth import authenticate_ws  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    except Exception:
        pass

    from sqlalchemy.orm import Session
    from app.core.database import SessionLocal
    from app.core.auth import hash_password
    from app.models.user import User

    if settings.ADMIN_USERNAME and settings.ADMIN_PASSWORD:
        db: Session = SessionLocal()
        try:
            admin = db.query(User).filter(User.username == settings.ADMIN_USERNAME).first()
            if not admin:
                admin = User(
                    username=settings.ADMIN_USERNAME,
                    email=f"{settings.ADMIN_USERNAME}@osint.local",
                    hashed_password=hash_password(settings.ADMIN_PASSWORD),
                    role="admin",
                )
                db.add(admin)
                db.commit()
                logger.info("Admin user '%s' created", settings.ADMIN_USERNAME)
            else:
                from app.core.auth import verify_password
                if not verify_password(settings.ADMIN_PASSWORD, admin.hashed_password):
                    admin.hashed_password = hash_password(settings.ADMIN_PASSWORD)
                    db.commit()
                    logger.info("Admin password updated from .env")
        except Exception as e:
            logger.warning("Admin seed skipped: %s", e)
        finally:
            db.close()

    try:
        from app.services.streaming.pipeline import start_pipeline
        start_pipeline()
        logger.info("Streaming pipeline started")
    except Exception as e:
        logger.warning("Streaming pipeline not started: %s", e)

    scheduler = None
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from app.services.ingestion_service import ingest_real_to_kafka

        if settings.INGESTION_ENABLED or settings.EXTERNAL_BRIDGE_ENABLED:
            scheduler = BackgroundScheduler()

        if settings.INGESTION_ENABLED:
            scheduler.add_job(
                ingest_real_to_kafka,
                "interval",
                minutes=settings.INGESTION_INTERVAL_MINUTES,
                id="real_ingestion",
                replace_existing=True,
            )
            logger.info("Auto-ingestion scheduled every %s minutes", settings.INGESTION_INTERVAL_MINUTES)
        else:
            logger.info("Auto-ingestion disabled via INGESTION_ENABLED=False")

        if settings.EXTERNAL_BRIDGE_ENABLED:
            from app.services.external_bridge_service import run_bridge_cycle

            scheduler.add_job(
                run_bridge_cycle,
                "interval",
                minutes=settings.EXTERNAL_BRIDGE_INTERVAL_MINUTES,
                id="external_bridge",
                replace_existing=True,
            )
            logger.info(
                "External bridge scheduled every %s minutes",
                settings.EXTERNAL_BRIDGE_INTERVAL_MINUTES,
            )
        else:
            logger.info("External bridge disabled via EXTERNAL_BRIDGE_ENABLED=False")

        if scheduler is not None:
            scheduler.start()
    except Exception as e:
        logger.warning("Scheduler not started: %s", e)

    yield

    if scheduler:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler shut down")

    from app.core.kafka_producer import flush_producer
    flush_producer()
    logger.info("Producer flushed")


app = FastAPI(title="OSINT INTEL API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

from app.core.rate_limiter import rate_limit_middleware  # noqa: E402
app.middleware("http")(rate_limit_middleware)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    correlation_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_var.set(correlation_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = correlation_id
        return response
    finally:
        request_id_var.reset(token)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path.startswith(("/health", "/metrics")):
        return await call_next(request)
    start = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start) * 1000
    from app.core.metrics import metrics
    metrics.record_request(request.method, request.url.path, response.status_code, duration_ms)
    return response


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "0"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' ws: wss:"
    return response


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    user = await authenticate_ws(websocket)
    if user is None:
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


app.include_router(auth.router)
app.include_router(health.router)
app.include_router(raw_items.router)
app.include_router(nlp.router)
app.include_router(events.router)
app.include_router(tiles.router)
app.include_router(alerts.router)
app.include_router(kpis.router)
app.include_router(activity.router)
app.include_router(event_types.router)
app.include_router(sources.router)
app.include_router(entities.router)
app.include_router(users.router)
app.include_router(audit.router)
app.include_router(datacrim.router)
app.include_router(bomberos.router)
app.include_router(sutran.router)
app.include_router(sismos.router)
app.include_router(cnat.router)
app.include_router(noticias.router)
app.include_router(militares.router)
app.include_router(dashboard.router)
app.include_router(mapa.router)
app.include_router(cop_router.router)
app.include_router(sitrep_router.router)
app.include_router(c2_enhanced.router)
app.include_router(ml.router)
app.include_router(files.router)
app.include_router(admin.router)
app.include_router(ai.router)

upload_dir = os.path.abspath(settings.UPLOAD_DIR)
if settings.UPLOADS_PUBLIC and os.path.isdir(upload_dir):
    app.mount("/uploads", StaticFiles(directory=upload_dir), name="uploads")
    logger.warning("UPLOADS_PUBLIC=true: /uploads se sirve sin autenticación. Use la descarga autenticada /api/files/{id}/download.")
elif not settings.UPLOADS_PUBLIC:
    logger.info("UPLOADS_PUBLIC=false: /uploads no se sirve como estático; use /api/files/{id}/download.")
else:
    logger.warning("Upload directory '%s' does not exist. Static file serving for uploads disabled.", upload_dir)


@app.websocket("/c2/ws")
async def cop_websocket_endpoint(websocket: WebSocket):
    user = await authenticate_ws(websocket)
    if user is None:
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
