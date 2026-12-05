# MediScan2 — Educational Medical Lab ML Project

MediScan2 is a student demonstration project built with Streamlit and Python. The **Kidney Disorders** workflow uses a real scikit-learn machine-learning pipeline trained on the public UCI Chronic Kidney Disease dataset. The Blood, Diabetes, and Thyroid screens remain illustrative rule-based demonstrations; they are not trained ML models.

> **Medical safety notice:** MediScan2 is an educational coursework project, not a medical device or diagnostic tool. It cannot diagnose, rule out, predict an individual's clinical outcome, or recommend treatment. Never use its output to make healthcare decisions. Only qualified healthcare professionals can interpret laboratory results in clinical context.

## Dataset and limitations

- **Dataset:** Chronic Kidney Disease (CKD), UCI Machine Learning Repository, dataset ID 336.
- **Official source:** https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease
- **Dataset size:** 400 rows in the source dataset.
- **Input columns:** 24 original attributes (the project uses the 24 predictor fields after excluding any identifier column, with 11 numeric and 13 categorical fields).
- **Target:** CKD / not CKD.
- **Missing values:** Present and imputed inside the scikit-learn pipeline.
- **License:** CC BY 4.0; retain attribution when redistributing the dataset.

**Important limitation:** This is a small and relatively easy/clean benchmark dataset compared with real-world clinical data. With an 80/20 stratified split, the test set contains only 80 rows. A small number of changed predictions can therefore move the reported metrics noticeably. Results may change with another split, random seed, dataset version, or software version. Perfect cross-validation scores, if observed, do not establish clinical validity or generalization to real patients.

The training script downloads the dataset from UCI and saves a local copy to `data/raw/chronic_kidney_disease.csv`.

## Machine-learning workflow

1. Download and clean the UCI dataset; normalize inconsistent text and missing-value markers.
2. Split the data once into **80% training / 20% test**, using stratification and `random_state=42`.
3. Keep preprocessing inside a scikit-learn `Pipeline` and `ColumnTransformer`:
   - Numeric features: median imputation followed by `StandardScaler`.
   - Categorical features: most-frequent imputation followed by `OneHotEncoder(handle_unknown="ignore")`.
   - This keeps imputation, scaling, and encoding fitted within each CV fold and on training data only.
4. Compare Logistic Regression, Random Forest, Extra Trees, Gradient Boosting, SVM, KNN, and Decision Tree using 5-fold stratified cross-validation on the training split only.
5. For **every model**, record the mean and sample standard deviation across CV folds for Accuracy, Precision, Recall, F1, and ROC-AUC.
6. Select a model using this declared rule:
   - Highest mean CV ROC-AUC.
   - If models are tied within a numerical tolerance of `1e-12`, choose the highest mean CV Recall among those tied models.
   - If still tied, choose the simplest according to this fixed order: Logistic Regression, Decision Tree, K-Nearest Neighbors, Support Vector Machine, Gradient Boosting, Random Forest, Extra Trees.
7. Fit the selected model on the full training split. Evaluate **only that selected model** on the held-out test set, exactly once. Test metrics are not used to compare or select models.
8. Generate the confusion matrix, ROC curve, and feature-importance analysis for the selected model.

## Results

The results below are populated by an actual successful run of `python train.py`. No metric is manually entered or estimated.

<!-- TEST_METRICS_START -->
- **Selected model:** Support Vector Machine
- **CV ROC-AUC:** 1.0000 ± 0.0000
- **CV Recall:** 1.0000 ± 0.0000
- **Test rows:** 80 (single evaluation of the selected model)
- **Test Accuracy:** 1.0000
- **Test Precision:** 1.0000
- **Test Recall:** 1.0000
- **Test F1:** 1.0000
- **Test Roc Auc:** 1.0000
<!-- TEST_METRICS_END -->

## Feature importance

The training script exports:
- `results/feature_importance.csv`: importance aggregated back to the original laboratory features.
- `results/feature_importance_transformed.csv`: importance for the encoded/transformed columns.
- `results/feature_importance.png`: plot of the leading original features.

For tree models, importance uses the estimator's native feature-importance values. For Logistic Regression, it uses mean absolute coefficients. For KNN and non-linear SVM models, it falls back to permutation importance computed on the training split only. These are model explanations, not proof of causation or clinical significance; correlated features and preprocessing can affect their interpretation.

## Project structure

```
MediScan2/
├── app.py
├── analysis.py
├── medical_rules.py
├── ml_model.py
├── train.py
├── requirements.txt
├── data/raw/                         # downloaded UCI CSV
├── models/
│   ├── ckd_model.joblib              # generated by train.py
│   └── metadata.json                 # CV + test metrics and selection details
└── results/
    ├── results.csv                  # CV mean/std for all models; test metrics for selected model only
    ├── confusion_matrix.png
    ├── roc_curve.png
    ├── feature_importance.csv
    ├── feature_importance_transformed.csv
    └── feature_importance.png
```

## Deploy on Streamlit Community Cloud

The repository is prepared for Streamlit Community Cloud with `app.py` as the entrypoint and the root `requirements.txt` as its Python dependency file.

**Important: choose Python 3.11 in Streamlit's Advanced settings when creating the app.** The model artifact was trained with the pinned scikit-learn stack in `requirements.txt`, and the GitHub training workflow verifies installation and model generation on Python 3.11. Community Cloud does not use `runtime.txt` to select the Python version.

Deployment settings:

- Repository: `z63510644-jpg/Mediscan2`
- Branch: `main`
- Main file path: `app.py`
- Advanced settings → Python version: `3.11`

If an app was already created with a different Python version, Community Cloud requires deleting and redeploying it to change that version. On redeployment, select Python 3.11 in Advanced settings before clicking Deploy. The app does not require secrets or external Linux packages.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv

# Windows
.venv\\Scripts\\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python train.py
streamlit run app.py
```

Run training before starting the app. The Kidney Disorders page loads the saved model from `models/ckd_model.joblib`; the app does not train the model while a user is entering results.

## Output files

- `data/raw/chronic_kidney_disease.csv` — local copy of the source dataset.
- `models/ckd_model.joblib` — selected fitted scikit-learn pipeline.
- `models/metadata.json` — selected model, CV selection details, measured test metrics, and feature importance.
- `results/results.csv` — all models' CV mean/std metrics; test metrics are populated for the selected model only.
- `results/confusion_matrix.png` and `results/roc_curve.png` — selected model's one-time test evaluation plots.
- `results/feature_importance*.csv` and `results/feature_importance.png` — selected model's feature-importance outputs.

## Dataset citation

Rubini, L., Soundarapandian, P., & Eswaran, P. (2015). *Chronic Kidney Disease* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5G020
