import json
from pathlib import Path
import pytest
from radiology_qc.demo import generate, evaluate
from radiology_qc.audit import audit
from radiology_qc.inspect import inspect_file, distance
from radiology_qc.journal import Journal, Conflict
from radiology_qc.server import create_app

@pytest.fixture
def dataset(tmp_path):
    m, t = generate(tmp_path / "collection")
    return tmp_path, m, t

def test_seeded_faults(dataset):
    p, m, truth = dataset
    result = audit(p / "collection", m)
    score = evaluate(result, truth)
    assert result["summary"]["records"] == 30
    assert result["summary"]["decoded"] == 29
    assert score["missed"] == []
    assert score["seeded"] == 13

def test_order_independent(dataset):
    p, m, _ = dataset
    assert audit(p / "collection", m) == audit(p / "collection", m[::-1])

def test_duplicate_id(dataset):
    p, m, _ = dataset
    with pytest.raises(ValueError):
        audit(p / "collection", m + [m[0]])

def test_traversal(dataset):
    p, m, _ = dataset
    m[0]["image"] = "../outside.png"
    (p / "outside.png").write_bytes(b"x")
    result = audit(p / "collection", m[:1])
    assert result["records"][0]["features"] is None

def test_no_raw_report_or_study(dataset):
    p, m, _ = dataset
    result = json.dumps(audit(p / "collection", m))
    assert "No clinical interpretation" not in result
    assert "S-999" not in result
    assert "PatientName" not in result

def test_hash_distance():
    assert distance("00", "ff") == 8

def test_dicom_decode(dataset):
    p, m, _ = dataset
    f, pixels = inspect_file(p / "collection" / m[1]["image"])
    assert f["format"] == "dcm"
    assert pixels.shape == (256, 256)
    assert f["metadata"]["view"] == "PA"

def test_journal_conflict(tmp_path):
    j = Journal(tmp_path / "j.sqlite")
    j.record("a", "confirmed", "Test", 0)
    with pytest.raises(Conflict):
        j.record("a", "dismissed", "Stale", 0)
    j.record("a", "defer", "Recheck", 1)
    assert len(j.history()) == 2
    assert j.latest()["a"]["revision"] == 2

def test_invalid_decision(tmp_path):
    j = Journal(tmp_path / "j.sqlite")
    for decision, note, rev in [("other", "x", 0), ("defer", "", 0), ("defer", "x", True)]:
        with pytest.raises(ValueError):
            j.record("a", decision, note, rev)

def test_server_boundaries(dataset):
    p, m, _ = dataset
    result = audit(p / "collection", m, p / "previews")
    result["mode"] = "synthetic"
    (p / "audit.json").write_text(json.dumps(result))
    app = create_app(p)
    client = app.test_client()
    f = result["findings"][0]["id"]
    url = "/api/decisions/" + f
    body = {"decision": "defer", "note": "Needs inspection", "revision": 0}
    assert client.get("/api/audit", headers={"Host": "external.test"}).status_code == 403
    assert client.post(url, json=body).status_code == 403
    h = {"Origin": "http://localhost"}
    assert client.post(url, json=body, headers=h).status_code == 200
    assert client.post(url, json=body, headers=h).status_code == 409
    assert client.get("/preview/unknown.png").status_code == 404
    assert len(client.get("/api/history").json) == 1

def test_non_synthetic_rejected(tmp_path):
    (tmp_path / "audit.json").write_text('{"mode":"restricted"}')
    with pytest.raises(ValueError):
        create_app(tmp_path)
