import pytest
from radiology_qc.journal import Journal

def test_atomic_snapshot(tmp_path):
    j=Journal(tmp_path/"journal.sqlite")
    a=j.record("a","defer","review again",0)
    b=j.record("a","confirmed","confirmed after inspection",1)
    latest,history=j.snapshot()
    assert latest["a"]==b
    assert history==[a,b]
    assert a["revision"]==1 and b["revision"]==2

def test_malformed_decision(tmp_path):
    j=Journal(tmp_path/"journal.sqlite")
    with pytest.raises(ValueError):j.record("a",[],"bad type",0)
