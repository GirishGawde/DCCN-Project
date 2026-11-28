"""Reliable Live Bus Tracking over an Unreliable Network - backend.

One simulated bus sends one position packet per tick (1 tick = 5 s) over a lossy
link. Three delivery strategies are compared on the SAME network conditions:
  none      - UDP-like: show whatever arrived last, no recovery
  inorder   - TCP-like: retransmit everything, show positions only in order
  selective - checksum + sequence numbers + resend only if the gap is still fresh
"""
import json
import random
import sqlite3
from bisect import bisect_right
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static")
DB = "bus_tracker.db"

TICKS = 120          # packets sent per run
TICK_S = 5           # seconds per tick
SPEED = 1 / TICKS    # route progress per tick (bus finishes route in TICKS ticks)
ROUTE_KM = 6.0
MAX_AGE = 5          # selective: only request a resend if the gap is this fresh
OUTAGE = (40, 60)    # tunnel / dead zone window (ticks)
STOPS = [("Panjim Bus Stand", 0.0), ("Miramar", 0.2), ("Caranzalem", 0.4),
         ("Dona Paula Junction", 0.6), ("Bambolim", 0.8), ("Goa University", 1.0)]


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS stops(id INTEGER PRIMARY KEY, name TEXT, pos REAL);
        CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, created TEXT, params TEXT, results TEXT);
        CREATE TABLE IF NOT EXISTS packets(run_id INTEGER, seq INTEGER, sent INTEGER,
                                           arrival INTEGER, status TEXT);""")
        if not c.execute("SELECT 1 FROM stops").fetchone():
            c.executemany("INSERT INTO stops(name, pos) VALUES(?, ?)", STOPS)


def attempt(p, seq, k, send):
    """Send packet `seq` (attempt k) at tick `send`. Returns (arrival_tick | None, corrupted)."""
    r = random.Random(f"{p['seed']}-{seq}-{k}")
    lost = r.random() < p["loss"] or (p["outage"] and OUTAGE[0] <= send < OUTAGE[1])
    bad = r.random() < p["corrupt"]
    arrival = None if lost else send + p["delay"] + int(r.random() * (p["jitter"] + 1))
    return arrival, bad


def run_none(p):
    arr = []
    for s in range(TICKS):
        a, bad = attempt(p, s, 0, s)
        if a is not None and not bad:          # corrupted packets are not checked, but unusable ones dropped
            arr.append((a, s))
    arr.sort()
    shown, i, last = [], 0, None
    for t in range(TICKS):
        while i < len(arr) and arr[i][0] <= t:
            last = arr[i][1]                   # last to arrive wins, even if older (out of order)
            i += 1
        shown.append(last)
    return shown, len(arr) / TICKS, 1.0, None


def run_inorder(p):
    rto, prev, tx, deliver = 2 * p["delay"] + 2, 0, 0, []
    for s in range(TICKS):
        send, a = s, None
        for k in range(60):
            tx += 1
            a, bad = attempt(p, s, k, send)
            if a is not None and not bad:
                break
            a = None
            send += rto
        prev = max(prev, a if a is not None else send)   # head-of-line blocking
        deliver.append(prev)
    shown = []
    for t in range(TICKS):
        n = bisect_right(deliver, t)
        shown.append(n - 1 if n else None)
    return shown, 1.0, tx / TICKS, None


def run_selective(p):
    got, status, tx = {}, {}, TICKS
    for s in range(TICKS):
        a, bad = attempt(p, s, 0, s)
        if a is not None and not bad:
            got[s], status[s] = a, "accepted"
        else:
            status[s] = "corrupted" if bad and a is not None else "lost"
    for s in range(TICKS):
        if s in got:
            continue
        later = [got[x] for x in got if x > s]
        if not later:
            continue
        notice = min(later)                    # receiver sees a gap when a newer packet arrives
        if notice - s <= MAX_AGE:              # still fresh enough to be worth resending
            tx += 1
            a, bad = attempt(p, s, 1, notice + p["delay"])
            if a is not None and not bad:
                got[s], status[s] = a, "recovered"
                continue
        status[s] = "skipped" if notice - s > MAX_AGE else status[s]
    shown = []
    for t in range(TICKS):
        ok = [s for s, a in got.items() if a <= t]
        shown.append(max(ok) if ok else None)  # newest accepted packet, so order is fixed
    return shown, len(got) / TICKS, tx / TICKS, status


def metrics(shown):
    age = [(t - s) if s is not None else t + 1 for t, s in enumerate(shown)]
    return {"avg_age_s": round(sum(age) / TICKS * TICK_S, 1),
            "max_age_s": max(age) * TICK_S,
            "error_m": round(sum(age) / TICKS * SPEED * ROUTE_KM * 1000),
            "timeline": [a * TICK_S for a in age]}


def stop_board(shown_at_now, now):
    """True vs predicted arrival (seconds) for stops still ahead of the bus."""
    prog = shown_at_now * SPEED if shown_at_now is not None else 0
    rows = []
    for name, pos in STOPS:
        if pos > now * SPEED:
            rows.append({"stop": name, "true_s": round((pos - now * SPEED) / SPEED * TICK_S),
                         "predicted_s": round((pos - prog) / SPEED * TICK_S)})
    return rows


@app.get("/")
def home():
    return send_from_directory("static", "index.html")


@app.post("/api/simulate")
def simulate():
    d = request.get_json(silent=True) or {}
    p = {"loss": float(d.get("loss", 10)) / 100, "delay": int(d.get("delay", 2)),
         "jitter": int(d.get("jitter", 3)), "corrupt": float(d.get("corrupt", 2)) / 100,
         "outage": bool(d.get("outage", True)), "seed": int(d.get("seed", 42))}
    now, out, status = 60, {}, {}
    for name, fn in (("none", run_none), ("inorder", run_inorder), ("selective", run_selective)):
        shown, delivery, overhead, st = fn(p)
        out[name] = metrics(shown)
        out[name].update(delivery_pct=round(delivery * 100), overhead=round(overhead, 2),
                         board=stop_board(shown[now], now))
        if st:
            status = st
    with db() as c:
        run_id = c.execute("INSERT INTO runs(created, params, results) VALUES(?,?,?)",
                           (datetime.now().isoformat(timespec="seconds"), json.dumps(p),
                            json.dumps({k: {m: v[m] for m in ("avg_age_s", "delivery_pct", "overhead")}
                                        for k, v in out.items()}))).lastrowid
        c.executemany("INSERT INTO packets VALUES(?,?,?,?,?)",
                      [(run_id, s, s, None, st) for s, st in status.items()])
    counts = {}
    for st in status.values():
        counts[st] = counts.get(st, 0) + 1
    return jsonify(run_id=run_id, results=out, packet_status=counts)


@app.get("/api/runs")
def runs():
    with db() as c:
        rows = c.execute("SELECT id, created, params, results FROM runs ORDER BY id DESC LIMIT 8").fetchall()
    return jsonify([{"id": r["id"], "created": r["created"], "params": json.loads(r["params"]),
                     "results": json.loads(r["results"])} for r in rows])


init_db()
if __name__ == "__main__":
    app.run(debug=True)
