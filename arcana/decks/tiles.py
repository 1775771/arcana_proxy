"""The card tiles of a deck page."""
from arcana.backs import get_standardized_backs
from arcana.decks.reader import group_entries

SECTION_ORDER = {"back": 0, "commander": 1, "main": 2, "token": 3, "other": 4}


def build_cards(deck_json: dict, resolved: dict) -> list:
    """The card tiles of the deck page: one per (card, section, printing), generated tokens, and the Card Back."""
    cards = []
    for (name, section, ref), quantity in group_entries(deck_json).items():
        data = resolved["by_ref"].get(ref) or resolved["by_name"].get(name) or {}
        cards.append({
            "id": f"{section}|{ref or name}",
            "name": name,
            "oracle_id": data.get("oracle_id"),
            "front": data.get("front"),
            "back_face": data.get("back"),
            "quantity": quantity,
            "section": section,
        })

    # Tokens made by the deck's cards, once each; skip those already listed in the deck
    seen = {c["oracle_id"] for c in cards if c["section"] == "token" and c["oracle_id"]}
    for token in sorted(resolved["tokens"], key=lambda t: (t.get("name") or "").lower()):
        oracle = token.get("oracle_id") or token["id"]
        if oracle in seen or not token.get("front"):
            continue
        seen.add(oracle)
        cards.append({
            "id": f"gen|{oracle}",
            "name": token.get("name"),
            "oracle_id": token.get("oracle_id"),
            "front": token["front"],
            "back_face": token.get("back"),
            "quantity": 1,
            "section": "token",
        })

    cards.sort(key=lambda c: (SECTION_ORDER[c["section"]], c["name"].lower()))

    backs = get_standardized_backs()
    cards.insert(0, {
        "id": "back",
        "name": "Card Back",
        "oracle_id": None,
        "front": backs[0] if backs else None,
        "back_face": None,
        "quantity": 1,
        "section": "back",
        "is_back": True,
    })
    return cards
