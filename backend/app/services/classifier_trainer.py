import logging
import os
import pickle
from typing import Optional
import numpy as np
from app.services.embedding_service import get_embedding

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
MODEL_PATH = os.path.join(MODEL_DIR, "classifier_model.pkl")

_classifier: Optional[dict] = None


def _load_model() -> Optional[dict]:
    global _classifier
    if _classifier is not None:
        return _classifier
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, "rb") as f:
                _classifier = pickle.load(f)
            logger.info("Loaded classifier from %s", MODEL_PATH)
        except Exception as e:
            logger.warning("Failed to load classifier: %s", e)
    return _classifier


def train(examples: list[dict]) -> dict:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score

    texts = [ex["text"] for ex in examples]
    labels = [ex["category"] for ex in examples]

    X = np.array([get_embedding(t) for t in texts])

    unique_labels = sorted(set(labels))
    label_to_id = {l: i for i, l in enumerate(unique_labels)}
    y = np.array([label_to_id[l] for l in labels])

    if len(unique_labels) < 2:
        return {"error": "Need at least 2 distinct categories to train", "samples": len(examples)}

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X, y)

    y_pred = clf.predict(X)
    accuracy = accuracy_score(y, y_pred)

    global _classifier
    _classifier = {
        "model": clf,
        "label_to_id": label_to_id,
        "id_to_label": {i: l for l, i in label_to_id.items()},
        "accuracy": float(accuracy),
    }

    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(_classifier, f)

    logger.info("Trained classifier: accuracy=%.3f samples=%d labels=%s", accuracy, len(examples), unique_labels)
    return {"accuracy": float(accuracy), "samples": len(examples), "labels": unique_labels}


def classify(text: str) -> dict:
    clf_data = _load_model()

    if clf_data:
        emb = get_embedding(text).reshape(1, -1)
        model = clf_data["model"]
        pred_id = model.predict(emb)[0]
        probs = model.predict_proba(emb)[0]
        confidence = float(max(probs))
        category = clf_data["id_to_label"][pred_id]
        return {"category": category, "confidence": round(confidence, 4), "method": "trained"}

    from app.services.event_classifier import zero_shot_classify
    category, confidence = zero_shot_classify(text)
    return {"category": category, "confidence": confidence, "method": "zero_shot"}
