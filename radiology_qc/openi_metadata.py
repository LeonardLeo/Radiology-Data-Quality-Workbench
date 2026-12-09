"""Aggregate-only public Indiana collection metadata reconciliation.

Fetches only documented public NLM resources. XML is parsed in memory;
no raw records or identifier lists are written or logged.
"""
import argparse
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import tarfile
import time
from collections import Counter, defaultdict
from urllib.request import urlopen, Request
from xml.etree import ElementTree as ET
from .report_views import extract_views

LABELS={
 "FRONTAL":"https://data.lhncbc.nlm.nih.gov/public/chest-xray/frontal_final.csv",
 "LATERAL":"https://data.lhncbc.nlm.nih.gov/public/chest-xray/lateral_final.csv"}
REPORTS="https://openi.nlm.nih.gov/imgs/collections/NLMCXR_reports.tgz"
IMAGES="https://openi.nlm.nih.gov/imgs/collections/NLMCXR_png.tgz"
IMAGE_ID=re.compile(r"(?i)(?<![A-Za-z0-9_])(?:CXR)?(\d+_IM-\d+(?:-\d+)+)(?![A-Za-z0-9_-])",re.ASCII)
MAX_REPORT=256*1024

def download(url,limit):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"Radiology-QC research validation"}),timeout=30) as r:
                content=r.read(limit+1)
            break
        except OSError:
            if attempt==2:raise
            time.sleep(1+attempt)
    if len(content)>limit:raise ValueError("Download limit")
    return content

def image_id(value):
    m=IMAGE_ID.search(value or "")
    return "CXR"+m.group(1).upper() if m else None

def parse_labels(data):
    raw=data.decode("utf-8-sig")
    if raw.lstrip().startswith("<"):raise ValueError("Not a label CSV")
    ids=set();duplicates=0;ambiguous=0;rows=0
    for row in csv.reader(StringIO(raw)):
        if not any(c.strip() for c in row):continue
        names={image_id(c) for c in row}-{None}
        if len(names)==0:continue
        rows+=1
        if len(names)!=1:ambiguous+=1;continue
        ident=names.pop()
        if ident in ids:duplicates+=1
        ids.add(ident)
    if not ids:raise ValueError("No recognised image identifiers")
    return ids,{"rows_with_identifiers":rows,"distinct_ids":len(ids),"duplicate_rows":duplicates,"ambiguous_rows":ambiguous}

def local_name(tag):
    return tag.rsplit("}",1)[-1].lower()

def read_report(raw):
    if len(raw)>MAX_REPORT or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Untrusted XML declaration or size")
    root=ET.fromstring(raw)
    sections=defaultdict(list); ids=set();title=[]; caption_sets=[]
    for item in root.iter():
        name=local_name(item.tag)
        if name=="parentimage":
            ident=image_id(item.attrib.get("id",""))
            if ident:ids.add(ident)
            for child in item:
                if local_name(child.tag)=="caption":
                    caption=" ".join("".join(child.itertext()).split())
                    cv=extract_views("EXAM: "+caption)
                    if cv:caption_sets.append(cv)
        if name=="abstracttext":
            label=item.attrib.get("Label","").upper()
            body=" ".join("".join(item.itertext()).split())
            if body:sections[label].append(body)
        if name=="articletitle":
            title.append(" ".join("".join(item.itertext()).split()))
    text="\n".join([f"EXAM: {v}" for v in title]+
        [f"{k}: {v}" for k,values in sections.items() if k in {"TECHNIQUE","EXAM","EXAMINATION","PROCEDURE"} for v in values])
    views=extract_views(text)
    caption_views=caption_sets[0] if caption_sets and all(x==caption_sets[0] for x in caption_sets) else ()
    return {"images":ids,"sections":set(sections),"views":views,"caption_views":caption_views}

def read_reports(blob):
    if blob[:2]!=b"\x1f\x8b":raise ValueError("Not a gzip report archive")
    reports=[];bad=0;total=0;members=0
    with tarfile.open(fileobj=BytesIO(blob),mode="r:gz") as tar:
        for member in tar:
            members+=1
            if members>10000:raise ValueError("Archive member limit")
            if not member.isfile():continue
            total+=member.size
            if total>128*1024*1024:raise ValueError("Expanded report limit")
            if not member.name.lower().endswith(".xml"):continue
            if member.size>MAX_REPORT:bad+=1;continue
            stream=tar.extractfile(member)
            raw=stream.read(MAX_REPORT+1)
            try:reports.append(read_report(raw))
            except (ValueError,ET.ParseError):bad+=1
    if not reports:raise ValueError("No valid XML reports")
    return reports,{"parsed":len(reports),"unparsed":bad,"archive_members":members}

