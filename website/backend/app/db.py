"""
app/db.py – SQLite connection helper, init_db(), and query helpers.

Usage inside a request:
    from app.db import get_db
    db = get_db()
    rows = db.execute("SELECT * FROM routes").fetchall()

Foreign keys are enabled on every connection.
Rows are returned as sqlite3.Row objects (dict-like, accessed by column name).
"""
import os
import sqlite3
from pathlib import Path

import click
from flask import current_app, g


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    """Return the database connection for the current request (create if needed)."""
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        g.db = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
        # Always enable foreign keys; SQLite does not do this by default.
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def init_db():
    """Create all tables from schema.sql (IF NOT EXISTS – safe to call repeatedly)."""
    db = get_db()
    # schema.sql lives in the backend root, one level above app/
    schema_path = Path(current_app.root_path).parent / "schema.sql"
    with schema_path.open() as f:
        db.executescript(f.read())
    db.commit()


# ---------------------------------------------------------------------------
# CLI helper (flask init-db)
# ---------------------------------------------------------------------------

@click.command("init-db")
def init_db_command():
    """Create database tables from schema.sql."""
    init_db()
    click.echo("Database initialised.")


def register_db(app):
    """Attach the teardown and CLI command to the app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def query_one(sql: str, params: tuple = ()) -> sqlite3.Row | None:
    """Execute *sql* and return the first row, or None."""
    return get_db().execute(sql, params).fetchone()


def query_all(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    """Execute *sql* and return all rows."""
    return get_db().execute(sql, params).fetchall()


def execute(sql: str, params: tuple = ()) -> sqlite3.Cursor:
    """Execute *sql* (INSERT/UPDATE/DELETE) and return the cursor."""
    db = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur
