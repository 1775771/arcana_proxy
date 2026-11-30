# Arcana Proxy

A small Flask web app that turns an [Archidekt](https://archidekt.com) deck into a printable A4 PDF of Magic: The Gathering proxies. Load a deck of any format, start from the printings the deck owner chose, swap the art of any card, and download a sheet-ready PDF with 9 cards per page, optionally with matching backs for double-sided printing.

Card data and images come from [Scryfall](https://scryfall.com).

*Created by n1775.*

## Features

- **Load any public Archidekt deck**, of any format (Commander, Oathbreaker, Modern, Standard, Pauper, ...), by pasting its URL or just its numeric id, with a live loading bar and time estimate. The deck format is shown in the page header.
- **Starts from the deck's own art.** Every card opens on the exact printing chosen in Archidekt. If the same card appears with different printings (basic lands, for example), each printing gets its own tile.
- **Choose the art** of every card from all its printings, in any language Scryfall has. The picker opens on the language of the card's current art.
- **Deck split into sections:**
  - **Back**: the card back. In decks with leader cards it becomes **Back / Commander**, **Back / Oathbreaker**, and so on, and also holds the leader cards (Commander, Oathbreaker and Signature Spell).
  - **Main Deck**: everything included in the deck.
  - **Tokens**: tokens and emblems listed in the deck, plus the tokens created by the leader and main deck cards. Tokens have art in every language Scryfall has, like cards.
  - **Rest**: maybeboard, sideboard and other cards not included in the deck.
- **Custom card backs** from your own images (see below).
- **Double-faced cards**: each front art is linked to its own back face. A *Flip card* button shows the back on the page.
- **Print options** for the card back, tokens and rest, as switches in the section headings.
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

## Usage

1. Paste an Archidekt deck URL, for example `https://archidekt.com/decks/1234567/my-deck`, or just the deck id (`1234567`), and click **Load deck**.
2. Wait for the card art to be fetched. The loading bar follows the cards first, then the tokens. Repeated loads are faster because results are cached.
3. Each card starts on the printing from the Archidekt deck. Click **Change art** to pick another printing or language. Use **Flip card** on double-faced cards to check the back.
4. Click **Change art** on the **Card Back** to pick one of your local backs.
5. Use the switches in the section headings to choose what to print:
   - **Print card back**: on by default. Adds the back pages for all cards.
   - **Print tokens**: on by default.
   - **Print rest**: off by default.
6. Click **Done** to download the PDF.

The leader cards and the main deck are always printed. Each tile is printed as many times as its quantity; tokens generated from your cards are printed once each.

## Deck formats

The header shows the deck name or leader(s), the format and the card count, for example `Atraxa — Commander / EDH — 100 cards` or `My Deck — Modern — 60 cards`. The count covers the leader cards and the main deck only, not tokens or the rest.

- **Leader cards** are cards in the Archidekt categories *Commander*, *Oathbreaker* or *Signature Spell*. They go in the first section, which is labeled after the deck type (**Back / Commander**, **Back / Oathbreaker**).
- **Decks without leader cards** (Standard, Modern, Pauper, ...) have a first section called just **Back**, and use the deck name as the title and as the PDF file name.
- **Sorting into sections:** a card in a leader category is a leader. Otherwise, a card that is itself a token or emblem goes to **Tokens**. Otherwise, a card in *Maybeboard*, *Sideboard* or any category not included in the deck goes to **Rest**. Everything else is **Main Deck**.
- The format name comes from Archidekt's numeric format id, listed in `DECK_FORMATS` in `app.py`. An id that isn't in the list is shown as "Deck". Add or correct entries there if a format is labeled wrongly.

## Art and languages

- Every card is searched on Scryfall by name, across all printings and all languages, following every page of results. Heavily reprinted cards (basic lands, Sol Ring, ...) have hundreds of printings, so they take a few extra requests.
- The starting art comes from the printing id (`uid`) that Archidekt stores for each card. If Archidekt gives no id, or Scryfall has no matching printing, the card starts on the first art in `DEFAULT_LANGUAGE`, or English.
- The art picker opens on the language of the card's current art. If that language isn't `DEFAULT_LANGUAGE`, all languages are shown, even when `ONLY_DEFAULT_LANGUAGE` is on, so the current art can be found.
- Tokens are looked up by their Scryfall oracle id, so they also have every printing in every language.
  - A token **listed in the deck** starts on the printing chosen in Archidekt, and only offers printings of that exact token.
  - A token **generated from your cards** has no printing in the deck to start from, so its tile opens on the first art in `DEFAULT_LANGUAGE`, or English.
  - A generated token is skipped if the same token is already listed in the deck.

## Card backs

Put your own back images in `static/backs/`. Supported formats: `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.bmp`.

Files are renamed automatically to `01`, `02`, `03`, ... the next time the backs are listed (when the deck page loads or when you open **Change art** on the Card Back). Files that are already numbered are left alone. Files that aren't valid images are ignored. The first back in numeric order is the one selected by default.

The original file names are lost after renaming, so keep a copy of the folder if the names matter to you.

## Printing

- Print the PDF at **100% / Actual size** on **A4**. Turn off "Fit to page" and "Shrink to fit".
- Each page has dashed cut guides and a small "Arcana Proxy" title at the top.
- For the backs to line up, print **double-sided, flip on the long edge**. The backs are mirrored left to right so each one ends up behind its front.
- Print one page first and measure a card before printing the whole deck. Standard cards are 63 × 88 mm.
- `PRINT_SCALE` in `app.py` compensates for printers that shrink or enlarge the page. A value of `1.0` produces exact 63 × 88 mm cards, and a lower value makes the cards in the PDF larger. It is set to `0.9` by default, which prints at the correct size on the author's printer, so change it if your cards don't measure 63 × 88 mm.

## Configuration

All settings are constants near the top of `app.py` or in the deck section:

| Setting | What it does |
| --- | --- |
| `PRINT_SCALE` | Scales the cards in the PDF (see Printing). Default `0.9`. |
| `DEFAULT_LANGUAGE` | Language used as the fallback art language, and shown first in the art picker when the card's current art is in it (`"en"`, `"fr"`, `"de"`, `"es"`, `"ja"`, ...). |
| `ONLY_DEFAULT_LANGUAGE` | `True` hides other languages in the art picker until "Show all languages" is ticked. |
| `DECK_FORMATS` | Maps Archidekt format ids to the names shown in the header. |
| `LEADER_CATEGORIES` | Archidekt categories treated as leader cards, and the label used for each. |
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
| `/` | Home page with the deck URL form (GET), and form submission (POST). |
| `/<deck_id>/` | Deck page with all sections. |
| `/stream_deck/<deck_id>` | Server-sent events with the loading progress. |
| `/api/backs` | List of local card backs (also renames new files). |
| `/generate_pdf/<deck_id>` | POST. Builds and returns the PDF. |

## Notes and limitations

- The app runs with `debug=False`, so **restart it** after changing `app.py` or a template. Hard refresh the browser (Ctrl+F5) after changing CSS or JS.
- Scryfall is rate limited, so the first load of a large deck takes a while, and cards with many printings take longer because every page of results is fetched. The time estimate on the loading screen is therefore optimistic for decks with many basic lands. Cached cards load instantly until the server is restarted, because the cache lives in memory. Restart the app after updating, so old cached results don't hide the new data.
- Tokens are found through Scryfall's related-card data. A token that Scryfall has no image for is skipped.
- Tokens are deduplicated by Scryfall oracle id, so different tokens that share a name (for example a 1/1 Soldier and a 2/2 Soldier) stay separate, while the same token made by several cards appears once.
- Cards are matched on Scryfall by name. Custom cards that exist only on Archidekt have no art, and a few card names containing a double quote can fail to match.
- Cards with a split or flip layout (for example Fire // Ice) are a single image and aren't treated as double-faced.
- Double-faced cards always get their real back face in the PDF. With **Print card back** off, a back page is still added for pages that contain double-faced cards, but the slots of all other cards are left blank. With it on, every card gets a back.

## Disclaimer

This is an unofficial fan project. It is not affiliated with or endorsed by Wizards of the Coast, Archidekt or Scryfall. Magic: The Gathering and its card images are property of Wizards of the Coast. Proxies are meant for playtesting and personal use. Please respect the [Scryfall API guidelines](https://scryfall.com/docs/api).