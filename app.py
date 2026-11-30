# pylint: disable=line-too-long
"""
Arcana Proxy Flask Application

This application provides a web interface for loading Magic: The Gathering decks
from Archidekt, displaying their cards, allowing users to select alternate card
art, and generating printable PDFs of the deck. It integrates with external
services such as Archidekt for deck data and Scryfall for card images, while
using caching to optimize repeated requests.

Modules and Features:
---------------------
- Flask Web Routes:
    - '/'             : Home page with form to submit Archidekt deck URLs.
    - '/<deck_id>/'   : Display deck page with all cards, quantities, and commanders.
    - '/generate_pdf/<deck_id>' : Generate a PDF of the deck cards with selected art.

- PDF Generation:
    - Uses ReportLab to create A4-sized PDFs.
    - Cards are arranged in a 3x3 grid per page with visual guides.
    - Draws a header/title and dashed lines for card alignment.
    - Supports multiple copies of the same card.
    - Fetches card images from Scryfall/local files and embeds them in the PDF.

- Caching:
    - Implements an in-memory LRU-style cache for card images to reduce network requests.
    - Limits total cache size to 50 MB and evicts oldest entries when full.
    - Functions: `cache_get`, `cache_set`, `estimate_size`.

- Deck Data Extraction:
    - Extracts commanders and all cards from Archidekt deck JSON.
    - Fetches card images, DFC back faces, and tokens from Scryfall and stores them in the cache.
    - Automatically prepends a default printable "Card Back" entry to the deck.
    - Supports concurrent fetching of card images using ThreadPoolExecutor.

- Error Handling:
    - Gracefully handles network errors (requests.RequestException), JSON/key errors, and other unexpected issues.
    - Displays user-friendly error messages on the front-end.

- Configuration Constants:
    - Page size, card dimensions, grid layout, margins, and maximum cache size are defined for easy adjustments.

Dependencies:
-------------
- Flask: Web framework for routing and templates.
- Requests: HTTP requests to Archidekt and Scryfall APIs.
- ReportLab: PDF generation and drawing.
- concurrent.futures: Parallel fetching of card images.
- collections.OrderedDict: LRU-style cache implementation.

Made by 1775
"""
# pylint: disable=wrong-import-order
# pylint: disable=no-name-in-module
import os
import re
import sys
import json
import time
import requests
import threading
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from collections import OrderedDict, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, render_template, request, redirect, send_file, make_response, Response, jsonify


# pylint: disable=global-statement
# pylint: disable=broad-exception-caught
app = Flask(__name__)

BACKS_DIR = os.path.join(app.root_path, "static", "backs")
DEFAULT_BACK_PATH = os.path.join(BACKS_DIR, "card_back.png")

try:
    from PIL import Image as PILImage
except ImportError:
    PILImage = None

VALID_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")


def is_valid_image(filepath: str) -> bool:
    """Check if a file has an image extension and passes basic image verification."""
    if not os.path.isfile(filepath):
        return False
    if not filepath.lower().endswith(VALID_IMAGE_EXTS):
        return False
    if PILImage is not None:
        try:
            with PILImage.open(filepath) as img:
                img.verify()
        except Exception:
            return False
    return True


backs_lock = threading.Lock()
STANDARD_BACK_RE = re.compile(r"^(\d{2,})(\.[a-z0-9]+)$", re.IGNORECASE)

def get_standardized_backs() -> list:
    """Rename non-standard images in static/backs to 01, 02, ... and return their URLs in numeric order."""
    with backs_lock:
        os.makedirs(BACKS_DIR, exist_ok=True)

        used_numbers = set()
        to_rename = []

        for fname in sorted(os.listdir(BACKS_DIR)):
            if not is_valid_image(os.path.join(BACKS_DIR, fname)):
                continue
            match = STANDARD_BACK_RE.match(fname)
            if match:
                used_numbers.add(int(match.group(1)))
            else:
                to_rename.append(fname)

        next_num = 1
        for fname in to_rename:
            while next_num in used_numbers:
                next_num += 1
            ext = os.path.splitext(fname)[1].lower()
            os.rename(
                os.path.join(BACKS_DIR, fname),
                os.path.join(BACKS_DIR, f"{next_num:02d}{ext}")
            )
            used_numbers.add(next_num)

        backs = []
        for fname in os.listdir(BACKS_DIR):
            match = STANDARD_BACK_RE.match(fname)
            if match and is_valid_image(os.path.join(BACKS_DIR, fname)):
                backs.append((int(match.group(1)), fname))

        backs.sort()
        return [f"/static/backs/{fname}" for _, fname in backs]

