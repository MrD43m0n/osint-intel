import numpy as np
import pytest


class TestEmbeddingService:
    def test_get_embedding_empty(self):
        from app.services.embedding_service import get_embedding
        emb = get_embedding("")
        assert isinstance(emb, np.ndarray)
        assert emb.shape == (384,)
        assert np.allclose(emb, 0)

    def test_get_embedding_none(self):
        from app.services.embedding_service import get_embedding
        emb = get_embedding("")
        assert np.allclose(emb, 0)

    def test_cosine_similarity_identical(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([1.0, 2.0, 3.0])
        sim = cosine_similarity(a, a)
        assert sim == pytest.approx(1.0, abs=1e-6)

    def test_cosine_similarity_orthogonal(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([1.0, 0.0, 0.0])
        b = np.array([0.0, 1.0, 0.0])
        sim = cosine_similarity(a, b)
        assert sim == pytest.approx(0.0, abs=1e-6)

    def test_cosine_similarity_opposite(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([1.0, 0.0])
        b = np.array([-1.0, 0.0])
        sim = cosine_similarity(a, b)
        assert sim == pytest.approx(-1.0, abs=1e-6)

    def test_cosine_similarity_zero_vector(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([0.0, 0.0, 0.0])
        b = np.array([1.0, 2.0, 3.0])
        sim = cosine_similarity(a, b)
        assert sim == 0.0

    def test_cosine_similarity_both_zero(self):
        from app.services.embedding_service import cosine_similarity
        a = np.array([0.0, 0.0])
        b = np.array([0.0, 0.0])
        sim = cosine_similarity(a, b)
        assert sim == 0.0

    def test_cosine_similarity_none(self):
        from app.services.embedding_service import cosine_similarity
        assert cosine_similarity(None, np.array([1.0, 2.0])) == 0.0
        assert cosine_similarity(np.array([1.0, 2.0]), None) == 0.0
