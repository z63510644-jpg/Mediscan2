"""Train and evaluate CKD classifiers using leakage-safe preprocessing."""
from pathlib import Path
import json
import re
import warnings

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, ConfusionMatrixDisplay, roc_curve, roc_auc_score
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent
RAW_DIR, MODEL_DIR, RESULTS_DIR = ROOT / "data" / "raw", ROOT / "models", ROOT / "results"
DATASET_ID, RANDOM_STATE = 336, 42
NUMERIC_FEATURES = ["age", "bp", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc"]
CATEGORICAL_FEATURES = ["sg", "al", "su", "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane"]


def clean_text(value):
    if pd.isna(value):
        return None
    value = re.sub(r"\s+", "", str(value)).lower()
    return None if value in {"", "?", "nan", "none"} else value


def load_dataset():
    """Fetch the official UCI CKD dataset and keep a local raw CSV copy."""
    from ucimlrepo import fetch_ucirepo
    dataset = fetch_ucirepo(id=DATASET_ID)
    X = dataset.data.features.copy()
    y_frame = dataset.data.targets.copy()
    X.columns = [str(c).strip().lower() for c in X.columns]
    X = X.drop(columns=[c for c in X.columns if c in {"id", "unnamed: 0"}], errors="ignore")
    target_col = next((c for c in y_frame.columns if str(c).strip().lower() in {"class", "classification"}), y_frame.columns[0])
    y = y_frame[target_col].map(clean_text).map({"ckd": 1, "notckd": 0, "not ckd": 0})
    valid = y.notna()
    X, y = X.loc[valid].reset_index(drop=True), y.loc[valid].astype(int).reset_index(drop=True)
    expected = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    missing = [c for c in expected if c not in X.columns]
    if missing:
        raise ValueError(f"UCI dataset is missing expected columns: {missing}")
    X = X[expected].copy()
    for col in NUMERIC_FEATURES:
        X[col] = pd.to_numeric(X[col].replace(r"^\s*\?\s*$", pd.NA, regex=True), errors="coerce")
    for col in CATEGORICAL_FEATURES:
        X[col] = X[col].map(clean_text)
    X["sg"] = pd.to_numeric(X["sg"], errors="coerce").map(lambda v: f"{v:.3f}" if pd.notna(v) else None)
    for col in ("al", "su"):
        X[col] = pd.to_numeric(X[col], errors="coerce").map(lambda v: str(int(v)) if pd.notna(v) else None)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pd.concat([X, y.rename("class")], axis=1).to_csv(RAW_DIR / "chronic_kidney_disease.csv", index=False)
    return X, y


def build_pipeline(estimator):
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])
    categorical = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))])
    preprocess = ColumnTransformer([("numeric", numeric, NUMERIC_FEATURES), ("categorical", categorical, CATEGORICAL_FEATURES)])
    return Pipeline([("preprocessing", preprocess), ("classifier", estimator)])


def main():
    warnings.filterwarnings("ignore", category=FutureWarning)
    MODEL_DIR.mkdir(exist_ok=True)
    RESULTS_DIR.mkdir(exist_ok=True)
    X, y = load_dataset()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=RANDOM_STATE, stratify=y)

    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=3000, class_weight="balanced", random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=RANDOM_STATE),
        "Extra Trees": ExtraTreesClassifier(n_estimators=400, class_weight="balanced", random_state=RANDOM_STATE),
        "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_STATE),
        "Support Vector Machine": SVC(probability=True, class_weight="balanced", random_state=RANDOM_STATE),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5),
        "Decision Tree": DecisionTreeClassifier(class_weight="balanced", random_state=RANDOM_STATE),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    pipelines, rows = {}, []
    for name, estimator in candidates.items():
        pipe = build_pipeline(estimator)
        scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)
        pipelines[name] = pipe
        rows.append({"model": name, "cv_roc_auc_mean": scores.mean(), "cv_roc_auc_std": scores.std()})
        print(f"{name}: CV ROC-AUC {scores.mean():.4f} +/- {scores.std():.4f}")

    comparison = pd.DataFrame(rows).sort_values("cv_roc_auc_mean", ascending=False)
    best_name = str(comparison.iloc[0]["model"])
    best_model = pipelines[best_name].fit(X_train, y_train)

    # Evaluate the selected model on the held-out test set exactly once.
    y_pred = best_model.predict(X_test)
    y_score = best_model.predict_proba(X_test)[:, 1]
    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1": f1_score(y_test, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test, y_score),
    }
    for key in metrics:
        comparison[f"test_{key}"] = None
    comparison.loc[comparison.model == best_name, [f"test_{k}" for k in metrics]] = list(metrics.values())
    comparison["selected_for_test"] = comparison.model.eq(best_name)
    comparison.to_csv(RESULTS_DIR / "results.csv", index=False)

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay(cm, display_labels=["Not CKD", "CKD"]).plot(ax=ax, colorbar=False)
    ax.set_title(f"Confusion Matrix - {best_name}")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "confusion_matrix.png", dpi=160)
    plt.close(fig)

    fpr, tpr, _ = roc_curve(y_test, y_score)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(fpr, tpr, label=f"{best_name} (AUC = {metrics['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], linestyle="--", label="Chance")
    ax.set(xlabel="False Positive Rate", ylabel="True Positive Rate", title="ROC Curve")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "roc_curve.png", dpi=160)
    plt.close(fig)

    joblib.dump(best_model, MODEL_DIR / "ckd_model.joblib")
    metadata = {
        "model_name": best_name,
        "target_mapping": {"notckd": 0, "ckd": 1},
        "features": NUMERIC_FEATURES + CATEGORICAL_FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "test_metrics": {k: round(float(v), 6) for k, v in metrics.items()},
        "dataset": "UCI Chronic Kidney Disease (id=336)",
        "test_size": 0.20,
        "random_state": RANDOM_STATE,
        "cv": "5-fold stratified ROC-AUC on training split only",
    }
    (MODEL_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    readme_path = ROOT / "README.md"
    if readme_path.exists():
        readme = readme_path.read_text(encoding="utf-8")
        metric_lines = "\n".join(f"- **{key.replace('_', ' ').title()}:** {value:.4f}" for key, value in metrics.items())
        generated = "<!-- TEST_METRICS_START -->\n" + f"**Selected model:** {best_name}\n\n" + metric_lines + "\n<!-- TEST_METRICS_END -->"
        start, end = "<!-- TEST_METRICS_START -->", "<!-- TEST_METRICS_END -->"
        if start in readme and end in readme:
            before = readme.split(start)[0]
            after = readme.split(end, 1)[1]
            readme_path.write_text(before + generated + after, encoding="utf-8")

    print("\nSelected model:", best_name)
    for key, value in metrics.items():
        print(f"{key}: {value:.4f}")
    print("Saved model, metrics, and plots.")


if __name__ == "__main__":
    main()
