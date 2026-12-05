"""Print settings: defaults from config.py, and validation of what the browser sends."""
import math

import config
from arcana.settings import BLEED_RANGE, GAP_RANGE, GUIDE_MODES, PAPERS, SCALE_RANGE


def default_print_settings() -> dict:
    """The starting print settings, from config.py."""
    return {
        "paper": str(config.PAPER).lower(),
        "scale": float(config.PRINT_SCALE),
        "guides": config.GUIDES,
        "gap_mm": float(config.GAP_MM),
        "bleed_mm": float(config.BLEED_MM),
    }


def client_print_defaults() -> dict:
    """Starting print settings and switches, as sent to the page."""
    defaults = default_print_settings()
    defaults.update(back=bool(config.PRINT_CARD_BACK), tokens=bool(config.PRINT_TOKENS), rest=bool(config.PRINT_REST))
    return defaults


def _number(raw: dict, key: str, label: str, rng: tuple, default: float) -> float:
    if key not in raw or raw[key] is None:
        return default
    value = raw[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a number.")
    if not rng[0] <= value <= rng[1]:
        raise ValueError(f"{label} must be between {rng[0]:g} and {rng[1]:g}.")
    return float(value)


def parse_print_settings(raw) -> dict:
    """Validate the print settings sent by the browser; missing values fall back to config.py."""
    settings = default_print_settings()
    if raw is None:
        return settings
    if not isinstance(raw, dict):
        raise ValueError("Invalid print settings.")
    if raw.get("paper") is not None:
        paper = str(raw["paper"]).lower()
        if paper not in PAPERS:
            raise ValueError("Unknown paper size.")
        settings["paper"] = paper
    if raw.get("guides") is not None:
        if raw["guides"] not in GUIDE_MODES:
            raise ValueError("Unknown guides option.")
        settings["guides"] = raw["guides"]
    settings["scale"] = _number(raw, "scale", "Scale", SCALE_RANGE, settings["scale"])
    settings["gap_mm"] = _number(raw, "gap_mm", "Gap", GAP_RANGE, settings["gap_mm"])
    settings["bleed_mm"] = _number(raw, "bleed_mm", "Bleed", BLEED_RANGE, settings["bleed_mm"])
    return settings
