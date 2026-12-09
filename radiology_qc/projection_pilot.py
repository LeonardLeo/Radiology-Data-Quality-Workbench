"""Public frontal/lateral research pilot. Export aggregate results only."""
import hashlib
import json
from collections import Counter,defaultdict
from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryFile
from urllib.request import Request,urlopen
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from buildml import Session
from .inspect import _normalise
from .openi_metadata import acquire,reconcile,image_id,IMAGES

PINNED={
 "FRONTAL":"1c28b124fe344f500bc53c9b6e01de035de589f7dce745cdd28897b9c8b30c62",
 "LATERAL":"8b8a686280fda5a545ce776a697023d539deacb532db56c779e6c4171e1c9659",
 "reports":"8fb6de7eec73d8c3665067ad4bb003ccd57f971ae316d2642e1627ac7268667a"}
IMAGE_ARCHIVE_SHA="baf3abfe19ba5d58efe69002aed1e71aa2e6d5efb3238db9adcac210ad44bdf2"
MAX_ARCHIVE=2*1024**3
MAX_EXPANDED=5*1024**3
MAX_IMAGE=32*1024**2
N_GROUPS=200

def stable(x):
    return hashlib.sha256(("20261209:"+str(x)).encode()).hexdigest()

def choose(candidates,n=N_GROUPS):
    groups=defaultdict(lambda:defaultdict(list))
    for ident,(g,label) in candidates.items():groups[g][label].append(ident)
    eligible=[g for g,p in groups.items() if p.get("FRONTAL") and p.get("LATERAL")]
    selected=sorted(eligible,key=stable)[:n]
    out={}
    for k,g in enumerate(selected):
        partition="train" if k<int(.6*len(selected)) else "validation" if k<int(.8*len(selected)) else "test"
        for label in ("FRONTAL","LATERAL"):
            ident=min(groups[g][label],key=stable)
            out[ident]=(g,label,partition)
    return out,len(eligible)

def acquire_images(file):
    digest=hashlib.sha256();size=0
    with urlopen(Request(IMAGES,headers={"User-Agent":"Radiology-QC research validation"}),timeout=60) as stream:
        advertised=stream.headers.get("Content-Length")
        if advertised and int(advertised)>MAX_ARCHIVE:raise ValueError("Image archive too large")
        while chunk:=stream.read(1024*1024):
            size+=len(chunk)
            if size>MAX_ARCHIVE:raise ValueError("Image archive limit")
            digest.update(chunk);file.write(chunk)
    if digest.hexdigest()!=IMAGE_ARCHIVE_SHA:raise ValueError("Image archive changed")
    file.seek(0)
    if file.read(2)!=b"\x1f\x8b":raise ValueError("Image archive is not gzip")
    file.seek(0)
    return {"url":IMAGES,"bytes":size,"sha256":digest.hexdigest()}

def image_features(raw):
    with Image.open(BytesIO(raw)) as im:
        if not (0<im.width<=4096 and 0<im.height<=4096) or getattr(im,"n_frames",1)!=1:raise ValueError("Image dimensions or frames")
        mode=im.mode
        if mode in {"RGB","RGBA","P"}:im=im.convert("L")
        elif mode not in {"L","I","I;16","I;16B"}:raise ValueError("Image mode")
        a=_normalise(np.asarray(im))
        pixel=hashlib.sha256(str(a.shape).encode()+a.tobytes()).hexdigest()
        image=Image.fromarray(a)
        w,h=image.size
        image=image.crop((int(.08*w),int(.08*h),int(.92*w),int(.92*h)))
        x=np.asarray(image.resize((64,64),Image.Resampling.LANCZOS),dtype=float)/255
        pooled=x.reshape(8,8,8,8).mean(axis=(1,3)).ravel()
        vertical=np.abs(np.diff(x,axis=0)).mean(axis=1)
        horizontal=np.abs(np.diff(x,axis=1)).mean(axis=0)
        edge=np.array([v.mean() for v in np.array_split(vertical,8)]+[v.mean() for v in np.array_split(horizontal,8)])
        values={"aspect":float(np.log(w/h)),**{f"pixel_{i:02}":float(v) for i,v in enumerate(pooled)},**{f"edge_{i:02}":float(v) for i,v in enumerate(edge)}}
        return values,pixel,mode