# PDF

PAGE_WIDTH, PAGE_HEIGHT = A4

MM_TO_PT = 72 / 25.4
PRINT_SCALE = 0.9

CARD_WIDTH = (63 / PRINT_SCALE) * MM_TO_PT
CARD_HEIGHT = (88 / PRINT_SCALE) * MM_TO_PT

COLS = 3
ROWS = 3
CARDS_PER_PAGE = COLS * ROWS

H_MARGIN = (PAGE_WIDTH - COLS * CARD_WIDTH) / 2
V_MARGIN = 12  # Anchors the grid 12 pt from the bottom to create room at the top


SCRYFALL_HEADERS = {
    "User-Agent": "ArcanaProxy/1.0",
    "Accept": "application/json"
}

SCRYFALL_RATE = 5
SCRYFALL_INTERVAL = 1.0 / SCRYFALL_RATE


scryfall_lock = threading.Lock()
last_scryfall_request = 0.0


def draw_guides(c):
    """Draw header text and dashed grid guidelines for card alignment on the canvas."""
    c.setFont("Helvetica-Bold", 14)
    # Position text closer to the top edge (14 pt down from page height)
    c.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - 14, "Arcana Proxy")
    c.setDash(3, 3)

    for i in range(COLS + 1):
        x = H_MARGIN + i * CARD_WIDTH
        c.line(x, V_MARGIN, x, V_MARGIN + ROWS * CARD_HEIGHT)

    for i in range(ROWS + 1):
        y = V_MARGIN + i * CARD_HEIGHT
        c.line(H_MARGIN, y, H_MARGIN + COLS * CARD_WIDTH, y)

    c.setDash()


def get_image_reader(src):
    """Fetch or load an image from URL or local static path and return a ReportLab ImageReader."""
    if not src:
        return None
    try:
        if src.startswith("http://") or src.startswith("https://"):
            response = requests.get(
                src,
                headers={"User-Agent": "ArcanaProxy/1.0"},
                timeout=10
            )
            response.raise_for_status()
            return ImageReader(BytesIO(response.content))
        else:
            rel_path = src.lstrip("/")
            local_path = os.path.join(app.root_path, rel_path)
            if os.path.exists(local_path):
                return ImageReader(local_path)
            elif os.path.exists(src):
                return ImageReader(src)
            else:
                print(f"Local image not found: {src}", flush=True)
                return None
    except Exception as e:
        print(f"Image load failed ({src}): {e}", flush=True)
        return None


