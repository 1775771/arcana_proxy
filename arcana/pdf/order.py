"""Validation of a PDF request (the cards to print), and the PDF file name."""
import re
import unicodedata

import config
from arcana.pdf.images import classify_image_src


def parse_pdf_cards(data: dict):
    """Validate the card list of a PDF request. Returns (cards, back_image); raises ValueError."""
    raw = data.get("cards")
    if not isinstance(raw, list) or not raw:
        raise ValueError("There are no cards to print.")
    if len(raw) > 2000:
        raise ValueError("Too many cards in one request.")

    cards, total = [], 0
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Invalid card entry.")
        if not item.get("image"):
            continue
        quantity = item.get("quantity", 1)
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= config.MAX_QUANTITY_PER_CARD:
            raise ValueError(f"A card quantity must be a whole number from 1 to {config.MAX_QUANTITY_PER_CARD}.")
        classify_image_src(item["image"])
        back = item.get("back") or None
        if back:
            classify_image_src(back)
        cards.append({"image": item["image"], "back": back, "quantity": quantity})
        total += quantity

    if not cards:
        raise ValueError("There are no cards to print.")
    if total > config.MAX_CARDS_PER_PDF:
        raise ValueError(f"Too many cards ({total}). The limit is {config.MAX_CARDS_PER_PDF} per PDF.")

    back_image = data.get("back") or None
    if back_image:
        classify_image_src(back_image)
    return cards, back_image


def pdf_filename(title) -> str:
    """A safe ASCII file name for the PDF, from the deck title."""
    text = unicodedata.normalize("NFKD", str(title or "")).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\-]+", "_", text).strip("_")[:80]
    return (text or "Arcana_Proxy") + ".pdf"
