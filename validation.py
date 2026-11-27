"""
MediNova - Input validation helpers
Validation for an educational demo, not clinical decision-making.
"""

from typing import Any, Dict, List, Tuple


def validate_patient_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate basic patient fields. Returns (is_valid, errors)."""
    errors: List[str] = []

    name = str(data.get("patient_name", "")).strip()
    if not name:
        errors.append("Patient name is required.")

    age = data.get("age")
    if age is not None and age != "":
        try:
            age_value = int(age)
            if age_value < 0 or age_value > 120:
                errors.append("Age must be between 0 and 120.")
        except (TypeError, ValueError):
            errors.append("Age must be a whole number.")

    if not str(data.get("specialty", "")).strip():
        errors.append("Please select a specialty.")

    return (len(errors) == 0, errors)


def validate_lab_values(lab_values: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Ensure entered lab values are numeric and finite, with basic bounds."""
    errors: List[str] = []

    for test_name, raw_value in lab_values.items():
        if raw_value is None or raw_value == "":
            continue

        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            errors.append(f"{test_name}: value must be numeric.")
            continue

        # Basic sanity limits to catch typos in demo inputs.
        if value < 0 or value > 1_000_000:
            errors.append(f"{test_name}: value is outside the accepted input range.")
        if value != value or value in (float("inf"), float("-inf")):
            errors.append(f"{test_name}: value must be a finite number.")

    return (len(errors) == 0, errors)


def validate_analysis_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate patient fields and lab values together."""
    is_patient_valid, patient_errors = validate_patient_data(data)
    is_labs_valid, lab_errors = validate_lab_values(data.get("lab_values", {}))

    errors = patient_errors + lab_errors
    return (is_patient_valid and is_labs_valid, errors)
