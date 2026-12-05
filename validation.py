"""Validation helpers for MediScan2 educational lab inputs."""
from typing import Any, Dict, List, Tuple
import math

CKD_NUMERIC_FIELDS = frozenset({
    "age", "bp", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc",
})

CKD_NUMERIC_LIMITS = {
    "age": (1, 120, "Age"), "bp": (40, 250, "Blood pressure"),
    "sc": (0.1, 30, "Serum creatinine"), "hemo": (3, 20, "Hemoglobin"),
    "sod": (100, 170, "Sodium"), "pot": (1.5, 9, "Potassium"),
}

def validate_patient_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    if not str(data.get("patient_name", "")).strip():
        errors.append("Patient name is required.")
    age = data.get("age")
    if age is not None and age != "":
        try:
            x = float(age)
            if not math.isfinite(x) or not 1 <= x <= 120:
                errors.append("Age must be between 1 and 120.")
        except (TypeError, ValueError):
            errors.append("Age must be a valid number.")
    if not str(data.get("specialty", "")).strip():
        errors.append("Please select a specialty.")
    return not errors, errors

def validate_lab_values(lab_values: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    for field, raw in lab_values.items():
        # CKD categorical inputs are intentionally excluded from numeric validation.
        if field not in CKD_NUMERIC_FIELDS or raw is None or raw == "":
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            errors.append(f"{field}: enter a numeric value.")
            continue
        if not math.isfinite(value):
            errors.append(f"{field}: value must be finite.")
            continue
        if field in CKD_NUMERIC_LIMITS:
            low, high, label = CKD_NUMERIC_LIMITS[field]
            if not low <= value <= high:
                errors.append(f"{label} must be between {low} and {high}.")
        elif value < 0 or value > 1_000_000:
            errors.append(f"{field}: value is outside the accepted input range.")
    return not errors, errors

def validate_analysis_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    ok_patient, patient_errors = validate_patient_data(data)
    ok_labs, lab_errors = validate_lab_values(data.get("lab_values", {}))
    errors = patient_errors + lab_errors
    return ok_patient and ok_labs, errors
