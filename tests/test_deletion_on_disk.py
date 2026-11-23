"""Deletion must remove text from the database file itself, not only from query results.

Before 2026-11-22 purged answers stayed readable in SQLite's free pages (found by reading the file's bytes).
"""

import sqlite3
from pathlib import Path

from curiosity_pet.call_parent import CallLog
from curiosity_pet.store import Store

T0 = 1_700_000_000.0
DAY = 86400


def on_disk(path: Path, marker: str) -> bool:
    data = b"".join(p.read_bytes() for p in path.parent.glob(path.name + "*"))
    return marker.encode() in data


def fill(store: Store):
    sid = store.start_session("ipad", now=T0)
    store.record_turn(sid, lang="zh", question="QMARK星星", answer="AMARK因为星星离我们很远" * 10, topic="space", now=T0)
    store.record_lookup("zh", "LMARK星星", "space", "星星", True, now=T0)
    store.add_note("zh", ["scared"], "NMARK我怕黑", now=T0)
    CallLog(store.db).add("ipad", "mom", "sent", "CMARK找妈妈", now=T0)


def test_seven_day_text_is_gone_from_the_file(tmp_path):
    path = tmp_path / "pet.db"
    store = Store(path)
    fill(store)
    assert all(on_disk(path, m) for m in ("AMARK", "LMARK", "NMARK", "CMARK"))
    store.purge(now=T0 + 8 * DAY)
    CallLog(store.db).purge(now=T0 + 8 * DAY)
    assert not on_disk(path, "AMARK")  # answer text
    assert not on_disk(path, "LMARK")  # search term
    assert not on_disk(path, "CMARK")  # parent call text
    assert on_disk(path, "QMARK")  # question text is kept long term (constraint 2)
    assert on_disk(path, "NMARK")  # parent notes are kept 30 days
    store.purge(now=T0 + 31 * DAY)
    assert not on_disk(path, "NMARK")


def test_compact_clears_text_deleted_without_secure_delete(tmp_path):
    path = tmp_path / "pet.db"
    store = Store(path)
    fill(store)
    store.db.execute("PRAGMA secure_delete = OFF")  # as files written before the fix were
    store.purge(now=T0 + 8 * DAY)
    assert on_disk(path, "AMARK")
    store.db.close()
    assert Store(path).compact()
    assert not on_disk(path, "AMARK")


def test_compact_skips_when_the_database_is_busy(tmp_path):
    path = tmp_path / "pet.db"
    Store(path)
    other = sqlite3.connect(path, timeout=0)
    other.execute("BEGIN EXCLUSIVE")
    try:
        busy = Store.__new__(Store)
        busy.db = sqlite3.connect(path, timeout=0)
        assert busy.compact() is False
    finally:
        other.rollback()
