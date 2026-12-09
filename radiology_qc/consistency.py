"""Conservative view evidence triage. It never corrects a label automatically.

Manifest and DICOM are declarations, not independent votes. A report may
describe multiple views. Predictions are optional experimental evidence.
"""
import math
from .report_views import canonical,compatible

def family(view):
    value=canonical(view)
    return "FRONTAL" if value in {"AP","PA","FRONTAL"} else "LATERAL" if value=="LATERAL" else None

def triage(declared,report_link,report_views=(),structured=None,dicom=None,model=None,threshold=None):
    if report_link not in {"matched","missing","mismatch"}:raise ValueError("Unknown report linkage")
    view=canonical(declared)
    conflicts=[];notes=[]
    if report_link=="mismatch":
        conflicts.append("report_link_mismatch")
        notes.append("Wrong-study report excluded")
    elif report_link=="missing":notes.append("Report absent")
    else:
        views=tuple(canonical(v) for v in report_views if canonical(v))
        if view and views and not any(compatible(view,v) for v in views):conflicts.append("report_technique_conflict")
        if view and canonical(structured) and not compatible(view,structured):conflicts.append("structured_report_conflict")
        if canonical(structured) and views and not any(compatible(structured,v) for v in views):conflicts.append("structured_technique_conflict")
        if not views:notes.append("Report technique not established")
    if view and canonical(dicom) and not compatible(view,dicom):conflicts.append("dicom_view_conflict")
    if not view:notes.append("Declared view absent or unsupported")
    model_state="not_evaluated"
    if model is not None:
        if not isinstance(model,dict) or model.get("label") not in {"FRONTAL","LATERAL"}:raise ValueError("Invalid model label")
        confidence=model.get("confidence")
        if type(confidence) not in (int,float) or not math.isfinite(confidence) or not .5<=confidence<=1:raise ValueError("Invalid model confidence")
        if threshold is not None and (type(threshold) not in (int,float) or not math.isfinite(threshold) or not .5<=threshold<=1):raise ValueError("Invalid acceptance threshold")
        if threshold is None or confidence<threshold:model_state="abstained"
        else:
            model_state="accepted_candidate"
            if family(view) and model["label"]!=family(view):conflicts.append("image_model_conflict")
    support=bool(view and ((canonical(dicom) and compatible(view,dicom)) or
        (report_link=="matched" and (canonical(structured) and compatible(view,structured) or any(compatible(view,v) for v in report_views))) or
        (model_state=="accepted_candidate" and model["label"]==family(view))))
    if conflicts:status="review_conflict"
    elif not view or report_link!="matched" or not support:status="insufficient_evidence"
    elif model_state=="abstained":status="model_abstained"
    else:status="no_observed_conflict"
    return {"status":status,"conflicts":conflicts,"notes":notes,"model_state":model_state,
            "interpretation":"Candidate review evidence only; no automatic correction or confirmation."}
