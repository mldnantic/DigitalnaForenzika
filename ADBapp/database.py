import sqlite3
from pathlib import Path
from datetime import datetime


DATABASE_PATH = (
    Path(__file__).resolve().parent / "forensics.db"
)


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                serial_number TEXT NOT NULL UNIQUE,
                manufacturer TEXT,
                brand TEXT,
                model TEXT,
                android_version TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                FOREIGN KEY (device_id)
                    REFERENCES devices(id)
            );

            CREATE TABLE IF NOT EXISTS artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                artifact_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                collection_time TEXT NOT NULL,
                FOREIGN KEY (session_id)
                    REFERENCES sessions(id)
            );
        """)


def save_device(
    serial_number,
    manufacturer,
    brand,
    model,
    android_version
):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO devices (
                serial_number,
                manufacturer,
                brand,
                model,
                android_version
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(serial_number)
            DO UPDATE SET
                manufacturer = excluded.manufacturer,
                brand = excluded.brand,
                model = excluded.model,
                android_version = excluded.android_version
        """, (
            serial_number,
            manufacturer,
            brand,
            model,
            android_version
        ))

        cursor = connection.execute(
            "SELECT id FROM devices WHERE serial_number = ?",
            (serial_number,)
        )

        return cursor.fetchone()[0]


def start_session(device_id):
    timestamp = datetime.now().astimezone().isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO sessions (
                device_id,
                start_time,
                status
            )
            VALUES (?, ?, 'active')
        """, (
            device_id,
            timestamp
        ))

        return cursor.lastrowid


def end_session(session_id):
    timestamp = datetime.now().astimezone().isoformat()

    with get_connection() as connection:
        connection.execute("""
            UPDATE sessions
            SET end_time = ?,
                status = 'completed'
            WHERE id = ?
              AND status = 'active'
        """, (
            timestamp,
            session_id
        ))


def save_artifact(
    session_id,
    artifact_type,
    file_path,
    sha256,
    collection_time
):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO artifacts (
                session_id,
                artifact_type,
                file_path,
                sha256,
                collection_time
            )
            SELECT ?, ?, ?, ?, ?
            WHERE EXISTS (
                SELECT 1
                FROM sessions
                WHERE id = ?
                  AND status = 'active'
            )
        """, (
            session_id,
            artifact_type,
            str(file_path),
            sha256,
            collection_time,
            session_id
        ))