import io
import tarfile
import pytest
from radiology_qc.openi_metadata import parse_labels,read_report,read_reports,reconcile

def test_label_parsing():
    ids,s=parse_labels(b"image\nCXR1_IM-0001-1001.png\nCXR1_IM-0001-1001.png\nCXR2_IM-0002-1001.png\n")
    assert len(ids)==2 and s["duplicate_rows"]==1
    other,_=parse_labels(b"1_IM-0001-1001.png\n2_IM-0002-1001.png\n")
    assert other==ids
    with pytest.raises(ValueError):parse_labels(b"<html>maintenance</html>")

def test_xml_reconciliation():
    report=b'<report><MedlineCitation><Article><ArticleTitle>PA and lateral chest</ArticleTitle><Abstract><AbstractText Label="FINDINGS">Example text</AbstractText></Abstract></Article></MedlineCitation><parentImage id="CXR1_IM-0001-1001"/><parentImage id="CXR1_IM-0001-2001"/></report>'
    raw=io.BytesIO()
    with tarfile.open(fileobj=raw,mode="w:gz") as tar:
        item=tarfile.TarInfo("../../not-extracted.xml");item.size=len(report);tar.addfile(item,io.BytesIO(report))
    reports,s=read_reports(raw.getvalue())
    counts,candidates=reconcile({"CXR1_IM-0001-1001"},{"CXR1_IM-0001-2001"},reports)
    assert s["parsed"]==1 and len(candidates)==2
    assert counts["exact_view_set_agreement"]==1
    assert counts["reports_without_impression"]==1
    assert "Example text" not in str(counts)

def test_reject_dtd():
    with pytest.raises(ValueError):read_report(b'<!DOCTYPE a [<!ENTITY x "bad">]><a>&x;</a>')
