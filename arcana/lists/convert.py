"""Turning a parsed list into an Archidekt-shaped deck, so it goes through the same code as a real deck."""
from arcana.lists.parser import LIST_REST_CATEGORIES


def deck_from_list(parsed: dict) -> dict:
    """An Archidekt-shaped deck for a parsed list."""
    cards = []
    for entry in parsed["entries"]:
        cards.append({
            "quantity": entry["qty"],
            "categories": [entry["category"]] if entry["category"] else [],
            "card": {
                "uid": None,
                "set": entry["set"],
                "number": entry["number"],
                "oracleCard": {"name": entry["name"], "layout": "token" if entry["token"] else "normal", "types": []},
            },
        })
    return {
        "name": parsed.get("title") or "Imported list",
        "deckFormat": None,
        "source": "list",
        "categories": [{"name": name.title(), "includedInDeck": False} for name in LIST_REST_CATEGORIES],
        "cards": cards,
    }
