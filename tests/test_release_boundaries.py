import hashlib
import numpy as np
import pytest
from PIL import Image
from radiology_qc.inspect import inspect_file
from radiology_qc.audit import audit

def test_equivalent_rgb_and_grayscale(tmp_path):
    a=np.arange(128*128,dtype=np.uint8).reshape(128,128)
    gray=tmp_path/"gray.png";rgb=tmp_path/"rgb.png"
    Image.fromarray(a).save(gray);Image.fromarray(np.repeat(a[:,:,None],3,axis=2)).save(rgb)
    g,_=inspect_file(gray);r,_=inspect_file(rgb)
    assert g["display_sha256"]==r["display_sha256"]
    assert r["sha256"]==hashlib.sha256(rgb.read_bytes()).hexdigest()
    assert g["sha256"]!=r["sha256"]

def test_colour_and_extension_mismatch_rejected(tmp_path):
    a=np.zeros((128,128,3),dtype=np.uint8);a[:,:,0]=255
    colour=tmp_path/"colour.png";Image.fromarray(a).save(colour)
    wrong=tmp_path/"wrong.jpg";Image.new("L",(128,128)).save(wrong,format="PNG")
    for p in (colour,wrong):
        with pytest.raises(ValueError):inspect_file(p)

def test_absolute_path_and_decompression_warning(tmp_path,monkeypatch):
    p=tmp_path/"source.png";Image.new("L",(128,128)).save(p)
    r={"id":"X","image":str(p),"study":"S","view":"PA","report":{"study":"S","view":"PA","text":"TECHNIQUE: PA"}}
    assert audit(tmp_path,[r])["summary"]["decoded"]==0
    r["image"]=p.name
    monkeypatch.setattr(Image,"MAX_IMAGE_PIXELS",10000)
    assert audit(tmp_path,[r])["summary"]["decoded"]==0
