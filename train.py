"""Leakage-safe CKD model comparison, selection, evaluation, and reporting."""
from __future__ import annotations

import json
import re
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.inspection import permutation_importance
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent
RAW_DIR, MODEL_DIR, RESULTS_DIR = ROOT / "data" / "raw", ROOT / "models", ROOT / "results"
DATASET_ID, RANDOM_STATE, TEST_SIZE, N_SPLITS = 336, 42, 0.20, 5
TIE_TOLERANCE = 1e-12

NUMERIC_FEATURES = ["age", "bp", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc"]
CATEGORICAL_FEATURES = ["sg", "al", "su", "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet", "pe", "ane"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
SCORING = {
    "accuracy": "accuracy",
    "precision": "precision",
    "recall": "recall",
    "f1": "f1",
    "roc_auc": "roc_auc",
}
# Explicit simplicity order used only after CV AUC and CV Recall are tied.
SIMPLICITY_ORDER = [
    "Logistic Regression", "Decision Tree", "K-Nearest Neighbors",
    "Support Vector Machine", "Gradient Boosting", "Random Forest", "Extra Trees",
]


def clean_text(value):
    if pd.isna(value):
        return None
    value = re.sub(r"\s+", "", str(value)).lower()
    return None if value in {"", "?", "nan", "none"} else value


def load_dataset():
    """Download the official UCI CKD data and save a reproducible local copy."""
    from ucimlrepo import fetch_ucirepo

    dataset = fetch_ucirepo(id=DATASET_ID)
    X = dataset.data.features.copy()
    y_frame = dataset.data.targets.copy()
    X.columns = [str(column).strip().lower() for column in X.columns]
    # UCI metadata currently exposes these two fields as wbcc/rbcc; older files use wc/rc.
    X = X.rename(columns={"wbcc": "wc", "rbcc": "rc", "white_blood_cell_count": "wc", "red_blood_cell_count": "rc"})
    X = X.drop(columns=[column for column in X.columns if column in {"id", "unnamed: 0"}], errors="ignore")
    target_column = next(
        (column for column in y_frame.columns if str(column).strip().lower() in {"class", "classification"}),
        y_frame.columns[0],
    )
    y = y_frame[target_column].map(clean_text).map({"ckd": 1, "notckd": 0, "not ckd": 0})
    valid = y.notna()
    X = X.loc[valid].reset_index(drop=True)
    y = y.loc[valid].astype(int).reset_index(drop=True)

    missing = [column for column in FEATURES if column not in X.columns]
    if missing:
        raise ValueError(f"UCI CKD dataset is missing expected columns: {missing}")
    X = X[FEATURES].copy()

    for column in NUMERIC_FEATURES:
        X[column] = pd.to_numeric(X[column].replace(r"^\s*\?\s*$", pd.NA, regex=True), errors="coerce")
    for column in CATEGORICAL_FEATURES:
        X[column] = X[column].map(clean_text)

    # Keep the ordinal CKD fields categorical, with stable string representations.
    X["sg"] = pd.to_numeric(X["sg"], errors="coerce").map(
        lambda value: f"{value:.3f}" if pd.notna(value) else None
    )
    for column in ("al", "su"):
        X[column] = pd.to_numeric(X[column], errors="coerce").map(
            lambda value: str(int(value)) if pd.notna(value) else None
        )

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pd.concat([X, y.rename("class")], axis=1).to_csv(RAW_DIR / "chronic_kidney_disease.csv", index=False)
    return X, y


def build_pipeline(estimator):
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocessing = ColumnTransformer([
        ("numeric", numeric_pipeline, NUMERIC_FEATURES),
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
    ])
    return Pipeline([("preprocessing", preprocessing), ("classifier", estimator)])


def choose_model(cv_table):
    """AUC first, then Recall, then the documented simplicity order."""
    best_auc = cv_table["cv_roc_auc_mean"].max()
    auc_tied = cv_table[
        (best_auc - cv_table["cv_roc_auc_mean"]).abs() <= TIE_TOLERANCE
    ].copy()
    best_recall = auc_tied["cv_recall_mean"].max()
    recall_tied = auc_tied[
        (best_recall - auc_tied["cv_recall_mean"]).abs() <= TIE_TOLERANCE
    ].copy()
    simplicity_rank = {name: index for index, name in enumerate(SIMPLICITY_ORDER)}
    recall_tied["_simplicity_rank"] = recall_tied["model"].map(simplicity_rank)
    return str(recall_tied.sort_values("_simplicity_rank").iloc[0]["model"]), {
        "top_cv_auc": float(best_auc),
        "top_cv_recall_among_auc_ties": float(best_recall),
        "auc_tied_models": auc_tied["model"].tolist(),
        "recall_tied_models": recall_tied["model"].tolist(),
        "simplicity_order": SIMPLICITY_ORDER,
        "tie_tolerance": TIE_TOLERANCE,
    }


def create_feature_importance(fitted_pipeline, selected_name, X_train, y_train):
    """Create transformed-feature and original-lab-feature importance outputs."""
    preprocessor = fitted_pipeline.named_steps["preprocessing"]
    estimator = fitted_pipeline.named_steps["classifier"]
    transformed_names = preprocessor.get_feature_names_out()

    if hasattr(estimator, "feature_importances_"):
        raw_importance = np.asarray(estimator.feature_importances_, dtype=float)
        feature_labels = transformed_names
        method = "tree_feature_importances"
    elif hasattr(estimator, "coef_"):
        coefficients = np.asarray(estimator.coef_, dtype=float)
        raw_importance = np.mean(np.abs(coefficients), axis=0) if coefficients.ndim > 1 else np.abs(coefficients)
        feature_labels = transformed_names
        method = "mean_absolute_coefficient"
    else:
        # KNN and non-linear SVC have no native coefficients; use training-only permutation importance.
        permutation = permutation_importance(
            fitted_pipeline, X_train, y_train, scoring="roc_auc",
            n_repeats=10, random_state=RANDOM_STATE, n_jobs=-1,
        )
        raw_importance = np.maximum(permutation.importances_mean, 0.0)
        feature_labels = FEATURES
        transformed_names = FEATURES
        method = "permutation_importance_training_split"

    transformed = pd.DataFrame({
        "transformed_feature": feature_labels,
        "importance": raw_importance,
    }).sort_values("importance", ascending=False)

    # One-hot columns are grouped back to the source lab feature.
    def source_feature(name):
        name = str(name)
        if name.startswith("numeric__"):
            return name.split("__", 1)[1]
        if name.startswith("categorical__"):
            remainder = name.split("__", 1)[1]
            return next((feature for feature in CATEGORICAL_FEATURES if remainder == feature or remainder.startswith(feature + "_")), remainder)
        return name

    transformed["feature"] = transformed["transformed_feature"].map(source_feature)
    grouped = (
        transformed.groupby("feature", as_index=False)["importance"]
        .sum()
        .sort_values("importance", ascending=False)
    )
    transformed.to_csv(RESULTS_DIR / "feature_importance_transformed.csv", index=False)
    grouped.to_csv(RESULTS_DIR / "feature_importance.csv", index=False)

    top = grouped.head(15).sort_values("importance")
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top["feature"], top["importance"])
    ax.set_xlabel("Importance (aggregated absolute contribution)")
    ax.set_title(f"Feature Importance — {selected_name}")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "feature_importance.png", dpi=180)
    plt.close(fig)
    return method, grouped.to_dict(orient="records")


