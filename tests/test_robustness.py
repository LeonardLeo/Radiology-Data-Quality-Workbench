import copy
import json
from pathlib import Path
import pytest
from PIL import Image
from radiology_qc.audit import audit
from radiology_qc.demo import generate
from radiology_qc.inspect import inspect_file
from radiology_qc.calibrate import run
from radiology_qc.public_probe import run as public_probe

def test_invalid_manifest(tmp_path):
    for manifest in [{"id":"a"}, [1], [{"id":[]}], [{"id":""}]]:
        with pytest.raises(ValueError):
            audit(tmp_path,manifest)

def test_changed_report_revises_finding_identity(tmp_path):
    m,_=generate(tmp_path)
    record=m[4]
    a=audit(tmp_path,[record])
    record["report"]["text"]="Updated generated research report."
    b=audit(tmp_path,[record])
    assert a["findings"][0]["rule"]==b["findings"][0]["rule"]=="study_mismatch"
    assert a["findings"][0]["id"]!=b["findings"][0]["id"]

def test_true_colour_rgb_rejected(tmp_path):
    path=tmp_path/"rgb.png"
    Image.new("RGB",(256,256),(255,0,0)).save(path)
    with pytest.raises(ValueError):
        inspect_file(path)

def test_multiple_frames_rejected(tmp_path):
    import pydicom
    m,_=generate(tmp_path)
    path=tmp_path/m[1]["image"]
    ds=pydicom.dcmread(path)
    ds.NumberOfFrames=2
    ds.save_as(path,enforce_file_format=True)
    with pytest.raises(ValueError):
        inspect_file(path)

def test_public_decoder():
    result=public_probe()
    assert result["decoded"]==4
    assert result["not_decoded"]==1

def test_calibration_held_out():
    result=run()
    assert result["held_out"]["positive_pairs"]==200
    assert result["held_out"]["negative_pairs"]==780
    assert result["held_out"]["threshold"]==result["selected"]
    assert result["held_out"]["recall"]>=.8
    assert result["held_out"]["false_positive_rate"]<=.01