def load_selected(file,selected,with_context=False):
    records={};duplicates=set();counts=Counter();modes=Counter();expanded=0;seen=set()
    with tarfile.open(fileobj=file,mode="r|gz") as tar:
        for member in tar:
            counts["archive_members"]+=1
            if counts["archive_members"]>20000:raise ValueError("Image member limit")
            if not member.isfile():continue
            expanded+=member.size
            if expanded>MAX_EXPANDED:raise ValueError("Image archive expansion limit")
            if not member.name.lower().endswith(".png"):continue
            if Path(member.name).name.startswith("._") or "__MACOSX" in Path(member.name).parts:continue
            ident=image_id(Path(member.name).name)
            if ident not in selected:continue
            if ident in seen:
                duplicates.add(ident);continue
            seen.add(ident)
            if member.size>MAX_IMAGE:
                counts["unsupported_selected_images"]+=1;continue
            raw=tar.extractfile(member).read(MAX_IMAGE+1)
            try:
                if len(raw)>MAX_IMAGE:raise ValueError("Image size")
                features,pixel,mode=image_features(raw)
            except (OSError,ValueError,TypeError):counts["unsupported_selected_images"]+=1;continue
            records[ident]=(features,pixel,hashlib.sha256(raw).hexdigest())
            modes[mode]+=1
    for ident in duplicates:records.pop(ident,None)
    by_pixel=Counter(v[1] for v in records.values());by_byte=Counter(v[2] for v in records.values())
    excluded=set()
    for ident,(g,_,_) in selected.items():
        if ident not in records or by_pixel[records[ident][1]]>1 or by_byte[records[ident][2]]>1:excluded.add(g)
    out={"train":[],"validation":[],"test":[]};groups=defaultdict(set);context={k:[] for k in out}
    for ident,(g,label,partition) in selected.items():
        if g in excluded:continue
        out[partition].append({**records[ident][0],"target":int(label=="LATERAL")})
        groups[partition].add(g)
        context[partition].append({"group":g,"label":label})
    assert not(groups["train"]&groups["validation"] or groups["train"]&groups["test"] or groups["validation"]&groups["test"])
    inventory={**counts,"image_modes":dict(modes),"selected_images":len(selected),"decoded_selected":len(records),
                "excluded_report_groups":len(excluded),"retained_report_groups":{k:len(v) for k,v in groups.items()},
                "retained_images":{k:len(v) for k,v in out.items()}}
    return (out,inventory,context) if with_context else (out,inventory)

def fit_models(parts):
    train,val,test=(parts[k] for k in ("train","validation","test"))
    if min(len(train),len(val),len(test))<40:raise ValueError("Insufficient retained groups")
    frame=pd.DataFrame(train+val+test);a,b=len(train),len(train)+len(val)
    all_features=[x for x in frame.columns if x!="target"]
    results={}
    for label,features in {"aspect_only":["aspect"],"pixels_and_edges":[x for x in all_features if x!="aspect"],"combined":all_features}.items():
        s=Session.ingest(frame[features+["target"]]).set_roles({**{x:"feature" for x in features},"target":"target"})
        s.inject_split(train_indices=list(range(a)),validation_indices=list(range(a,b)),test_indices=list(range(b,len(frame))))
        s.scale(method="standard")
        s.fit(LogisticRegression(max_iter=1000,random_state=42),task="classification")
        results[label]={}
        for part in ("validation","test"):
            result=s.evaluate(partition=part)
            results[label][part]={str(k):float(v) for k,v in result.metrics.items() if isinstance(v,(int,float,np.integer,np.floating)) and np.isfinite(v)}
    return results

def main():
    sources,sets,reports=acquire()
    if any(sources.get(k,{}).get("sha256")!=v for k,v in PINNED.items()):raise ValueError("Metadata source mismatch")
    reconciliation,candidates=reconcile(sets["FRONTAL"],sets["LATERAL"],reports)
    selected,eligible=choose(candidates)
    with TemporaryFile() as file:
        archive=acquire_images(file);parts,inventory=load_selected(file,selected)
    result={"source":archive,"metadata_hashes":PINNED,"eligible_paired_report_groups":eligible,"inventory":inventory,
            "models":fit_models(parts),"scope":"Independent NLM frontal/lateral labels; report-group-disjoint, not verified patient-disjoint. Balanced paired-report subset. No AP/PA differentiation, clinical claims or raw data export."}
    Path("runs").mkdir(exist_ok=True)
    Path("runs/projection-pilot.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