def write_readme_metrics(model_name, cv_table, test_metrics, dataset_rows, test_rows):
    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        return
    readme = readme_path.read_text(encoding="utf-8")
    cv = cv_table.loc[cv_table["model"] == model_name].iloc[0]
    metric_lines = [
        f"- **Selected model:** {model_name}",
        f"- **CV ROC-AUC:** {cv['cv_roc_auc_mean']:.4f} ± {cv['cv_roc_auc_std']:.4f}",
        f"- **CV Recall:** {cv['cv_recall_mean']:.4f} ± {cv['cv_recall_std']:.4f}",
        f"- **Test rows:** {test_rows} (single evaluation of the selected model)",
    ]
    metric_lines.extend(f"- **Test {key.replace('_', ' ').title()}:** {value:.4f}" for key, value in test_metrics.items())
    metric_block = "<!-- TEST_METRICS_START -->\n" + "\n".join(metric_lines) + "\n<!-- TEST_METRICS_END -->"
    start, end = "<!-- TEST_METRICS_START -->", "<!-- TEST_METRICS_END -->"
    if start in readme and end in readme:
        readme = readme.split(start)[0] + metric_block + readme.split(end, 1)[1]
    readme = readme.replace("<!-- DATASET_ROWS -->", str(dataset_rows))
    readme_path.write_text(readme, encoding="utf-8")