def reconcile(front,lateral,reports):
    conflict=front&lateral
    labels={**{x:"FRONTAL" for x in front-conflict},**{x:"LATERAL" for x in lateral-conflict}}
    owners=defaultdict(list); counts=Counter()
    for i,r in enumerate(reports):
        ids=r["images"]
        for x in ids:owners[x].append(i)
        counts["reports"]+=1
        counts["reports_without_image_link"]+=not ids
        counts["reports_without_findings"]+="FINDINGS" not in r["sections"]
        counts["reports_without_impression"]+="IMPRESSION" not in r["sections"]
        counts["reports_with_explicit_view"]+=bool(r["views"])
        cv=r.get("caption_views",())
        counts["reports_with_consistent_explicit_caption_views"]+=bool(cv)
        if cv and ids and ids<=labels.keys():
            counts["comparable_caption_view_sets"]+=1
            declared={"FRONTAL" if x in {"AP","PA","FRONTAL"} else "LATERAL" for x in cv}
            actual={labels[x] for x in ids}
            if declared==actual:counts["exact_caption_view_set_agreement"]+=1
            elif declared&actual:counts["partial_caption_view_set_agreement"]+=1
            else:counts["disjoint_caption_view_sets"]+=1
        if r["views"] and ids and ids<=labels.keys():
            counts["comparable_report_view_sets"]+=1
            declared={"FRONTAL" if x in {"AP","PA","FRONTAL"} else "LATERAL" for x in r["views"]}
            actual={labels[x] for x in ids}
            if declared==actual:counts["exact_view_set_agreement"]+=1
            elif declared&actual:counts["partial_view_set_agreement"]+=1
            else:counts["disjoint_view_sets"]+=1
    counts["linked_distinct_images"]=len(owners)
    counts["labelled_distinct_images"]=len(labels)
    counts["contradictory_label_ids"]=len(conflict)
    counts["labelled_without_report_link"]=len(labels.keys()-owners.keys())
    counts["report_linked_without_label"]=len(owners.keys()-labels.keys())
    counts["images_with_multiple_report_links"]=sum(len(v)>1 for v in owners.values())
    # For a future source-disjoint view experiment, use only uniquely linked images.
    candidates={x:(v[0],labels[x]) for x,v in owners.items() if len(v)==1 and x in labels}
    counts["unique_labelled_report_links"]=len(candidates)
    return dict(sorted(counts.items())),candidates

def acquire():
    source={};sets={};reports=None
    for kind,url in LABELS.items():
        raw=None
        try:
            raw=download(url,4*1024*1024);ids,stats=parse_labels(raw);sets[kind]=ids
            source[kind]={"status":"ok","url":url,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),**stats}
        except (OSError,ValueError,UnicodeError,csv.Error) as e:
            source[kind]={"status":"unavailable","url":url,"error_class":type(e).__name__}
            if raw is not None:source[kind].update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),html=raw.lstrip().startswith(b"<"),nonempty_lines=sum(bool(l.strip()) for l in raw.splitlines()))
    try:
        raw=download(REPORTS,64*1024*1024);reports,stats=read_reports(raw)
        source["reports"]={"status":"ok","url":REPORTS,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),**stats}
    except (OSError,ValueError,tarfile.TarError,EOFError) as e:
        source["reports"]={"status":"unavailable","url":REPORTS,"error_class":type(e).__name__}
    return source,sets,reports

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()
    source,sets,reports=acquire()
    ready=reports is not None and all(k in sets for k in LABELS)
    result={"sources":source,"status":"reconciled" if ready else "source_unavailable",
            "scope":"Public NLM reference labels are frontal/lateral, not AP versus PA. Report technique set comparison is descriptive, not clinical adjudication."}
    if reports is not None:
        result["report_inventory"],_=reconcile(set(),set(),reports)
        # Label-independent report counts remain useful even if label acquisition fails.
        result["report_inventory"]={k:v for k,v in result["report_inventory"].items() if not any(x in k for x in ("label","view_set"))}
    if ready:
        result["reconciliation"],_=reconcile(sets["FRONTAL"],sets["LATERAL"],reports)
    Path("runs").mkdir(exist_ok=True)
    Path("runs/openi-metadata.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    if args.strict and (not ready or result["reconciliation"]["unique_labelled_report_links"]<100):
        raise SystemExit("Public metadata gate not met")

if __name__=="__main__":main()
