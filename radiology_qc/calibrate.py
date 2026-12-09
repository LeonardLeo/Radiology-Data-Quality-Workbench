"""Separate synthetic similarity experiment, with fixed source-disjoint groups."""
from pathlib import Path
import json
from itertools import combinations
from io import BytesIO
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from .demo import phantom
from .inspect import _normalise, _dhash, distance

def fingerprint(im):
    return _dhash(_normalise(np.asarray(im.convert("L"))))

def experiment(seeds):
    positives, negatives = [], []
    originals = [(seed, phantom(seed)) for seed in seeds]
    hashes = {seed: fingerprint(img) for seed, img in originals}
    for seed, im in originals:
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=65)
        buf.seek(0)
        with Image.open(buf) as jpeg:
            variants = {"jpeg65": jpeg.copy(), "brightness": ImageEnhance.Brightness(im).enhance(.65),
                        "blur": im.filter(ImageFilter.GaussianBlur(2)),
                        "resize": im.resize((128,128)).resize((256,256)),
                        "translation": Image.fromarray(np.roll(np.asarray(im), 5, axis=0))}
        for name, transformed in variants.items():
            positives.append((name, distance(hashes[seed], fingerprint(transformed))))
    for a,b in combinations(hashes,2):
        negatives.append(distance(hashes[a], hashes[b]))
    return positives, negatives

def metrics(positives, negatives, threshold):
    tp=sum(d<=threshold for _,d in positives)
    fp=sum(d<=threshold for d in negatives)
    per={name:sum(d<=threshold for n,d in positives if n==name)/sum(n==name for n,_ in positives)
         for name in sorted(set(n for n,_ in positives))}
    return {"threshold":threshold,"positive_pairs":len(positives),"negative_pairs":len(negatives),
            "tp":tp,"fp":fp,"recall":tp/len(positives),"false_positive_rate":fp/len(negatives),
            "by_transform_recall":per}

def run():
    calibration=experiment(range(2000,2040))
    evaluation=experiment(range(3000,3040))
    candidates=[metrics(*calibration,t) for t in (0,2,4,6,8,10,12,14,16)]
    selected=max(candidates,key=lambda r:(r["recall"]-r["false_positive_rate"],-r["threshold"]))
    result={"scope":"Synthetic geometric patterns only; distinct generator seeds between calibration and evaluation",
            "calibration":candidates,"selected":selected["threshold"],
            "held_out":metrics(*evaluation,selected["threshold"]),
            "fixed_workbench_threshold":metrics(*evaluation,8)}
    return result

if __name__=="__main__":
    result=run()
    Path("runs").mkdir(exist_ok=True)
    Path("runs/calibration.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
