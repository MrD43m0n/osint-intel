FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc g++ build-essential libffi-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./

# PyTorch CPU primero: sentence-transformers arrastra torch con CUDA (varios GB, >15 min).
# Al instalarlo antes, el resolver de requirements.txt ve torch ya satisfecho.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt && \
    python -m spacy download es_core_news_sm

COPY . .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "172.16.0.0/12"]