def main():
    warnings.filterwarnings("ignore", category=FutureWarning)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    X, y = load_dataset()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )

    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=3000, class_weight="balanced", random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1),
        "Extra Trees": ExtraTreesClassifier(n_estimators=400, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1),
        "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_STATE),
        "Support Vector Machine": SVC(probability=True, class_weight="balanced", random_state=RANDOM_STATE),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5),
        "Decision Tree": DecisionTreeClassifier(class_weight="balanced", random_state=RANDOM_STATE),
    }
    cv = StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    pipelines, rows = {}, []
    for name, estimator in candidates.items():
        pipeline = build_pipeline(estimator)
        scores = cross_validate(
            pipeline, X_train, y_train, cv=cv, scoring=SCORING,
            n_jobs=-1, error_score="raise", return_train_score=False,
        )
        pipelines[name] = pipeline
        row = {"model": name}
        for metric in SCORING:
            values = scores[f"test_{metric}"]
            row[f"cv_{metric}_mean"] = float(np.mean(values))
            row[f"cv_{metric}_std"] = float(np.std(values, ddof=1))
        rows.append(row)
        print(
            f"{name}: AUC={row['cv_roc_auc_mean']:.4f}±{row['cv_roc_auc_std']:.4f}; "
            f"Recall={row['cv_recall_mean']:.4f}±{row['cv_recall_std']:.4f}"
        )

    comparison = pd.DataFrame(rows)
    best_name, selection_details = choose_model(comparison)
    selected_cv = comparison.loc[comparison["model"] == best_name].iloc[0].to_dict()
    print(f"Selected by CV-only tie-break rule: {best_name}")

    # Fit only the selected candidate on all training rows.
    best_model = pipelines[best_name].fit(X_train, y_train)

    # The held-out test set is evaluated exactly once, only for the selected model.
    y_pred = best_model.predict(X_test)
    y_score = best_model.predict_proba(X_test)[:, list(best_model.classes_).index(1)]
    test_metrics = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, y_score)),
    }

    # CV metrics for every candidate; test metrics populated for selected model only.
    for metric, value in test_metrics.items():
        comparison[f"test_{metric}"] = np.nan
        comparison.loc[comparison["model"] == best_name, f"test_{metric}"] = value
    comparison["selected_for_test"] = comparison["model"].eq(best_name)
    comparison.to_csv(RESULTS_DIR / "results.csv", index=False)

    matrix = confusion_matrix(y_test, y_pred, labels=[0, 1])
    fig, ax = plt.subplots(figsize=(6, 5))
    ConfusionMatrixDisplay(matrix, display_labels=["Not CKD", "CKD"]).plot(ax=ax, colorbar=False)
    ax.set_title(f"Confusion Matrix — {best_name}")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "confusion_matrix.png", dpi=180)
    plt.close(fig)

    fpr, tpr, _ = roc_curve(y_test, y_score)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(fpr, tpr, label=f"{best_name} (AUC={test_metrics['roc_auc']:.3f})")
    ax.plot([0, 1], [0, 1], linestyle="--", label="Chance")
    ax.set(xlabel="False Positive Rate", ylabel="True Positive Rate", title="ROC Curve — Selected Model Only")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "roc_curve.png", dpi=180)
    plt.close(fig)

    importance_method, feature_importance = create_feature_importance(best_model, best_name, X_train, y_train)
    joblib.dump(best_model, MODEL_DIR / "ckd_model.joblib")
    metadata = {
        "model_name": best_name,
        "target_mapping": {"notckd": 0, "ckd": 1},
        "features": FEATURES,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "cv_metrics": {
            metric: {
                "mean": float(selected_cv[f"cv_{metric}_mean"]),
                "std": float(selected_cv[f"cv_{metric}_std"]),
            } for metric in SCORING
        },
        "test_metrics": test_metrics,
        "selection_rule": selection_details,
        "feature_importance_method": importance_method,
        "feature_importance": feature_importance,
        "dataset": "UCI Chronic Kidney Disease (id=336)",
        "dataset_rows": int(len(X)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "test_size": TEST_SIZE,
        "random_state": RANDOM_STATE,
        "cv": f"{N_SPLITS}-fold stratified CV on training split only",
        "test_evaluations": 1,
    }
    (MODEL_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    write_readme_metrics(best_name, comparison, test_metrics, len(X), len(X_test))

    print("\nSelected model:", best_name)
    print("Test metrics:", json.dumps(test_metrics, indent=2))
    print(f"Dataset rows={len(X)} | train rows={len(X_train)} | test rows={len(X_test)}")
    print("Generated models/ and results/ successfully.")


if __name__ == "__main__":
    main()
