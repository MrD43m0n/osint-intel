# syntax=docker/dockerfile:1
# ── Etapa de build: compiladores, dependencias y modelos (PR-21) ──
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/opt/hf

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ build-essential libffi-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH

COPY requirements.txt ./

# PyTorch CPU primero: sentence-transformers arrastra torch con CUDA (varios GB, >15 min).
# Al instalarlo antes, el resolver de requirements.txt ve torch ya satisfecho.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu && \
    pip install -r requirements.txt && \
    python -m spacy download es_core_news_sm

# Modelo de embeddings dentro de la imagen: sin descarga en runtime ni salida a HuggingFace.
ARG EMBEDDING_MODEL=all-MiniLM-L6-v2
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${EMBEDDING_MODEL}', device='cpu')"

# ── Etapa final: solo el entorno virtual, los modelos y el código ──
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH \
    HF_HOME=/opt/hf \
    HF_HUB_OFFLINE=1 \
    HOME=/home/app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Usuario sin privilegios (PR-21)
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /home/app --create-home app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/hf /opt/hf

WORKDIR /app
COPY . .

# Solo estas rutas son escribibles por la app: subidas, modelo del clasificador
RUN mkdir -p /uploads /app/uploads /app/app/data \
    && chown -R app:app /uploads /app/uploads /app/app/data
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/health/ready || exit 1

# REL-8: solo confiar en X-Forwarded-For de la red del compose; --timeout-graceful-shutdown da tiempo a cerrar al parar.
# PR-74 paso 4: 2 workers (pool por proceso 10+20 => maximo ~60 conexiones de API + 30 del worker, bajo el limite de 100 de Postgres).
# PR-79: validar la configuracion antes de lanzar uvicorn. Sin esto, una configuracion invalida hacia que
# uvicorn relanzara los workers en bucle (115 errores FATAL en ~1 min). `import app.core.config` ejecuta
# validate_production() y sale con codigo 1; `exec` hace que uvicorn reciba las señales de parada.
CMD ["sh", "-c", "python -c 'import app.core.config' && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips 172.28.0.0/16 --timeout-graceful-shutdown 25"]
