"""Deterministic, reviewable rules. No disease inference or diagnosis."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from collections import Counter, defaultdict
from PIL import Image
from .inspect import inspect_file, sha256_file, VIEWS
from .report_views import extract_views, contradicts, compatible
from .duplicate_index import pairs
from .consistency import triage

RULE_VERSION = "1.3.0"
MAX_RECORDS = 2000
MAX_FINDINGS = 100000
RULES = {
    "decode_failed": (5, "File unavailable or unsupported decoder input"),
    "missing_report": (4, "No linked report"),
    "study_mismatch": (5, "Report study identifier differs from manifest"),
    "missing_view": (2, "No supported view in manifest"),
    "technique_view_mismatch": (4, "Current-exam report technique differs from image view"),
    "report_view_conflict": (3, "Structured report view differs from explicit technique"),
    "partition_overlap": (5, "Exact or normalised duplicate spans dataset partitions"),
    "view_mismatch": (4, "Declared image and report views disagree"),
    "dicom_view_mismatch": (4, "DICOM view differs from manifest"),
    "missing_dicom_identity": (4, "Required DICOM identifier absent"),
    "burned_in_annotation": (5, "DICOM explicitly declares burned-in annotation"),
    "low_resolution": (2, "A decoded dimension is below 128 pixels"),
    "flat_display": (4, "Display-normalised image has very low variance"),
    "low_edge": (1, "Display-normalised edge response is low"),
    "exact_duplicate": (4, "Identical file bytes"),
    "display_duplicate": (3, "Identical normalised display pixels"),
    "near_duplicate": (2, "Similar perceptual hash; requires human review"),
}


def _identity(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()[:24]


def _path(root, rel):
    if not isinstance(rel, str) or Path(rel).is_absolute():
        raise ValueError("Path must be a string")
    p = (root / rel).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("File outside collection or missing")
    return p


def audit(root: Path, manifest: list[dict], preview_dir: Path | None = None, near_threshold=8):
    if type(near_threshold) is not int or not 0 <= near_threshold <= 16:
        raise ValueError("Near threshold must be between 0 and 16")
    if not isinstance(manifest, list) or len(manifest) > MAX_RECORDS:
        raise ValueError("Expected a list with at most 2000 records")
    root = Path(root).resolve()
    if any(not isinstance(r, dict) for r in manifest):
        raise ValueError("Each manifest entry must be an object")
    ids = [r.get("id") for r in manifest]
    if any(not isinstance(i, str) or not i or len(i) > 80 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Unique nonempty record identifiers required")
    # Only explicit synthetic mode may request previews. Caller controls that policy.
    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
    records, findings = [], []
    partitions = {}
    contexts = {}
    def add(code, ids, evidence, fingerprints=()):
        if len(findings) >= MAX_FINDINGS:
            raise ValueError("Finding budget exceeded; audit incomplete, no partial result returned")
        severity, label = RULES[code]
        ids = sorted(ids)
        findings.append({"id": _identity(RULE_VERSION, code, ids, evidence, fingerprints),
                         "rule": code, "records": ids, "severity": severity,
                         "label": label, "evidence": evidence})
    for r in sorted(manifest, key=lambda x: x["id"]):
        rid = r["id"]
        view = r.get("view", "")
        view = view if isinstance(view, str) and view in VIEWS else ""
        row = {"id": rid, "view": view, "features": None, "preview": None}
        records.append(row)
        partition=r.get("partition")
        partitions[rid]=partition if partition in ("train","validation","test") else None
        contexts[rid]=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
        row["partition"]=partitions[rid]
        row["technique_views"]=[]
        row["report_link"]="missing"
        row["view_evidence"]={}
        try:
            features, a = inspect_file(_path(root, r.get("image")))
            row["features"] = features
            if preview_dir is not None:
                name = _identity(rid, features["sha256"]) + ".png"
                img = Image.fromarray(a)
                img.thumbnail((512, 512))
                img.save(preview_dir / name)
                row["preview"] = name
        except (OSError, ValueError, AttributeError, TypeError, NotImplementedError, RuntimeError, OverflowError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            failure_fp=[contexts[rid]]
            try: failure_fp.append(sha256_file(_path(root,r.get("image"))))
            except (OSError,ValueError,TypeError): pass
            row["features"]=None
            row["preview"]=None
            add("decode_failed", [rid], {"status": "not decoded"},failure_fp)
        f = row["features"]
        fp = [f["sha256"]] if f else []
        # Include manifest context so a changed report or declared view cannot inherit a stale review.
        fp.append(contexts[rid])
        if not view:
            add("missing_view", [rid], {"manifest_view": "unknown"}, fp)
        report = r.get("report")
        if not isinstance(report, dict) or not isinstance(report.get("text"), str) or not report["text"].strip():
            add("missing_report", [rid], {"status": "not linked"}, fp)
        else:
            study = r.get("study")
            linked=bool(study and report.get("study")==study)
            row["report_link"]="matched" if linked else "mismatch"
            if not linked:
                add("study_mismatch", [rid], {"identifiers_match": False}, fp)
            rv = report.get("view")
            # A wrong-study report is not projection evidence about this image.
            if linked:
                if view and isinstance(rv, str) and rv in VIEWS and not compatible(rv,view):
                    add("view_mismatch", [rid], {"image": view, "report": rv}, fp)
                technique=extract_views(report["text"])
                row["technique_views"]=list(technique)
                row["view_evidence"]["structured_report"]=rv if isinstance(rv,str) and rv in VIEWS else None
                row["view_evidence"]["report_technique"]=list(technique)
                if contradicts(view,technique):
                    add("technique_view_mismatch",[rid],{"image":view,"technique_views":list(technique)},fp)
                if isinstance(rv,str) and contradicts(rv,technique):
                    add("report_view_conflict",[rid],{"structured_report_view":rv,"technique_views":list(technique)},fp)
        row["view_evidence"]["manifest"]=view or None
        row["view_evidence"]["dicom"]=f["metadata"].get("view") or None if f else None
        row["consistency"]=triage(view,row["report_link"],row["technique_views"],row["view_evidence"].get("structured_report"),row["view_evidence"]["dicom"])
        if f is None:
            continue
        m = f["metadata"]
        if f["format"] == "dcm":
            if not m["study_uid_present"] or not m["sop_uid_present"]:
                add("missing_dicom_identity", [rid], {"study_present": m["study_uid_present"], "sop_present": m["sop_uid_present"]}, fp)
            if view and m["view"] and not compatible(view,m["view"]):
                add("dicom_view_mismatch", [rid], {"manifest": view, "dicom": m["view"]}, fp)
            if m["burned_in"]:
                add("burned_in_annotation", [rid], {"declared": True}, fp)
        if min(f["rows"], f["cols"]) < 128:
            add("low_resolution", [rid], {"rows": f["rows"], "cols": f["cols"]}, fp)
        if f["display_std"] < 5:
            add("flat_display", [rid], {"std": f["display_std"]}, fp)
        elif f["display_edge"] < 1:
            add("low_edge", [rid], {"edge": f["display_edge"]}, fp)
    valid = [r for r in records if r["features"]]
    for i,j,code,d in pairs(valid,near_threshold):
        left,right=valid[i],valid[j]
        fa,fb=left["features"],right["features"]
        ids=[left["id"],right["id"]]
        fingerprints=sorted([fa["sha256"],fb["sha256"],contexts[ids[0]],contexts[ids[1]]])
        evidence={"sha256_equal":True} if code=="exact_duplicate" else {"normalised_pixels_equal":True} if code=="display_duplicate" else {"distance":d,"bits":128,"threshold":near_threshold}
        pa,pb=(partitions[x] for x in ids)
        if pa and pb and pa!=pb:
            evidence["cross_partition"]=True
            if code in {"exact_duplicate","display_duplicate"}:
                add("partition_overlap",ids,{"duplicate_rule":code,"partitions":sorted([pa,pb])},fingerprints)
        add(code,ids,evidence,fingerprints)
    findings.sort(key=lambda x: (-x["severity"], x["rule"], x["records"]))
    counts = Counter(f["rule"] for f in findings)
    index=defaultdict(list)
    for finding in findings:
        for rid in finding["records"]:index[rid].append(finding["id"])
    for row in records:
        row["finding_ids"]=index[row["id"]]
    return {"rule_version": RULE_VERSION, "near_threshold": near_threshold, "records": records,
            "findings": findings, "summary": {"records": len(records), "decoded": len(valid),
            "flagged_records": sum(bool(r["finding_ids"]) for r in records),
            "findings": len(findings), "by_rule": dict(sorted(counts.items()))}}
