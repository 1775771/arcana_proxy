"""
Arcana Proxy - user settings
============================

Everything you may want to change without touching the code lives in this file.
Edit a value, save the file and RESTART the app (python app.py) for it to apply.

Settings marked "starting value" can also be changed in the web page (the gear
button on a deck page). Whatever you pick there is remembered by your browser
and wins over the value here, until you press "Reset to defaults".
"""

# =============================================================================
# 1. Server
# =============================================================================

# Address the web server listens on.
# "127.0.0.1" = only this computer. Use "0.0.0.0" to open it to your network
# (do that only on a network you trust, or behind a reverse proxy).
HOST = "127.0.0.1"

# Port the web server listens on (open http://127.0.0.1:5000 in your browser).
PORT = 5000

# Flask debug mode. Leave False. True shows an interactive debugger to anyone who
# can reach the server, so never enable it when the app is reachable by others.
DEBUG = False

# Largest request body the server accepts, in bytes. Only the PDF request sends
# a body (the list of cards), and 1 MB is plenty even for huge decks.
MAX_REQUEST_BYTES = 1 * 1024 * 1024


# =============================================================================
# 2. Card art and languages
# =============================================================================

# Language the art picker opens on, when the card's current art is in it.
# Scryfall language codes: "en", "fr", "de", "es", "it", "pt", "ja", "ko",
# "ru", "zhs" (Simplified Chinese), "zht" (Traditional Chinese), "ph" (Phyrexian).
DEFAULT_LANGUAGE = "en"

# True  = the art picker lists only DEFAULT_LANGUAGE until "Show all languages"
#         is ticked.
# False = the art picker lists every language from the start.
ONLY_DEFAULT_LANGUAGE = False


# =============================================================================
# 3. Printing (starting values, changeable on the deck page)
# =============================================================================

# Paper size the PDF is made for. Must be a key of PAPER_SIZES below.
PAPER = "a4"

# Paper sizes offered in the print settings.
#   key: ("Name shown in the menu", width in mm, height in mm)   (portrait)
# Add your own line, for example:  "a5": ("A5", 148.0, 210.0)
PAPER_SIZES = {
    "a4": ("A4", 210.0, 297.0),
    "letter": ("Letter", 215.9, 279.4),
}

# Compensation for printers that shrink or enlarge the page.
#   1.0 = cards are drawn in the PDF at exactly 63 x 88 mm.
#   A value below 1 draws them larger (0.9 -> 70 x 97.8 mm), a value above 1
#   draws them smaller. Allowed range: 0.5 to 1.5.
# Print one page at 100% / Actual size, measure a card, and use the
# "Calibrate" box in the print settings to find your value.
# Note: the 3x3 grid has to fit on the paper. On Letter paper the scale must
# be about 0.96 or higher; the app tells you the exact minimum if it doesn't fit.
PRINT_SCALE = 0.9

# Cut guides drawn on every page:
#   "lines" = dashed lines between the cards
#   "marks" = short crop marks in the page margin (needs some free margin)
#   "none"  = nothing
GUIDES = "lines"

# Empty space between neighbouring cards, in printed millimetres (0 to 10).
# 0 = cards touch each other. A gap makes cutting easier and gives room for bleed.
GAP_MM = 0.0

# Bleed, in printed millimetres (0 to 5): every card image is enlarged by this
# much on all four sides, past the cut line, so a slightly crooked cut never
# leaves a white edge (you only lose some of the card's black border).
# The bleed is limited to half of GAP_MM, so it needs GAP_MM > 0 to do anything.
BLEED_MM = 0.0

# Starting position of the three print switches in the section headings.
PRINT_CARD_BACK = True    # "Print card back": add back pages for double-sided printing
PRINT_TOKENS = True       # "Print tokens"
PRINT_REST = False        # "Print rest" (maybeboard, sideboard, ...)


# =============================================================================
# 4. Page layout (change only if you print on unusual cards or grids)
# =============================================================================

# Size of one card in millimetres (standard Magic cards are 63 x 88).
CARD_WIDTH_MM = 63.0
CARD_HEIGHT_MM = 88.0

# Number of cards per page = GRID_COLUMNS x GRID_ROWS (3 x 3 = 9 cards).
# The grid must fit on the paper, see PRINT_SCALE above.
GRID_COLUMNS = 3
GRID_ROWS = 3

# Distance from the bottom edge of the page to the bottom row of cards, in points
# (72 points = 1 inch). The free space left above the grid holds the page title.
BOTTOM_MARGIN_PT = 12

