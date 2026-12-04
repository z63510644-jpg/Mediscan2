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
