import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "sushruta.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS child_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            parent_contact TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY (child_id) REFERENCES child_profile(id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS symptom_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER NOT NULL,
            symptom TEXT NOT NULL,
            note TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY (child_id) REFERENCES child_profile(id)
        )
        """
    )
    conn.commit()
    conn.close()


def save_profile(name, age, parent_contact):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM child_profile WHERE lower(name) = lower(?)",
        (name.strip(),),
    )
    row = cur.fetchone()

    if row:
        child_id = row["id"]
        cur.execute(
            """
            UPDATE child_profile
            SET age = ?, parent_contact = ?
            WHERE id = ?
            """,
            (age, parent_contact.strip(), child_id),
        )
    else:
        cur.execute(
            """
            INSERT INTO child_profile (name, age, parent_contact)
            VALUES (?, ?, ?)
            """,
            (name.strip(), age, parent_contact.strip()),
        )
        child_id = cur.lastrowid

    conn.commit()
    conn.close()
    return child_id


def get_profile(child_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM child_profile WHERE id = ?", (child_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_latest_profile():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM child_profile ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def save_chat(child_id, role, message):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO chat_history (child_id, role, message, time)
        VALUES (?, ?, ?, ?)
        """,
        (child_id, role, message, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def get_chat(child_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT role, message, time
        FROM chat_history
        WHERE child_id = ?
        ORDER BY id
        """,
        (child_id,),
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows


def save_symptom_note(child_id, symptom, note):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO symptom_notes (child_id, symptom, note, time)
        VALUES (?, ?, ?, ?)
        """,
        (
            child_id,
            symptom,
            note,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()


def get_symptom_notes(child_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT symptom, note, time
        FROM symptom_notes
        WHERE child_id = ?
        ORDER BY id DESC
        """,
        (child_id,),
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows
