"""Reading pasted deck lists: Moxfield, Archidekt, MTGO, Arena, MTGGoldfish, TappedOut, plain text."""
import re

import config

# Section headings found in exported lists, and what they mean for the cards below them:
#   ""            main deck
#   category      Commander / Oathbreaker / Signature spell / Sideboard / Maybeboard / Companion
#   "token"       tokens
#   "about"       Arena's "About / Name ..." block (only the name is used)
LIST_HEADINGS = {
    "deck": "", "main": "", "mainboard": "", "main deck": "", "maindeck": "",
    "commander": "commander", "commanders": "commander",
    "oathbreaker": "oathbreaker", "signature spell": "signature spell",
    "sideboard": "sideboard", "side": "sideboard", "sb": "sideboard",
    "maybeboard": "maybeboard", "maybe": "maybeboard", "considering": "maybeboard",
    "companion": "companion",
    "token": "token", "tokens": "token",
    "about": "about",
}
LIST_REST_CATEGORIES = ("sideboard", "maybeboard", "companion")

# 4 Lightning Bolt / 4x Lightning Bolt / Lightning Bolt ("3 X Marks the Spot" is 3 copies of "X Marks the Spot")
CARD_LINE_RE = re.compile(r"^(?:(\d{1,3})(?:[xX]\s+|\s+))?(.+)$")
# Lightning Bolt (M11) 149 -> name, set, number (the number is optional)
SET_RE = re.compile(r"^(.*\S)\s+\(([A-Za-z0-9]{2,6})\)(?:\s+(\S{1,12}))?$")
CATEGORY_RE = re.compile(r"^(.*?)\s*\[([^\]]*)\]\s*$")
FOIL_RE = re.compile(r"^(.*?)\s*\*[A-Za-z]{1,3}\*\s*$")        # *F* / *E*
TAGS_RE = re.compile(r"^(.*?)\s*\^[^^]*\^\s*$")                # ^Have,#37d67a^


def list_heading(line: str):
    """The key of LIST_HEADINGS when `line` is a section heading
    (Deck, Sideboard:, [Commander], // Maybeboard, Sideboard (15)), else None."""
    text = line.strip().lstrip("/#").strip()
    text = re.sub(r"\s*\(\d+\)\s*$", "", text)
    text = text.strip("[]").rstrip(":").strip().lower()
    return text if text in LIST_HEADINGS else None


def list_category(text):
    """Category named in brackets after a card, e.g. [Commander{top}] or [Maybeboard]; None if it means nothing here."""
    name = re.split(r"[{,]", text or "")[0].strip().lower()
    if name in config.LEADER_CATEGORIES or name in LIST_REST_CATEGORIES:
        return name
    if name in {c.lower() for c in config.REST_CATEGORIES}:
        return name
    return None


def parse_list_line(line: str):
    """One card line -> {"name", "qty", "set", "number", "category"} or None when there is no card on it."""
    match = CARD_LINE_RE.match(line.strip())
    if not match:
        return None
    qty = int(match.group(1)) if match.group(1) else 1
    if qty == 0:
        return None
    rest = match.group(2).strip()

    category, set_code, number = None, None, None
    changed = True
    while changed:                      # trailing foil marks, tags, [category] and (SET) number, in any order
        changed = False
        for pattern in (FOIL_RE, TAGS_RE):
            found = pattern.match(rest)
            if found and found.group(1) != rest:
                rest, changed = found.group(1).strip(), True
        found = CATEGORY_RE.match(rest)
        if found:
            category = category or list_category(found.group(2))
            rest, changed = found.group(1).strip(), True
        found = SET_RE.match(rest)
        if found and set_code is None:
            rest, set_code, number = found.group(1).strip(), found.group(2).lower(), found.group(3)
            changed = True

    name = re.sub(r"\s+", " ", rest)
    name = re.sub(r"\s*/{1,2}\s*", " // ", name)      # Fire/Ice, Fire / Ice -> Fire // Ice
    if not name or len(name) > 150 or any(ord(ch) < 32 for ch in name):
        return None
    return {
        "name": name,
        "qty": min(qty, config.MAX_QUANTITY_PER_CARD),
        "set": set_code if number else None,          # a set code alone doesn't identify a printing
        "number": number,
        "category": category,
    }


def parse_decklist(text: str) -> dict:
    """Read a pasted deck list. Understands the usual exports: Moxfield, Archidekt, MTGO, Arena,
    MTGGoldfish, TappedOut... Returns {"title": str | None, "entries": [...]}; raises ValueError."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Paste a deck list first.")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if len(lines) > config.MAX_IMPORT_LINES * 3:
        raise ValueError("That list is too long.")

    has_headings = any(list_heading(line) is not None for line in lines if line.strip())
    mode = ""                # section set by the last heading
    block = 0                # blank-line separated blocks, used by lists without headings (MTGO: deck, blank line, sideboard)
    blank_seen = False
    title = None
    entries = []

    for raw in lines:
        line = raw.strip()
        if not line:
            blank_seen = True
            if mode in config.LEADER_CATEGORIES:     # "Commander", the card(s), a blank line, then the deck
                mode = ""
            continue
        heading = list_heading(line)
        if heading is not None:
            mode = LIST_HEADINGS[heading]
            continue
        if mode == "about":
            found = re.match(r"^name\s+(.+)$", line, re.IGNORECASE)
            if found and title is None:
                title = found.group(1).strip()[:80]
            continue
        if line.startswith(("//", "#")):                  # a comment
            continue

        sideboard_prefix = False
        found = re.match(r"^SB:\s*(.*)$", line, re.IGNORECASE)
        if found:
            line, sideboard_prefix = found.group(1), True
        entry = parse_list_line(line)
        if entry is None:
            continue
        if blank_seen and entries and not has_headings:
            block += 1
        blank_seen = False

        token = mode == "token"
        category = entry["category"]
        if category is None:
            if sideboard_prefix:
                category = "sideboard"
            elif not has_headings and block >= 1:
                category = "sideboard"
            elif mode and mode not in ("token", "about"):
                category = mode
        entry.update(category=category, token=token)
        entries.append(entry)
        if len(entries) > config.MAX_IMPORT_LINES:
            raise ValueError(f"Too many cards: the limit is {config.MAX_IMPORT_LINES} different lines.")

    if not entries:
        raise ValueError("No cards found in that list.")
    return {"title": title, "entries": entries}
