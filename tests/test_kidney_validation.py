import pytest
from validation import validate_lab_values

@pytest.mark.parametrize("field,value",[
 ("age",1),("age",120),("bp",40),("bp",250),("sc",0.1),("sc",30),
 ("hemo",3),("hemo",20),("sod",100),("sod",170),("pot",1.5),("pot",9)])
def test_ckd_numeric_bounds_accept_edges(field,value):
    assert validate_lab_values({field:value})[0]

@pytest.mark.parametrize("field,value",[
 ("age",0),("age",121),("bp",39),("bp",251),("sc",0.09),("sc",30.1),
 ("hemo",2.9),("hemo",20.1),("sod",99),("sod",171),("pot",1.4),("pot",9.1)])
def test_ckd_numeric_bounds_reject_out_of_range(field,value):
    valid,errors=validate_lab_values({field:value})
    assert not valid
    assert errors


# Full CKD sample used by the app's CKD demo selector.
CKD_DEMO_RECORD = {
    "age": 60, "bp": 90, "bgr": 74, "bu": 25, "sc": 1.1, "sod": 142,
    "pot": 3.2, "hemo": 12.2, "pcv": 39, "wc": 7800, "rc": 4.4,
    "sg": "1.015", "al": "3", "su": "0", "rbc": "Not provided",
    "pc": "Not provided", "pcc": "Not provided", "ba": "notpresent",
    "htn": "yes", "dm": "yes", "cad": "no", "appet": "good",
    "pe": "yes", "ane": "no",
}


def test_full_ckd_demo_record_passes_lab_validation():
    valid, errors = validate_lab_values(CKD_DEMO_RECORD)
    assert valid, errors


def test_ckd_categorical_fields_are_ignored_by_numeric_validation():
    categorical_values = {
        "sg": "1.025", "al": "0", "su": "0", "rbc": "normal",
        "pc": "normal", "pcc": "notpresent", "ba": "notpresent",
        "htn": "no", "dm": "no", "cad": "no", "appet": "good",
        "pe": "no", "ane": "no",
    }
    assert validate_lab_values(categorical_values) == (True, [])
