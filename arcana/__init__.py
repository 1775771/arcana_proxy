"""
Arcana Proxy application package.

Loads Magic: The Gathering decks from Archidekt (or a pasted list), shows their cards,
lets the user pick alternate art, and builds a printable PDF of proxies.
Card data and images come from Scryfall.

    factory.py      Builds the Flask app (used by app.py).
    settings.py     Values derived from config.py, and its start-up check.
    cache.py        Thread-safe LRU cache, optionally backed by SQLite.
    errors.py       Exceptions shown to the user.
    util.py         Small generic helpers.
    backs.py        Local card back images (static/backs).
    scryfall/       Scryfall API: client, card fields, lookups, printings, autocomplete.
    decks/          Archidekt download, deck reading, card resolving, page tiles.
    lists/          Pasted deck lists: parser, conversion, storage.
    pdf/            Print settings, layout, image loading, PDF drawing.
    web/            Flask routes (pages, loading stream, JSON API, PDF download).
"""
