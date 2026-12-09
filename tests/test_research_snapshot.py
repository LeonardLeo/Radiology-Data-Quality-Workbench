import json
from pathlib import Path

def test_snapshot_reconciles():
    d=json.loads((Path(__file__).parents[1]/"radiology_qc/web/research-results.json").read_text())
    m=d["metadata"]["aggregate"]["reconciliation"]
    assert m["exact_caption_view_set_agreement"]+m["partial_caption_view_set_agreement"]+m["disjoint_caption_view_sets"]==m["comparable_caption_view_sets"]
    assert m["unique_labelled_report_links"]+m["report_linked_without_label"]==m["linked_distinct_images"]
    s=d["similarity"]["aggregate"]
    assert sum(s["source_split_counts"])==55
    assert sum(s["pair_counts"])==1023
    assert s["archive_sha256"]==d["annotation"]["aggregate"]["source_archive_sha256"]
    a=d["annotation"]["aggregate"]
    assert [r["total_labels"] for r in a["validation_curve"]]==list(range(8,57,8))
    assert a["margin_wins"]+a["random_wins"]+a["ties"]==len(a["split_seeds"])
    c=d["capacity"]["aggregate"]
    assert c["decoded"]==c["records"]==2000
    assert c["possible_pairs"]==c["records"]*(c["records"]-1)//2
    assert c["exhaustive_oracle_match"] is True
    p=d["projection"]["aggregate"]
    assert sum(p["inventory"]["retained_images"].values())==400
    assert sum(p["inventory"]["retained_report_groups"].values())==200
    assert p["models"]["pixels_and_edges"]["test"]["accuracy"]==1.0
    for k in ("metadata","similarity","annotation","capacity","projection"):
        assert len(d[k]["source_commit"])==40 and d[k]["run_id"]>0
