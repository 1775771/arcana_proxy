"""Template variables, and the settings handed to the page's script."""
from flask import render_template

import config
from arcana.pdf.images import ALLOWED_HOSTS
from arcana.pdf.print_settings import client_print_defaults
from arcana.settings import BLEED_RANGE, GAP_RANGE, MAX_ADDED_CARDS, PAPERS, SCALE_RANGE


def page_context(**extra) -> dict:
    """Template variables shared by every page."""
    context = {
        "cards": [], "sections": [], "commander_label": None, "deck_format": None, "total_cards": 0,
        "deck_id": None, "error": None, "print_defaults": client_print_defaults(),
        "paper_sizes": PAPERS, "arcana_config": {}, "warning": None, "import_text": "",
    }
    context.update(extra)
    return context


def render_page(status=200, **extra):
    """index.html with the shared variables, and an HTTP status."""
    return render_template("index.html", **page_context(**extra)), status


def script_config(deck_key: str, source: str, title: str) -> dict:
    """The `arcanaConfig` object read by static/app.js on a deck page."""
    return {
        "deckId": deck_key,
        "source": source,
        "deckTitle": title,
        "defaultLang": config.DEFAULT_LANGUAGE,
        "onlyDefaultLang": bool(config.ONLY_DEFAULT_LANGUAGE),
        "printDefaults": client_print_defaults(),
        "paperSizes": PAPERS,
        "allowedImageHosts": sorted(ALLOWED_HOSTS),
        "cardWidthMm": config.CARD_WIDTH_MM,
        "maxQuantity": config.MAX_QUANTITY_PER_CARD,
        "maxAddedCards": MAX_ADDED_CARDS,
        "limits": {"scale": SCALE_RANGE, "gap": GAP_RANGE, "bleed": BLEED_RANGE},
    }
