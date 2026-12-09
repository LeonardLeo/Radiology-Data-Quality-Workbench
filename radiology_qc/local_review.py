"""Offline review of an already authorised dataset. Never serves or uploads data."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import mkdtemp
from .audit import audit
from .journal import Journal, Conflict
from getpass import getpass

MAX_MANIFEST=64*1024*1024
MAX_AUDIT=256*1024*1024
STATUSES=("pending","confirmed","dismissed","defer")

def private_path(path):
    p=Path(path).resolve()
    project=Path(__file__).resolve().parents[1]
    if p.is_relative_to(project) or any((ancestor/".git").exists() for ancestor in (p,*p.parents)):
        raise ValueError("Review workspace must be outside Git checkouts and the application directory")
    return p

def read_bounded(path,limit):
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    if len(raw)>limit:raise ValueError("Input exceeds size limit")
    return raw

def init(collection,workspace,threshold=8):
    root=Path(collection).resolve()
    dest=private_path(workspace)
    if dest.is_relative_to(root) or root.is_relative_to(dest):
        raise ValueError("Review workspace must be separate from the source collection")
    if dest.exists():raise ValueError("Review workspace already exists; use a new path for a new audit")
    if not dest.parent.is_dir():raise ValueError("Workspace parent must exist")
    raw=read_bounded(root/"manifest.json",MAX_MANIFEST)
    result=audit(root,json.loads(raw),near_threshold=threshold)
    # No previews, source paths, report bodies or original DICOM free text.
    result["mode"]="authorised_local"
    result["manifest_sha256"]=hashlib.sha256(raw).hexdigest()
    temp=Path(mkdtemp(prefix=".review-",dir=dest.parent))
    try:
        encoded=json.dumps(result,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
        if len(encoded)>MAX_AUDIT:raise ValueError("Audit output exceeds size limit")
        with (temp/"audit.json").open("xb") as stream:stream.write(encoded)
        (temp/"audit.json").chmod(0o600)
        (temp/"audit.sha256").write_text(hashlib.sha256(encoded).hexdigest()+"\n",encoding="ascii")
        (temp/"audit.sha256").chmod(0o600)
        Journal(temp/"review.sqlite")
        (temp/"review.sqlite").chmod(0o600)
        if dest.exists():raise ValueError("Review workspace already exists")
        # Directory rename publishes a complete run, never a partial successful audit.
        temp.rename(dest)
    finally:
        if temp.exists():shutil.rmtree(temp)
    return {"mode":"authorised_local","summary":result["summary"],"rule_version":result["rule_version"]}

def load(workspace):
    root=private_path(workspace)
    for name in ("audit.json","audit.sha256","review.sqlite"):
        if (root/name).is_symlink() or not (root/name).is_file():raise ValueError("Invalid workspace files")
    raw=read_bounded(root/"audit.json",MAX_AUDIT)
    expected=read_bounded(root/"audit.sha256",128).decode("ascii").strip()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("Audit snapshot integrity mismatch")
    data=json.loads(raw)
    if data.get("mode")!="authorised_local":raise ValueError("Not an authorised local review workspace")
    journal=Journal(root/"review.sqlite")
    return data,journal

def disposition(f,latest):
    return latest.get(f["id"],{}).get("decision","pending")

def summary(data,journal):
    latest,history=journal.snapshot()
    counts=Counter(disposition(f,latest) for f in data["findings"])
    ids={f["id"] for f in data["findings"]}
    return {"mode":"authorised_local","rule_version":data["rule_version"],"collection":data["summary"],
            "review_counts":{s:counts[s] for s in STATUSES},"resolved":counts["confirmed"]+counts["dismissed"],
            "revisions":sum(r["finding"] in ids for r in history)}

def page(data,journal,status="all",rule=None,offset=0,limit=20):
    if status not in (*STATUSES,"all") or not 0<=offset or not 1<=limit<=100:raise ValueError("Invalid pagination/filter")
    latest,_=journal.snapshot()
    rows=[{**f,"review_state":disposition(f,latest),"revision":latest.get(f["id"],{}).get("revision",0)}
          for f in data["findings"] if (status=="all" or disposition(f,latest)==status) and (not rule or rule==f["rule"])]
    return {"total":len(rows),"offset":offset,"items":rows[offset:offset+limit]}

def finding(data,ident):
    match=next((f for f in data["findings"] if f["id"]==ident),None)
    if match is None:raise ValueError("Unknown finding")
    return match

def inspect(data,journal,ident):
    f=finding(data,ident)
    latest,history=journal.snapshot()
    return {"finding":f,"records":[r for r in data["records"] if r["id"] in f["records"]],
            "latest":latest.get(ident),"history":[r for r in history if r["finding"]==ident]}

def decide(data,journal,ident,decision,note,revision):
    finding(data,ident)
    return journal.record(ident,decision,note,revision)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-local-authorisation",action="store_true",required=True)
    sub=p.add_subparsers(dest="command",required=True)
    initp=sub.add_parser("init");initp.add_argument("collection",type=Path);initp.add_argument("workspace",type=Path);initp.add_argument("--near-threshold",type=int,default=8)
    for cmd in ("summary","list","inspect","decide"):
        sp=sub.add_parser(cmd);sp.add_argument("workspace",type=Path)
        if cmd=="list":
            sp.add_argument("--status",choices=(*STATUSES,"all"),default="all");sp.add_argument("--rule");sp.add_argument("--offset",type=int,default=0);sp.add_argument("--limit",type=int,default=20)
        if cmd in ("inspect","decide"):sp.add_argument("finding")
        if cmd=="decide":
            sp.add_argument("--revision",type=int,required=True);sp.add_argument("--decision",choices=STATUSES[1:],required=True);sp.add_argument("--note",help="Non-sensitive note only; omit for a private interactive prompt")
    args=p.parse_args()
    try:
        if args.command=="init":out=init(args.collection,args.workspace,args.near_threshold)
        else:
            data,journal=load(args.workspace)
            if args.command=="summary":out=summary(data,journal)
            elif args.command=="list":out=page(data,journal,args.status,args.rule,args.offset,args.limit)
            elif args.command=="inspect":out=inspect(data,journal,args.finding)
            else:
                note=args.note if args.note is not None else getpass("Evidence note (not echoed): ")
                out=decide(data,journal,args.finding,args.decision,note,args.revision)
        print(json.dumps(out,indent=2,ensure_ascii=True))
    except (Conflict,ValueError,OSError,EOFError) as exc:
        # Avoid printing potentially sensitive OS paths or arbitrary input fragments.
        print("Local review failed: "+type(exc).__name__,file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
