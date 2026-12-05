"""JSON endpoints used by the page's script."""
from flask import Blueprint, jsonify, request

from arcana.backs import get_standardized_backs
from arcana.decks.added_cards import resolve_added_cards
from arcana.errors import ScryfallUnavailable
from arcana.scryfall.autocomplete import autocomplete
from arcana.scryfall.client import UUID_RE
from arcana.scryfall.printings import fetch_printings

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.errorhandler(ScryfallUnavailable)
def scryfall_down(exc):
    """Every API route answers 502 with the message when Scryfall can't be reached."""
    return jsonify(error=str(exc)), 502


@bp.route("/autocomplete")
def api_autocomplete():
    """Card (and token) names that start like the search text, for the "Add cards" box."""
    return jsonify(autocomplete(request.args.get("q")))


@bp.route("/resolve_list", methods=["POST"])
def api_resolve_list():
    """Look up the cards of a pasted list (or of one search) for the "Add cards" box."""
    data = request.get_json(silent=True)
    try:
        return jsonify(resolve_added_cards(data.get("text") if isinstance(data, dict) else None))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@bp.route("/printings")
def api_printings():
    """Every printing of one card in every language (loaded when 'Change art' is clicked)."""
    oracle_id = request.args.get("oracle", "")
    if not UUID_RE.match(oracle_id):
        return jsonify(error="Invalid card id."), 400
    return jsonify(fetch_printings(oracle_id.lower()))


@bp.route("/backs")
def get_card_backs():
    """Return standardized list of card back image URLs."""
    return jsonify(get_standardized_backs())
