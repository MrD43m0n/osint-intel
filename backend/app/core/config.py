import logging
from pydantic_settings import BaseSettings
from typing import Optional

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    API_KEY: Optional[str] = None

    ENV: str = "development"
    DATABASE_URL: str
    KAFKA_BOOTSTRAP_SERVERS: str
    REDIS_URL: str

    NEWSAPI_API_KEY: str = ""
    GNEWS_API_KEY: str = ""

    SCRAPER_TIMEOUT: int = 15
    SCRAPER_MAX_ITEMS_PER_SITE: int = 5

    CONTENT_ENRICHMENT_ENABLED: bool = True
    CONTENT_ENRICHMENT_MAX_ITEMS: int = 15

    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    REFRESH_TOKEN_EXPIRATION_HOURS: int = 168
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8001"
    ADMIN_USERNAME: str = ""
    ADMIN_PASSWORD: str = ""

    SPACY_MODEL: str = "es_core_news_sm"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    RISK_THRESHOLD_LOW: float = 0.3
    RISK_THRESHOLD_MEDIUM: float = 0.6
    RISK_THRESHOLD_HIGH: float = 0.8

    SPIKE_WINDOW_HOURS: int = 1
    SPIKE_BASELINE_HOURS: int = 6
    SPIKE_THRESHOLD: float = 0.6

    EMBEDDING_SIMILARITY_THRESHOLD: float = 0.78

    INGESTION_INTERVAL_MINUTES: int = 15
    INGESTION_ENABLED: bool = True

    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    RATE_LIMIT_ENABLED: bool = True

    BACKUP_DIR: str = "/backups/postgres"
    BACKUP_RETENTION_DAYS: int = 30
    METRICS_RETENTION_REQUESTS: int = 1000

    UPLOAD_DIR: str = "/app/uploads"
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: str = "jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,ppt,pptx,txt,csv,mp4,mp3"

    # ─── Fase 1 (SACCOE) ───────────────────────────────────────────────────
    # Sirve /uploads como archivos estáticos sin autenticación. Mantener en
    # true solo si algo depende del montaje público (el frontend actual NO lo usa).
    UPLOADS_PUBLIC: bool = True

    # ─── Fase 2 (SACCOE): pipeline Kafka ───────────────────────────────────
    # Nivel mínimo de riesgo para crear alertas. "informativo" reproduce el
    # comportamiento actual (alertar todo). Valores: informativo|bajo|medio|alto|critico
    ALERT_MIN_RISK_LEVEL: str = "informativo"
    # Commit manual de offsets en los consumidores Kafka.
    KAFKA_MANUAL_COMMIT: bool = False

    # ─── Fase 3 (SACCOE): spaCy ───────────────────────────────────────────
    NLP_USE_SPACY: bool = False

    # ─── Fase 4 (SACCOE): puente external_events ───────────────────────────
    EXTERNAL_BRIDGE_ENABLED: bool = False
    EXTERNAL_BRIDGE_INTERVAL_MINUTES: int = 30
    EXTERNAL_BRIDGE_MAX_ROWS: int = 200
    EXTERNAL_BRIDGE_SINCE_HOURS: int = 48

    # ─── Fase 5 (SACCOE): geocercas ────────────────────────────────────────
    GEOFENCE_ALERTS_ENABLED: bool = False
    GEOFENCE_EVAL_EVENTS_ENABLED: bool = False

    # ─── Fase 6 (SACCOE): RAG / LLM ────────────────────────────────────────
    RAG_RECENT_EVENTS_LIMIT: int = 200
    # none | ollama | openai_compatible | anthropic
    LLM_PROVIDER: str = "none"
    LLM_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3.1"
    LLM_API_KEY: str = ""
    LLM_TIMEOUT_SECONDS: int = 20

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins

    def validate_production(self) -> None:
        if self.ENV != "production":
            return

        errors: list[str] = []

        if not self.JWT_SECRET:
            errors.append(
                "JWT_SECRET no está configurado. "
                "Genera uno con: python -c \"import secrets; print(secrets.token_hex(32))\""
            )

        if not self.CORS_ORIGINS or self.CORS_ORIGINS.strip() == "*":
            errors.append(
                "CORS_ORIGINS está en '*' en modo producción. "
                "Debes especificar orígenes concretos (ej: https://tudominio.com)."
            )

        if not self.ADMIN_USERNAME or not self.ADMIN_PASSWORD:
            errors.append(
                "ADMIN_USERNAME y ADMIN_PASSWORD deben estar configurados en producción."
            )

        if self.DATABASE_URL and "postgresql://" in self.DATABASE_URL:
            from urllib.parse import urlparse
            parsed = urlparse(self.DATABASE_URL)
            if parsed.password and parsed.password in ("osint", "postgres", "admin", "password", "changeme"):
                logger.warning(
                    "La contraseña de la base de datos parece ser un valor por defecto (%s). "
                    "Cámbiala en producción.", parsed.password
                )

        if errors:
            raise RuntimeError(
                "FATAL: Configuración de producción inválida:\n" +
                "\n".join(f"  - {e}" for e in errors)
            )


settings = Settings()

settings.validate_production()