# Small title printed at the top of every page, when there is room for it.
SHOW_PAGE_TITLE = True
PAGE_TITLE = "Arcana Proxy"

# Crop marks (GUIDES = "marks"): length of each mark, and its distance from the
# grid, both in printed millimetres. Marks that don't fit in the margin are shortened.
CROP_MARK_LENGTH_MM = 3.0
CROP_MARK_OFFSET_MM = 0.5


# =============================================================================
# 5. PDF limits and image sources (safety)
# =============================================================================

# Most card copies one PDF may contain, and most copies of a single tile
# (e.g. 40 Forests). Protects the server from huge requests.
MAX_CARDS_PER_PDF = 1000
MAX_QUANTITY_PER_CARD = 99

# Websites the PDF may download card images from. Anything else is refused,
# which stops the server from being used to fetch arbitrary addresses.
# Only add hosts you trust. Your own backs in static/backs are always allowed.
ALLOWED_IMAGE_HOSTS = ("cards.scryfall.io",)

# How many card images are downloaded at the same time when making a PDF.
IMAGE_FETCH_WORKERS = 4

# Seconds to wait for one image before giving up on it.
IMAGE_FETCH_TIMEOUT = 10

# Largest single image accepted, in bytes.
MAX_IMAGE_BYTES = 15 * 1024 * 1024


# =============================================================================
# 6. Scryfall and Archidekt
# =============================================================================

# Highest number of Scryfall requests per second this app makes.
# Scryfall asks for at most 10 per second; keep it at 5 or lower.
# The limit applies per process: with several server workers, divide it between them.
SCRYFALL_RATE = 5

# Seconds to wait for a Scryfall answer / an Archidekt answer.
SCRYFALL_TIMEOUT = 10
ARCHIDEKT_TIMEOUT = 8

# Name sent to Scryfall and Archidekt so they can identify the app.
USER_AGENT = "ArcanaProxy/1.0"


# =============================================================================
# 7. Cache
# =============================================================================

# Memory limit of the cache, in bytes (50 MB). Oldest entries are dropped first.
CACHE_MAX_BYTES = 50 * 1024 * 1024

# True  = also keep the cache in a file, so it survives restarts and is shared
#         by several server workers.
# False = memory only (lost on restart, separate for every worker).
PERSISTENT_CACHE = True

# Cache file name (created next to app.py). Safe to delete at any time.
CACHE_FILE = "cache.sqlite3"

# Days a cached card, token or printing list is kept before it is fetched again.
CACHE_TTL_DAYS = 7

# Seconds the Archidekt deck itself is kept, so the loading screen and the deck
# page don't download it twice. Kept short so deck edits show up quickly.
DECK_CACHE_SECONDS = 60


# =============================================================================
# 8. Imported lists
# =============================================================================

# Most different card lines accepted in a pasted list (the "Import a list" box on the
# home page, and the list box of "Add cards"). Lines of the same card with different
# printings count separately.
MAX_IMPORT_LINES = 500

# Days an imported list stays available at its /list/... address. After that it has to
# be imported again. Lists are kept in the cache file, so with PERSISTENT_CACHE = False
# they are lost when the server restarts (and are not shared between workers).
IMPORT_TTL_DAYS = 30


# =============================================================================
# 9. How decks are read
# =============================================================================

# Archidekt category names (lower case) that always count as "Rest", on top of
# any category that Archidekt itself marks as "not included in the deck".
REST_CATEGORIES = {"maybeboard", "sideboard"}

# Archidekt categories that hold the deck's leader cards, and the label used for
# each one (it becomes the "Back / <label>" section title).
LEADER_CATEGORIES = {
    "commander": "Commander",
    "oathbreaker": "Oathbreaker",
    "signature spell": "Signature Spell",
}

# Archidekt "deckFormat" ids and the names shown in the page header.
# An id that is not listed is shown as "Deck". Add or correct entries as needed.
DECK_FORMATS = {
    1: "Standard", 2: "Modern", 3: "Commander / EDH", 4: "Legacy", 5: "Vintage",
    6: "Pauper", 7: "Custom", 8: "Frontier", 9: "Future Standard", 10: "Penny Dreadful",
    11: "1v1 Commander", 12: "Dual Commander", 13: "Brawl", 14: "Oathbreaker",
    15: "Pioneer", 16: "Historic", 17: "Pauper EDH", 18: "Alchemy", 19: "Explorer",
    20: "Historic Brawl", 21: "Gladiator", 22: "Premodern", 23: "PreDH",
}
