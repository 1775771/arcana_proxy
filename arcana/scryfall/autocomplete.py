"""Card name suggestions for the "Add cards" box."""
from arcana.cache import CACHE_VERSION, cache
from arcana.scryfall.client import SCRYFALL_API, scryfall_request


def autocomplete(text: str) -> list:
    """Card (and token) names that start like `text`, at most 20.
    Empty for searches shorter than 2 or longer than 100 characters. May raise ScryfallUnavailable."""
    query = " ".join((text or "").split())
    if not 2 <= len(query) <= 100:
        return []
    key = f"{CACHE_VERSION}ac:{query.lower()}"
    names = cache.get(key)
    if names is None:
        data = scryfall_request("GET", f"{SCRYFALL_API}/cards/autocomplete",
                                params={"q": query, "include_extras": "true"})
        names = [n for n in (data or {}).get("data", []) if isinstance(n, str)][:20]
        cache.set(key, names, ttl=3600, persist=False)
    return names
