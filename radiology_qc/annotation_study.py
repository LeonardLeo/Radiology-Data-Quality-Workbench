"""Budget-matched BuildML active-learning experiment on source-separated real images.

Labels come from controlled same-source transformations versus different-image
comparisons, not from human adjudication. Only aggregate outcomes are exported.
"""
import json
from pathlib import Path
from tempfile import TemporaryFile
import numpy as np
import pandas as pd
from buildml import Session
from .public_similarity import acquire,load,population,EXPECTED_SHA,FEATURES

# Exclude aspect ratio: it is constant by construction for positive pairs.
COLUMNS=[x for x in FEATURES if x!="aspect_difference"]
SEEDS=(17,31,53,79,101)
BUDGET=48
BATCH=8
INITIAL_PER_CLASS=4

def make_split(images,seed):
    order=np.random.default_rng(seed).permutation(len(images))
    a,b=int(.6*len(images)),int(.8*len(images))
    parts=[order[:a],order[a:b],order[b:]]
    assert len(set().union(*(set(p) for p in parts)))==len(images)
    assert sum(map(len,parts))==len(images)
    return [population([images[i] for i in p])[0] for p in parts]

def initialise(parts,seed):
    train,val,test=parts
    frame=pd.DataFrame(train+val+test)[COLUMNS+["target"]]
    frame["target"]=frame["target"].map({0:"different_source",1:"same_source"})
    truth=frame["target"].copy()
    rng=np.random.default_rng(seed)
    initial=set()
    for label in ("different_source","same_source"):
        available=np.flatnonzero(truth.iloc[:len(train)].to_numpy()==label)
        initial.update(int(i) for i in rng.choice(available,INITIAL_PER_CLASS,replace=False))
    mask=[i for i in range(len(train)) if i not in initial]
    frame.loc[mask,"target"]=None
    return frame,truth,initial

def session_for(frame,parts,seed):
    n,m=len(parts[0]),len(parts[0])+len(parts[1])
    session=Session.ingest(frame.copy(deep=True)).set_roles({**{x:"feature" for x in COLUMNS},"target":"target"})
    session.inject_split(train_indices=list(range(n)),validation_indices=list(range(n,m)),test_indices=list(range(m,len(frame))))
    # Unlabelled TRAIN features are available to both strategies; no holdout fit.
    session.scale(method="standard")
    fit=session.active_learning.fit(strategy="margin",base_estimator="logistic_regression",batch_size=BATCH,label_budget=BUDGET,random_state=seed)
    assert fit.n_labeled_train==INITIAL_PER_CLASS*2
    assert fit.n_unlabeled_pool==n-INITIAL_PER_CLASS*2
    return session

def evaluate(session,partition,expected):
    ev=session.active_learning.evaluate(partition=partition)
    assert ev.n_labeled_eval==expected and ev.n_unlabeled_eval==0
    return {k:float(ev.metrics[k]) for k in ("accuracy","f1_macro","recall_macro")}

def run_policy(parts,frame,truth,initial,seed,policy):
    session=session_for(frame,parts,seed)
    remaining=set(range(len(parts[0])))-initial
    rng=np.random.default_rng(seed+10000)
    curve=[]
    for used in range(0,BUDGET+1,BATCH):
        curve.append({"additional_labels":used,"total_labels":used+len(initial),
                      "validation":evaluate(session,"validation",len(parts[1]))})
        if used==BUDGET:break
        if policy=="margin":
            query=session.active_learning.suggest_query(batch_size=BATCH)
            indices=[int(i) for i in query.indices]
        else:
            indices=[int(i) for i in rng.choice(sorted(remaining),BATCH,replace=False)]
        assert len(indices)==BATCH and len(set(indices))==BATCH and set(indices)<=remaining
        # Simulation-only oracle; unseen targets are never passed into fit.
        result=session.active_learning.label_rows(indices=indices,labels=[truth.iloc[i] for i in indices])
        assert result.n_newly_labeled==BATCH
        assert result.n_labeled_now==used+BATCH+len(initial)
        assert result.budget_remaining==BUDGET-used-BATCH
        remaining.difference_update(indices)
    # Predeclared final budget only: no test-based policy or stopping selection.
    return {"curve":curve,"test_final":evaluate(session,"test",len(parts[2]))}

def experiment(images):
    trials=[]
    for seed in SEEDS:
        parts=make_split(images,seed)
        frame,truth,initial=initialise(parts,seed)
        trials.append({"split_seed":seed,"pair_counts":list(map(len,parts)),
                       **{p:run_policy(parts,frame,truth,initial,seed,p) for p in ("margin","random")}})
    def summary(values):
        v=np.asarray(values,dtype=float)
        return {"mean":float(v.mean()),"min":float(v.min()),"max":float(v.max())}
    curve=[]
    for i,n in enumerate(range(0,BUDGET+1,BATCH)):
        curve.append({"additional_labels":n,"total_labels":n+INITIAL_PER_CLASS*2,
                      **{p:summary([t[p]["curve"][i]["validation"]["f1_macro"] for t in trials]) for p in ("margin","random")}})
    tests={p:summary([t[p]["test_final"]["f1_macro"] for t in trials]) for p in ("margin","random")}
    differences=[t["margin"]["test_final"]["f1_macro"]-t["random"]["test_final"]["f1_macro"] for t in trials]
    return {"source_archive_sha256":EXPECTED_SHA,"split_seeds":list(SEEDS),
            "initial_labels":INITIAL_PER_CLASS*2,"additional_label_budget":BUDGET,"batch_size":BATCH,
            "features":COLUMNS,"validation_curve":curve,"final_test_macro_f1":tests,
            "paired_final_test_difference":summary(differences),
            "margin_wins":sum(x>1e-12 for x in differences),"ties":sum(abs(x)<=1e-12 for x in differences),
            "random_wins":sum(x< -1e-12 for x in differences),"trials":trials,
            "scope":"Simulated same-source versus different-image labels on real frontal radiographs. Source-image disjoint per split, not verified patient-disjoint. Pair rows and repeated splits are dependent; ranges are descriptive, not confidence intervals. Initial balanced seeds use oracle labels. No human time-saving or clinical effectiveness claim."}

def main():
    with TemporaryFile() as f:
        acquire(f);images,inventory=load(f)
    result={"inventory":inventory,**experiment(images)}
    Path("runs").mkdir(exist_ok=True)
    Path("runs/annotation-study.json").write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!="trials"},indent=2))

if __name__=="__main__":main()
