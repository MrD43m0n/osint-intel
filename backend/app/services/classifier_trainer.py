import hashlib
import logging
import os
from typing import Optional
import joblib
import numpy as np
from app.services.embedding_service import get_embedding

logger = logging.getLogger(__name__)

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
MODEL_PATH = os.path.join(MODEL_DIR, "classifier_model.pkl")
MODEL_HASH_PATH = os.path.join(MODEL_DIR, "classifier_model.sha256")

_classifier: Optional[dict] = None


def _verify_model_integrity(path: str, hash_path: str) -> bool:
    if not os.path.exists(hash_path):
        return True
    try:
        with open(hash_path, "r") as f:
            expected_hash = f.read().strip()
        with open(path, "rb") as f:
            actual_hash = hashlib.sha256(f.read()).hexdigest()
        if actual_hash != expected_hash:
            logger.warning("Model integrity check failed for %s", path)
            return False
        return True
    except Exception as e:
        logger.warning("Model hash verification error: %s", e)
        return True


def _load_model() -> Optional[dict]:
    global _classifier
    if _classifier is not None:
        return _classifier
    if os.path.exists(MODEL_PATH):
        if not _verify_model_integrity(MODEL_PATH, MODEL_HASH_PATH):
            logger.warning("Skipping model load due to integrity failure")
            return None
        try:
            _classifier = joblib.load(MODEL_PATH)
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
    label_to_id = {label: i for i, label in enumerate(unique_labels)}
    y = np.array([label_to_id[label] for label in labels])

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
        "id_to_label": {i: label for label, i in label_to_id.items()},
        "accuracy": float(accuracy),
    }

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(_classifier, MODEL_PATH)
    try:
        with open(MODEL_PATH, "rb") as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()
        with open(MODEL_HASH_PATH, "w") as f:
            f.write(file_hash)
    except Exception as e:
        logger.warning("Failed to write model hash: %s", e)

    logger.info("Trained classifier: accuracy=%.3f samples=%d labels=%s", accuracy, len(examples), unique_labels)
    return {"accuracy": float(accuracy), "samples": len(examples), "labels": unique_labels}


def classify(text: str) -> dict:
    from app.core.metrics import metrics

    clf_data = _load_model()

    if clf_data:
        emb = get_embedding(text).reshape(1, -1)
        model = clf_data["model"]
        pred_id = model.predict(emb)[0]
        probs = model.predict_proba(emb)[0]
        confidence = float(max(probs))
        category = clf_data["id_to_label"][pred_id]
        metrics.record_classifier_confidence(confidence, method="trained")
        return {"category": category, "confidence": round(confidence, 4), "method": "trained"}

    from app.services.event_classifier import zero_shot_classify
    category, confidence = zero_shot_classify(text)
    metrics.record_classifier_confidence(confidence, method="zero_shot")
    return {"category": category, "confidence": confidence, "method": "zero_shot"}
