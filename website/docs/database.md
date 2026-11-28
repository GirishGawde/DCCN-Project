# Database Design

SQLite, one file. Foreign keys are enabled with `PRAGMA foreign_keys = ON` on every connection. Column names use `snake_case`.

## Entity overview

```
routes 1---* stops
routes 1---* route_points
routes 1---* buses
runs   1---* run_buses *---1 buses
runs   1---* run_results
runs   1---* packets
runs   1---* alerts
```

## Schema

```sql
CREATE TABLE routes (
  id        INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,
  length_km REAL NOT NULL
);

CREATE TABLE stops (
  id       INTEGER PRIMARY KEY,
  route_id INTEGER NOT NULL REFERENCES routes(id),
  name     TEXT NOT NULL,
  pos      REAL NOT NULL CHECK (pos BETWEEN 0 AND 1),
  seq      INTEGER NOT NULL
);

CREATE TABLE route_points (
  route_id INTEGER NOT NULL REFERENCES routes(id),
  seq      INTEGER NOT NULL,
  lat      REAL NOT NULL,
  lon      REAL NOT NULL,
  PRIMARY KEY (route_id, seq)
);

CREATE TABLE buses (
  id       INTEGER PRIMARY KEY,
  route_id INTEGER NOT NULL REFERENCES routes(id),
  name     TEXT NOT NULL
);

CREATE TABLE runs (
  id         INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL,
  route_id   INTEGER NOT NULL REFERENCES routes(id),
  params     TEXT NOT NULL,          -- JSON of the request (link settings, seed, ticks)
  engine     TEXT NOT NULL,          -- 'cpp' or 'python', with version
  status     TEXT NOT NULL CHECK (status IN ('done', 'failed'))
);

CREATE TABLE run_buses (
  run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id INTEGER NOT NULL REFERENCES buses(id),
  PRIMARY KEY (run_id, bus_id)
);

CREATE TABLE run_results (
  run_id   INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id   INTEGER NOT NULL REFERENCES buses(id),
  strategy TEXT NOT NULL CHECK (strategy IN ('none', 'inorder', 'selective')),
  metrics  TEXT NOT NULL,            -- JSON: avgAgeS, maxAgeS, errorM, deliveryPct, overhead
  shown    TEXT NOT NULL,            -- JSON array of sequence numbers (or null) per tick
  age_s    TEXT NOT NULL,            -- JSON array of data age in seconds per tick
  PRIMARY KEY (run_id, bus_id, strategy)
);

CREATE TABLE packets (
  run_id       INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id       INTEGER NOT NULL REFERENCES buses(id),
  seq          INTEGER NOT NULL,
  sent_tick    INTEGER NOT NULL,
  arrival_tick INTEGER,              -- NULL if never arrived
  status       TEXT NOT NULL CHECK (status IN
               ('accepted','recovered','lost','corrupted','duplicate','skipped')),
  PRIMARY KEY (run_id, bus_id, seq)
);

CREATE TABLE alerts (
  id         INTEGER PRIMARY KEY,
  run_id     INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id     INTEGER REFERENCES buses(id),
  type       TEXT NOT NULL CHECK (type IN ('offline', 'high_loss', 'outage')),
  tick       INTEGER NOT NULL,
  message    TEXT NOT NULL
);

CREATE INDEX idx_packets_run ON packets(run_id, bus_id);
CREATE INDEX idx_alerts_run  ON alerts(run_id);
```

## Packet status meanings

The status is recorded for the **selective** strategy, which makes the decisions about each packet.

| Status | Meaning |
|---|---|
| `accepted` | Arrived intact on the first attempt |
| `recovered` | Missing at first, resent on request, then arrived intact |
| `lost` | Never arrived |
| `corrupted` | Arrived but failed the checksum |
| `duplicate` | A second copy of a sequence number already accepted |
| `skipped` | Missing, but too old to be worth requesting again |

## Seed data

- One route: "Panjim to Goa University", 6.0 km, six stops at positions 0.0, 0.2, 0.4, 0.6, 0.8, 1.0
- About 10 route points for the line shown on the map (coordinates are approximate and illustrative)
- Ten buses named "Bus 1" to "Bus 10" on that route

`seed.py` must be safe to run more than once (insert only if the tables are empty).

## Notes

- JSON columns are stored as text and parsed in the backend
- Deleting a run removes its results, packets, and alerts through `ON DELETE CASCADE`
- Back up the database file before changing the schema; for this project, deleting the file and re-seeding is acceptable
