"""
database.py - Opens the SQLite connection and creates the tables.
"""
import os
import sqlite3

from flask import current_app, g


def get_db():
    """Return one database connection per request (stored on Flask's `g`)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # access columns by name: row["email"]
    return g.db


def close_db(error=None):
    """Close the connection at the end of every request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE,
    email      TEXT NOT NULL UNIQUE,
    password   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL,
    reference_number  TEXT NOT NULL UNIQUE,
    sender_name       TEXT NOT NULL,
    beneficiary_name  TEXT NOT NULL,
    account_number    TEXT NOT NULL,
    ifsc_code         TEXT NOT NULL,
    transaction_type  TEXT NOT NULL CHECK (transaction_type IN ('RTGS', 'NEFT')),
    amount            REAL NOT NULL,
    bank_charge       REAL NOT NULL,
    gst               REAL NOT NULL,
    total_amount      REAL NOT NULL,
    status            TEXT NOT NULL DEFAULT 'Success',
    created_at        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
"""


def init_db(app):
    """Create the instance folder and tables if they don't exist yet."""
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    with sqlite3.connect(app.config["DATABASE"]) as conn:
        conn.executescript(SCHEMA)
    app.teardown_appcontext(close_db)
