"""Exercise the real synthetic server and capture genuine browser evidence."""
from pathlib import Path
import json
import subprocess
import sys
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

OUT = Path("runs/screenshots")
OUT.mkdir(parents=True, exist_ok=True)
root = Path("runs/demo")
# Start from a clean journal in a disposable CI run.
assert not (root / "review.sqlite").exists(), "Use a fresh demo run for browser checks"
server = subprocess.Popen([sys.executable, "-m", "radiology_qc.server", "--port", "8765"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
url = "http://127.0.0.1:8765"
try:
    for _ in range(100):
        try:
            with urlopen(url + "/api/audit", timeout=1) as r:
                data = json.load(r)
            break
        except OSError:
            time.sleep(.1)
    else:
        raise RuntimeError("Server did not start")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width":1440,"height":1000}, accept_downloads=True)
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith(url) and not r.url.startswith("blob:") else None)
        page.goto(url)
        page.locator(".queue-item").first.wait_for()
        assert page.locator("#metrics dd").first.inner_text() == "30"
        page.locator("#severity").select_option("5")
        assert all(x=="5" for x in page.locator(".queue-item .severity").all_inner_texts())
        page.locator("#rule").select_option("partition_overlap")
        assert page.locator("#cross-partition").is_visible()
        assert page.locator(".frame img").count()==2
        page.screenshot(path=OUT/"partition-overlap.png",full_page=True)
        page.locator("#severity").select_option("all")
        page.locator("#rule").select_option("exact_duplicate")
        assert page.locator(".queue-item").count() == 1
        assert page.locator(".frame img").count() == 2
        page.get_by_role("button",name="Invert").click()
        assert page.locator("#film").evaluate("(e)=>e.classList.contains('inverted')")
        page.get_by_role("button",name="Invert").click()
        page.get_by_role("button",name="Magnify").click()
        assert page.locator("#film").evaluate("(e)=>e.classList.contains('magnified')")
        page.get_by_role("button",name="Magnify").click()
        page.screenshot(path=OUT/"duplicate-inspection.png",full_page=True)
        page.get_by_label("Confirm flag").check()
        page.locator("#note").fill("Synthetic exact byte match reviewed.")
        with page.expect_response(lambda r: "/api/decisions/" in r.url and r.request.method=="POST") as saved:
            page.get_by_role("button",name="Save decision").click()
        assert saved.value.status==200, saved.value.json()
        page.get_by_text("Decision saved",exact=False).wait_for()
        assert page.locator("#review-progress").get_attribute("value")=="1"
        page.reload()
        page.locator(".queue-item").first.wait_for()
        page.locator("#rule").select_option("exact_duplicate")
        assert page.locator("#note").input_value()=="Synthetic exact byte match reviewed."
        page.locator("#status").select_option("confirmed")
        assert page.locator(".queue-item").count()==1
        page.screenshot(path=OUT/"decision-record.png",full_page=True)
        with page.expect_download() as dl:
            page.get_by_role("button",name="Export synthetic review JSON").click()
        exported=json.loads(Path(dl.value.path()).read_text())
        assert len(exported["history"])==1
        assert exported["mode"]=="synthetic"
        page.locator("#next-pending").click()
        assert page.locator("#status").input_value()=="pending"
        assert "PENDING" in page.locator("#selection").inner_text()
        page.locator("#rule").select_option("technique_view_mismatch")
        assert "LATERAL" in page.locator("#features").inner_text()
        page.screenshot(path=OUT/"report-technique.png",full_page=True)
        page.locator("#status").select_option("all")
        page.locator("#rule").select_option("all")
        page.locator("#search").fill("no matching record")
        assert page.locator(".queue-item").count()==0
        assert page.locator("#save").is_disabled()
        page.locator("#search").fill("")
        page.locator(".queue-item").first.wait_for()
        page.locator("#rule").select_option("decode_failed")
        assert page.locator(".no-image").count()==1
        page.locator("#rule").select_option("all")
        page.locator("#rule").select_option("exact_duplicate")
        page.locator("#note").fill("Unsaved draft")
        page.locator("#rule").select_option("decode_failed")
        page.locator("#rule").select_option("exact_duplicate")
        assert page.locator("#note").input_value()=="Unsaved draft"
        page.locator("#rule").select_option("all")
        page.locator("#rule").select_option("technique_view_mismatch")
        page.set_viewport_size({"width":1440,"height":900})
        box=page.locator(".canvas").bounding_box()
        image=page.locator(".canvas img").bounding_box()
        assert box["height"]<=421
        assert image["height"]<=box["height"]+1 and image["width"]<=box["width"]+1
        assert page.locator(".canvas img").evaluate("(e)=>getComputedStyle(e).objectFit")=="contain"
        page.locator("#rule").select_option("all")
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            if width==390:
                page.get_by_role("navigation",name="Review sections").get_by_text("Decision").click()
                assert page.evaluate("location.hash")== "#adjudication"
                page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=OUT/f"station-{width}.png",full_page=True)
        page.keyboard.press("Control+Home")
        page.locator(".skip").focus()
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id")=="inspection"
        page.get_by_role("navigation",name="Workbench pages").get_by_text("Research evidence").click()
        page.locator("#research-content").wait_for()
        assert "3,955" in page.locator("#cohort-metrics").inner_text()
        assert "600" in page.locator("#fusion-metrics").inner_text()
        assert page.locator("#fusion-table tbody tr").count()==5
        assert page.locator("#fusion-table tbody tr").nth(1).inner_text().split()==["Flipped","declaration","6/96","96/96","96/96"]
        assert "400" in page.locator("#projection-metrics").inner_text()
        assert "100.00%" in page.locator("#projection-results").inner_text()
        assert page.locator("#annotation-curve polyline").count()==2
        assert page.locator("#annotation-table tbody tr").count()==7
        page.locator("details summary").click()
        assert "56" in page.locator("#annotation-table").inner_text()
        page.locator("details summary").click()
        with page.expect_download() as dl:
            page.get_by_text("Download aggregate evidence JSON").click()
        evidence=json.loads(Path(dl.value.path()).read_text())
        assert evidence["metadata"]["aggregate"]["reconciliation"]["unique_labelled_report_links"]==7460
        for width in (320,390,768,1440):
            page.set_viewport_size({"width":width,"height":900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), ("research",width)
            if width in (390,1440):page.screenshot(path=OUT/f"research-{width}.png",full_page=True)
        page.get_by_role("navigation",name="Workbench pages").get_by_text("Review station").click()
        page.locator(".queue-item").first.wait_for()
        assert page.locator("#review-progress").get_attribute("value")=="1"
        assert not errors, errors
        assert not external, external
        browser.close()
    print("Browser checks: priority and next-review navigation, report and partition evidence, filters, image controls, missing image, journal persistence, export, empty states, four widths, keyboard skip, research evidence and aggregate download, return navigation, and no external requests passed.")
finally:
    server.terminate()
    server.wait(timeout=10)
