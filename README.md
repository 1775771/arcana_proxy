# Arcana Proxy

A small Flask web app that turns an [Archidekt](https://archidekt.com) deck into a printable PDF of Magic: The Gathering proxies. Load a deck of any format, start from the printings the deck owner chose, swap the art of any card, and download a sheet-ready PDF with 9 cards per page, optionally with matching backs for double-sided printing.

Card data and images come from [Scryfall](https://scryfall.com).

*Created by n1775.*

## Features

- **Load any public Archidekt deck**, of any format (Commander, Oathbreaker, Modern, Standard, Pauper, ...), by pasting its URL or just its numeric id, with a live loading bar and time estimate. The deck format is shown in the page header.
- **Fast loading.** Only the printings chosen in Archidekt are fetched, 75 per Scryfall request, so a 100-card deck needs about 3 requests (cards and tokens). The full list of printings of a card is fetched only when you click **Change art**.
- **Starts from the deck's own art.** Every card opens on the exact printing chosen in Archidekt. If the same card appears with different printings (basic lands, for example), each printing gets its own tile.
- **Change the number of copies** of any card with the **− / +** buttons under it. The section badges and the deck total follow.
- **Add cards that are not in the deck** (**＋ Add cards** in the top bar): search by name with suggestions and a quantity, or paste a list. Tokens work too. They go in an **Added cards** section, can change art and quantity like any card, and can be removed.
- **Import a deck list** from the home page instead of an Archidekt link: paste the text export of Moxfield, MTGO, Arena, MTGGoldfish, TappedOut or Archidekt, or just a plain list. A set code and number such as `(C21) 263` picks that exact printing.
- **Choose the art** of every card from all its printings, in any language Scryfall has. The picker opens on the language of the card's current art.
- **Your choices are remembered.** Art picks, quantities, added cards, the card back, the print switches and the per-card "Print" boxes are saved in your browser for each deck, so reloading the page keeps them. *Forget my choices for this deck* (in the print settings) clears them.
- **Deck split into sections:**
  - **Back**: the card back. In decks with leader cards it becomes **Back / Commander**, **Back / Oathbreaker**, and so on, and also holds the leader cards (Commander, Oathbreaker and Signature Spell).
  - **Main Deck**: everything included in the deck.
  - **Tokens**: tokens and emblems listed in the deck, plus the tokens created by the leader and main deck cards.
  - **Rest**: maybeboard, sideboard and other cards not included in the deck.
- **Custom card backs** from your own images (see below).
- **Double-faced cards**: each front art is linked to its own back face. A *Flip card* button shows the back on the page.
- **Print options**: switches for the card back, tokens and rest in the section headings, and a **Print** checkbox under every card to leave single cards out.
- **Print settings panel** (gear button): paper (A4 or Letter), scale with a calibration helper, cut guides (dashed lines, crop marks or none), gap between cards and bleed.
- **Double-sided PDF**: after every page of fronts comes a mirrored page of backs. Double-faced cards get their real back face, all other cards get your chosen card back.
- Light and dark theme (remembered in the browser).

## Requirements

- Python 3.9 or newer
- An internet connection (Archidekt and Scryfall)

Python packages:

```
Flask>=3.0.0
requests>=2.31.0
reportlab>=4.0.0
```

Pillow is also used, to check that the files in `static/backs` are real images. It is installed automatically as a dependency of reportlab, so it doesn't need its own line. (Without it, only the file extension is checked.)

## Installation

```bash
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000> in your browser.

Keep `app.py`, `config.py` and the `arcana/` folder side by side in the project folder. With a WSGI server, start it from that folder (or pass `--chdir`), for example `gunicorn app:app`.

## Usage

1. Paste an Archidekt deck URL, for example `https://archidekt.com/decks/1234567/my-deck`, or just the deck id (`1234567`), and click **Load deck**.
2. Wait for the card data to be fetched. Repeated loads are faster because results are cached.
3. Each card starts on the printing from the Archidekt deck. Click **Change art** to pick another printing or language. Use **Flip card** on double-faced cards to check the back.
4. Click **Change art** on the **Card Back** to pick one of your local backs.
5. Use the switches in the section headings to choose what to print:
   - **Print card back**: on by default. Adds the back pages for all cards.
   - **Print tokens**: on by default.
   - **Print rest**: off by default.

   Untick **Print** under a card to leave that card out, and use **− / +** to print more or fewer copies.
6. Click **＋ Add cards** to add cards that are not in the deck.
7. Open the gear button to set paper, scale, guides, gap and bleed.
8. Click **Done** to download the PDF.

### Importing a list

Open **Or import a deck list** on the home page, paste the list and click **Import list**. The deck then works exactly like an Archidekt one. Understood in the pasted text:

- `4 Lightning Bolt`, `4x Lightning Bolt`, or just `Lightning Bolt` (one copy).
- `1 Sol Ring (C21) 263`: set code and collector number select that printing. If Scryfall doesn't know that combination, the card is found by name. A set code alone (`(CMR)`) is ignored.
- Section headings: `Commander`, `Oathbreaker`, `Signature Spell`, `Deck`, `Sideboard`, `Maybeboard`, `Companion`, `Tokens`, also written `SIDEBOARD:`, `[Sideboard]` or `// Sideboard`. A blank line ends a `Commander` section. In a list without any heading, the part after a blank line is the sideboard (MTGO style), and `SB: 2 Negate` is a sideboard card.
- Archidekt's own text export, including `[Commander{top}]` and `[Maybeboard]`, and Moxfield's `*F*` foil marks. Other tags and categories are ignored.
- Arena's `About` / `Name ...` block gives the deck name; the name field under the box overrides it.
- `Fire/Ice` and `Fire / Ice` become `Fire // Ice`; the front face alone (`Bala Ged Recovery`) finds a double-faced card.

An imported list is kept for `IMPORT_TTL_DAYS` days at its own address (`/list/...`), which you can bookmark. Cards Scryfall doesn't know get a tile without image and a warning banner, and aren't printed.

Moxfield links aren't supported (Moxfield doesn't offer a public API); use its text export instead.

The leader cards and the main deck are always printed (unless unticked). Each tile is printed as many times as its quantity; tokens generated from your cards are printed once each.

## Configuration: `config.py`

Everything you may want to change lives in **`config.py`**, with a comment on every variable. Edit it and restart the app. The main groups:

| Group | Examples |
| --- | --- |
| Server | `HOST`, `PORT`, `DEBUG`, `MAX_REQUEST_BYTES` |
| Card art | `DEFAULT_LANGUAGE`, `ONLY_DEFAULT_LANGUAGE` |
| Printing defaults | `PAPER`, `PAPER_SIZES`, `PRINT_SCALE`, `GUIDES`, `GAP_MM`, `BLEED_MM`, `PRINT_CARD_BACK`, `PRINT_TOKENS`, `PRINT_REST` |
| Page layout | `CARD_WIDTH_MM`, `CARD_HEIGHT_MM`, `GRID_COLUMNS`, `GRID_ROWS`, `BOTTOM_MARGIN_PT`, `PAGE_TITLE`, crop mark size |
| PDF limits and image sources | `MAX_CARDS_PER_PDF`, `MAX_QUANTITY_PER_CARD`, `ALLOWED_IMAGE_HOSTS`, `IMAGE_FETCH_WORKERS`, `IMAGE_FETCH_TIMEOUT`, `MAX_IMAGE_BYTES` |
| Scryfall and Archidekt | `SCRYFALL_RATE`, `SCRYFALL_TIMEOUT`, `ARCHIDEKT_TIMEOUT`, `USER_AGENT` |
| Cache | `CACHE_MAX_BYTES`, `PERSISTENT_CACHE`, `CACHE_FILE`, `CACHE_TTL_DAYS`, `DECK_CACHE_SECONDS` |
| Imported lists | `MAX_IMPORT_LINES`, `IMPORT_TTL_DAYS` |
| Reading decks | `REST_CATEGORIES`, `LEADER_CATEGORIES`, `DECK_FORMATS` |

The print values in `config.py` are only **starting values**. Whatever you set in the gear panel is saved in your browser and wins until you press *Reset to defaults*. An invalid value in `config.py` stops the app at start with a message naming the variable.

## Deck formats

The header shows the deck name or leader(s), the format and the card count, for example `Atraxa — Commander / EDH — 100 cards` or `My Deck — Modern — 60 cards`. The count covers the leader cards and the main deck only, not tokens or the rest.

- **Leader cards** are cards in the Archidekt categories *Commander*, *Oathbreaker* or *Signature Spell*. They go in the first section, which is labeled after the deck type (**Back / Commander**, **Back / Oathbreaker**).
- **Decks without leader cards** (Standard, Modern, Pauper, ...) have a first section called just **Back**, and use the deck name as the title and as the PDF file name.
- **Sorting into sections:** a card in a leader category is a leader. Otherwise, a card that is itself a token or emblem goes to **Tokens**. Otherwise, a card in a rest category (`REST_CATEGORIES`) or any category not included in the deck goes to **Rest**. Everything else is **Main Deck**.
- The format name comes from Archidekt's numeric format id, listed in `DECK_FORMATS` in `config.py`. An id that isn't in the list is shown as "Deck".

## Art and languages

- The starting art comes from the printing id (`uid`) that Archidekt stores for each card. If Archidekt gives no id, or Scryfall doesn't know it, the card is looked up by name and starts on Scryfall's default English printing.
- Clicking **Change art** loads every printing of that card in every language (by Scryfall oracle id), following every page of results. Heavily reprinted cards (basic lands, Sol Ring, ...) have hundreds of printings, so they take a few seconds the first time. Results are cached, and the picker loads its images lazily.
- The art picker opens on the language of the card's current art. If that language isn't `DEFAULT_LANGUAGE`, all languages are shown, even when `ONLY_DEFAULT_LANGUAGE` is on, so the current art can be found.
- Tokens also have all their printings. A token **listed in the deck** starts on the printing chosen in Archidekt. A token **generated from your cards** starts on the printing Scryfall links from the card. A generated token is skipped if the same token is already listed in the deck.

## Card backs

Put your own back images in `static/backs/`. Supported formats: `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.bmp`. The folder is created automatically the first time the backs are listed.

Files are renamed automatically to `01`, `02`, `03`, ... the next time the backs are listed (when the deck page loads or when you open **Change art** on the Card Back). Files that are already numbered are left alone. Files that aren't valid images are ignored. The first back in numeric order is the one selected by default.

The original file names are lost after renaming, so keep a copy of the folder if the names matter to you.

## Printing

- Print the PDF at **100% / Actual size**. Turn off "Fit to page" and "Shrink to fit".
- For the backs to line up, print **double-sided, flip on the long edge**. The backs are mirrored left to right so each one ends up behind its front.
- Print one page first and measure a card (standard cards are 63 × 88 mm). Type the measured width into **Calibrate** in the print settings and press Apply: the scale is corrected for your printer.
- **Scale**: `1` draws cards at exactly 63 × 88 mm. A lower value draws them larger, to make up for printers that shrink the page. The default is `0.9` (the author's printer).
- **Paper**: A4 or Letter. The 3 × 3 grid has to fit on the page; if it doesn't at the chosen scale, the app tells you the smallest scale that works (about 0.96 for Letter).
- **Cut guides**: dashed lines between the cards, short crop marks in the page margin (marks that don't fit in the margin are shortened or left out), or nothing.
- **Gap** puts space between the cards, which makes cutting easier. **Bleed** enlarges each card image past the cut line (by at most half the gap), so a slightly crooked cut doesn't leave a white edge; you only lose some of the black border.
- Each page has a small "Arcana Proxy" title at the top when there is room for it.

## Project structure

```
arcana_proxy/
├── app.py                  # Entry point: creates the app and runs it (gunicorn: app:app)
├── config.py               # All user-editable settings, with comments
├── requirements.txt
├── README.md
├── cache.sqlite3           # Created at run time when PERSISTENT_CACHE is on (safe to delete; also holds imported lists)
├── arcana/                 # The application code
│   ├── factory.py          # Builds the Flask app and registers the routes
│   ├── settings.py         # Paper sizes, value ranges, config.py check at start-up
│   ├── cache.py            # Thread-safe LRU cache, optionally backed by SQLite
│   ├── errors.py           # ScryfallUnavailable, DeckError
│   ├── util.py             # chunks(), consume()
│   ├── backs.py            # Card backs in static/backs (validation, renaming to 01, 02...)
│   ├── scryfall/
│   │   ├── client.py       # Rate-limited, retrying requests to api.scryfall.com
│   │   ├── cards.py        # Reading fields of Scryfall card objects
│   │   ├── lookups.py      # Batched /cards/collection lookups (by id, name, set + number)
│   │   ├── printings.py    # Every printing of a card ("Change art")
│   │   └── autocomplete.py # Name suggestions ("Add cards")
│   ├── decks/
│   │   ├── archidekt.py    # Downloading a deck, reading a deck URL
│   │   ├── reader.py       # Format, leaders, section of each entry
│   │   ├── resolver.py     # Fetches every card and token a deck needs (with progress events)
│   │   ├── tiles.py        # The card tiles of a deck page
│   │   ├── view.py         # Title, sections, card count and warnings of a deck page
│   │   └── added_cards.py  # Looking up cards for "Add cards"
│   ├── lists/
│   │   ├── parser.py       # Reading pasted lists (Moxfield, MTGO, Arena...)
│   │   ├── convert.py      # Parsed list -> Archidekt-shaped deck
│   │   └── store.py        # Keeping imported lists under a /list/<token>/ address
│   ├── pdf/
│   │   ├── print_settings.py # Defaults and validation of the print settings
│   │   ├── layout.py       # Page geometry
│   │   ├── guides.py       # Page title, cut lines and crop marks
│   │   ├── images.py       # Allowed image sources, downloading images
│   │   ├── order.py        # Validation of a PDF request, file name
│   │   ├── render.py       # Drawing fronts and mirrored backs
│   │   └── builder.py      # Request -> finished PDF
│   └── web/                # Flask routes, one blueprint per file
│       ├── pages.py        # /, /<deck_id>/, /list/<token>/, /import
│       ├── stream.py       # /stream_deck/..., /stream_list/... (loading bar)
│       ├── api.py          # /api/...
│       ├── download.py     # /generate_pdf
│       ├── context.py      # Template variables, settings sent to app.js
│       └── security.py     # Hardening headers
├── templates/
│   └── index.html          # Single page template
└── static/
    ├── app.js              # Art picker, saved choices, settings panel, loading stream, PDF request
    ├── style.css
    ├── logo.png
    ├── mtg.png
    └── backs/              # Your card back images
```

## Routes

| Route | Description |
| --- | --- |
| `/` | Home page with the deck URL form (GET), and form submission (POST). |
| `/<deck_id>/` | Deck page with all sections. |
| `/import` | POST. Imports a pasted deck list. |
| `/list/<token>/` | Page of an imported list (`/stream_list/<token>` is its loading stream). |
| `/stream_deck/<deck_id>` | Server-sent events with the loading progress. |
| `/api/printings?oracle=<id>` | All printings of one card in every language, loaded on "Change art". |
| `/api/autocomplete?q=<text>` | Card and token names for the "Add cards" box. |
| `/api/resolve_list` | POST. Looks up the cards of a pasted list (used by "Add cards"). |
| `/api/backs` | List of local card backs (also renames new files). |
| `/generate_pdf` | POST. Builds and returns the PDF (the old `/generate_pdf/<deck_id>` still works). |

## Hosting notes

- **Image sources.** The PDF endpoint only downloads images from `ALLOWED_IMAGE_HOSTS` (`cards.scryfall.io` by default) over https, never follows redirects, and limits the size of each image. Local backs are only accepted as files directly inside `static/backs`. Anything else is refused with an error, which closes the SSRF and path-traversal holes of fetching "whatever the browser sends".
- Deck ids must be numeric, request bodies and PDF sizes are limited (`MAX_REQUEST_BYTES`, `MAX_CARDS_PER_PDF`), Scryfall pagination links are only followed on `api.scryfall.com`, and the responses carry basic hardening headers.
- Don't use `python app.py` or `DEBUG = True` on a public server. Run it behind a real WSGI server, for example `gunicorn -w 2 --threads 8 app:app`.
- **Several workers:** keep `PERSISTENT_CACHE = True` so workers share one SQLite cache (without it every worker has its own memory cache, which still works but fetches more). The loading stream holds one worker thread per open load, so use threads (`--threads`) or enough workers. `SCRYFALL_RATE` is per process, so divide it by the number of workers to stay polite to Scryfall (for example `SCRYFALL_RATE = 2` with 2 workers).

## Notes and limitations

- Restart the app after changing any Python file (`app.py`, `config.py`, anything in `arcana/`) or a template. Hard refresh the browser (Ctrl+F5) after changing CSS or JS.
- Scryfall is rate limited. Cards and tokens are cached (in memory, and in `cache.sqlite3` for `CACHE_TTL_DAYS` days), so repeated loads are instant. Cards Scryfall doesn't know are only remembered in memory, for an hour.
- Cards added by name get Scryfall's default printing. A token added by name may be another token with the same name (several tokens are called "Soldier"): use **Change art** or paste its set and number to get the right one. Cards you add with **Add cards** never bring tokens with them; an imported list does generate the tokens of its cards, like an Archidekt deck.
- Imported lists live in the cache. Keep `PERSISTENT_CACHE = True` if you host the app with several workers or want lists to survive a restart.
- Tokens are found through Scryfall's related-card data. A token that Scryfall has no image for is skipped.
- Tokens are deduplicated by Scryfall oracle id, so different tokens that share a name (for example a 1/1 Soldier and a 2/2 Soldier) stay separate, while the same token made by several cards appears once.
- Custom cards that exist only on Archidekt have no art: they get a tile marked "No image", which isn't printed.
- Cards with a split or flip layout (for example Fire // Ice) are a single image and aren't treated as double-faced.
- Double-faced cards always get their real back face in the PDF. With **Print card back** off, a back page is still added for pages that contain double-faced cards, but the slots of all other cards are left blank. With it on, every card gets a back.
- If some images can't be downloaded while the PDF is made, the PDF is still produced with those slots blank, and the page tells you how many.

## Disclaimer

This is an unofficial fan project. It is not affiliated with or endorsed by Wizards of the Coast, Archidekt or Scryfall. Magic: The Gathering and its card images are property of Wizards of the Coast. Proxies are meant for playtesting and personal use. Please respect the [Scryfall API guidelines](https://scryfall.com/docs/api).
