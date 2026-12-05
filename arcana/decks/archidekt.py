"""Downloading decks from Archidekt."""
import re

import requests

import config
from arcana.cache import CACHE_VERSION, cache
from arcana.errors import DeckError


def parse_deck_id(text: str):
    """Deck id from a full Archidekt link, or from a bare numeric id. None if neither."""
    text = (text or "").strip()
    if text.isdigit():
        return text
    match = re.search(r"/decks/(\d+)", text)
    return match.group(1) if match else None


def fetch_deck(deck_id: str) -> dict:
    """Retrieve deck data from the Archidekt API (kept for a short time, see DECK_CACHE_SECONDS)."""
    key = f"{CACHE_VERSION}deck:{deck_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        response = requests.get(f"https://archidekt.com/api/decks/{deck_id}/",
                                headers={"User-Agent": config.USER_AGENT}, timeout=config.ARCHIDEKT_TIMEOUT)
    except requests.RequestException as exc:
        raise DeckError("Couldn't reach Archidekt. Try again in a moment.") from exc
    if response.status_code in (403, 404):
        raise DeckError("Deck not found, or it is private.", 404)
    if not response.ok:
        raise DeckError(f"Archidekt returned an error (HTTP {response.status_code}).")
    try:
        deck = response.json()
    except ValueError as exc:
        raise DeckError("Archidekt sent an unreadable answer.") from exc
    cache.set(key, deck, ttl=config.DECK_CACHE_SECONDS, persist=False)
    return deck