def make_pdf_from_cards(cards: list, buffer: BytesIO, back_image=None):
    """Generate a PDF of cards. After each page of fronts comes a mirrored page of backs
    whenever at least one card on that page has a back. A card's own back face (double-faced
    cards) is always used. Other cards get `back_image` (Print card back on), or a blank slot."""
    c = canvas.Canvas(buffer, pagesize=A4)
    readers = {}

    def reader(src):
        if src not in readers:
            readers[src] = get_image_reader(src)
        return readers[src]

    page_backs = []   # back image (or None) for each card on the current page
    printed = 0

    def slot(pos, mirrored=False):
        col = pos % COLS
        if mirrored:
            col = (COLS - 1) - col
        row = pos // COLS
        return (H_MARGIN + col * CARD_WIDTH,
                V_MARGIN + (ROWS - 1 - row) * CARD_HEIGHT)

    def flush_page():
        nonlocal page_backs
        if not page_backs:
            return
        c.showPage()
        if any(page_backs):  # skip the back page entirely if nothing on it has a back
            draw_guides(c)
            for pos, back_src in enumerate(page_backs):
                if not back_src:
                    continue  # blank slot for cards without a back
                img = reader(back_src)
                if img:
                    x, y = slot(pos, mirrored=True)
                    c.drawImage(img, x, y, CARD_WIDTH, CARD_HEIGHT, preserveAspectRatio=False, mask="auto")
            c.showPage()
        page_backs = []

    for card in cards:
        image_url = card.get("image")
        quantity = card.get("quantity", 1)
        if not image_url:
            continue
        back_src = card.get("back") or back_image  # own back face first, else the generic back (or None)

        for _ in range(quantity):
            if not page_backs:
                draw_guides(c)

            img = reader(image_url)
            if img:
                x, y = slot(len(page_backs))
                c.drawImage(img, x, y, CARD_WIDTH, CARD_HEIGHT, preserveAspectRatio=False, mask="auto")

            page_backs.append(back_src)
            printed += 1
            if len(page_backs) == CARDS_PER_PAGE:
                flush_page()

    flush_page()
    if printed == 0:
        draw_guides(c)
    c.save()


# Cache


IMAGE_CACHE_MAX_BYTES = 50 * 1024 * 1024  # 50 MB
image_cache = OrderedDict()
CACHE_SIZE = 0


def estimate_size(obj) -> int:
    """Estimate memory size of an object, including list contents."""
    size = sys.getsizeof(obj)
    if isinstance(obj, list):
        size += sum(sys.getsizeof(i) for i in obj)
    return size


def cache_get(key):
    """Retrieve a value from the image cache, updating its recency."""
    if key in image_cache:
        image_cache.move_to_end(key)
        return image_cache[key]["value"]
    return None


def cache_set(key, value):
    """Store a value in the image cache, evicting old items if needed."""
    global CACHE_SIZE

    size = estimate_size(value)
    while CACHE_SIZE + size > IMAGE_CACHE_MAX_BYTES and image_cache:
        _, old = image_cache.popitem(last=False)
        CACHE_SIZE -= old["size"]

    image_cache[key] = {"value": value, "size": size}
    CACHE_SIZE += size


# Deck Fetching

SECTION_ORDER = {"back": 0, "commander": 1, "main": 2, "token": 3, "other": 4}

SECTION_GROUPS = [
    ("back", "Back", ("back", "commander")),
    ("main", "Main Deck", ("main",)),
    ("tokens", "Tokens", ("token",)),
    ("rest", "Rest", ("other",)),
]

# Archidekt categories that hold the deck's "leader" cards
LEADER_CATEGORIES = {"commander": "Commander", "oathbreaker": "Oathbreaker", "signature spell": "Signature Spell"}

# Archidekt "deckFormat" ids. Unknown ids fall back to "Deck".
DECK_FORMATS = {
    1: "Standard", 2: "Modern", 3: "Commander / EDH", 4: "Legacy", 5: "Vintage",
    6: "Pauper", 7: "Custom", 8: "Frontier", 9: "Future Standard", 10: "Penny Dreadful",
    11: "1v1 Commander", 12: "Dual Commander", 13: "Brawl", 14: "Oathbreaker",
    15: "Pioneer", 16: "Historic", 17: "Pauper EDH", 18: "Alchemy", 19: "Explorer",
    20: "Historic Brawl", 21: "Gladiator", 22: "Premodern", 23: "PreDH",
}


def get_deck_format(deck_json: dict) -> str:
    """Human-readable format name of an Archidekt deck."""
    return DECK_FORMATS.get(deck_json.get("deckFormat"), "Deck")


def get_excluded_categories(deck_json: dict) -> set:
    """Names of deck categories that are not part of the main deck (maybeboard, sideboard...)."""
    excluded = {"maybeboard", "sideboard"}
    for cat in deck_json.get("categories", []):
        if cat.get("includedInDeck") is False:
            excluded.add(cat.get("name", "").lower())
    return excluded


