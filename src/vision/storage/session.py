import json
import sqlite3
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from vision.core.models import AnalysisConfig, TrackPoint


class SessionStore:
    """Une transaction par frame : aucune trajectoire perdue silencieusement."""

    def __init__(self, path: Path, source: str, config: AnalysisConfig):
        self.connection = sqlite3.connect(path)
        self.id = str(uuid4())
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, source TEXT, config TEXT, versions TEXT,
                status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS points (
                session_id TEXT, track_id INTEGER, frame INTEGER, timestamp REAL,
                data TEXT, PRIMARY KEY(session_id, track_id, frame));
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY, session_id TEXT, timestamp REAL, data TEXT);
            CREATE TABLE IF NOT EXISTS session_details (
                session_id TEXT PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS frames (
                session_id TEXT, frame INTEGER, timestamp REAL, latency REAL,
                detections TEXT, PRIMARY KEY(session_id,frame));
            CREATE INDEX IF NOT EXISTS event_session ON events(session_id,timestamp);
            CREATE INDEX IF NOT EXISTS point_frame ON points(session_id,frame);
        """)
        versions = {
            name: version(name)
            for name in ("vision-desktop", "numpy", "scipy", "opencv-python", "ultralytics")
        }
        with self.connection:
            self.connection.execute(
                "INSERT INTO sessions(id,source,config,versions,status) VALUES (?,?,?,?,?)",
                (self.id, source, config.model_dump_json(), json.dumps(versions), "running"),
            )

    def append(self, points: list[TrackPoint]):
        with self.connection:
            self.connection.executemany(
                "INSERT INTO points VALUES (?,?,?,?,?)",
                [
                    (
                        self.id,
                        point.track_id,
                        point.frame,
                        point.timestamp,
                        json.dumps(asdict(point)),
                    )
                    for point in points
                ],
            )

    def set_details(self, details: dict):
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO session_details VALUES (?,?)",
                (self.id, json.dumps(details, ensure_ascii=False)),
            )

    def append_result(self, result):
        with self.connection:
            self.connection.executemany(
                "INSERT INTO points VALUES (?,?,?,?,?)",
                [
                    (self.id, p.track_id, p.frame, p.timestamp, json.dumps(asdict(p)))
                    for p in result.points
                ],
            )
            self.connection.executemany(
                "INSERT INTO events VALUES (?,?,?,?)",
                [
                    (
                        e.id,
                        self.id,
                        e.timestamp,
                        json.dumps({**asdict(e), "session_id": self.id}, ensure_ascii=False),
                    )
                    for e in result.events
                ],
            )
            self.connection.execute(
                "INSERT INTO frames VALUES (?,?,?,?,?)",
                (
                    self.id,
                    result.frame.index,
                    result.frame.timestamp,
                    result.latency_seconds,
                    json.dumps([asdict(d) for d in result.detections]),
                ),
            )

    def close(self, status: str):
        try:
            with self.connection:
                self.connection.execute(
                    "UPDATE sessions SET status=? WHERE id=?", (status, self.id)
                )
        finally:
            self.connection.close()
