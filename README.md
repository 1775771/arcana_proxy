# Arcana Proxy

A small Flask web app that turns an [Archidekt](https://archidekt.com) deck into a printable A4 PDF of Magic: The Gathering proxies. Load a deck, pick the art you want for each card, and download a sheet-ready PDF with 9 cards per page, optionally with matching backs for double-sided printing.

Card data and images come from [Scryfall](https://scryfall.com).

*Created by n1775.*

## Features

- **Load any public Archidekt deck** by pasting its URL, with a live loading bar and time estimate.
- **Choose the art** of every card from all its printings, in any language Scryfall has.
- **Deck split into sections:**
  - **Back / Commander**: the card back and your commander(s).
  - **Main Deck**: everything included in the deck.
  - **Tokens**: tokens listed in the deck, plus the tokens your commander and main deck cards create (deduplicated by name).
  - **Rest**: maybeboard, sideboard and other cards not included in the deck.
- **Custom card backs** from your own images (see below).
- **Double-faced cards**: each front art is linked to its own back face. A *Flip card* button shows the back on the page.
- **Print options** for the card back, tokens and rest, as switches in each section heading.
- **Double-sided PDF**: after every page of fronts comes a mirrored page of backs. Double-faced cards get their real back face, all other cards get your chosen card back.
- Light and dark theme.

## Requirements

- Python 3.9 or newer
- An internet connection (Archidekt and Scryfall)

Python packages:

```
Flask>=3.0.0
requests>=2.31.0
reportlab>=4.0.0
```

Pillow is also used, to check that the files in `static/backs` are real images. It is installed automatically as a dependency of reportlab, so it doesn't need its own line.

## Installation

```bash
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000> in your browser.

## Usage

1. Paste an Archidekt deck URL, for example `https://archidekt.com/decks/1234567/my-deck`, and click **Load deck**.
2. Wait for the card art to be fetched. Repeated loads are faster because results are cached.
3. Click **Change art** on any card to pick another printing or language. Use **Flip card** on double-faced cards to check the back.
4. Click **Change art** on the **Card Back** to pick one of your local backs.
5. Use the switches in the section headings to choose what to print:
   - **Print card back**: on by default. Adds the back pages.
   - **Print tokens**: on by default.
   - **Print rest**: off by default.
6. Click **Done** to download the PDF.

The commander and main deck are always printed.

## Card backs

Put your own back images in `static/backs/`. Supported formats: `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.bmp`.

Files are renamed automatically to `01`, `02`, `03`, ... the next time the backs are listed (when the deck page loads or when you open **Change art** on the Card Back). Files that are already numbered are left alone. Files that aren't valid images are ignored.

The original file names are lost after renaming, so keep a copy of the folder if the names matter to you.

## Printing

- Print the PDF at **100% / Actual size** on **A4**. Turn off "Fit to page" and "Shrink to fit".
- For the backs to line up, print **double-sided, flip on the long edge**. The backs are mirrored left to right so each one ends up behind its front.
- Print one page first and measure a card before printing the whole deck. Standard cards are 63 × 88 mm.
- If your printer shrinks or enlarges the page, adjust `PRINT_SCALE` in `app.py`. A value of `1.0` produces exact 63 × 88 mm cards, and a lower value makes the cards in the PDF larger. I use `0.9`, which prints at the correct size on my printer.

## Configuration

All settings are constants near the top of `app.py` or in the deck section:

| Setting | What it does |
| --- | --- |
| `PRINT_SCALE` | Scales the cards in the PDF (see Printing). |
| `DEFAULT_LANGUAGE` | Language shown first in the art picker (`"en"`, `"fr"`, `"de"`, `"es"`, `"ja"`, ...). |
| `ONLY_DEFAULT_LANGUAGE` | `True` hides other languages in the art picker until "Show all languages" is ticked. |
| `IMAGE_CACHE_MAX_BYTES` | Size limit of the in-memory Scryfall cache (50 MB by default). |
| `SCRYFALL_RATE` | Maximum Scryfall requests per second (5 by default). |
| `app.run(host, port, debug)` | Where the server listens. Defaults to `127.0.0.1:5000`. |

## Project structure

```
arcana_proxy/
├── app.py              # Flask app, Scryfall/Archidekt fetching, PDF generation
├── requirements.txt
├── templates/
│   └── index.html       # Single page template
└── static/
    ├── app.js           # Art picker, flip button, loading stream, PDF request
    ├── style.css
    ├── logo.png
    ├── mtg.png
    └── backs/           # Your card back images
```

## Routes

| Route | Description |
| --- | --- |
| `/` | Home page with the deck URL form. |
| `/<deck_id>/` | Deck page with all sections. |
| `/stream_deck/<deck_id>` | Server-sent events with the loading progress. |
| `/api/backs` | List of local card backs (also renames new files). |
| `/generate_pdf/<deck_id>` | POST. Builds and returns the PDF. |

## Notes and limitations

- The app runs with `debug=False`, so **restart it** after changing `app.py` or a template. Hard refresh the browser (Ctrl+F5) after changing CSS or JS.
- Scryfall is rate limited, so the first load of a large deck takes a while. Cached cards load instantly until the server is restarted, because the cache lives in memory.
- Tokens are found through Scryfall's related-card data. A token that Scryfall has no image for is skipped.
- Cards with a split or flip layout (for example Fire // Ice) are a single image and aren't treated as double-faced.
- Double-faced back faces are only printed when **Print card back** is on, because that option controls the double-sided pages.

## Disclaimer

This is an unofficial fan project. It is not affiliated with or endorsed by Wizards of the Coast, Archidekt or Scryfall. Magic: The Gathering and its card images are property of Wizards of the Coast. Proxies are meant for playtesting and personal use. Please respect the [Scryfall API guidelines](https://scryfall.com/docs/api).
