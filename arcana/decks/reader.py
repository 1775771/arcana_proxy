"""Reading an Archidekt-shaped deck: format, leaders, sections of each entry."""
import config


def get_deck_format(deck_json: dict) -> str:
    """Human-readable format name of an Archidekt deck."""
    if deck_json.get("source") == "list":
        return "Imported list"
    return config.DECK_FORMATS.get(deck_json.get("deckFormat"), "Deck")


def get_excluded_categories(deck_json: dict) -> set:
    """Names of deck categories that are not part of the main deck (maybeboard, sideboard...)."""
    excluded = {c.lower() for c in config.REST_CATEGORIES}
    for cat in deck_json.get("categories", []):
        if cat.get("includedInDeck") is False:
            excluded.add(cat.get("name", "").lower())
    return excluded


def is_token_entry(entry: dict) -> bool:
    """True if the card itself is a token (by layout/types), regardless of its category."""
    oracle = entry.get("card", {}).get("oracleCard", {}) or {}
    layout = str(oracle.get("layout", "")).lower()
    types = " ".join(str(t) for t in (oracle.get("types") or [])).lower()
    return "token" in layout or "token" in types or "emblem" in types


def classify_entry(entry: dict, excluded: set) -> str:
    """Return 'commander', 'token', 'other' or 'main' for an Archidekt card entry."""
    cats = [c.lower() for c in entry.get("categories", [])]
    if any(c in config.LEADER_CATEGORIES for c in cats):
        return "commander"
    if is_token_entry(entry):
        return "token"
    if any(c in excluded for c in cats):
        return "other"
    return "main"


def extract_commanders(deck_json: dict) -> list:
    """Names of the deck's leader cards (Commander / Oathbreaker / Signature Spell). Empty for 60-card decks."""
    return [
        entry["card"]["oracleCard"]["name"]
        for entry in deck_json.get("cards", [])
        if any(c.lower() in config.LEADER_CATEGORIES for c in entry.get("categories", []))
    ]


def leader_label(deck_json: dict):
    """'Commander', 'Oathbreaker'... or None if the deck has no leader cards."""
    for entry in deck_json.get("cards", []):
        for c in entry.get("categories", []):
            if c.lower() in config.LEADER_CATEGORIES:
                return config.LEADER_CATEGORIES[c.lower()]
    return None


def entry_ref(card: dict):
    """What identifies the printing of a deck entry: the Scryfall id (Archidekt), "set/number"
    (imported lists that give them), or None (the card is then found by its name)."""
    uid = card.get("uid")
    if uid:
        return uid
    set_code, number = card.get("set"), card.get("number")
    if set_code and number:
        return f"{str(set_code).lower()}/{number}"
    return None


def group_entries(deck_json: dict) -> dict:
    """{(name, section, printing ref): quantity}. The same card with different printings gets separate keys."""
    excluded = get_excluded_categories(deck_json)
    entries = {}
    for entry in deck_json.get("cards", []):
        card = entry["card"]
        key = (card["oracleCard"]["name"], classify_entry(entry, excluded), entry_ref(card))
        entries[key] = entries.get(key, 0) + entry["quantity"]
    return entries
