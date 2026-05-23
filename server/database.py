import sqlite3
import json
from contextlib import contextmanager

DB_PATH = "sounds.db"


def init_db():
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS registered_sounds (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                sound_name   TEXT NOT NULL,
                priority     TEXT NOT NULL,
                emoji        TEXT NOT NULL,
                display_text TEXT NOT NULL,
                filename     TEXT,
                content_type TEXT,
                file_size    INTEGER,
                features     TEXT NOT NULL,
                created_at   TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alert_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                sound_id    INTEGER NOT NULL,
                sound_name  TEXT NOT NULL,
                sensor_id   TEXT NOT NULL,
                location    TEXT NOT NULL,
                priority    TEXT NOT NULL,
                similarity  REAL NOT NULL,
                detected_at TEXT NOT NULL
            )
        """)


@contextmanager
def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def save_registered_sound(sound_name, priority, emoji, display_text,
                           filename, content_type, file_size, features, created_at) -> int:
    with _get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO registered_sounds
               (sound_name, priority, emoji, display_text, filename, content_type, file_size, features, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (sound_name, priority, emoji, display_text,
             filename, content_type, file_size, json.dumps(features), created_at)
        )
        return cursor.lastrowid


def load_registered_sounds() -> list:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM registered_sounds ORDER BY id"
        ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        result.append({
            "sound_id": d["id"],
            "sound_name": d["sound_name"],
            "priority": d["priority"],
            "emoji": d["emoji"],
            "display_text": d["display_text"],
            "file_info": {
                "filename": d["filename"],
                "content_type": d["content_type"],
                "file_size": d["file_size"],
            },
            "features": json.loads(d["features"]),
            "created_at": d["created_at"],
        })
    return result


def save_alert(sound_id, sound_name, sensor_id, location, priority, similarity, detected_at):
    with _get_conn() as conn:
        conn.execute(
            """INSERT INTO alert_history
               (sound_id, sound_name, sensor_id, location, priority, similarity, detected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (sound_id, sound_name, sensor_id, location, priority, similarity, detected_at)
        )


def load_alert_history() -> list:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM alert_history ORDER BY detected_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_registered_sound(sound_id: int) -> bool:
    with _get_conn() as conn:
        cursor = conn.execute(
            "DELETE FROM registered_sounds WHERE id = ?", (sound_id,)
        )
        return cursor.rowcount > 0


def load_last_alert_times() -> dict:
    """sound_id별 마지막 알림 시각 반환 — 서버 재시작 후 쿨다운 복원용"""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT sound_id, MAX(detected_at) as last_at FROM alert_history GROUP BY sound_id"
        ).fetchall()
    return {row["sound_id"]: row["last_at"] for row in rows}
