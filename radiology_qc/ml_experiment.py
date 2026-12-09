"""BuildML comparison on controlled, source-disjoint synthetic image pairs.

Training, validation and test are separate original-image populations.
No report text, patient data, labels inferred from audit rules or online APIs.
"""
from itertools import combinations
from io import BytesIO
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix
from buildml import Session
from .demo import phantom
from .inspect import _normalise, _dhash, distance

FEATURES=["hash_distance","mean_abs_difference","pixel_correlation","std_difference"]

def features(a,b):
    def canonical(im):
        return _normalise(np.asarray(im.convert("L").resize((64,64),Image.Resampling.LANCZOS)))
    aa,bb=canonical(a),canonical(b)
    x,y=aa.astype(float).ravel()/255,bb.astype(float).ravel()/255
    corr=float(np.corrcoef(x,y)[0,1]) if x.std()>0 and y.std()>0 else 0.
    return [distance(_dhash(aa),_dhash(bb)),float(np.abs(x-y).mean()),corr,abs(float(x.std()-y.std()))]

def pairs(start,n=36):
    originals=[phantom(s) for s in range(start,start+n)]
    rows=[]
    def add(a,b,label):
        rows.append(dict(zip(FEATURES,features(a,b)),target=label))
    for im in originals:
        buf=BytesIO();im.save(buf,format="JPEG",quality=55);buf.seek(0)
        with Image.open(buf) as jpeg:
            variants=[jpeg.copy(),ImageEnhance.Brightness(im).enhance(.6),
                      im.filter(ImageFilter.GaussianBlur(3)),im.resize((100,100)).resize((256,256)),
                      Image.fromarray(np.roll(np.asarray(im),7,axis=0))]
        for other in variants:
            add(im,other,1)
    for a,b in combinations(originals,2):
        add(a,b,0)
    return rows

def run():
    train,val,test=pairs(5000),pairs(6000),pairs(7000)
    frame=pd.DataFrame(train+val+test)
    a,b=len(train),len(train)+len(val)
    s=Session.ingest(frame).set_roles({**{k:"feature" for k in FEATURES},"target":"target"})
    s.inject_split(train_indices=list(range(a)),validation_indices=list(range(a,b)),test_indices=list(range(b,len(frame))))
    s.scale(method="standard")
    s.fit(LogisticRegression(max_iter=500,class_weight="balanced",random_state=42),task="classification")
    validation=s.evaluate(partition="validation")
    heldout=s.evaluate(partition="test")
    # Fixed hash-only baseline; selected on validation without test access.
    def baseline(rows,t):
        y=[r["target"] for r in rows]
        pred=[int(r["hash_distance"]<=t) for r in rows]
        return {"threshold":t,"precision":precision_score(y,pred,zero_division=0),
                "recall":recall_score(y,pred),"f1":f1_score(y,pred),
                "confusion":confusion_matrix(y,pred,labels=[0,1]).tolist()}
    threshold=max(range(0,33,2),key=lambda t:(baseline(val,t)["f1"],-t))
    def numeric(metrics):
        return {str(k):float(v) for k,v in metrics.items() if isinstance(v,(int,float,np.integer,np.floating)) and np.isfinite(v)}
    return {"scope":"Synthetic non-anatomical images, source-disjoint train/validation/test; no clinical claims",
            "source_counts":[36,36,36],"pair_counts":[a,len(val),len(test)],
            "feature_names":FEATURES,"buildml_validation":numeric(validation.metrics),
            "buildml_test":numeric(heldout.metrics),"hash_baseline_validation":baseline(val,threshold),
            "hash_baseline_test":baseline(test,threshold)}

if __name__=="__main__":
    result=run()
    Path("runs").mkdir(exist_ok=True)
    Path("runs/buildml-comparison.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
