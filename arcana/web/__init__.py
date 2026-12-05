"""Flask routes, one blueprint per file.

    pages.py      /  /<deck_id>/  /list/<token>/  /import
    stream.py     /stream_deck/<deck_id>  /stream_list/<token>   (loading bar, server-sent events)
    api.py        /api/autocomplete  /api/resolve_list  /api/printings  /api/backs
    download.py   /generate_pdf  (and the old /generate_pdf/<deck_id>)
"""
