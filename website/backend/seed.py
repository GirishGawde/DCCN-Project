"""
seed.py – Insert the demo route, stops, route points, and buses.

Safe to run more than once: inserts only when the tables are empty.
Run from the backend/ directory:
    python seed.py
"""
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration – mirror what app/config.py uses
# ---------------------------------------------------------------------------
DATABASE_PATH = os.environ.get("DATABASE_PATH", "bustrack.db")
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

# ---------------------------------------------------------------------------
# Seed data (from database.md)
# ---------------------------------------------------------------------------

ROUTE = {"name": "Panjim to Goa University", "length_km": 6.0}

STOPS = [
    {"name": "Panjim Bus Stand",         "pos": 0.0, "seq": 1},
    {"name": "Miramar Circle",            "pos": 0.2, "seq": 2},
    {"name": "Caranzalem",               "pos": 0.4, "seq": 3},
    {"name": "Dona Paula Junction",      "pos": 0.6, "seq": 4},
    {"name": "St. Cruz",                 "pos": 0.8, "seq": 5},
    {"name": "Goa University",           "pos": 1.0, "seq": 6},
]

# Approximate GPS coordinates along the Panjim → Goa University corridor
ROUTE_POINTS = [
    {"seq": 1,  "lat": 15.4989, "lon": 73.8278},   # Panjim Bus Stand
    {"seq": 2,  "lat": 15.4941, "lon": 73.8220},
    {"seq": 3,  "lat": 15.4897, "lon": 73.8172},   # Miramar area
    {"seq": 4,  "lat": 15.4852, "lon": 73.8134},
    {"seq": 5,  "lat": 15.4800, "lon": 73.8083},   # Caranzalem area
    {"seq": 6,  "lat": 15.4751, "lon": 73.8030},
    {"seq": 7,  "lat": 15.4700, "lon": 73.7985},   # Dona Paula Junction
    {"seq": 8,  "lat": 15.4645, "lon": 73.7960},
    {"seq": 9,  "lat": 15.4590, "lon": 73.7935},   # St. Cruz area
    {"seq": 10, "lat": 15.4530, "lon": 73.7900},   # Goa University
]

BUSES = [f"Bus {i}" for i in range(1, 11)]   # Bus 1 … Bus 10


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_connection() -> sqlite3.Connection:
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_schema(db: sqlite3.Connection):
    with SCHEMA_PATH.open() as f:
        db.executescript(f.read())
    db.commit()
    print("  Schema applied (IF NOT EXISTS – existing tables untouched).")


def seed(db: sqlite3.Connection):
    # Only seed when routes table is empty
    count = db.execute("SELECT COUNT(*) FROM routes").fetchone()[0]
    if count > 0:
        print("  Tables already contain data – skipping seed.")
        return

    # Insert route
    cur = db.execute(
        "INSERT INTO routes (name, length_km) VALUES (?, ?)",
        (ROUTE["name"], ROUTE["length_km"]),
    )
    route_id = cur.lastrowid
    print(f"  Inserted route id={route_id}: {ROUTE['name']}")

    # Insert stops
    for stop in STOPS:
        db.execute(
            "INSERT INTO stops (route_id, name, pos, seq) VALUES (?, ?, ?, ?)",
            (route_id, stop["name"], stop["pos"], stop["seq"]),
        )
    print(f"  Inserted {len(STOPS)} stops.")

    # Insert route points
    for pt in ROUTE_POINTS:
        db.execute(
            "INSERT INTO route_points (route_id, seq, lat, lon) VALUES (?, ?, ?, ?)",
            (route_id, pt["seq"], pt["lat"], pt["lon"]),
        )
    print(f"  Inserted {len(ROUTE_POINTS)} route points.")

    # Insert buses
    for name in BUSES:
        db.execute(
            "INSERT INTO buses (route_id, name) VALUES (?, ?)",
            (route_id, name),
        )
    print(f"  Inserted {len(BUSES)} buses.")

    db.commit()
    print("  Seed complete.")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print(f"Database: {Path(DATABASE_PATH).resolve()}")
    db = get_connection()
    try:
        init_schema(db)
        seed(db)
    finally:
        db.close()
    print("Done.")