def is_token_entry(entry: dict) -> bool:
    """True if the card itself is a token (by layout/types), regardless of its category."""
    oracle = entry.get("card", {}).get("oracleCard", {}) or {}
    layout = str(oracle.get("layout", "")).lower()
    types = " ".join(str(t) for t in (oracle.get("types") or [])).lower()
    return "token" in layout or "token" in types or "emblem" in types


def classify_entry(entry: dict, excluded: set) -> str:
    """Return 'commander', 'token', 'other' or 'main' for an Archidekt card entry."""
    cats = [c.lower() for c in entry.get("categories", [])]
    if any(c in LEADER_CATEGORIES for c in cats):
        return "commander"
    if is_token_entry(entry):
        return "token"
    if any(c in excluded for c in cats):
        return "other"
    return "main"


def group_sections(cards: list, leader_label=None) -> list:
    """Group cards into display sections, skipping empty ones."""
    sections = []
    for key, title, keys in SECTION_GROUPS:
        group = [c for c in cards if c.get("section") in keys]
        if group:
            if key == "back" and leader_label:
                title = f"Back / {leader_label}"
            sections.append({"key": key, "title": title, "cards": group})
    return sections


# Change to "fr", "de", "es", "ja", etc.
DEFAULT_LANGUAGE = "en"
# Set to True to restrict art selection to default language only
ONLY_DEFAULT_LANGUAGE = False


def fetch_scryfall_images(card_name: str) -> dict:
    """Fetch all PNGs (every page), DFC backs and tokens for a card."""
    cached = cache_get(card_name)
    if cached is not None:
        return cached

    empty = {"images": {}, "backs": {}, "ids": {}, "oracles": {}, "dfc_back": None, "tokens": []}
    params = {
        "q": f'!"{card_name}" lang:any',
        "unique": "prints",
        "include_multilingual": "true",
        "include_extras": "true",
    }

    all_cards = []
    next_url = "https://api.scryfall.com/cards/search"
    complete = True
    while next_url:
        data = scryfall_get(next_url, params)
        params = None  # next_page already contains the query
        if data is None:
            complete = False
            break
        all_cards.extend(data.get("data", []))
        next_url = data.get("next_page") if data.get("has_more") else None

    if not all_cards:
        return empty

    images_by_lang = defaultdict(list)
    back_map = {}
    ids_map = {}      # Scryfall printing id -> front PNG
    oracles_map = {}  # Scryfall printing id -> oracle id
    dfc_back_image = None
    tokens = []

    for card in all_cards:
        lang = card.get("lang", "en")
        png = card_png(card)
        if png:
            images_by_lang[lang].append(png)
            ids_map[card["id"]] = png
            oracles_map[card["id"]] = card_oracle_id(card)
            back_png = card_back_png(card)
            if back_png:
                back_map[png] = back_png
                dfc_back_image = dfc_back_image or back_png

        # Tokens are the same for every printing of a card: take them from the first one that has any
        if not tokens:
            for part in card.get("all_parts", []):
                if part.get("component") == "token" and part.get("uri"):
                    if not any(t["uri"] == part["uri"] for t in tokens):
                        tokens.append({"name": part.get("name"), "uri": part["uri"]})

    result = {
        "images": dict(images_by_lang),
        "backs": back_map,
        "ids": ids_map,
        "oracles": oracles_map,
        "dfc_back": dfc_back_image,
        "tokens": tokens,
    }
    if complete:  # don't cache a partial result
        cache_set(card_name, result)
    return result


def scryfall_throttle():
    """Block until the next Scryfall request is allowed."""
    global last_scryfall_request
    with scryfall_lock:
        wait = SCRYFALL_INTERVAL - (time.monotonic() - last_scryfall_request)
        if wait > 0:
            time.sleep(wait)
        last_scryfall_request = time.monotonic()


def scryfall_card_by_id(uid):
    """One printing by Scryfall id, cached (misses too, until the server restarts)."""
    key = f"id:{uid}"
    cached = cache_get(key)
    if cached is not None:
        return cached or None
    card = scryfall_get(f"https://api.scryfall.com/cards/{uid}")
    cache_set(key, card or {})
    return card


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


