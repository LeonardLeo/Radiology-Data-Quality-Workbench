"""Aggregate-only research experiment on the pinned NLM frontal subset.

Same-source controlled transformations are positive pairs; different archive
images are comparison pairs, not independently adjudicated clinical negatives.
No source images, identifiers, feature rows or model bundles are exported.
"""
from collections import Counter
import hashlib
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryFile
from urllib.request import Request, urlopen
from zipfile import ZipFile
import numpy as np
import pandas as pd
from PIL import Image, ImageEnhance, ImageFilter, UnidentifiedImageError
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score
from buildml import Session
from .inspect import _normalise, _dhash, distance
from .nlm_probe import URL, MAX_ARCHIVE, MAX_TOTAL, MAX_FILES, MAX_MEMBER

EXPECTED_SHA = "ebbeb9b01077839f2aed2925260ec8bd17a95416afcacfca5b775923a478387e"
FEATURES = ["hash_distance","mean_abs_difference","pixel_correlation","std_difference",
            "gradient_correlation","aspect_difference"]

def acquire(file):
    h=hashlib.sha256(); n=0
    with urlopen(Request(URL,headers={"User-Agent":"Radiology-QC research validation"}),timeout=45) as stream:
        while block:=stream.read(1024*1024):
            n+=len(block)
            if n>MAX_ARCHIVE: raise ValueError("Archive limit")
            h.update(block); file.write(block)
    if h.hexdigest()!=EXPECTED_SHA: raise ValueError("Source archive changed")
    file.seek(0)

def load(file):
    images=[]; modes=Counter(); suffixes=Counter(); seen=set(); duplicates=0; sidecars=0; invalid=0; other_types=Counter()
    with ZipFile(file) as z:
        entries=z.infolist()
        if len(entries)>MAX_FILES or sum(x.file_size for x in entries)>MAX_TOTAL:
            raise ValueError("Archive expansion limit")
        for item in sorted(entries,key=lambda x:x.filename):
            suffix=PurePosixPath(item.filename).suffix.lower()
            if suffix not in {".png",".jpg",".jpeg"}: continue
            suffixes[suffix]+=1
            parts=PurePosixPath(item.filename).parts
            if "__MACOSX" in parts or PurePosixPath(item.filename).name.startswith("._"):
                sidecars+=1; continue
            if item.file_size>MAX_MEMBER: raise ValueError("Image member limit")
            with z.open(item) as s: raw=s.read(MAX_MEMBER+1)
            if len(raw)>MAX_MEMBER: raise ValueError("Image read limit")
            try: image=Image.open(BytesIO(raw))
            except UnidentifiedImageError:
                invalid+=1;continue
            with image as im:
                modes[im.mode]+=1
                if im.mode not in {"L","I","I;16","I;16B"}: continue
                if not (0<im.width<=4096 and 0<im.height<=4096): raise ValueError("Image dimension limit")
                a=_normalise(np.asarray(im))
                # Full canonical digest for excluding repeated display images.
                digest=hashlib.sha256(str(a.shape).encode()+a.tobytes()).hexdigest()
                if digest in seen: duplicates+=1; continue
                seen.add(digest)
                # Only low-resolution arrays are retained during experiment.
                images.append((Image.fromarray(a).resize((192,192),Image.Resampling.LANCZOS),im.width/im.height))
    if len(images)+duplicates!=55: raise ValueError("Grayscale radiograph count does not reconcile")
    return images,{"image_modes":dict(modes),"suffix_counts":dict(suffixes),"distinct_display_images":len(images),"excluded_identical_displays":duplicates,"archive_sidecars":sidecars,"invalid_image_members":invalid}

def transform(im):
    buf=BytesIO();im.save(buf,format="JPEG",quality=45);buf.seek(0)
    with Image.open(buf) as jpeg: compressed=jpeg.copy()
    a=np.array(im)
    shifted=np.zeros_like(a);shifted[8:,5:]=a[:-8,:-5]
    return {"jpeg":compressed,"brightness":ImageEnhance.Brightness(im).enhance(.65),
            "blur":im.filter(ImageFilter.GaussianBlur(2.5)),
            "resize":im.resize((96,96)).resize(im.size),
            "shift":Image.fromarray(shifted),
            "crop":im.crop((8,8,184,184)).resize(im.size),
            "rotation":im.rotate(5,resample=Image.Resampling.BILINEAR)}

