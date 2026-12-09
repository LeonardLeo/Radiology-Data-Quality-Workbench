"""Exhaustive Hamming search, vectorised and bounded; no approximate misses."""
from collections import defaultdict
from itertools import combinations
import numpy as np

POPCOUNT=np.array([i.bit_count() for i in range(256)],dtype=np.uint8)

def pairs(records,threshold):
    """Yield one strongest rule per pair, exact > display > perceptual."""
    files,displays=defaultdict(list),defaultdict(list)
    for i,row in enumerate(records):
        f=row["features"]
        files[f["sha256"]].append(i)
        displays[f["display_sha256"]].append(i)
    for indices in files.values():
        for i,j in combinations(indices,2):yield i,j,"exact_duplicate",None
    for indices in displays.values():
        for i,j in combinations(indices,2):
            if records[i]["features"]["sha256"]!=records[j]["features"]["sha256"]:
                yield i,j,"display_duplicate",None
    valid=[i for i,r in enumerate(records) if r["features"]["display_std"]>=5]
    if not valid:return
    h=np.array([list(bytes.fromhex(records[i]["features"]["dhash"])) for i in valid],dtype=np.uint8)
    for k,i in enumerate(valid[:-1]):
        a=records[i]["features"]
        d=POPCOUNT[np.bitwise_xor(h[k+1:],h[k])].sum(axis=1)
        for offset in np.flatnonzero(d<=threshold):
            j=valid[k+1+int(offset)];b=records[j]["features"]
            if a["sha256"]==b["sha256"] or a["display_sha256"]==b["display_sha256"]:continue
            yield i,j,"near_duplicate",int(d[offset])
