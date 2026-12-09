"""Aggregate-only console audit for a locally authorised collection."""
import argparse
import json
from pathlib import Path
from .audit import audit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("collection", type=Path)
    parser.add_argument("--confirm-local-authorisation", action="store_true", required=True)
    args = parser.parse_args()
    path=args.collection / "manifest.json"
    if path.stat().st_size>64*1024*1024:raise SystemExit("Manifest exceeds 64 MiB limit")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    result = audit(args.collection, manifest)
    print(json.dumps({"rule_version": result["rule_version"], "summary": result["summary"]}, indent=2))

if __name__ == "__main__":
    main()
