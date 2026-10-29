import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def connection(path: Path):
    conn = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def sessions(path: Path):
    if not path.exists():
        return []
    # Migration additive des bases créées par la première architecture.
    with sqlite3.connect(path) as writable:
        writable.executescript("""
            CREATE TABLE IF NOT EXISTS session_details(session_id TEXT PRIMARY KEY,data TEXT);
            CREATE TABLE IF NOT EXISTS frames(session_id TEXT,frame INTEGER,timestamp REAL,
                latency REAL,detections TEXT,PRIMARY KEY(session_id,frame));
            CREATE INDEX IF NOT EXISTS point_frame ON points(session_id,frame);
            CREATE INDEX IF NOT EXISTS event_session ON events(session_id,timestamp);
        """)
    with connection(path) as conn:
        return [
            dict(row)
            for row in conn.execute(
                "SELECT * FROM sessions ORDER BY created_at DESC, rowid DESC LIMIT 200"
            )
        ]


def session_info(path: Path, session_id: str):
    with connection(path) as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if row is None:
            raise ValueError("Cette session n'existe pas.")
        info = dict(row)
        for name in ("config", "versions"):
            info[name] = json.loads(info[name])
        details = conn.execute(
            "SELECT data FROM session_details WHERE session_id=?", (session_id,)
        ).fetchone()
        info["details"] = json.loads(details[0]) if details else {}
        metrics = conn.execute(
            "SELECT COUNT(*),AVG(latency),MAX(timestamp) FROM frames WHERE session_id=?",
            (session_id,),
        ).fetchone()
        info["metrics"] = {
            "frames": metrics[0],
            "mean_latency_ms": (metrics[1] or 0) * 1000,
            "fps": 1 / metrics[1] if metrics[1] else 0,
            "duration": metrics[2] or 0,
        }
        info["metrics"]["tracks"] = conn.execute(
            "SELECT COUNT(DISTINCT track_id) FROM points WHERE session_id=? AND "
            "json_extract(data,'$.state')='confirmed'",
            (session_id,),
        ).fetchone()[0]
        info["counts"] = [
            dict(row)
            for row in conn.execute(
                "SELECT json_extract(data,'$.rule_name') AS rule, "
                "json_extract(data,'$.label') AS label, json_extract(data,'$.kind') AS kind, "
                "json_extract(data,'$.direction') AS direction,COUNT(*) AS count "
                "FROM events WHERE session_id=? GROUP BY rule,label,kind,direction",
                (session_id,),
            )
        ]
        return info


def iter_rows(path: Path, session_id: str, table: str):
    if table not in {"points", "events", "frames"}:
        raise ValueError("Table inconnue.")
    order = "timestamp,id" if table == "events" else "frame"
    with connection(path) as conn:
        for row in conn.execute(
            f"SELECT * FROM {table} WHERE session_id=? ORDER BY {order}", (session_id,)
        ):
            yield dict(row)


def frame_points(path: Path, session_id: str, frame: int):
    with connection(path) as conn:
        return [
            json.loads(row[0])
            for row in conn.execute(
                "SELECT data FROM points WHERE session_id=? AND frame=?", (session_id, frame)
            )
        ]


def event_page(path: Path, session_id: str, offset=0, search=""):
    from vision.analysis.overlay import KINDS, LABELS

    term = search.casefold().strip()
    candidates = [term]
    if term:
        candidates.extend(k for k, v in {**KINDS, **LABELS}.items() if term in v.casefold())
    expressions = " OR ".join('lower(data) LIKE ? ESCAPE "\\"' for _ in candidates)
    patterns = [
        "%" + c.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        for c in candidates
    ]
    with connection(path) as conn:
        return [
            json.loads(r[0])
            for r in conn.execute(
                f"SELECT data FROM events WHERE session_id=? AND ({expressions}) "
                "ORDER BY timestamp,id LIMIT 500 OFFSET ?",
                [session_id, *patterns, offset],
            )
        ]
