import sqlite3
from typing import Optional

from src import config
from src.models import PropertyRecord


class HistoryRepository:
    def __init__(self, db_path: Optional[str] = None) -> None:
        self.db_path = db_path or str(config.DB_PATH)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    google_url TEXT,
                    latitude REAL,
                    longitude REAL,
                    chiban TEXT,
                    address TEXT,
                    word_path TEXT,
                    created_at TEXT
                )
                """
            )

    def save(self, record: PropertyRecord) -> PropertyRecord:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO records
                    (google_url, latitude, longitude, chiban, address, word_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.google_url,
                    record.latitude,
                    record.longitude,
                    record.chiban,
                    record.address,
                    record.word_path,
                    record.created_at,
                ),
            )
            record.id = cursor.lastrowid
        return record

    def list_all(self, limit: int = 100) -> list[PropertyRecord]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, google_url, latitude, longitude, chiban, address, word_path, created_at
                FROM records
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            PropertyRecord(
                id=row[0],
                google_url=row[1],
                latitude=row[2],
                longitude=row[3],
                chiban=row[4],
                address=row[5],
                word_path=row[6],
                created_at=row[7],
            )
            for row in rows
        ]

    def get_by_id(self, record_id: int) -> Optional[PropertyRecord]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, google_url, latitude, longitude, chiban, address, word_path, created_at
                FROM records WHERE id = ?
                """,
                (record_id,),
            ).fetchone()

        if not row:
            return None
        return PropertyRecord(
            id=row[0],
            google_url=row[1],
            latitude=row[2],
            longitude=row[3],
            chiban=row[4],
            address=row[5],
            word_path=row[6],
            created_at=row[7],
        )
