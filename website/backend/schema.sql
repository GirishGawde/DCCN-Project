-- Live Bus Tracker – SQLite schema
-- Run once; db.py calls init_db() which executes this file.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS routes (
  id        INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,
  length_km REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS stops (
  id       INTEGER PRIMARY KEY,
  route_id INTEGER NOT NULL REFERENCES routes(id),
  name     TEXT NOT NULL,
  pos      REAL NOT NULL CHECK (pos BETWEEN 0 AND 1),
  seq      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS route_points (
  route_id INTEGER NOT NULL REFERENCES routes(id),
  seq      INTEGER NOT NULL,
  lat      REAL NOT NULL,
  lon      REAL NOT NULL,
  PRIMARY KEY (route_id, seq)
);

CREATE TABLE IF NOT EXISTS buses (
  id       INTEGER PRIMARY KEY,
  route_id INTEGER NOT NULL REFERENCES routes(id),
  name     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
  id         INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL,
  route_id   INTEGER NOT NULL REFERENCES routes(id),
  params     TEXT NOT NULL,   -- JSON of the request (link settings, seed, ticks)
  engine     TEXT NOT NULL,   -- 'cpp' or 'python', with version
  status     TEXT NOT NULL CHECK (status IN ('done', 'failed'))
);

CREATE TABLE IF NOT EXISTS run_buses (
  run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id INTEGER NOT NULL REFERENCES buses(id),
  PRIMARY KEY (run_id, bus_id)
);

CREATE TABLE IF NOT EXISTS run_results (
  run_id   INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id   INTEGER NOT NULL REFERENCES buses(id),
  strategy TEXT NOT NULL CHECK (strategy IN ('none', 'inorder', 'selective')),
  metrics  TEXT NOT NULL,  -- JSON: avgAgeS, maxAgeS, errorM, deliveryPct, overhead
  shown    TEXT NOT NULL,  -- JSON array of sequence numbers (or null) per tick
  age_s    TEXT NOT NULL,  -- JSON array of data age in seconds per tick
  PRIMARY KEY (run_id, bus_id, strategy)
);

CREATE TABLE IF NOT EXISTS packets (
  run_id       INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id       INTEGER NOT NULL REFERENCES buses(id),
  seq          INTEGER NOT NULL,
  sent_tick    INTEGER NOT NULL,
  arrival_tick INTEGER,          -- NULL if never arrived
  status       TEXT NOT NULL CHECK (status IN
               ('accepted','recovered','lost','corrupted','duplicate','skipped')),
  PRIMARY KEY (run_id, bus_id, seq)
);

CREATE TABLE IF NOT EXISTS alerts (
  id         INTEGER PRIMARY KEY,
  run_id     INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  bus_id     INTEGER REFERENCES buses(id),
  type       TEXT NOT NULL CHECK (type IN ('offline', 'high_loss', 'outage')),
  tick       INTEGER NOT NULL,
  message    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_packets_run ON packets(run_id, bus_id);
CREATE INDEX IF NOT EXISTS idx_alerts_run  ON alerts(run_id);