def scryfall_get(url: str, params=None):
    """Throttled GET against Scryfall with 429 retry. Returns JSON or None (404 is not retried)."""
    for attempt in range(3):
        try:
            scryfall_throttle()
            r = requests.get(url, params=params, headers=SCRYFALL_HEADERS, timeout=10)
            if r.status_code == 404:
                return None
            if r.status_code == 429:
                time.sleep(1.5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            time.sleep(1.0)
    return None


def fetch_token_image(uri: str) -> dict:
    """Fetch a token and all its printings in every language.
    Returns {"images": {lang: [png, ...]}, "backs": {...}, "oracle_id": str|None}."""
    card = cache_get(f"card:{uri}")
    if card is None:
        card = scryfall_get(uri)
        if not card:
            return {"images": {}, "backs": {}, "oracle_id": None}
        cache_set(f"card:{uri}", card)

    oracle_id = card_oracle_id(card)
    cache_key = f"token:{oracle_id or uri}"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    images = defaultdict(list)
    backs = {}

    def add(c):
        png = card_png(c)
        if not png:
            return
        lang = c.get("lang", "en")
        if png not in images[lang]:
            images[lang].append(png)
        back = card_back_png(c)
        if back:
            backs[png] = back

    add(card)  # the linked print comes first

    if oracle_id:
        next_url = "https://api.scryfall.com/cards/search"
        params = {
            "q": f"oracleid:{oracle_id} lang:any",
            "unique": "prints",
            "include_multilingual": "true",
            "include_extras": "true",
        }
    else:
        next_url = card.get("prints_search_uri")
        params = None

    complete = True
    while next_url:
        data = scryfall_get(next_url, params)
        params = None
        if data is None:
            complete = False
            break
        for p in data.get("data", []):
            add(p)
        next_url = data.get("next_page") if data.get("has_more") else None

    result = {"images": dict(images), "backs": backs, "oracle_id": oracle_id}
    if result["images"] and complete:
        cache_set(cache_key, result)
    return result


def printed_card_names(deck_json: dict) -> set:
    """Names of cards in the commander/main sections (the ones whose tokens we list)."""
    excluded = get_excluded_categories(deck_json)
    return {
        entry["card"]["oracleCard"]["name"]
        for entry in deck_json.get("cards", [])
        if classify_entry(entry, excluded) in ("commander", "main")
    }


def token_oracle_id(name: str, uid, card_data: dict):
    """Oracle id of a card of the deck, from its chosen printing."""
    oid = (card_data.get("oracles") or {}).get(uid)
    if oid or not uid:
        return oid
    card = scryfall_card_by_id(uid)
    return card_oracle_id(card) if card else None


def deck_token_oracles(deck_json: dict) -> set:
    """Oracle ids of the tokens already listed in the Archidekt deck."""
    excluded = get_excluded_categories(deck_json)
    result = set()
    for entry in deck_json.get("cards", []):
        if classify_entry(entry, excluded) != "token":
            continue
        name = entry["card"]["oracleCard"]["name"]
        oid = token_oracle_id(name, entry["card"].get("uid"), fetch_scryfall_images(name))
        if oid:
            result.add(oid)
    return result


def iter_tokens(names, skip=frozenset()):
    """Yield (token name, token data) once per distinct token (by oracle id) made by the given cards."""
    seen_uris, seen = set(), set(skip)
    for name in sorted(names):
        for t in fetch_scryfall_images(name).get("tokens", []):
            uri = t.get("uri")
            if not uri or uri in seen_uris:
                continue
            seen_uris.add(uri)
            data = fetch_token_image(uri)
            if not data.get("images"):
                continue
            key = data.get("oracle_id") or uri
            if key in seen:
                continue
            seen.add(key)
            yield t.get("name"), data


def extract_commanders(deck_json: dict) -> list:
    """Names of the deck's leader cards (Commander / Oathbreaker / Signature Spell). Empty for 60-card decks."""
    return [
        entry["card"]["oracleCard"]["name"]
        for entry in deck_json.get("cards", [])
        if any(c.lower() in LEADER_CATEGORIES for c in entry.get("categories", []))
    ]


def leader_label(deck_json: dict):
    """'Commander', 'Oathbreaker'... or None if the deck has no leader cards."""
    for entry in deck_json.get("cards", []):
        for c in entry.get("categories", []):
            if c.lower() in LEADER_CATEGORIES:
                return LEADER_CATEGORIES[c.lower()]
    return None


def printing_image(card_data: dict, uid):
    """Front PNG of the exact printing chosen in Archidekt, or None."""
    if not uid:
        return None
    png = (card_data.get("ids") or {}).get(uid)
    if png:
        return png
    card = scryfall_card_by_id(uid)
    return card_png(card) if card else None


def extract_cards(deck_json: dict) -> list:
    """Extract card info, grouped by section, prepending the Card Back."""
    excluded = get_excluded_categories(deck_json)

    entries = {}  # (name, section, uid) -> quantity
    for entry in deck_json.get("cards", []):
        card = entry["card"]
        name = card["oracleCard"]["name"]
        section = classify_entry(entry, excluded)
        key = (name, section, card.get("uid"))
        entries[key] = entries.get(key, 0) + entry["quantity"]

    unique_names = {name for name, _, _ in entries}
    images_by_name = {}
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(fetch_scryfall_images, n): n for n in unique_names}
        for future in as_completed(futures):
            name = futures[future]
            try:
                images_by_name[name] = future.result()
            except Exception:
                images_by_name[name] = {"images": {}, "dfc_back": None, "tokens": []}

    cards = []
    for (name, section, uid), quantity in entries.items():
        card_data = images_by_name.get(name, {})
        images = card_data.get("images", {})

        # A token listed in the deck: only offer printings of that exact token (not other tokens with the same name)
        if section == "token":
            oid = token_oracle_id(name, uid, card_data)
            if oid:
                allowed = {png for pid, png in (card_data.get("ids") or {}).items()
                           if (card_data.get("oracles") or {}).get(pid) == oid}
                filtered = {l: [p for p in lst if p in allowed] for l, lst in images.items()}
                filtered = {l: lst for l, lst in filtered.items() if lst}
                images = filtered or images

        cards.append({
            "name": name,
            "images": images,
            "backs": card_data.get("backs", {}),
            "default_image": printing_image(card_data, uid),
            "dfc_back": card_data.get("dfc_back"),
            "tokens": card_data.get("tokens", []),
            "quantity": quantity,
            "section": section,
        })

    existing = {token_oracle_id(n, u, images_by_name.get(n, {}))
                for (n, s, u) in entries if s == "token"} - {None}
    printed_names = {n for (n, s, _) in entries if s in ("commander", "main")}
    for token_name, token_data in iter_tokens(printed_names, existing):
        cards.append({
            "name": token_name,
            "images": token_data["images"],
            "backs": token_data.get("backs", {}),
            "dfc_back": None,
            "tokens": [],
            "quantity": 1,
            "section": "token",
        })

    cards.sort(key=lambda c: (SECTION_ORDER[c["section"]], c["name"].lower()))

    cards.insert(0, {
        "name": "Card Back",
        "images": {"en": get_standardized_backs()},
        "dfc_back": None,
        "tokens": [],
        "quantity": 1,
        "section": "back",
        "is_back": True,
    })
    return cards