def vector(im,aspect):
    a=_normalise(np.asarray(im.resize((96,96),Image.Resampling.LANCZOS)))
    v=a.astype(np.float64)/255
    g=np.hypot(np.diff(v,axis=0)[:,:-1],np.diff(v,axis=1)[:-1,:]).ravel()
    return _dhash(a),v.ravel(),g,aspect

def corr(x,y):
    x=x-x.mean();y=y-y.mean()
    denom=np.linalg.norm(x)*np.linalg.norm(y)
    return float(np.dot(x,y)/denom) if denom else 0.

def pair(a,b):
    h,x,g,r=a;k,y,j,s=b
    return [distance(h,k),float(np.abs(x-y).mean()),corr(x,y),abs(float(x.std()-y.std())),corr(g,j),abs(float(r-s))]

def population(images):
    originals=[vector(im,aspect) for im,aspect in images]
    rows=[]; kinds=[]
    def add(a,b,y,kind):
        rows.append(dict(zip(FEATURES,pair(a,b)),target=y));kinds.append(kind)
    for (im,aspect),a in zip(images,originals):
        for kind,other in transform(im).items():add(a,vector(other,aspect),1,kind)
    for a,b in combinations(originals,2):add(a,b,0,"different_source")
    return rows,kinds

def score(rows,pred,kinds):
    y=np.array([r["target"] for r in rows]);p=np.asarray(pred)
    tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    return {"pairs":len(y),"positive_pairs":int(y.sum()),"comparison_pairs":int((1-y).sum()),
            "precision":float(precision_score(y,p,zero_division=0)),"recall":float(recall_score(y,p)),
            "f1":float(f1_score(y,p)),"confusion":[[int(tn),int(fp)],[int(fn),int(tp)]],
            "transform_recall":{k:float(p[np.array(kinds)==k].mean()) for k in sorted(set(kinds)-{"different_source"})}}

def experiment(images):
    order=np.random.default_rng(20261209).permutation(len(images))
    a,b=int(.6*len(images)),int(.8*len(images))
    parts=[[images[i] for i in idx] for idx in (order[:a],order[a:b],order[b:])]
    (train,tk),(val,vk),(test,ek)=map(population,parts)
    n,m=len(train),len(train)+len(val)
    frame=pd.DataFrame(train+val+test)
    session=Session.ingest(frame).set_roles({**{c:"feature" for c in FEATURES},"target":"target"})
    session.inject_split(train_indices=list(range(n)),validation_indices=list(range(n,m)),test_indices=list(range(m,len(frame))))
    session.scale(method="standard")
    session.fit(LogisticRegression(max_iter=500,class_weight="balanced",random_state=42),task="classification")
    def bm(partition):
        return {str(k):float(v) for k,v in session.evaluate(partition=partition).metrics.items()
                if isinstance(v,(int,float,np.integer,np.floating)) and np.isfinite(v)}
    def hashscore(rows,kinds,t):return score(rows,[int(r["hash_distance"]<=t) for r in rows],kinds)
    threshold=max(range(129),key=lambda t:(hashscore(val,vk,t)["f1"],-t))
    return {"source_split_counts":[len(x) for x in parts],"pair_counts":[n,len(val),len(test)],
            "features":FEATURES,"buildml_validation":bm("validation"),"buildml_test":bm("test"),
            "selected_hash_threshold":threshold,"hash_validation":hashscore(val,vk,threshold),
            "hash_test":hashscore(test,ek,threshold),"fixed_threshold_8_test":hashscore(test,ek,8),
            "fixed_threshold_16_test":hashscore(test,ek,16),
            "limitations":"Source-image-disjoint, not verified patient-disjoint. Different images are presumed comparison negatives, not adjudicated. Controlled transforms do not represent clinical acquisition errors. Only frontal contrast-enhanced images."}

def main():
    with TemporaryFile() as f:
        acquire(f);images,inventory=load(f)
    result={"archive_sha256":EXPECTED_SHA,"inventory":inventory,**experiment(images)}
    Path("runs").mkdir(exist_ok=True)
    Path("runs/public-similarity.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
