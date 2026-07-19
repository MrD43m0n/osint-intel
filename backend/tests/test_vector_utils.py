import pytest
import numpy as np
from app.utils.vector_utils import vector_to_json, json_to_vector


def test_vector_to_json_roundtrip():
    original = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
    json_str = vector_to_json(original)
    restored = json_to_vector(json_str)
    assert np.allclose(original, restored)


def test_vector_to_json_empty():
    json_str = vector_to_json(np.zeros(384))
    restored = json_to_vector(json_str)
    assert len(restored) == 384
    assert np.all(restored == 0)


def test_json_to_vector_none():
    assert json_to_vector(None) is None
    assert json_to_vector("") is None
