"""Inference helpers for the educational CKD classifier."""
from pathlib import Path
import json
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "ckd_model.joblib"
METADATA_PATH = ROOT / "models" / "metadata.json"
NUMERIC_FEATURES = ["age", "bp", "sg", "al", "su", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc"]
CATEGORICAL_FEATURES = ["rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def load_model():
    if not MODEL_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError("CKD model not found. Run python train.py before starting the app.")
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text(encoding="utf-8"))


def predict_ckd(values):
    model, metadata = load_model()
    row = {}
    for name in NUMERIC_FEATURES:
        value = values.get(name)
        row[name] = None if value in (None, "") else float(value)
    for name in CATEGORICAL_FEATURES:
        value = values.get(name)
        row[name] = None if value in (None, "", "Not provided") else str(value).strip().lower()
    frame = pd.DataFrame([row], columns=FEATURES)
    return {
        "prediction": int(model.predict(frame)[0]),
        "probability": float(model.predict_proba(frame)[0][1]),
        "model_name": metadata["model_name"],
    }
