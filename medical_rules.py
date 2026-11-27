"""Illustrative demo rules only. Not suitable for medical diagnosis."""
SPECIALTY_LABELS = {
    "Blood Disorders": "أمراض الدم",
    "Diabetes": "السكري",
    "Kidney Disorders": "أمراض الكلى",
    "Thyroid Disorders": "أمراض الغدة الدرقية",
}
LAB_RULES = {
    "Blood Disorders": {
        "Hemoglobin": (12.0, 16.0, "g/dL"),
        "MCV": (80.0, 100.0, "fL"),
        "MCH": (27.0, 33.0, "pg"),
        "Ferritin": (15.0, 150.0, "ng/mL"),
        "Serum Iron": (50.0, 170.0, "µg/dL"),
        "TIBC": (250.0, 450.0, "µg/dL"),
        "WBC": (4000.0, 11000.0, "cells/µL"),
        "Platelets": (150000.0, 450000.0, "cells/µL"),
    },
    "Diabetes": {
        "Fasting Glucose": (70.0, 99.0, "mg/dL"),
        "HbA1c": (4.0, 5.6, "%"),
        "Random Glucose": (70.0, 199.0, "mg/dL"),
    },
    "Kidney Disorders": {
        "Creatinine": (0.6, 1.3, "mg/dL"),
        "BUN": (7.0, 20.0, "mg/dL"),
        "eGFR": (90.0, 130.0, "mL/min/1.73m²"),
    },
    "Thyroid Disorders": {
        "TSH": (0.4, 4.0, "mIU/L"),
        "Free T4": (0.8, 1.8, "ng/dL"),
        "Free T3": (2.0, 4.4, "pg/mL"),
    },
}
def get_specialty_rules(specialty):
    return LAB_RULES.get(specialty, {})
def flag_lab_value(test_name, value, specialty):
    rule = get_specialty_rules(specialty).get(test_name)
    if not rule:
        return {"test": test_name, "value": value, "unit": "", "low": None,
                "high": None, "status": "unknown_test",
                "message": "No illustrative interval configured."}
    low, high, unit = rule
    status = "below_demo_range" if value < low else "above_demo_range" if value > high else "within_demo_range"
    return {"test": test_name, "value": value, "unit": unit, "low": low,
            "high": high, "status": status,
            "message": "Below illustrative range" if status == "below_demo_range"
            else "Above illustrative range" if status == "above_demo_range"
            else "Within illustrative range"}
