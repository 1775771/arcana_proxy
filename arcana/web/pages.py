"""HTML pages: home, Archidekt deck, imported list, and the list import form."""
# pylint: disable=broad-exception-caught
import logging

from flask import Blueprint, jsonify, redirect, request

from arcana.decks.archidekt import fetch_deck, parse_deck_id
from arcana.decks.view import deck_view
from arcana.errors import DeckError, ScryfallUnavailable
from arcana.lists.store import import_text, load_list
from arcana.web.context import render_page, script_config

log = logging.getLogger(__name__)

bp = Blueprint("pages", __name__)


@bp.route("/", methods=["GET", "POST"])
def home():
    """Render home page and handle deck URL submissions."""
    if request.method == "POST":
        deck_id = parse_deck_id(request.form.get("deck_url", ""))
        if deck_id:
            return redirect(f"/{deck_id}/")
        return render_page(400, error="Invalid Archidekt URL or deck id.")
    return render_page()


def deck_page(load_deck, deck_key: str, source: str):
    """Build a deck page. `load_deck()` returns the deck JSON, or raises DeckError.
    `deck_key` names the deck in the browser's storage; `source` is "archidekt" or "list"."""
    try:
        view = deck_view(load_deck())
    except DeckError as exc:
        return render_page(exc.status, error=str(exc))
    except ScryfallUnavailable as exc:
        return render_page(502, error=str(exc))
    except Exception:
        log.exception("Could not load deck %s", deck_key)
        return render_page(500, error="Something went wrong while loading the deck. Check the server log.")

    return render_page(
        cards=view["cards"],
        sections=view["sections"],
        commander_label=view["title"],
        deck_format=view["deck_format"],
        total_cards=view["total_cards"],
        deck_id=deck_key,
        arcana_config=script_config(deck_key, source, view["title"]),
        warning=view["warning"],
    )


@bp.route("/<int:deck_id>/")
def show_deck(deck_id):
    """Display an Archidekt deck page with cards and format information."""
    deck_id = str(deck_id)
    return deck_page(lambda: fetch_deck(deck_id), deck_id, "archidekt")


@bp.route("/list/<token>/")
def show_list(token):
    """Display the page of an imported list."""
    return deck_page(lambda: load_list(token), f"list-{token}", "list")


@bp.route("/import", methods=["POST"])
def import_list():
    """Import a pasted deck list. Answers with JSON for the page's script, with a redirect otherwise."""
    text = request.form.get("deck_text", "")
    name = (request.form.get("deck_name") or "").strip()[:80]
    wants_json = request.accept_mimetypes.best == "application/json"
    try:
        token = import_text(text, name)
    except ValueError as exc:
        if wants_json:
            return jsonify(error=str(exc)), 400
        return render_page(400, error=str(exc), import_text=text)
    if wants_json:
        return jsonify(token=token, stream=f"/stream_list/{token}", page=f"/list/{token}/")
    return redirect(f"/list/{token}/")
