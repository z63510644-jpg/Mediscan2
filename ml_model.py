"""Inference helpers for the educational CKD classifier."""
from pathlib import Path
import json

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "ckd_model.joblib"
METADATA_PATH = ROOT / "models" / "metadata.json"
NUMERIC_FEATURES = ["age", "bp", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc"]
CATEGORICAL_FEATURES = ["sg", "al", "su", "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def load_model():
    if not MODEL_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError(
            "CKD model files are missing. Run 'python train.py' before starting the app."
        )
    model = joblib.load(MODEL_PATH)
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    return model, metadata


def predict_ckd(values):
    # The 24 original predictors must be sufficiently complete before inference.
    missing_count = sum(values.get(name) in (None, "") for name in FEATURES)
    if missing_count > 3:
        return {"insufficient_data": True, "missing_count": int(missing_count),
                "required_fields": len(FEATURES)}
    model, metadata = load_model()
    row = {}
    for name in NUMERIC_FEATURES:
        value = values.get(name)
        row[name] = None if value in (None, "") else float(value)
    for name in CATEGORICAL_FEATURES:
        value = values.get(name)
        row[name] = None if value in (None, "", "Not provided") else str(value).strip().lower()

    frame = pd.DataFrame([row], columns=FEATURES)
    prediction = int(model.predict(frame)[0])
    probabilities = model.predict_proba(frame)[0]
    positive_index = list(model.classes_).index(1)
    cv_metrics = metadata.get("cv_metrics", {})
    return {
        "insufficient_data": False,
        "missing_count": int(missing_count),
        "required_fields": len(FEATURES),
        "prediction": prediction,
        "probability": float(probabilities[positive_index]),
        "model_name": metadata.get("model_name", "Unknown"),
        "cv_auc": cv_metrics.get("roc_auc", {}).get("mean"),
        "cv_recall": cv_metrics.get("recall", {}).get("mean"),
        "test_metrics": metadata.get("test_metrics", {}),
        "dataset_rows": metadata.get("dataset_rows"),
        "test_rows": metadata.get("test_rows"),
        "feature_importance": metadata.get("feature_importance", []),
    }
