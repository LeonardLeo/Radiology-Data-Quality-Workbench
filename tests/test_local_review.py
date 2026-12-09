import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from radiology_qc.demo import generate
from radiology_qc.audit import audit
from radiology_qc.local_review import init,load,page,inspect,decide,summary,private_path
from radiology_qc.journal import Journal,Conflict

def test_private_review_roundtrip(tmp_path):
    collection=tmp_path/"collection";generate(collection)
    workspace=tmp_path/"review"
    result=init(collection,workspace)
    assert result["summary"]["records"]==30
    data,j=load(workspace)
    assert data["mode"]=="authorised_local"
    assert "No clinical interpretation" not in (workspace/"audit.json").read_text()
    assert all(r["preview"] is None for r in data["records"])
    rows=page(data,j,status="pending",limit=2)
    assert len(rows["items"])==2 and rows["total"]==16
    ident=rows["items"][0]["id"]
    assert inspect(data,j,ident)["latest"] is None
    decide(data,j,ident,"defer","Check source",0)
    assert summary(data,j)["resolved"]==0
    decide(data,j,ident,"confirmed","Evidence inspected",1)
    assert summary(data,j)["resolved"]==1
    with pytest.raises(Conflict):decide(data,j,ident,"dismissed","Stale",1)
    assert len(inspect(data,j,ident)["history"])==2
    with pytest.raises(ValueError):decide(data,j,"missing","confirmed","Invalid",0)
    with pytest.raises(ValueError):init(collection,workspace)
    with pytest.raises(ValueError):init(collection,collection/"review")

def test_git_workspace_rejected(tmp_path):
    (tmp_path/".git").mkdir()
    with pytest.raises(ValueError):private_path(tmp_path/"review")

def test_wrong_report_excluded_from_view_evidence(tmp_path):
    m,_=generate(tmp_path)
    r=m[0];r["report"]={"study":"wrong","view":"LATERAL","text":"TECHNIQUE: lateral"}
    out=audit(tmp_path,[r])
    assert out["records"][0]["report_link"]=="mismatch"
    assert out["records"][0]["technique_views"]==[]
    assert {f["rule"] for f in out["findings"]}=={"study_mismatch"}

def test_journal_concurrent_same_revision(tmp_path):
    j=Journal(tmp_path/"j.sqlite")
    barrier=Barrier(8)
    def contender(i):
        barrier.wait(timeout=10)
        try:return j.record("finding","confirmed",f"writer {i}",0)
        except Conflict:return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes=list(pool.map(contender,range(8)))
    assert sum(x is not None for x in outcomes)==1
    latest,history=j.snapshot()
    assert len(history)==1 and latest["finding"]["revision"]==1

def test_snapshot_integrity(tmp_path):
    collection=tmp_path/"collection";generate(collection)
    workspace=tmp_path/"review";init(collection,workspace)
    p=workspace/"audit.json";p.write_bytes(p.read_bytes()+b" ")
    with pytest.raises(ValueError,match="integrity"):load(workspace)
