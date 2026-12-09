"""Bounded single-frame grayscale decoding and auditable file checks."""
from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
import warnings
import numpy as np
from PIL import Image
import pydicom
from pydicom.uid import UID

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 4096 * 4096
MAX_DIM = 4096
VIEWS = {"AP", "PA", "LATERAL", "LL", "RL"}
ALLOWED_SUFFIXES = {".dcm", ".png", ".jpg", ".jpeg"}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(_read_bytes(path)).hexdigest()


def _read_bytes(path):
    with path.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("File exceeds size limit")
    return raw


def _dimensions(rows, cols):
    if not (0 < rows <= MAX_DIM and 0 < cols <= MAX_DIM and rows * cols <= MAX_PIXELS):
        raise ValueError("Unsupported dimensions")


def _normalise(a):
    a = np.asarray(a, dtype=np.float64)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError("Expected finite single-frame grayscale pixels")
    lo, hi = np.percentile(a, [1, 99])
    if hi <= lo:
        return np.zeros(a.shape, dtype=np.uint8)
    return np.rint(np.clip((a - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)


def _dhash(a):
    # Fixed-order horizontal AND vertical differences, 128 bits.
    im = Image.fromarray(a).resize((9, 9), Image.Resampling.LANCZOS)
    b = np.asarray(im, dtype=np.int16)
    horizontal = (b[:8, 1:] > b[:8, :-1]).ravel()
    vertical = (b[1:, :8] > b[:-1, :8]).ravel()
    return np.packbits(np.concatenate((horizontal, vertical))).tobytes().hex()


def distance(left, right):
    return (int(left, 16) ^ int(right, 16)).bit_count()


def inspect_file(path: Path):
    """Returns allowlisted metadata, technical features and display pixels.
    Never returns free-text DICOM attributes or patient identifiers.
    Exceptions are converted by the caller to a generic decode failure.
    """
    path = Path(path)
    raw = _read_bytes(path)
    digest = hashlib.sha256(raw).hexdigest()
    suffix = path.suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise ValueError("Unsupported extension")
    metadata = {}
    if suffix == ".dcm":
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            ds = pydicom.dcmread(BytesIO(raw), force=False)
            rows, cols = int(ds.Rows), int(ds.Columns)
            _dimensions(rows, cols)
            if int(ds.get("NumberOfFrames", 1)) != 1 or int(ds.get("SamplesPerPixel", 1)) != 1:
                raise ValueError("Unsupported frame or sample count")
            if int(ds.BitsAllocated) not in (8, 16):
                raise ValueError("Unsupported allocation")
            if ds.PhotometricInterpretation not in ("MONOCHROME1", "MONOCHROME2"):
                raise ValueError("Unsupported photometric interpretation")
            transfer = UID(ds.file_meta.TransferSyntaxUID)
            if transfer.is_compressed:
                raise ValueError("Compressed DICOM not supported in this release")
            pixels = ds.pixel_array
            if pixels.shape != (rows, cols):
                raise ValueError("Declared dimensions differ from decoded dimensions")
            a = _normalise(pixels)
            if ds.PhotometricInterpretation == "MONOCHROME1":
                a = 255 - a
            modality = str(ds.get("Modality", "")).upper()
            view = str(ds.get("ViewPosition", "")).upper()
            metadata = {"modality": modality if modality in {"CR", "DX", "CT", "MR", "US", "NM"} else "",
                        "view": view if view in VIEWS else "",
                        "photometric": str(ds.PhotometricInterpretation),
                        "burned_in": str(ds.get("BurnedInAnnotation", "")).upper() in {"YES"},
                        "study_uid_present": bool(ds.get("StudyInstanceUID")),
                        "sop_uid_present": bool(ds.get("SOPInstanceUID"))}
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as im:
                expected = "PNG" if suffix==".png" else "JPEG"
                if im.format != expected:
                    raise ValueError("File content differs from declared extension")
                _dimensions(im.height, im.width)
                if getattr(im, "n_frames", 1) != 1:
                    raise ValueError("Unsupported frame count")
                rows, cols = im.height, im.width
                if im.mode=="RGB":
                    channels=np.asarray(im)
                    if not (np.array_equal(channels[:,:,0],channels[:,:,1]) and np.array_equal(channels[:,:,0],channels[:,:,2])):
                        raise ValueError("True colour image not supported")
                    a=_normalise(channels[:,:,0])
                elif im.mode in {"L", "I", "I;16", "I;16B"}:
                    a = _normalise(np.asarray(im))
                else:raise ValueError("Unsupported image mode")
    pixel_digest = hashlib.sha256(f"{rows}x{cols}:".encode() + a.tobytes()).hexdigest()
    return {"format": suffix[1:], "rows": rows, "cols": cols, "sha256": digest,
            "display_sha256": pixel_digest, "dhash": _dhash(a), "metadata": metadata,
            "display_std": round(float(a.std()), 3),
            "display_edge": round(float(np.abs(np.diff(a.astype(float), axis=1)).mean()), 3) if cols > 1 else 0.0}, a
