"""Reproducible 2,000-record synthetic full-audit stress test."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import numpy as np
from PIL import Image
from .audit import audit,MAX_RECORDS
from .duplicate_index import pairs
from .inspect import distance

def run():
    with TemporaryDirectory() as temp:
        root=Path(temp);rows=[]
        rng=np.random.default_rng(20261209)
        for i in range(MAX_RECORDS):
            # Small independent arrays keep the stress test focused on collection scale.
            path=f"{i:04}.png"
            Image.fromarray(rng.integers(0,256,(128,128),dtype=np.uint8)).save(root/path)
            rows.append({"id":f"S-{i:04}","image":path,"study":f"G-{i:04}","view":"PA",
                         "partition":"train" if i<MAX_RECORDS//2 else "test",
                         "report":{"study":f"G-{i:04}","view":"PA","text":"TECHNIQUE: PA view."}})
        # Deliberate cross-partition duplicate; expected exactly two flags.
        (root/rows[-1]["image"]).write_bytes((root/rows[0]["image"]).read_bytes())
        start=perf_counter()
        result=audit(root,rows)
        elapsed=perf_counter()-start
        expected={"exact_duplicate","partition_overlap"}
        target=[f for f in result["findings"] if f["records"]==[rows[0]["id"],rows[-1]["id"]]]
        assert {f["rule"] for f in target}==expected
        assert result["summary"]["decoded"]==MAX_RECORDS
        # Independently recompute pair matches over the actual extracted feature population.
        records=result["records"]
        start=perf_counter();oracle=[]
        for i,a in enumerate(records):
            x=a["features"]
            for j in range(i+1,len(records)):
                y=records[j]["features"]
                if x["sha256"]==y["sha256"]:oracle.append((i,j,"exact_duplicate",None))
                elif x["display_sha256"]==y["display_sha256"]:oracle.append((i,j,"display_duplicate",None))
                elif min(x["display_std"],y["display_std"])>=5:
                    d=distance(x["dhash"],y["dhash"])
                    if d<=8:oracle.append((i,j,"near_duplicate",d))
        oracle_seconds=perf_counter()-start
        start=perf_counter();indexed=list(pairs(records,8));index_seconds=perf_counter()-start
        assert sorted(oracle)==sorted(indexed)
        return {"records":MAX_RECORDS,"decoded":result["summary"]["decoded"],
                "possible_pairs":MAX_RECORDS*(MAX_RECORDS-1)//2,"findings":result["summary"]["by_rule"],
                "injected_pair_matched":True,"exhaustive_oracle_match":True,
                "full_audit_seconds":round(elapsed,3),"brute_force_seconds":round(oracle_seconds,3),
                "vectorised_search_seconds":round(index_seconds,3),
                "scope":"Generated 128x128 grayscale noise; timings are runner-specific, not large-radiograph throughput."}

if __name__=="__main__":
    result=run()
    Path("runs").mkdir(exist_ok=True)
    Path("runs/scale-check.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
