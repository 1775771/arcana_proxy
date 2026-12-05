"""Every printing of one card, in every language (loaded when "Change art" is clicked)."""
from collections import defaultdict

from arcana.cache import CACHE_VERSION, cache
from arcana.scryfall.cards import card_back_png, card_png
from arcana.scryfall.client import SCRYFALL_API, scryfall_request


def fetch_printings(oracle_id: str) -> dict:
    """Every printing of one card (or token), in every language:
    {"images": {lang: [png, ...]}, "backs": {front png: back png}}."""
    key = f"{CACHE_VERSION}printings:{oracle_id}"
    cached = cache.get(key)
    if cached is not None:
        return cached

    images = defaultdict(list)
    backs = {}
    seen = set()
    url = f"{SCRYFALL_API}/cards/search"
    params = {
        "q": f"oracleid:{oracle_id} lang:any",
        "unique": "prints",
        "include_multilingual": "true",
        "include_extras": "true",
    }
    complete = True
    first_page = True
    while url:
        data = scryfall_request("GET", url, params)
        params = None   # next_page already contains the query
        if data is None:
            complete = first_page   # no results at all is a complete (empty) answer
            break
        first_page = False
        for card in data.get("data", []):
            png = card_png(card)
            if not png or png in seen:
                continue
            seen.add(png)
            images[card.get("lang", "en")].append(png)
            back = card_back_png(card)
            if back:
                backs[png] = back
        url = data.get("next_page") if data.get("has_more") else None

    result = {"images": dict(images), "backs": backs}
    if images and complete:   # don't cache a partial result
        cache.set(key, result)
    return result
