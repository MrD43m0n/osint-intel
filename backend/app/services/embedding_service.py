import logging
from functools import lru_cache

import numpy as np

logger = logging.getLogger(__name__)

_model = None
_model_name: str = "all-MiniLM-L6-v2"


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        logger.info("Loading embedding model '%s' on CPU...", _model_name)
        _model = SentenceTransformer(_model_name, device="cpu")
        logger.info("Embedding model loaded")
    return _model


@lru_cache(maxsize=512)
def _cached_encode(text: str) -> np.ndarray:
    model = _get_model()
    embedding = model.encode(text)

    # RSK-007 (mitigación parcial): exponer la norma L2 del embedding como
    # proxy barato de calidad/drift. Se registra aquí (no en get_embedding)
    # para contar solo invocaciones reales del modelo, no hits de la cache
    # de textos repetidos.
    try:
        from app.core.metrics import metrics
        metrics.record_embedding_norm(float(np.linalg.norm(embedding)))
    except Exception:
        logger.debug("No se pudo registrar la métrica nlp_embedding_norm", exc_info=True)

    return embedding


def get_embedding(text: str) -> np.ndarray:
    if not text:
        return np.zeros(384)
    return _cached_encode(text)


async def aget_embedding(text: str) -> np.ndarray:
    import asyncio
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _cached_encode, text)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    if a is None or b is None:
        return 0.0

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(np.dot(a, b) / (norm_a * norm_b))
