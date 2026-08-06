from flask import Blueprint, current_app, jsonify, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from app.services.ollama_client import ollama_status
from app.services.reviewer import review_sources
from app.services.scanner import UploadError, collect_sources


bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return render_template(
        "index.html",
        default_model=current_app.config["OLLAMA_MODEL"],
        max_upload_mb=current_app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024),
    )


@bp.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/api/ollama/status")
def ollama_health():
    return jsonify(ollama_status(current_app.config["OLLAMA_URL"]))


@bp.post("/api/analyze")
def analyze():
    uploads = request.files.getlist("files")
    if not uploads or not any(upload.filename for upload in uploads):
        return jsonify({"error": "Choose at least one Python, JavaScript, or ZIP file."}), 400

    try:
        sources, skipped = collect_sources(
            uploads,
            max_files=current_app.config["MAX_FILES"],
            max_file_bytes=current_app.config["MAX_FILE_BYTES"],
        )
    except UploadError as exc:
        return jsonify({"error": str(exc)}), 400

    if not sources:
        return jsonify({"error": "No supported .py, .js, .jsx, .mjs, or .cjs files were found."}), 400

    use_ollama = request.form.get("use_ollama", "false").lower() == "true"
    model = request.form.get("ollama_model", "").strip() or current_app.config["OLLAMA_MODEL"]
    report = review_sources(
        sources,
        skipped_files=skipped,
        use_ollama=use_ollama,
        ollama_url=current_app.config["OLLAMA_URL"],
        ollama_model=model,
        ollama_timeout=current_app.config["OLLAMA_TIMEOUT"],
    )
    return jsonify(report.to_dict())


@bp.app_errorhandler(RequestEntityTooLarge)
def upload_too_large(_error):
    max_mb = current_app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
    return jsonify({"error": f"Upload is larger than the {max_mb} MB limit."}), 413


@bp.app_errorhandler(500)
def internal_error(_error):
    return jsonify({"error": "The review failed unexpectedly. Check the server logs for details."}), 500
