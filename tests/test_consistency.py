import pytest
from radiology_qc.consistency import triage

def test_wrong_study_excluded():
    r=triage("PA","mismatch",("LATERAL",),structured="LATERAL")
    assert r["conflicts"]==["report_link_mismatch"]

def test_multiview_not_false_conflict():
    r=triage("PA","matched",("PA","LATERAL"),dicom="PA")
    assert r["status"]=="no_observed_conflict"

def test_distinct_projection_sources():
    r=triage("PA","matched",("LATERAL",),structured="PA",dicom="AP")
    assert set(r["conflicts"])=={"report_technique_conflict","structured_technique_conflict","dicom_view_conflict"}

def test_model_abstention():
    r=triage("PA","matched",("PA",),model={"label":"LATERAL","confidence":.7},threshold=.9)
    assert r["status"]=="model_abstained" and not r["conflicts"]

def test_model_candidate_conflict_not_correction():
    r=triage("PA","matched",("PA","LATERAL"),model={"label":"LATERAL","confidence":.99},threshold=.9)
    assert r["status"]=="review_conflict" and r["conflicts"]==["image_model_conflict"]

def test_model_no_threshold_never_accepted():
    assert triage("PA","matched",("PA",),model={"label":"FRONTAL","confidence":1})["model_state"]=="abstained"

def test_missing_evidence():
    assert triage("","missing")["status"]=="insufficient_evidence"
    assert triage("PA","matched",())["status"]=="insufficient_evidence"

@pytest.mark.parametrize("confidence",[float("nan"),float("inf"),.3,1.1,True,"0.9"])
def test_reject_invalid_confidence(confidence):
    with pytest.raises(ValueError):triage("PA","matched",("PA",),model={"label":"FRONTAL","confidence":confidence},threshold=.9)
