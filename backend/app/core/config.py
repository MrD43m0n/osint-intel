import logging
from pydantic import field_validator
from pydantic_settings import BaseSettings
from typing import Optional

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    API_KEY: Optional[str] = None

    # Fail-closed (PR-72): sin ENV explicito se valida como produccion.
    # Desarrollo lo fija backend/.env (ENV=development) y los tests lo fijan a testing.
    ENV: str = "production"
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
    # PR-51: el registro público está desactivado. Las cuentas las crea un administrador (POST /users).
    PUBLIC_REGISTRATION_ENABLED: bool = False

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

    # Módulo «Indicadores del estudio» (tesis). Apagado por defecto: si es false no se registran sus rutas.
    STUDY_MODULE_ENABLED: bool = False

    # Procesos (PR-32). Por defecto todo corre en la API, como antes. En compose la API no ejecuta
    # el pipeline ni el scheduler; los corre el servicio worker (app/worker.py).
    RUN_BACKGROUND_JOBS: bool = True
    # Eventos WebSocket entre procesos por Redis pub/sub: el worker publica y la API difunde.
    WS_RELAY_PUBLISH: bool = False
    WS_RELAY_SUBSCRIBE: bool = False
    WS_RELAY_CHANNEL: str = "osint:ws-events"

    # Retención de datos personales (PR-43). Desactivada por defecto: no borra nada hasta activarla.
    RETENTION_ENABLED: bool = False
    RETENTION_INTERVAL_HOURS: int = 24
    AUDIT_LOG_RETENTION_DAYS: int = 365
    RAW_ITEMS_RETENTION_DAYS: int = 90

    BACKUP_DIR: str = "/backups/postgres"
    BACKUP_RETENTION_DAYS: int = 30
    METRICS_RETENTION_REQUESTS: int = 1000

    UPLOAD_DIR: str = "/app/uploads"
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: str = "jpg,jpeg,png,gif,webp,pdf,doc,docx,xls,xlsx,ppt,pptx,txt,csv,mp4,mp3"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins

    @field_validator("ENV", mode="before")
    @classmethod
    def _normalize_env(cls, value: str) -> str:
        """PR-27: "Production", " prod " y similares contaban como no-producción y saltaban las
        validaciones. Se normaliza antes de cualquier comparación."""
        normalized = str(value or "").strip().lower()
        if normalized in ("prod", "production"):
            return "production"
        # PR-84: "" cuenta como producción (fail closed), igual que una variable ausente.
        return normalized or "production"

    def validate_production(self) -> None:
        # Solo los entornos de desarrollo y pruebas se saltan; cualquier otro valor se valida (fail closed).
        if self.ENV in ("development", "dev", "local", "test", "testing"):
            return

        errors: list[str] = []

        if not self.JWT_SECRET:
            errors.append(
                "JWT_SECRET no está configurado. "
                "Genera uno con: python -c \"import secrets; print(secrets.token_hex(32))\""
            )

        origins = [o.strip() for o in (self.CORS_ORIGINS or "").split(",") if o.strip()]
        if not origins or "*" in origins:
            errors.append(
                "CORS_ORIGINS está en '*' en modo producción. "
                "Debes especificar orígenes concretos (ej: https://tudominio.com)."
            )

        if not self.ADMIN_USERNAME or not self.ADMIN_PASSWORD:
            errors.append(
                "ADMIN_USERNAME y ADMIN_PASSWORD deben estar configurados en producción."
            )

        # No se registra nunca el valor de la contraseña: solo que es un valor conocido.
        weak_passwords = ("osint", "postgres", "admin", "password", "changeme", "123456", "12345678", "qwerty", "admin123", "secret")
        if self.DATABASE_URL and "postgresql" in self.DATABASE_URL:
            from urllib.parse import urlparse
            parsed = urlparse(self.DATABASE_URL)
            if parsed.password and parsed.password in weak_passwords:
                errors.append(
                    "La contraseña de la base de datos es un valor por defecto conocido. "
                    "Cámbiala en DATABASE_URL antes de desplegar."
                )

        if self.JWT_SECRET and len(self.JWT_SECRET) < 32:
            errors.append(
                "JWT_SECRET es demasiado corto (mínimo 32 caracteres). "
                "Genera uno con: python -c \"import secrets; print(secrets.token_hex(32))\""
            )

        from urllib.parse import urlparse as _urlparse
        redis_pw = _urlparse(self.REDIS_URL or "").password or ""
        if not redis_pw:
            errors.append("REDIS_URL no tiene contraseña: Redis debe exigir autenticación en producción.")
        elif len(redis_pw) < 16:
            errors.append("La contraseña de Redis es demasiado corta (mínimo 16 caracteres).")

        if not self.RATE_LIMIT_ENABLED:
            errors.append("RATE_LIMIT_ENABLED=false no está permitido en producción (PR-69).")

        # PR-84: "none" desactiva la firma de los tokens.
        if self.JWT_ALGORITHM not in ("HS256", "HS384", "HS512"):
            errors.append("JWT_ALGORITHM debe ser HS256, HS384 o HS512 en producción.")

        if self.JWT_EXPIRATION_HOURS > 24:
            errors.append("JWT_EXPIRATION_HOURS no puede superar 24 en producción (sin revocación de tokens).")

        if self.ADMIN_PASSWORD and self.ADMIN_PASSWORD.lower() in weak_passwords:
            errors.append(
                "ADMIN_PASSWORD es un valor por defecto conocido. Usa una contraseña única."
            )

        # SEC-1: API_KEY concede rol admin sin identidad de usuario (auth.py).
        if self.API_KEY:
            errors.append("API_KEY no está permitido en producción: concede rol admin sin identidad de usuario.")

        # SEC-2: vida del refresh token y entropía mínima del secreto de firma.
        if self.REFRESH_TOKEN_EXPIRATION_HOURS > 168:
            errors.append("REFRESH_TOKEN_EXPIRATION_HOURS no puede superar 168 en producción (sin revocación de sesiones).")
        if self.JWT_SECRET and len(set(self.JWT_SECRET)) < 8:
            errors.append("JWT_SECRET tiene muy poca entropía (menos de 8 caracteres distintos).")

        # SEC-3 y PR-55: misma política de contraseña que el registro de usuarios.
        pw = self.ADMIN_PASSWORD or ""
        if pw and (len(pw) < 10 or not any(c.isalpha() for c in pw) or not any(c.isdigit() for c in pw)):
            errors.append("ADMIN_PASSWORD no cumple la política: mínimo 10 caracteres, con letra y dígito.")

        # REL-9 y PR-51: registro público cerrado, nombre de admin no previsible y contraseña de BD con longitud mínima.
        if self.PUBLIC_REGISTRATION_ENABLED:
            errors.append("PUBLIC_REGISTRATION_ENABLED=true no está permitido en producción (PR-51).")
        if (self.ADMIN_USERNAME or "").strip().lower() in ("admin", "administrator", "root"):
            errors.append("ADMIN_USERNAME es un nombre previsible. Usa un nombre propio.")
        if self.DATABASE_URL and "postgresql" in self.DATABASE_URL:
            from urllib.parse import urlparse as _pg
            db_pw = _pg(self.DATABASE_URL).password or ""
            if db_pw and len(db_pw) < 16:
                errors.append("La contraseña de la base de datos es demasiado corta (mínimo 16 caracteres).")

        if errors:
            raise RuntimeError(
                "FATAL: Configuración de producción inválida:\n" +
                "\n".join(f"  - {e}" for e in errors)
            )


# PR-57: la documentacion interactiva de la API solo esta disponible en entornos de desarrollo y pruebas.
# Cerrado por defecto: cualquier otro valor (incluido uno desconocido) la oculta.
DOCS_ENVIRONMENTS = ("development", "dev", "local", "test", "testing")


def docs_enabled(env: str) -> bool:
    return (env or "").strip().lower() in DOCS_ENVIRONMENTS


settings = Settings()

settings.validate_production()