def fetch_deck(deck_id: str) -> dict:
    """Retrieve deck data from Archidekt API by deck ID."""
    url = f"https://archidekt.com/api/decks/{deck_id}/"
    r = requests.get(url, timeout=5)
    r.raise_for_status()
    return r.json()


# Flask


def parse_deck_id(text: str):
    """Deck id from a full Archidekt link, or from a bare numeric id. None if neither."""
    text = (text or "").strip()
    if text.isdigit():
        return text
    match = re.search(r"/decks/(\d+)", text)
    return match.group(1) if match else None


@app.route("/", methods=["GET", "POST"])
def home():
    """Render home page and handle deck URL submissions."""
    if request.method == "POST":
        deck_id = parse_deck_id(request.form.get("deck_url", ""))
        if deck_id:
            return redirect(f"/{deck_id}/")
        return render_template("index.html", cards=[], error="Invalid Archidekt URL or deck id")
    return render_template("index.html", cards=[], error=None)


@app.route("/<deck_id>/")
def show_deck(deck_id):
    """Display a deck page with cards and format information."""
    try:
        deck = fetch_deck(deck_id)
        cards = extract_cards(deck)
        commanders = extract_commanders(deck)
        total = sum(c["quantity"] for c in cards if c["section"] in ("commander", "main"))
        label = leader_label(deck)
        sections = group_sections(cards, label)
        title = " / ".join(commanders) if commanders else deck.get("name") or "Deck"

        return render_template(
            "index.html",
            cards=cards,
            sections=sections,
            commander_label=title,
            deck_format=get_deck_format(deck),
            total_cards=total,
            deck_id=deck_id,
            default_lang=DEFAULT_LANGUAGE,
            only_default_lang=ONLY_DEFAULT_LANGUAGE,
            error=None
        )
    except Exception as e:
        return render_template(
            "index.html",
            cards=[],
            sections=[],
            commander_label=None,
            deck_format=None,
            total_cards=0,
            deck_id=None,
            default_lang=DEFAULT_LANGUAGE,
            only_default_lang=ONLY_DEFAULT_LANGUAGE,
            error=str(e)
        )


