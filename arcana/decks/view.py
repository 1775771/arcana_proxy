"""What the deck page shows: title, format, sections, card count and warnings."""
from arcana.decks.reader import extract_commanders, get_deck_format, leader_label
from arcana.decks.resolver import resolve_deck
from arcana.decks.tiles import build_cards
from arcana.util import consume

SECTION_GROUPS = [
    ("back", "Back", ("back", "commander")),
    ("main", "Main Deck", ("main",)),
    ("tokens", "Tokens", ("token",)),
    ("rest", "Rest", ("other",)),
]


def group_sections(cards: list, label=None) -> list:
    """Group cards into display sections, skipping empty ones."""
    sections = []
    for key, title, keys in SECTION_GROUPS:
        group = [c for c in cards if c.get("section") in keys]
        if group:
            if key == "back" and label:
                title = f"Back / {label}"
            sections.append({"key": key, "title": title, "cards": group})
    return sections


def missing_warning(cards: list):
    """Banner text naming the cards Scryfall has no image for, or None."""
    missing = [c["name"] for c in cards if not c.get("front") and not c.get("is_back")]
    if not missing:
        return None
    shown = ", ".join(missing[:8]) + (f" and {len(missing) - 8} more" if len(missing) > 8 else "")
    return f"Scryfall has no image for: {shown}. They won't be printed."


def deck_view(deck: dict) -> dict:
    """Resolve a deck and return what its page shows. May raise ScryfallUnavailable."""
    cards = build_cards(deck, consume(resolve_deck(deck)))
    commanders = extract_commanders(deck)
    return {
        "title": " / ".join(commanders) if commanders else deck.get("name") or "Deck",
        "cards": cards,
        "sections": group_sections(cards, leader_label(deck)),
        "deck_format": get_deck_format(deck),
        "total_cards": sum(c["quantity"] for c in cards if c["section"] in ("commander", "main")),
        "warning": missing_warning(cards),
    }
