"""Looking up the cards typed or pasted in the "Add cards" box."""
import config
from arcana.decks.reader import entry_ref
from arcana.decks.resolver import resolve_deck
from arcana.lists.convert import deck_from_list
from arcana.lists.parser import parse_decklist
from arcana.util import consume


def resolve_added_cards(text) -> dict:
    """{"cards": [{id, name, oracle_id, front, back_face, quantity}], "not_found": [names]}.
    Raises ValueError for an unreadable list, ScryfallUnavailable when Scryfall can't be reached."""
    deck = deck_from_list(parse_decklist(text))
    resolved = consume(resolve_deck(deck, with_tokens=False))

    merged, not_found = {}, []
    for entry in deck["cards"]:
        name = entry["card"]["oracleCard"]["name"]
        found = resolved["by_ref"].get(entry_ref(entry["card"])) or resolved["by_name"].get(name)
        if not found or not found.get("front"):
            if name not in not_found:
                not_found.append(name)
            continue
        card = merged.setdefault(found["id"], {
            "id": found["id"], "name": found["name"], "oracle_id": found.get("oracle_id"),
            "front": found["front"], "back_face": found.get("back"), "quantity": 0,
        })
        card["quantity"] = min(card["quantity"] + entry["quantity"], config.MAX_QUANTITY_PER_CARD)
    return {"cards": list(merged.values()), "not_found": not_found}
