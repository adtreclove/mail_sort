import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime

DB_PATH = "tickets.db"
_db_lock = threading.Lock()


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False) 
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _db_lock:
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    gmail_message_id TEXT PRIMARY KEY,
                    ticketnummer TEXT,
                    stoerungsgrund TEXT,
                    datum TEXT,
                    kundennummer TEXT,
                    sender TEXT,
                    subject TEXT,
                    received_at TEXT,
                    internal_date INTEGER NOT NULL,
                    body TEXT,
                    created_at TEXT NOT NULL
                )
            """)

            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_ticketnummer_unique
                ON tickets(ticketnummer)
                WHERE ticketnummer IS NOT NULL
            """)



def save_ticket(record: dict):
    """Legt ein Ticket an oder aktualisiert es, wenn eine neuere E-Mail dazu kommt.

    Gibt True zurück, wenn etwas gespeichert wurde, sonst False.
    """
    now = datetime.utcnow().isoformat()

    with _db_lock:
        with get_connection() as conn:
            cursor = conn.cursor()

            # COALESCE: Fehlt ein Wert in der neuen E-Mail, bleibt der alte erhalten.
            # WHERE: Nur neuere E-Mails überschreiben, egal in welcher Reihenfolge sie ankommen.
            # DO NOTHING: Dieselbe E-Mail wird nie doppelt gespeichert.
            cursor.execute("""
                INSERT INTO tickets (
                    gmail_message_id,
                    ticketnummer,
                    stoerungsgrund,
                    datum,
                    kundennummer,
                    sender,
                    subject,
                    received_at,
                    internal_date,
                    body,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (ticketnummer) WHERE ticketnummer IS NOT NULL DO UPDATE SET
                    gmail_message_id = excluded.gmail_message_id,
                    stoerungsgrund = COALESCE(excluded.stoerungsgrund, tickets.stoerungsgrund),
                    datum = COALESCE(excluded.datum, tickets.datum),
                    kundennummer = COALESCE(excluded.kundennummer, tickets.kundennummer),
                    sender = excluded.sender,
                    subject = excluded.subject,
                    received_at = excluded.received_at,
                    internal_date = excluded.internal_date,
                    body = excluded.body
                WHERE excluded.internal_date > tickets.internal_date
                ON CONFLICT DO NOTHING
            """, (
                record["gmail_message_id"],
                record.get("ticketnummer"),
                record.get("stoerungsgrund"),
                record.get("datum"),
                record.get("kundennummer"),
                record.get("sender"),
                record.get("subject"),
                record.get("received_at"),
                record["internal_date"],
                record.get("body"),
                now
            ))

            return cursor.rowcount > 0


def get_all_tickets():
    with _db_lock:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ticketnummer, stoerungsgrund, datum, kundennummer, sender, subject, received_at
                FROM tickets
                ORDER BY created_at DESC
            """)
            return cursor.fetchall()
