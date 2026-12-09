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
    manifest = json.loads((args.collection / "manifest.json").read_text(encoding="utf-8"))
    result = audit(args.collection, manifest)
    print(json.dumps({"rule_version": result["rule_version"], "summary": result["summary"]}, indent=2))

if __name__ == "__main__":
    main()
