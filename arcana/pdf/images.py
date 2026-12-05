"""Image sources the PDF is allowed to load, and loading them.

Allowed: https URLs on config.ALLOWED_IMAGE_HOSTS (no redirects, size-limited),
and files directly inside static/backs (paths are checked).
"""
# pylint: disable=broad-exception-caught
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from urllib.parse import urlparse

import requests
from reportlab.lib.utils import ImageReader

import config
from arcana.backs import BACKS_DIR, BACKS_URL_PREFIX, VALID_IMAGE_EXTS

log = logging.getLogger(__name__)

ALLOWED_HOSTS = {h.lower() for h in config.ALLOWED_IMAGE_HOSTS}
LOCAL_BACK_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}$")


def classify_image_src(src):
    """Return ("local", path) or ("remote", url) for an allowed image source, else raise ValueError."""
    refused = ValueError("Image source not allowed.")
    if not isinstance(src, str) or not src or len(src) > 2048:
        raise refused
    if any(ch.isspace() or ch == "\\" or ord(ch) < 32 for ch in src):
        raise refused

    if src.startswith(BACKS_URL_PREFIX):
        name = src[len(BACKS_URL_PREFIX):]
        if not LOCAL_BACK_RE.match(name) or not name.lower().endswith(VALID_IMAGE_EXTS):
            raise refused
        backs_root = os.path.realpath(BACKS_DIR)
        path = os.path.realpath(os.path.join(backs_root, name))
        if os.path.dirname(path) != backs_root or not os.path.isfile(path):
            raise refused
        return "local", path

    try:
        parsed = urlparse(src)
        port = parsed.port
    except ValueError as exc:
        raise refused from exc
    if (parsed.scheme == "https" and (parsed.hostname or "").lower() in ALLOWED_HOSTS
            and port in (None, 443) and not parsed.username and not parsed.password):
        return "remote", src
    raise refused


def download_image(url: str):
    """Download an image (no redirects, size-limited) and return an ImageReader."""
    data = bytearray()
    with requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=config.IMAGE_FETCH_TIMEOUT,
                      stream=True, allow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        for chunk in response.iter_content(65536):
            data.extend(chunk)
            if len(data) > config.MAX_IMAGE_BYTES:
                raise ValueError("image too large")
    return ImageReader(BytesIO(bytes(data)))


def load_image(src: str):
    """ImageReader for an (already validated) source, or None if it can't be loaded."""
    try:
        kind, target = classify_image_src(src)
        return ImageReader(target) if kind == "local" else download_image(target)
    except Exception as exc:
        log.warning("Image load failed (%s): %s", src, exc)
        return None


def load_images(sources: list) -> dict:
    """{source: ImageReader or None}, downloaded IMAGE_FETCH_WORKERS at a time."""
    with ThreadPoolExecutor(max_workers=max(1, config.IMAGE_FETCH_WORKERS)) as pool:
        return dict(zip(sources, pool.map(load_image, sources)))