@app.route("/stream_deck/<deck_id>")
def stream_deck(deck_id):
    """Stream real-time deck loading progress and time estimates via Server-Sent Events."""
    def generate():
        try:
            deck_json = fetch_deck(deck_id)
            name_counts = {
                entry["card"]["oracleCard"]["name"]: entry["quantity"]
                for entry in deck_json.get("cards", [])
            }
            total_unique = len(name_counts)

            uncached_count = sum(1 for name in name_counts if cache_get(name) is None)
            est_seconds = round(uncached_count * 0.75 + 0.5, 1)

            yield f"data: {json.dumps({'type': 'init', 'total': total_unique, 'uncached': uncached_count, 'estimated_seconds': est_seconds})}\n\n"

            completed = 0
            for name in name_counts:
                fetch_scryfall_images(name)
                completed += 1
                yield f"data: {json.dumps({'type': 'progress', 'completed': completed, 'total': total_unique, 'card': name})}\n\n"

            # Resolve the exact printings now, so the deck page doesn't have to
            for entry in deck_json.get("cards", []):
                n = entry["card"]["oracleCard"]["name"]
                printing_image(fetch_scryfall_images(n), entry["card"].get("uid"))

            # Token phase
            skip = deck_token_oracles(deck_json)
            for token_name, _ in iter_tokens(printed_card_names(deck_json), skip):
                yield f"data: {json.dumps({'type': 'progress', 'completed': total_unique, 'total': total_unique, 'card': 'token ' + token_name})}\n\n"

            yield f"data: {json.dumps({'type': 'complete'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return Response(generate(), mimetype="text/event-stream")


@app.route('/api/backs')
def get_card_backs():
    """Return standardized list of card back image URLs."""
    return jsonify(get_standardized_backs())


@app.route("/generate_pdf/<deck_id>", methods=["POST"])
def generate_pdf(deck_id):
    """Generate a PDF from the submitted deck cards and return it as a file."""
    data = request.get_json(force=True)
    cards = data.get("cards", [])
    back_image = data.get("back")

    try:
        deck = fetch_deck(deck_id)
        commanders = extract_commanders(deck)
        title = " / ".join(commanders) if commanders else deck.get("name") or "Arcana Proxy"
    except Exception:
        title = "Arcana Proxy"

    filename = re.sub(r"[^\w\-]+", "_", title).strip("_") + ".pdf"

    buffer = BytesIO()
    make_pdf_from_cards(cards, buffer, back_image)
    buffer.seek(0)

    response = make_response(send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename
    ))

    response.headers["X-Filename"] = filename
    return response


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        # port=443,
        # ssl_context=("server.crt", "server.key"),
        debug=False
    )
