"""The PDF download."""
from flask import Blueprint, jsonify, make_response, request, send_file

from arcana.pdf.builder import build_pdf

bp = Blueprint("download", __name__)


@bp.route("/generate_pdf", methods=["POST"])
@bp.route("/generate_pdf/<int:deck_id>", methods=["POST"])
def generate_pdf(deck_id=None):  # pylint: disable=unused-argument
    """Generate a PDF from the submitted cards and return it as a file."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Invalid request."), 400
    try:
        buffer, filename, failed = build_pdf(data)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    response = make_response(send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=filename))
    response.headers["X-Filename"] = filename
    response.headers["X-Failed-Images"] = str(failed)
    return response
