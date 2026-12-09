import numpy as np
import pytest
from itertools import combinations
from radiology_qc.report_views import extract_views,contradicts,compatible
from radiology_qc.duplicate_index import pairs
from radiology_qc.inspect import distance
from radiology_qc.audit import audit
from radiology_qc.demo import generate

@pytest.mark.parametrize("text,expected",[
("TECHNIQUE: PA and lateral chest views.\nCOMPARISON: Prior AP film.",("LATERAL","PA")),
("EXAM: Anteroposterior chest.",("AP",)),
("FINDINGS: lateral opacity.\nIMPRESSION: no AP view.",()),
("TECHNIQUE: Prior PA film. No lateral view. Recommend AP.",()),
("TECHNIQUE: PA chest.\nHISTORY: prior lateral view.",("PA",)),
("PROCEDURE: Left lateral.",("LATERAL",)),
("Unheaded AP chest",()),
("TECHNIQUE: Frontal view.",("FRONTAL",)),
])
def test_explicit_technique(text,expected):
    assert extract_views(text)==expected

def test_view_family():
    assert compatible("LL","LATERAL")
    assert compatible("PA","FRONTAL")
    assert not compatible("AP","PA")
    assert not contradicts("LATERAL",("PA","LATERAL"))
    assert contradicts("AP",("PA","LATERAL"))

def test_exhaustive_index():
    rng=np.random.default_rng(21)
    rows=[]
    for i in range(140):
        h=int.from_bytes(rng.bytes(16),"big")
        if i in (2,3,4,5): h=int(rows[0]["features"]["dhash"],16)^((1<<(i+1))-1)
        rows.append({"features":{"sha256":str(i),"display_sha256":str(i),"dhash":f"{h:032x}","display_std":30}})
    rows[3]["features"]["sha256"]="0"
    rows[4]["features"]["display_sha256"]="0"
    rows[5]["features"]["display_std"]=0
    for threshold in (0,4,8,16):
        actual=set(pairs(rows,threshold));expected=set()
        for i,j in combinations(range(len(rows)),2):
            a,b=(rows[k]["features"] for k in (i,j))
            d=distance(a["dhash"],b["dhash"])
            if a["sha256"]==b["sha256"]:expected.add((i,j,"exact_duplicate",None))
            elif a["display_sha256"]==b["display_sha256"]:expected.add((i,j,"display_duplicate",None))
            elif min(a["display_std"],b["display_std"])>=5 and d<=threshold:expected.add((i,j,"near_duplicate",d))
        assert actual==expected

def test_partition_leakage_and_report(tmp_path):
    m,_=generate(tmp_path);out=audit(tmp_path,m)
    f=[x for x in out["findings"] if x["rule"]=="partition_overlap"]
    assert len(f)==1 and f[0]["records"]==["R-019","R-021"]
    assert [r for r in out["records"] if r["id"]=="R-003"][0]["technique_views"]==["LATERAL"]
    assert "Lateral chest view" not in str(out)

def test_corrupt_identity_changes(tmp_path):
    m,_=generate(tmp_path);r=m[16];a=audit(tmp_path,[r])
    (tmp_path/r["image"]).write_bytes(b"another malformed image")
    b=audit(tmp_path,[r])
    assert a["findings"][0]["id"]!=b["findings"][0]["id"]
