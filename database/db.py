import sqlite3
import os

from flask import current_app, g


def get_db():

    if "db" not in g:

        db_path = os.path.join(
            current_app.instance_path,
            current_app.config["DATABASE_NAME"]
        )

        g.db = sqlite3.connect(db_path)

        g.db.row_factory = sqlite3.Row

        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):

    db = g.pop("db", None)

    if db is not None:
        db.close()