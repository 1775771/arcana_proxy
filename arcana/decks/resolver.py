"""Fetching (or taking from the cache) every printing and token a deck needs.

    * The deck's own printings are fetched with Scryfall's /cards/collection
      endpoint, 75 ids per request, so a 100-card deck needs about two requests.
    * Cards without a Scryfall id are looked up by set + number, else by name.
    * Tokens are fetched the same way, by the ids listed in each card's related cards.
"""
from arcana.cache import cache
from arcana.decks.reader import group_entries
from arcana.scryfall.client import COLLECTION_BATCH, SCRYFALL_INTERVAL, UUID_RE
from arcana.scryfall.lookups import card_key, fetch_batch, fetch_idents, ident_key
from arcana.util import chunks


def estimate_seconds(requests_left: int) -> float:
    """Rough time for that many Scryfall requests."""
    return round(requests_left * (SCRYFALL_INTERVAL + 0.35), 1)


def _is_uuid(ref):
    return bool(ref) and UUID_RE.match(ref) is not None


def _ident_of(name, ref):
    if ref and not _is_uuid(ref):
        return ("sc",) + tuple(ref.split("/", 1))
    return ("name", name)


def resolve_deck(deck_json: dict, with_tokens: bool = True):
    """Fetch (or take from the cache) every printing and token the deck needs.

    A generator: it yields {"type": "init" | "progress", ...} events for the loading
    bar, and returns {"by_ref": {...}, "by_name": {...}, "tokens": [...]} when done.
    One step = one Scryfall request (75 cards at a time). The total can still grow
    while loading, when a printing turns out to be unknown and has to be searched by name.
    """
    entries = group_entries(deck_json)
    steps = {"done": 0, "total": 0}

    def progress(label):
        return {"type": "progress", "completed": steps["done"], "total": steps["total"], "card": label}

    # 1. The printings chosen in the deck (Scryfall ids)
    uids = sorted({r for (_, _, r) in entries if _is_uuid(r)})
    found = {}
    for uid in uids:
        hit = cache.get(card_key(uid))
        if hit is not None:
            found[uid] = hit
    id_batches = list(chunks([u for u in uids if u not in found], COLLECTION_BATCH))

    # Total for the first estimate: ids now, plus cards that have no id, plus the tokens request
    direct = {_ident_of(n, r) for (n, _, r) in entries if not _is_uuid(r)}
    direct_todo = sum(1 for i in direct if cache.get(ident_key(i)) is None)
    # tokens are only counted when something else has to be fetched: a fully cached deck is "0 steps"
    token_step = 1 if with_tokens and (id_batches or direct_todo) else 0
    steps["total"] = len(id_batches) + -(-direct_todo // COLLECTION_BATCH) + token_step
    yield {"type": "init", "total": steps["total"], "estimated_seconds": estimate_seconds(steps["total"])}

    for batch in id_batches:
        found.update(fetch_batch(batch))
        steps["done"] += 1
        yield progress("card data")
    by_ref = {u: c for u, c in found.items() if not c.get("missing")}

    # 2. Cards without a usable id: by set + number when the list gives them, else by name
    named = {}

    def uncached_batches(idents):
        todo = []
        for ident in dict.fromkeys(idents):
            hit = cache.get(ident_key(ident))
            if hit is not None:
                named[ident] = hit
            else:
                todo.append(ident)
        return list(chunks(todo, COLLECTION_BATCH))

    batches = uncached_batches([_ident_of(n, r) for (n, _, r) in entries if r not in by_ref])
    steps["total"] = steps["done"] + len(batches) + token_step
    for batch in batches:
        named.update(fetch_idents(batch))
        steps["done"] += 1
        yield progress("card data")

    # A set + number that Scryfall doesn't know: try the card's name instead
    retry = [("name", n) for (n, _, r) in entries
             if r not in by_ref and r and not _is_uuid(r) and named.get(_ident_of(n, r), {}).get("missing")]
    batches = uncached_batches(retry)
    steps["total"] = steps["done"] + len(batches) + token_step
    for batch in batches:
        named.update(fetch_idents(batch))
        steps["done"] += 1
        yield progress("card data")

    for (name, _, ref) in entries:
        if ref and not _is_uuid(ref) and ref not in by_ref:
            hit = named.get(_ident_of(name, ref))
            if hit and not hit.get("missing"):
                by_ref[ref] = hit
    by_name = {i[1]: c for i, c in named.items() if i[0] == "name" and not c.get("missing")}

    # 3. Tokens created by the leader and main deck cards
    tokens = []
    if with_tokens:
        token_ids, seen = [], set()
        for (name, section, ref), _ in entries.items():
            if section not in ("commander", "main"):
                continue
            card = by_ref.get(ref) or by_name.get(name) or {}
            for token in card.get("tokens", []):
                if token["id"] not in seen and UUID_RE.match(token["id"]):
                    seen.add(token["id"])
                    token_ids.append(token["id"])
        token_found = {}
        for tid in token_ids:
            hit = cache.get(card_key(tid))
            if hit is not None:
                token_found[tid] = hit
        token_batches = list(chunks([t for t in token_ids if t not in token_found], COLLECTION_BATCH))
        steps["total"] = steps["done"] + len(token_batches)
        if token_batches:
            yield progress("tokens")
        for batch in token_batches:
            token_found.update(fetch_batch(batch))
            steps["done"] += 1
            yield progress("tokens")
        tokens = [c for c in token_found.values() if not c.get("missing")]

    return {"by_ref": by_ref, "by_name": by_name, "tokens": tokens}
