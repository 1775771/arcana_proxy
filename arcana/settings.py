"""Values derived from config.py, and the start-up check of config.py."""
import os

import config

# Project folder (the one holding config.py, templates/ and static/)
ROOT_DIR = os.path.dirname(os.path.abspath(config.__file__))

MM_TO_PT = 72 / 25.4

GUIDE_MODES = ("lines", "marks", "none")
SCALE_RANGE = (0.5, 1.5)
GAP_RANGE = (0.0, 10.0)
BLEED_RANGE = (0.0, 5.0)

MAX_ADDED_CARDS = 300     # most different cards the page lets you add to one deck

PAPERS = {
    str(key).lower(): {"label": label, "w": float(w), "h": float(h)}
    for key, (label, w, h) in config.PAPER_SIZES.items()
}


def check_config():
    """Fail early, with a readable message, when config.py has an unusable value."""
    problems = []
    if str(config.PAPER).lower() not in PAPERS:
        problems.append(f"PAPER {config.PAPER!r} is not a key of PAPER_SIZES ({', '.join(PAPERS)})")
    if config.GUIDES not in GUIDE_MODES:
        problems.append(f"GUIDES must be one of {GUIDE_MODES}")
    for name, rng in (("PRINT_SCALE", SCALE_RANGE), ("GAP_MM", GAP_RANGE), ("BLEED_MM", BLEED_RANGE)):
        value = getattr(config, name)
        if not isinstance(value, (int, float)) or not rng[0] <= value <= rng[1]:
            problems.append(f"{name} must be a number from {rng[0]} to {rng[1]}")
    for name in ("GRID_COLUMNS", "GRID_ROWS"):
        value = getattr(config, name)
        if not isinstance(value, int) or value < 1:
            problems.append(f"{name} must be a whole number of 1 or more")
    for name in ("CARD_WIDTH_MM", "CARD_HEIGHT_MM", "SCRYFALL_RATE", "IMPORT_TTL_DAYS"):
        if not getattr(config, name) > 0:
            problems.append(f"{name} must be greater than 0")
    if not isinstance(config.MAX_IMPORT_LINES, int) or config.MAX_IMPORT_LINES < 1:
        problems.append("MAX_IMPORT_LINES must be a whole number of 1 or more")
    if problems:
        raise ValueError("Invalid config.py:\n - " + "\n - ".join(problems))


check_config()
