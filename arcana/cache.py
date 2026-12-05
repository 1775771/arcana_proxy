"""Thread-safe LRU cache with a real byte limit, optional expiry, and an optional
SQLite file so it survives restarts and is shared between server workers."""
import json
import logging
import os
import sqlite3
import threading
import time
from collections import OrderedDict
from contextlib import closing

import config
from arcana.settings import ROOT_DIR

log = logging.getLogger(__name__)

CACHE_VERSION = "v3:"   # bump when the shape of cached data changes


class Cache:
    """Thread-safe LRU cache for JSON-serialisable values.

    * The memory limit counts the real size of the stored data.
    * Entries can expire (ttl, in seconds).
    * With db_path set, entries are also written to a SQLite file, so they survive
      restarts and are shared by several processes. Pass persist=False to keep an
      entry in memory only.
    Values that come out of the cache are shared: do not modify them.
    """

    def __init__(self, max_bytes, db_path=None, default_ttl=None):
        self.max_bytes = max_bytes
        self.default_ttl = default_ttl
        self._lock = threading.Lock()
        self._items = OrderedDict()   # key -> (value, size, expires)
        self._bytes = 0
        self._db_path = db_path
        if db_path:
            self._init_db()

    @property
    def size(self):
        """Bytes currently held in memory."""
        return self._bytes

    def __len__(self):
        return len(self._items)

    # -- SQLite file --------------------------------------------------------

    def _init_db(self):
        try:
            with closing(sqlite3.connect(self._db_path, timeout=10)) as conn:
                conn.execute("PRAGMA journal_mode=WAL")
                with conn:
                    conn.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL, expires REAL)")
                    conn.execute("DELETE FROM cache WHERE expires IS NOT NULL AND expires < ?", (time.time(),))
        except sqlite3.Error as exc:
            log.warning("Cache file %s can't be used (%s); using memory only.", self._db_path, exc)
            self._db_path = None

    def _db_run(self, sql, args=(), fetch=False):
        if not self._db_path:
            return None
        try:
            with closing(sqlite3.connect(self._db_path, timeout=10)) as conn:
                with conn:
                    cursor = conn.execute(sql, args)
                    return cursor.fetchone() if fetch else None
        except sqlite3.Error as exc:
            log.warning("Cache file error: %s", exc)
            return None

    # -- memory (call with the lock held) -----------------------------------

    def _remove_locked(self, key):
        item = self._items.pop(key, None)
        if item is not None:
            self._bytes -= item[1]

    def _store_locked(self, key, value, size, expires):
        self._remove_locked(key)
        if size > self.max_bytes:
            return
        while self._bytes + size > self.max_bytes and self._items:
            _, (_, old_size, _) = self._items.popitem(last=False)
            self._bytes -= old_size
        self._items[key] = (value, size, expires)
        self._bytes += size

    # -- public API ---------------------------------------------------------

    def get(self, key):
        """The cached value, or None."""
        now = time.time()
        with self._lock:
            item = self._items.get(key)
            if item is not None:
                if item[2] is None or item[2] > now:
                    self._items.move_to_end(key)
                    return item[0]
                self._remove_locked(key)
        row = self._db_run("SELECT value, expires FROM cache WHERE key = ?", (key,), fetch=True)
        if row and (row[1] is None or row[1] > now):
            try:
                value = json.loads(row[0])
            except ValueError:
                return None
            with self._lock:
                self._store_locked(key, value, len(row[0]), row[1])
            return value
        return None

    def set(self, key, value, ttl=None, persist=True):
        """Store a value. ttl in seconds (default: the cache's default_ttl)."""
        ttl = self.default_ttl if ttl is None else ttl
        expires = time.time() + ttl if ttl else None
        text = json.dumps(value, separators=(",", ":"))
        with self._lock:
            self._store_locked(key, value, len(text), expires)
        if persist:
            self._db_run("INSERT OR REPLACE INTO cache (key, value, expires) VALUES (?, ?, ?)", (key, text, expires))

    def clear(self):
        """Forget everything (memory and file)."""
        with self._lock:
            self._items.clear()
            self._bytes = 0
        self._db_run("DELETE FROM cache")


cache = Cache(
    max_bytes=config.CACHE_MAX_BYTES,
    db_path=os.path.join(ROOT_DIR, config.CACHE_FILE) if config.PERSISTENT_CACHE else None,
    default_ttl=config.CACHE_TTL_DAYS * 86400,
)
