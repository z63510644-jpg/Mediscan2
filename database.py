"""
MediNova - SQLite database helpers
Demo storage only. Avoid storing real patient information.
"""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path(__file__).parent / "medinova.db"


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with rows accessible by column name."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    """Create the analyses table if it does not already exist."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                specialty TEXT NOT NULL,
                symptoms TEXT,
                medical_history TEXT,
                lab_values TEXT,
                result_title TEXT,
                result_details TEXT,
                recommendations TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def save_analysis(data: Dict[str, Any]) -> int:
    """Save one demo analysis and return its database ID."""
    fields = (
        "patient_name", "age", "gender", "specialty", "symptoms",
        "medical_history", "lab_values", "result_title", "result_details",
        "recommendations",
    )
    values = [data.get(field) for field in fields]

    with get_connection() as connection:
        cursor = connection.execute(
            f"""
            INSERT INTO analyses ({", ".join(fields)})
            VALUES ({", ".join(["?"] * len(fields))})
            """,
            values,
        )
        connection.commit()
        return int(cursor.lastrowid)


def get_analysis(analysis_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single analysis by ID."""
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()
    return dict(row) if row else None


def get_recent_analyses(limit: int = 10) -> List[Dict[str, Any]]:
    """Return newest analyses first."""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, patient_name, age, specialty, result_title, created_at
            FROM analyses
            ORDER BY id DESC
            LIMIT ?
            """,
            (max(1, int(limit)),),
        ).fetchall()
    return [dict(row) for row in rows]


def get_analysis_count() -> int:
    """Return total number of saved analyses."""
    with get_connection() as connection:
        row = connection.execute("SELECT COUNT(*) AS total FROM analyses").fetchone()
    return int(row["total"])


def delete_analysis(analysis_id: int) -> bool:
    """Delete an analysis. Returns True if a row was removed."""
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM analyses WHERE id = ?",
            (analysis_id,),
        )
        connection.commit()
    return cursor.rowcount > 0
