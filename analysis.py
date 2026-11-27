"""Educational pattern analysis. Never use as a clinical diagnosis."""
from medical_rules import get_specialty_rules, flag_lab_value

def analyze_lab_values(specialty, lab_values, symptoms=None):
    rules = get_specialty_rules(specialty)
    findings = []
    for name, raw in (lab_values or {}).items():
        if raw is None or raw == "":
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        findings.append(flag_lab_value(name, value, specialty))

    flagged = [x for x in findings if x["status"] in ("below_demo_range", "above_demo_range")]
    possible_pattern = "Insufficient data to suggest a pattern"
    if specialty == "Blood Disorders":
        low_hb = any(x["test"] == "Hemoglobin" and x["status"] == "below_demo_range" for x in flagged)
        low_ferritin = any(x["test"] == "Ferritin" and x["status"] == "below_demo_range" for x in flagged)
        low_mcv = any(x["test"] == "MCV" and x["status"] == "below_demo_range" for x in flagged)
        if low_hb and (low_ferritin or low_mcv):
            possible_pattern = "Pattern may be consistent with iron-deficiency anemia"
        elif low_hb:
            possible_pattern = "Low hemoglobin pattern; cause cannot be determined"
    elif specialty == "Diabetes":
        a1c = next((x["value"] for x in findings if x["test"] == "HbA1c"), None)
        glucose = next((x["value"] for x in findings if x["test"] == "Fasting Glucose"), None)
        if a1c is not None and a1c >= 6.5 or glucose is not None and glucose >= 126:
            possible_pattern = "Values are in a range that warrants assessment for diabetes"
        elif a1c is not None and 5.7 <= a1c < 6.5 or glucose is not None and 100 <= glucose < 126:
            possible_pattern = "Values may indicate increased diabetes risk (prediabetes range)"
        elif findings:
            possible_pattern = "No diabetes-range pattern in the entered values"
    elif specialty == "Kidney Disorders":
        egfr = next((x["value"] for x in findings if x["test"] == "eGFR"), None)
        creat = next((x["value"] for x in findings if x["test"] == "Creatinine"), None)
        if egfr is not None and egfr < 60 or creat is not None and creat > 1.3:
            possible_pattern = "Kidney-related values are abnormal and need clinical review"
        elif findings:
            possible_pattern = "No clear kidney-related abnormal pattern in the entered values"
    elif specialty == "Thyroid Disorders":
        tsh = next((x["value"] for x in findings if x["test"] == "TSH"), None)
        t4 = next((x["value"] for x in findings if x["test"] == "Free T4"), None)
        if tsh is not None and tsh > 4 and (t4 is None or t4 < 0.8):
            possible_pattern = "Pattern may suggest an underactive thyroid; confirm clinically"
        elif tsh is not None and tsh < 0.4 and t4 is not None and t4 > 1.8:
            possible_pattern = "Pattern may suggest an overactive thyroid; confirm clinically"
        elif findings:
            possible_pattern = "No clear thyroid pattern in the entered values"
    return {
        "specialty": specialty, "findings": findings, "flagged_findings": flagged,
        "possible_pattern": possible_pattern,
        "result_title": "Values need review" if flagged else "No demo-range flags",
        "result_summary": f"{len(flagged)} of {len(findings)} entered value(s) are outside illustrative ranges.",
        "recommendations": [
            "Compare results with the reference intervals printed by the performing laboratory.",
            "Discuss abnormal values and symptoms with a qualified healthcare professional.",
            "Do not start, stop, or change treatment based on this educational demo."
        ],
        "is_demo": True
    }

def run_analysis(data):
    return analyze_lab_values(data.get("specialty", ""), data.get("lab_values", {}), data.get("symptoms"))
