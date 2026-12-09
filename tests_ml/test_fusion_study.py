import numpy as np
from radiology_qc.fusion_study import choose_fresh,select_threshold,evaluate_test

def test_fresh_group_separation():
    candidates={f"{g}-{label}":(g,label) for g in range(550) for label in ("FRONTAL","LATERAL")}
    selected,n=choose_fresh(candidates)
    assert n==550 and len(selected)==600
    assert len({x[0] for x in selected.values()})==300
    groups={k:{g for g,_,p in selected.values() if p==k} for k in ("train","validation","test")}
    assert list(map(len,groups.values()))==[180,60,60]
    assert not (groups["train"]&groups["test"] or groups["train"]&groups["validation"] or groups["validation"]&groups["test"])

def test_threshold_refuses_unqualified_model():
    t,_=select_threshold((np.array([0,1,0,1]),np.array([.99,.99,.99,.99]),np.array([1,0,1,0])))
    assert t is None

def test_fusion_adds_image_evidence_to_multiview_caption():
    p=(np.array([0,1]),np.array([.99,.99]),np.array([0,1]))
    context=[{"group":0,"label":"FRONTAL"},{"group":0,"label":"LATERAL"}]
    reports=[{"caption_views":("PA","LATERAL")}]
    result=evaluate_test(p,context,reports,.9)["controlled_scenarios"]
    assert result["unchanged"]["fused_attention"]==0
    assert result["flipped_declaration"]["metadata_attention"]==0
    assert result["flipped_declaration"]["fused_attention"]==2
    assert result["wrong_study_link"]["fused_attention"]==2
    assert result["corrupted_caption"]["fused_attention"]==2
    assert result["missing_declaration"]["fused_attention"]==2
