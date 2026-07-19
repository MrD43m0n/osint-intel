import json
import numpy as np

def vector_to_json(vec: np.ndarray) -> str:
    return json.dumps(vec.tolist())

def json_to_vector(text: str) -> np.ndarray:
    if not text:
        return None
    return np.array(json.loads(text))