"""Copy allowlisted genuine synthetic browser captures and bind to source revision."""
from pathlib import Path
import hashlib
import json
import os
import shutil
from PIL import Image

NAMES=("duplicate-inspection.png","partition-overlap.png","report-technique.png","decision-record.png","station-390.png","station-1440.png","research-1440.png","research-390.png")
src=Path("runs/screenshots")
dest=Path("docs/screenshots")
dest.mkdir(parents=True,exist_ok=True)
evidence=[]
for name in NAMES:
    source=src/name
    with Image.open(source) as im:
        im.verify()
    with Image.open(source) as im:
        width,height=im.size
    shutil.copyfile(source,dest/name)
    evidence.append({"path":name,"sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"width":width,"height":height})
manifest={"source_commit":os.environ["GITHUB_SHA"],"workflow_run":os.environ["GITHUB_RUN_ID"],
          "source":"Synthetic review station and frozen public aggregate research evidence. Captured after passing Playwright checks.",
          "captures":evidence}
(dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
