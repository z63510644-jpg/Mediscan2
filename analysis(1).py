"""Educational screening-pattern engine; not a diagnostic medical device."""
from medical_rules import flag_lab_value

def analyze_lab_values(specialty, lab_values, symptoms=None):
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
    values = {x["test"]: x["value"] for x in findings}
    pattern = "Insufficient data"
    disease = "Not enough data"
    screen = "inconclusive"

    if specialty == "Blood Disorders":
        hb, ferritin, mcv = values.get("Hemoglobin"), values.get("Ferritin"), values.get("MCV")
        if hb is not None and hb < 12 and ((ferritin is not None and ferritin < 15) or (mcv is not None and mcv < 80)):
            disease = "Possible iron-deficiency anemia"
            pattern = "Results show a pattern that can be consistent with iron-deficiency anemia."
            screen = "needs_confirmation"
        elif hb is not None and hb < 12:
            disease = "Low hemoglobin (cause undetermined)"
            pattern = "Hemoglobin is below the demo interval; more tests and clinical assessment are needed."
            screen = "abnormal_finding"
        elif hb is not None and ferritin is not None and mcv is not None:
            disease = "No anemia pattern detected in entered values"
            pattern = "The entered hemoglobin, ferritin and MCV do not show the demo pattern for iron-deficiency anemia."
            screen = "no_pattern"
    elif specialty == "Diabetes":
        a1c, fasting = values.get("HbA1c"), values.get("Fasting Glucose")
        if (a1c is not None and a1c >= 6.5) or (fasting is not None and fasting >= 126):
            disease = "Diabetes-range screening result"
            pattern = "One or more values meet a diabetes screening threshold; repeat/confirm testing and clinician review are required."
            screen = "needs_confirmation"
        elif (a1c is not None and 5.7 <= a1c < 6.5) or (fasting is not None and 100 <= fasting < 126):
            disease = "Prediabetes-range result"
            pattern = "Values fall in a higher-risk (prediabetes) screening range, not a confirmed diabetes diagnosis."
            screen = "risk_range"
        elif a1c is not None or fasting is not None:
            disease = "No diabetes-range result detected"
            pattern = "The entered glucose screening value(s) do not meet the demo thresholds for diabetes or prediabetes."
            screen = "no_pattern"
    elif specialty == "Kidney Disorders":
        egfr, creat = values.get("eGFR"), values.get("Creatinine")
        if (egfr is not None and egfr < 60) or (creat is not None and creat > 1.3):
            disease = "Abnormal kidney-function screening values"
            pattern = "At least one kidney-related value is outside the demo interval; a single test cannot diagnose chronic kidney disease."
            screen = "needs_confirmation"
        elif egfr is not None or creat is not None:
            disease = "No kidney-function flag detected"
            pattern = "The entered kidney-related value(s) do not show the demo abnormal pattern."
            screen = "no_pattern"
    elif specialty == "Thyroid Disorders":
        tsh, t4 = values.get("TSH"), values.get("Free T4")
        if tsh is not None and tsh > 4 and (t4 is None or t4 < 0.8):
            disease = "Possible hypothyroid pattern"
            pattern = "TSH and Free T4 show a pattern that may be associated with an underactive thyroid; clinical confirmation is needed."
            screen = "needs_confirmation"
        elif tsh is not None and tsh < 0.4 and t4 is not None and t4 > 1.8:
            disease = "Possible hyperthyroid pattern"
            pattern = "TSH and Free T4 show a pattern that may be associated with an overactive thyroid; clinical confirmation is needed."
            screen = "needs_confirmation"
        elif tsh is not None and t4 is not None:
            disease = "No clear thyroid pattern detected"
            pattern = "The entered TSH and Free T4 do not show the demo patterns for hypo- or hyperthyroidism."
            screen = "no_pattern"

    return {
        "specialty": specialty, "findings": findings, "flagged_findings": flagged,
        "possible_pattern": pattern, "disease_type": disease,
        "screening_status": screen,
        "result_title": "Review recommended" if screen in ("needs_confirmation", "abnormal_finding", "risk_range") else "No demo pattern detected",
        "result_summary": f"{len(flagged)} of {len(findings)} entered value(s) are outside illustrative ranges.",
        "recommendations": [
            "Use the reference interval printed by the laboratory that performed the test.",
            "Discuss abnormal or borderline results with a qualified healthcare professional.",
            "Do not start, stop, or change treatment based on this educational screening demo."
        ],
        "is_demo": True
    }

def run_analysis(data):
    return analyze_lab_values(data.get("specialty", ""), data.get("lab_values", {}), data.get("symptoms"))
