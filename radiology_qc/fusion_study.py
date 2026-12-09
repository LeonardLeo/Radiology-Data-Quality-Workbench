"""Controlled multimodal consistency research on a fresh set of real reports.

This is a corruption-injection experiment, not clinical error adjudication.
Only aggregate outcomes leave the process. Image predictions remain experimental.
"""
from collections import Counter,defaultdict
import json
from pathlib import Path
from tempfile import TemporaryFile
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score,f1_score
from .projection_pilot import PINNED,IMAGE_ARCHIVE_SHA,choose,stable,acquire_images,load_selected
from .openi_metadata import acquire,reconcile
from .consistency import family,triage

N_GROUPS=300
PILOT_GROUPS=200
THRESHOLDS=(.5,.6,.7,.8,.85,.9,.95,.97,.99)
MIN_VALIDATION_ACCURACY=.98
MIN_VALIDATION_COVERAGE=.7

def choose_fresh(candidates):
    old,_=choose(candidates,PILOT_GROUPS)
    combined,eligible=choose(candidates,PILOT_GROUPS+N_GROUPS)
    old_groups={v[0] for v in old.values()}
    fresh_groups=sorted({v[0] for v in combined.values()}-old_groups,key=stable)
    if len(fresh_groups)!=N_GROUPS:raise ValueError("Fresh group target not met")
    ranks={g:i for i,g in enumerate(fresh_groups)}
    selected={}
    for ident,(g,label,_) in combined.items():
        if g not in ranks:continue
        i=ranks[g]
        partition="train" if i<180 else "validation" if i<240 else "test"
        selected[ident]=(g,label,partition)
    assert len(selected)==2*N_GROUPS and not old_groups.intersection(ranks)
    return selected,eligible

def fit(parts):
    frame={k:pd.DataFrame(v) for k,v in parts.items()}
    if any(len(frame[k])<80 for k in ("train","validation","test")):raise ValueError("Too few retained rows")
    columns=[k for k in frame["train"].columns if k not in {"target","aspect"}]
    # Independent sklearn implementation of the fixed pixel/edge approach.
    pipeline=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42))
    pipeline.fit(frame["train"][columns],frame["train"]["target"])
    predictions={}
    for k in ("validation","test"):
        prob=pipeline.predict_proba(frame[k][columns])
        predictions[k]=(pipeline.classes_[prob.argmax(axis=1)],prob.max(axis=1),frame[k]["target"].to_numpy())
    return predictions

def select_threshold(validation):
    labels,confidence,truth=validation
    choices=[]
    for t in THRESHOLDS:
        accepted=confidence>=t
        coverage=float(accepted.mean())
        accuracy=float((labels[accepted]==truth[accepted]).mean()) if accepted.any() else None
        choices.append({"threshold":t,"coverage":coverage,"accepted_accuracy":accuracy})
    valid=[r for r in choices if r["coverage"]>=MIN_VALIDATION_COVERAGE and r["accepted_accuracy"] is not None and r["accepted_accuracy"]>=MIN_VALIDATION_ACCURACY]
    best=max(valid,key=lambda r:(r["coverage"],-r["threshold"])) if valid else None
    return best["threshold"] if best else None,choices

def attention(status):
    return status in {"review_conflict","insufficient_evidence"}

def assessment(declared,link,views,model,threshold):
    metadata=triage(declared,link,views)
    fused=triage(declared,link,views,model=model,threshold=threshold)
    image_flag=not family(declared) or (threshold is not None and model["confidence"]>=threshold and family(declared)!=model["label"])
    return {"metadata":attention(metadata["status"]),"image":bool(image_flag),"fused":attention(fused["status"]),
            "fused_status":fused["status"]}

def scenarios(label,views):
    other="LATERAL" if label=="FRONTAL" else "FRONTAL"
    return {"unchanged":(label,"matched",views),
            "flipped_declaration":(other,"matched",views),
            "corrupted_caption":(label,"matched",(other,)),
            "wrong_study_link":(label,"mismatch",views),
            "missing_declaration":("","matched",views)}

def evaluate_test(prediction,context,reports,threshold):
    labels,confidence,truth=prediction
    accepted=(confidence>=threshold) if threshold is not None else np.zeros(len(truth),dtype=bool)
    natural=Counter()
    controlled=defaultdict(Counter)
    eligible_groups=set()
    for i,row in enumerate(context):
        label=row["label"]
        assert int(label=="LATERAL")==truth[i]
        views=tuple(sorted({family(v) for v in reports[row["group"]].get("caption_views",())}-{None}))
        model={"label":"LATERAL" if labels[i] else "FRONTAL","confidence":float(confidence[i])}
        a=assessment(label,"matched",views,model,threshold)
        natural[a["fused_status"]]+=1
        # Controlled faults start only from captions that support the reference label.
        # Unchanged controls are not selected using image predictions.
        if label not in views:continue
        eligible_groups.add(row["group"])
        for case,(declared,link,caption) in scenarios(label,views).items():
            score=assessment(declared,link,caption,model,threshold)
            c=controlled[case];c["cases"]+=1
            for k in ("metadata","image","fused"):c[k+"_attention"]+=score[k]
            c["fused_abstained"]+=score["fused_status"]=="model_abstained"
            if case=="flipped_declaration":
                c["caption_supports_both"]+=len(views)==2
    return {"test_accuracy":float(accuracy_score(truth,labels)),
            "test_macro_f1":float(f1_score(truth,labels,average="macro")),
            "accepted_coverage":float(accepted.mean()),
            "accepted_accuracy":float((truth[accepted]==labels[accepted]).mean()) if accepted.any() else None,
            "natural_observation_counts":dict(natural),
            "controlled_eligible_report_groups":len(eligible_groups),
            "controlled_scenarios":{k:dict(v) for k,v in controlled.items()}}

def main():
    sources,sets,reports=acquire()
    if any(sources.get(k,{}).get("sha256")!=v for k,v in PINNED.items()):raise ValueError("Metadata source mismatch")
    _,candidates=reconcile(sets["FRONTAL"],sets["LATERAL"],reports)
    selected,eligible=choose_fresh(candidates)
    with TemporaryFile() as file:
        archive=acquire_images(file)
        parts,inventory,context=load_selected(file,selected,with_context=True)
    predictions=fit(parts)
    threshold,choices=select_threshold(predictions["validation"])
    result={"image_archive":archive,"metadata_hashes":PINNED,"excluded_original_pilot_report_groups":PILOT_GROUPS,
            "eligible_source_groups":eligible,"inventory":inventory,"validation_threshold_candidates":choices,
            "selected_threshold":threshold,**evaluate_test(predictions["test"],context["test"],reports,threshold),
            "scope":"Fresh report groups relative to the first pilot. Independent sklearn pixel/edge logistic implementation. Real image/caption evidence plus controlled metadata corruptions. No patient-disjoint or cross-archive claim. Natural disagreements are not adjudicated errors. No automatic correction, raw records, features or model export."}
    Path("runs").mkdir(exist_ok=True)
    Path("runs/fusion-study.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
