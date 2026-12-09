"""Loopback-only public synthetic demonstration. No upload endpoint."""
import argparse
import json
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from .journal import Journal, Conflict

def create_app(root):
    root = Path(root).resolve()
    result = json.loads((root / "audit.json").read_text(encoding="utf-8"))
    if result.get("mode") != "synthetic":
        raise ValueError("Only a generated synthetic audit may be served")
    app = Flask(__name__, static_folder="web", static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 4096
    findings = {f["id"] for f in result["findings"]}
    previews = {r["preview"] for r in result["records"] if r["preview"]}
    journal = Journal(root / "review.sqlite")
    @app.before_request
    def guard():
        if request.host.split(":")[0] not in {"localhost", "127.0.0.1"}:
            return jsonify(error="Local host required"), 403
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin != f"http://{request.host}" or not request.is_json:
                return jsonify(error="Same-origin JSON required"), 403
    @app.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        return response
    @app.get("/")
    def index():
        return app.send_static_file("index.html")
    @app.get("/research")
    def research():
        return app.send_static_file("research.html")
    @app.get("/api/audit")
    def get_audit():
        return jsonify(**result, decisions=journal.latest())
    @app.get("/api/snapshot")
    def snapshot():
        latest, history = journal.snapshot()
        return jsonify(audit={**result,"decisions":latest},history=history)
    @app.get("/api/history")
    def history():
        return jsonify(journal.history())
    @app.get("/preview/<name>")
    def preview(name):
        if name not in previews:
            return jsonify(error="Unknown preview"), 404
        return send_from_directory(root / "previews", name)
    @app.post("/api/decisions/<finding>")
    def decide(finding):
        if finding not in findings:
            return jsonify(error="Unknown finding"), 404
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(error="Invalid JSON"), 400
        try:
            return jsonify(journal.record(finding, body.get("decision"), body.get("note"), body.get("revision")))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except Conflict as exc:
            return jsonify(error=str(exc)), 409
    return app

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=Path("runs/demo"))
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    create_app(args.run).run(host="127.0.0.1", port=args.port, debug=False)

if __name__ == "__main__":
    main()
