"""Reading fields out of Scryfall card objects."""


def card_png(card: dict):
    """Front-face PNG URL of a Scryfall card object."""
    png = (card.get("image_uris") or {}).get("png")
    if not png and card.get("card_faces"):
        png = (card["card_faces"][0].get("image_uris") or {}).get("png")
    return png


def card_oracle_id(card: dict):
    """Oracle id of a Scryfall card object (taken from the first face if needed)."""
    faces = card.get("card_faces") or [{}]
    return card.get("oracle_id") or faces[0].get("oracle_id")


def card_back_png(card: dict):
    """Back-face PNG URL of a double-faced Scryfall card, else None."""
    faces = card.get("card_faces") or []
    if "image_uris" not in card and len(faces) > 1:
        return (faces[1].get("image_uris") or {}).get("png")
    return None


def slim_card(card: dict) -> dict:
    """The few fields of a Scryfall card that the app needs (keeps the cache small)."""
    return {
        "id": card.get("id"),
        "oracle_id": card_oracle_id(card),
        "name": card.get("name"),
        "set": card.get("set"),
        "number": card.get("collector_number"),
        "front": card_png(card),
        "back": card_back_png(card),
        "tokens": [
            {"id": part["id"], "name": part.get("name")}
            for part in card.get("all_parts") or []
            if part.get("component") == "token" and part.get("id")
        ],
    }


def name_variants(name: str) -> list:
    """A card name as Scryfall may return it: the full name first, then the front face alone."""
    full = " ".join(name.lower().split())
    return [full, full.split(" // ")[0]] if " // " in full else [full]
