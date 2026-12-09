"""Deterministic nonclinical geometric phantoms; independent fault key."""
import argparse
import json
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, DigitalXRayImageStorageForPresentation
from .audit import audit


def phantom(seed):
    rng = np.random.default_rng(seed)
    # These are abstract test patterns, not anatomical simulations.
    a = Image.fromarray(rng.integers(12, 65, (256, 256), dtype=np.uint8))
    d = ImageDraw.Draw(a)
    for _ in range(12):
        x, y = rng.integers(5, 190, 2)
        w, h = rng.integers(15, 65, 2)
        d.ellipse((int(x), int(y), int(x+w), int(y+h)), fill=int(rng.integers(75, 240)))
    return a.filter(ImageFilter.GaussianBlur(1.2))


def write_dicom(path, img, number, view="PA", burned="NO", identity=True):
    meta = FileMetaDataset()
    uid = f"2.25.{1000000 + number}"
    meta.MediaStorageSOPClassUID = DigitalXRayImageStorageForPresentation
    meta.MediaStorageSOPInstanceUID = uid
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0"*128)
    ds.SOPClassUID = meta.MediaStorageSOPClassUID
    ds.SOPInstanceUID = uid
    if identity:
        ds.StudyInstanceUID = f"2.25.{2000000 + number}"
    ds.SeriesInstanceUID = f"2.25.{3000000 + number}"
    ds.Modality = "DX"
    ds.ViewPosition = view
    ds.BurnedInAnnotation = burned
    ds.Rows, ds.Columns = img.height, img.width
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = np.asarray(img, dtype=np.uint8).tobytes()
    ds.save_as(path, enforce_file_format=True)


def generate(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    images = root / "images"
    images.mkdir(exist_ok=True)
    manifest = []
    truth = []
    for n in range(1, 31):
        rid = f"R-{n:03}"
        study = f"S-{n:03}"
        img = phantom(1000+n)
        view = "LATERAL" if n % 4 == 0 else "PA"
        path = images / (rid + (".dcm" if n % 2 == 0 else ".png"))
        if n % 2 == 0:
            write_dicom(path, img, n, view)
        else:
            img.save(path)
        manifest.append({"id": rid, "image": str(path.relative_to(root)), "study": study,
                         "view": view, "report": {"study": study, "view": view,
                         "text": "Generated research fixture. No clinical interpretation."}})
    def seed(code, *nums):
        truth.append({"rule": code, "records": sorted(f"R-{n:03}" for n in nums)})
    def path(n):
        return root / manifest[n-1]["image"]
    manifest[2]["report"]["text"]="TECHNIQUE: Lateral chest view."
    seed("technique_view_mismatch",3); seed("report_view_conflict",3)
    manifest[10]["report"]["text"]="TECHNIQUE: PA and lateral views.\nCOMPARISON: Prior AP film."
    manifest[18]["partition"]="train"; manifest[20]["partition"]="test"
    seed("partition_overlap",19,21)
    manifest[1]["report"] = None; seed("missing_report", 2)
    manifest[4]["report"]["study"] = "S-999"; seed("study_mismatch", 5)
    manifest[6]["view"] = ""; seed("missing_view", 7)
    manifest[8]["report"]["view"] = "AP"; seed("view_mismatch", 9)
    write_dicom(path(10), phantom(1010), 10, "AP"); seed("dicom_view_mismatch", 10)
    write_dicom(path(12), phantom(1012), 12, "LATERAL", burned="YES", identity=False)
    seed("missing_dicom_identity", 12); seed("burned_in_annotation", 12)
    phantom(1013).resize((80, 80)).save(path(13)); seed("low_resolution", 13)
    Image.new("L", (256, 256), 90).save(path(15)); seed("flat_display", 15)
    path(17).write_bytes(b"intentionally malformed image"); seed("decode_failed", 17)
    shutil.copyfile(path(19), path(21)); seed("exact_duplicate", 19, 21)
    write_dicom(path(24), phantom(1023), 24, "LATERAL"); seed("display_duplicate", 23, 24)
    # A small, controlled spatial change to an otherwise identical pattern.
    im = phantom(1025)
    d = ImageDraw.Draw(im)
    d.rectangle((1, 1, 4, 4), fill=230)
    im.save(path(27)); seed("near_duplicate", 25, 27)
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (root / "truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return manifest, truth


def evaluate(result, truth):
    expected = {(x["rule"], tuple(x["records"])) for x in truth}
    actual = {(x["rule"], tuple(x["records"])) for x in result["findings"]}
    tp, fp, fn = expected & actual, actual - expected, expected - actual
    serial = lambda seq: [{"rule": r, "records": list(ids)} for r, ids in sorted(seq)]
    return {"seeded": len(expected), "matched": len(tp), "unseeded_flags": serial(fp),
            "missed": serial(fn), "seeded_recall": len(tp)/len(expected) if expected else None,
            "seeded_precision": len(tp)/len(actual) if actual else None,
            "interpretation": "Unseeded flags are not independently confirmed false positives."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("runs/demo"))
    args = parser.parse_args()
    manifest, truth = generate(args.output / "collection")
    result = audit(args.output / "collection", manifest, args.output / "previews")
    result["mode"] = "synthetic"
    (args.output / "audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    metrics = evaluate(result, truth)
    (args.output / "evaluation.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps({"summary": result["summary"], "evaluation": metrics}, indent=2))


if __name__ == "__main__":
    main()
