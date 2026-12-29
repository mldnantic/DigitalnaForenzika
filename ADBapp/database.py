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
        """, (device_id, timestamp))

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
        """, (timestamp, session_id))


def save_artifact(
    session_id,
    artifact_type,
    file_path,
    sha256,
    collection_time
):
    with get_connection() as connection:
        cursor = connection.execute("""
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

        if cursor.rowcount != 1:
            raise ValueError(
                "Artifact was not recorded: session is not active."
            )


def get_session_details(session_id):
    with get_connection() as connection:
        connection.row_factory = sqlite3.Row

        cursor = connection.execute("""
            SELECT
                sessions.id AS session_id,
                sessions.start_time,
                sessions.end_time,
                sessions.status,
                devices.serial_number,
                devices.manufacturer,
                devices.brand,
                devices.model,
                devices.android_version
            FROM sessions
            JOIN devices
                ON sessions.device_id = devices.id
            WHERE sessions.id = ?
        """, (session_id,))

        result = cursor.fetchone()

        return dict(result) if result else None


def get_session_artifacts(session_id):
    with get_connection() as connection:
        connection.row_factory = sqlite3.Row

        cursor = connection.execute("""
            SELECT
                id,
                artifact_type,
                file_path,
                sha256,
                collection_time
            FROM artifacts
            WHERE session_id = ?
            ORDER BY collection_time, id
        """, (session_id,))

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

def get_latest_completed_session():
    with get_connection() as connection:
        cursor = connection.execute("""
            SELECT id
            FROM sessions
            WHERE status = 'completed'
            ORDER BY id DESC
            LIMIT 1
        """)

        result = cursor.fetchone()

        return result[0] if result else None

def get_active_sessions():
    """
    Returns all sessions that are still marked as active.
    """

    with get_connection() as connection:
        connection.row_factory = sqlite3.Row

        cursor = connection.execute("""
            SELECT
                sessions.id,
                sessions.start_time,
                devices.serial_number,
                devices.model
            FROM sessions
            JOIN devices
                ON sessions.device_id = devices.id
            WHERE sessions.status = 'active'
            ORDER BY sessions.id
        """)

        return [
            dict(row)
            for row in cursor.fetchall()
        ]


def interrupt_session(session_id):
    """
    Marks an active session as interrupted.
    """

    timestamp = datetime.now().astimezone().isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE sessions
            SET
                end_time = ?,
                status = 'interrupted'
            WHERE id = ?
              AND status = 'active'
        """, (
            timestamp,
            session_id
        ))

        if cursor.rowcount != 1:
            raise ValueError(
                "Session is not active or does not exist."
            )


def recover_interrupted_sessions():
    """
    Marks sessions left active by a previous application
    execution as interrupted.

    Returns the affected session IDs.
    """

    with get_connection() as connection:
        cursor = connection.execute("""
            SELECT id
            FROM sessions
            WHERE status = 'active'
            ORDER BY id
        """)

        session_ids = [
            row[0]
            for row in cursor.fetchall()
        ]

        if not session_ids:
            return []

        timestamp = datetime.now().astimezone().isoformat()

        connection.execute("""
            UPDATE sessions
            SET
                end_time = ?,
                status = 'interrupted'
            WHERE status = 'active'
        """, (timestamp,))

        return session_ids