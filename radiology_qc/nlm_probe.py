"""Optional aggregate-only public image probe. No redistribution or record-level outputs."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.request import Request, urlopen
from zipfile import ZipFile, BadZipFile
from collections import Counter
from .inspect import inspect_file

URL="https://data.lhncbc.nlm.nih.gov/public/chest-xray/indiana.zip"
MAX_ARCHIVE=512*1024*1024
MAX_MEMBER=32*1024*1024
MAX_TOTAL=1024*1024*1024
MAX_FILES=600

def run():
    # NLM publicly offers this subset for research. Do not redistribute the archive or derived images.
    req=Request(URL,headers={"User-Agent":"Radiology-QC research validation"})
    with TemporaryFile() as archive_file:
        digest=hashlib.sha256()
        size=0
        with urlopen(req,timeout=35) as response:
            while True:
                chunk=response.read(1024*1024)
                if not chunk: break
                size+=len(chunk)
                if size>MAX_ARCHIVE:
                    return {"source":URL,"status":"archive_size_limit","archive_bytes_at_stop":size}
                digest.update(chunk)
                archive_file.write(chunk)
        archive_file.seek(0)
        return inspect_archive(archive_file, size, digest.hexdigest())

def inspect_archive(archive_file, size, digest):
    result={"source":URL,"archive_sha256":digest,
            "archive_bytes":size,"image_candidates":0,"decoded":0,"unsupported":0,
            "image_dimensions":{},"excluded_mask_files":0,"archive_sidecars":0,"interpretation":"Technical decoding only; no clinical quality labels"}
    dimensions=Counter()
    with ZipFile(archive_file) as archive, TemporaryDirectory() as temp:
        entries=archive.infolist()
        result["archive_entries"]=len(entries)
        result["declared_expanded_bytes"]=sum(i.file_size for i in entries)
        if len(entries)>MAX_FILES or result["declared_expanded_bytes"]>MAX_TOTAL:
            result["status"]="archive_expansion_limit"
            return result
        for member in entries:
            if member.is_dir(): continue
            # No archive extraction. Select ordinary image candidates, skip explicitly named masks.
            parts=PurePosixPath(member.filename.replace(chr(92),"/")).parts
            suffix=PurePosixPath(member.filename).suffix.lower()
            if suffix not in {".png",".jpg",".jpeg"}: continue
            if any("mask" in p.lower() for p in parts):
                result["excluded_mask_files"]+=1
                continue
            if "__MACOSX" in parts or PurePosixPath(member.filename).name.startswith("._"):
                result["archive_sidecars"]+=1
                continue
            result["image_candidates"]+=1
            if member.file_size>MAX_MEMBER:
                result["unsupported"]+=1
                continue
            target=Path(temp)/("candidate"+suffix)
            with archive.open(member) as stream:
                content=stream.read(MAX_MEMBER+1)
            if len(content)>MAX_MEMBER:
                result["unsupported"]+=1
                continue
            target.write_bytes(content)
            try:
                features,_=inspect_file(target)
            except (ValueError,OSError,AttributeError,TypeError,RuntimeError,NotImplementedError,OverflowError):
                result["unsupported"]+=1
                continue
            result["decoded"]+=1
            dimensions[f'{features["cols"]}x{features["rows"]}']+=1
        result["image_dimensions"]=dict(sorted(dimensions.items()))
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--allow-public-research-download",action="store_true",required=True)
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()
    try:
        result=run()
        result.setdefault("status","completed" if result.get("decoded") else "no decoded candidates")
    except (OSError,ValueError,BadZipFile,TimeoutError) as e:
        result={"source":URL,"status":"unavailable","error_class":type(e).__name__}
    Path("runs").mkdir(exist_ok=True)
    Path("runs/nlm-summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    if args.strict and (result.get("status")!="completed" or result.get("decoded")!=55 or result.get("unsupported")!=0):
        raise SystemExit("Expected 55 frontal images; inspect archive classification locally")

if __name__=="__main__":
    main()
