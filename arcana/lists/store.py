"""Keeping imported lists in the cache, under a short token used in their /list/<token>/ address."""
import hashlib
import json
import re

import config
from arcana.cache import CACHE_VERSION, cache
from arcana.errors import DeckError
from arcana.lists.convert import deck_from_list
from arcana.lists.parser import parse_decklist

LIST_TOKEN_RE = re.compile(r"^[0-9a-f]{16}$")


def store_list(deck: dict) -> str:
    """Keep an imported list (so its page and loading bar can read it) and return its token.
    The same list always gives the same token."""
    token = hashlib.sha256(json.dumps(deck, sort_keys=True).encode()).hexdigest()[:16]
    cache.set(f"{CACHE_VERSION}list:{token}", deck, ttl=config.IMPORT_TTL_DAYS * 86400)
    return token


def load_list(token: str) -> dict:
    """An imported list by its token; DeckError (404) if it never existed or has expired."""
    deck = cache.get(f"{CACHE_VERSION}list:{token}") if LIST_TOKEN_RE.match(token or "") else None
    if deck is None:
        raise DeckError("This list was not found, or it has expired. Import it again.", 404)
    return deck


def import_text(text: str, name: str = "") -> str:
    """Parse a pasted list, store it and return its token. Raises ValueError for an unreadable list."""
    parsed = parse_decklist(text)
    if name:
        parsed["title"] = name
    return store_list(deck_from_list(parsed))
