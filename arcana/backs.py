"""Card backs: your own images in static/backs."""
# pylint: disable=broad-exception-caught
import logging
import os
import re
import threading

from arcana.settings import ROOT_DIR

try:
    from PIL import Image as PILImage
except ImportError:
    PILImage = None

log = logging.getLogger(__name__)

BACKS_DIR = os.path.join(ROOT_DIR, "static", "backs")
BACKS_URL_PREFIX = "/static/backs/"
VALID_IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")
STANDARD_BACK_RE = re.compile(r"^(\d{2,})(\.[a-z0-9]+)$", re.IGNORECASE)

backs_lock = threading.Lock()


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
            ext = os.path.splitext(fname)[1].lower()
            while True:
                while next_num in used_numbers:
                    next_num += 1
                dest = os.path.join(BACKS_DIR, f"{next_num:02d}{ext}")
                used_numbers.add(next_num)
                if os.path.exists(dest):   # taken meanwhile, e.g. by another worker
                    continue
                try:
                    os.rename(os.path.join(BACKS_DIR, fname), dest)
                except FileNotFoundError:  # another worker already renamed it
                    pass
                except OSError as exc:
                    log.warning("Could not rename %s: %s", fname, exc)
                break

        backs = []
        for fname in os.listdir(BACKS_DIR):
            match = STANDARD_BACK_RE.match(fname)
            if match and is_valid_image(os.path.join(BACKS_DIR, fname)):
                backs.append((int(match.group(1)), fname))

        backs.sort()
        return [f"{BACKS_URL_PREFIX}{fname}" for _, fname in backs]
