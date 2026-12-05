"""Server-sent events with the loading progress of a deck (the loading bar)."""
# pylint: disable=broad-exception-caught
import json
import logging

from flask import Blueprint, Response

from arcana.decks.archidekt import fetch_deck
from arcana.decks.resolver import resolve_deck
from arcana.errors import DeckError, ScryfallUnavailable
from arcana.lists.store import load_list

log = logging.getLogger(__name__)

bp = Blueprint("stream", __name__)


def _event(payload) -> str:
    return f"data: {json.dumps(payload)}\n\n"


def stream_response(load_deck, label: str):
    """Server-sent events with the loading progress of a deck."""
    def generate():
        try:
            for payload in resolve_deck(load_deck()):
                yield _event(payload)
            yield _event({"type": "complete"})
        except (DeckError, ScryfallUnavailable) as exc:
            yield _event({"type": "error", "message": str(exc)})
        except Exception:
            log.exception("Streaming deck %s failed", label)
            yield _event({"type": "error", "message": "Something went wrong while loading the deck."})

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@bp.route("/stream_deck/<int:deck_id>")
def stream_deck(deck_id):
    """Stream real-time deck loading progress and time estimates via Server-Sent Events."""
    deck_id = str(deck_id)
    return stream_response(lambda: fetch_deck(deck_id), deck_id)


@bp.route("/stream_list/<token>")
def stream_list(token):
    """Same as stream_deck, for an imported list."""
    return stream_response(lambda: load_list(token), f"list-{token}")
