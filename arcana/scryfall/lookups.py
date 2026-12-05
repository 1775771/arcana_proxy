"""Batched card lookups with Scryfall's /cards/collection endpoint (75 cards per request)."""
from arcana.cache import CACHE_VERSION, cache
from arcana.errors import ScryfallUnavailable
from arcana.scryfall.cards import name_variants, slim_card
from arcana.scryfall.client import SCRYFALL_API, scryfall_request

MISSING_TTL = 3600   # how long "Scryfall doesn't know this id" is remembered


def card_key(uid: str) -> str:
    """Cache key of a Scryfall printing."""
    return f"{CACHE_VERSION}card:{uid.lower()}"


def ident_key(ident: tuple) -> str:
    """Cache key of a card looked up by ("name", name) or ("sc", set, collector number)."""
    if ident[0] == "name":
        return f"{CACHE_VERSION}named:{ident[1].lower()}"
    return f"{CACHE_VERSION}sc:{ident[1]}/{str(ident[2]).lower()}"


def _collection(identifiers: list) -> list:
    data = scryfall_request("POST", f"{SCRYFALL_API}/cards/collection", body={"identifiers": identifiers})
    if data is None:
        raise ScryfallUnavailable("Scryfall refused the card list.")
    return data.get("data", [])


def fetch_batch(ids: list) -> dict:
    """One /cards/collection request for up to 75 printing ids.
    Caches and returns {id: slim card, or {"missing": True} when Scryfall doesn't know it}."""
    result = {}
    for card in _collection([{"id": i} for i in ids]):
        slim = slim_card(card)
        result[slim["id"]] = slim
        cache.set(card_key(slim["id"]), slim)
    for uid in ids:
        if uid not in result:
            result[uid] = {"missing": True}
            cache.set(card_key(uid), {"missing": True}, ttl=MISSING_TTL, persist=False)
    return result


def fetch_idents(idents: list) -> dict:
    """One /cards/collection request for up to 75 cards given by name, or by set + collector number.
    Caches and returns {ident: slim card, or {"missing": True} when Scryfall doesn't know it}."""
    body = [{"name": i[1]} if i[0] == "name" else {"set": i[1], "collector_number": str(i[2])} for i in idents]
    by_name, by_set = {}, {}
    for card in _collection(body):
        slim = slim_card(card)
        cache.set(card_key(slim["id"]), slim)
        for variant in name_variants(slim.get("name") or ""):
            by_name.setdefault(variant, slim)
        by_set[((slim.get("set") or "").lower(), str(slim.get("number") or "").lower())] = slim
    result = {}
    for ident in idents:
        if ident[0] == "name":
            slim = next((by_name[v] for v in name_variants(ident[1]) if v in by_name), None)
        else:
            slim = by_set.get((str(ident[1]).lower(), str(ident[2]).lower()))
        if slim:
            result[ident] = slim
            cache.set(ident_key(ident), slim)
        else:
            result[ident] = {"missing": True}
            cache.set(ident_key(ident), {"missing": True}, ttl=MISSING_TTL, persist=False)
    return result
