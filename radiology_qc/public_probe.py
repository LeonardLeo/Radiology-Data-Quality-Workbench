"""Exercise actual third-party DICOM test files; output aggregates only."""
import json
from pathlib import Path
from pydicom.data import get_testdata_file
from .inspect import inspect_file

def run():
    counts = {"decoded": 0, "not_decoded": 0, "formats": {}}
    # Pydicom's distributed technical fixtures, not a clinical validation cohort.
    for name in ("CT_small.dcm", "MR_small.dcm", "MR_small_bigendian.dcm",
                 "MR_small_implicit.dcm", "rtplan.dcm"):
        path = get_testdata_file(name, download=False)
        if path is None:
            counts["not_decoded"] += 1
            continue
        try:
            f, _ = inspect_file(Path(path))
        except (OSError, ValueError, AttributeError, TypeError, NotImplementedError, RuntimeError, OverflowError):
            counts["not_decoded"] += 1
            continue
        counts["decoded"] += 1
        mod = f["metadata"]["modality"] or "other"
        counts["formats"][mod] = counts["formats"].get(mod, 0) + 1
    return counts

if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    if result["decoded"] < 2:
        raise SystemExit("Insufficient public decoder coverage")
