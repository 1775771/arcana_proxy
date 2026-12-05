"""Throttled, retrying requests to api.scryfall.com."""
import re
import threading
import time
from urllib.parse import urlparse

import requests

import config
from arcana.errors import ScryfallUnavailable

SCRYFALL_API = "https://api.scryfall.com"
SCRYFALL_API_HOST = "api.scryfall.com"
SCRYFALL_HEADERS = {"User-Agent": config.USER_AGENT, "Accept": "application/json"}
SCRYFALL_INTERVAL = 1.0 / config.SCRYFALL_RATE
COLLECTION_BATCH = 75   # most identifiers Scryfall accepts per /cards/collection request

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)

_lock = threading.Lock()
_last_request = 0.0


def scryfall_throttle():
    """Block until the next Scryfall request is allowed."""
    global _last_request  # pylint: disable=global-statement
    with _lock:
        wait = SCRYFALL_INTERVAL - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        _last_request = time.monotonic()


def scryfall_request(method: str, url: str, params=None, body=None):
    """Throttled request to api.scryfall.com with retries.
    Returns the JSON, or None for 404. Raises ScryfallUnavailable when Scryfall can't be reached."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != SCRYFALL_API_HOST:
        raise ValueError(f"Refusing to call a non-Scryfall address: {url}")

    last_problem = "no answer"
    for attempt in range(3):
        try:
            scryfall_throttle()
            response = requests.request(method, url, params=params, json=body,
                                        headers=SCRYFALL_HEADERS, timeout=config.SCRYFALL_TIMEOUT)
        except requests.RequestException as exc:
            last_problem = str(exc)
            time.sleep(1.0)
            continue
        if response.status_code == 404:
            return None
        if response.status_code == 429 or response.status_code >= 500:
            last_problem = f"HTTP {response.status_code}"
            time.sleep(1.5 * (attempt + 1))
            continue
        if not response.ok:
            raise ScryfallUnavailable(f"Scryfall refused the request (HTTP {response.status_code}).")
        try:
            return response.json()
        except ValueError as exc:
            raise ScryfallUnavailable("Scryfall sent an unreadable answer.") from exc
    raise ScryfallUnavailable(f"Scryfall is not responding ({last_problem}). Try again in a moment.")
