import sqlite3
from contextlib import closing
from pathlib import Path


def write_progress(path: Path, stage: str, current: int = 0, total: int = 1) -> None:
    with closing(sqlite3.connect(path)) as database, database:
        database.execute("CREATE TABLE IF NOT EXISTS progress (id INTEGER PRIMARY KEY CHECK(id = 1), stage TEXT NOT NULL, current INTEGER NOT NULL, total INTEGER NOT NULL)")
        database.execute(
            "INSERT INTO progress VALUES (1, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET stage=excluded.stage, current=excluded.current, total=excluded.total",
            (stage, current, total),
        )


def read_progress(path: Path) -> dict:
    with closing(sqlite3.connect(path)) as database:
        row = database.execute("SELECT stage, current, total FROM progress WHERE id=1").fetchone()
    if row is None:
        raise ValueError("The preparation progress record is missing.")
    return {"stage": row[0], "current": row[1], "total": row[2]}
