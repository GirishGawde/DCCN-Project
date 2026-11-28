# BusTrack Project Technical Report & Implementation Dossier

**Course:** CMP-303 Data Communication and Computer Networks (DCCN)  
**Project Title:** BusTrack – Live Bus Tracking over Unreliable Wireless Telemetry Links  
**Submission Date:** 27 November 2026 (Updated: 29 November 2026)  
**Repository Working Directory:** `website/`  
**Target Audience:** Final Project Report Generator / Academic Reviewers  

---

## 1. Executive Summary & Problem Formulation

### 1.1 Problem Statement
In Intelligent Transportation Systems (ITS), public transit buses transmit periodic GPS telemetry updates over cellular/wireless links to a central dispatch and passenger display system. Real-world wireless channels exhibit significant non-idealities:
- **Packet Loss:** Random dropped transmissions due to multipath fading, interference, and cell tower handoffs.
- **Variable Latency & Jitter:** Buffering, queuing delays, and cellular scheduling variations.
- **Packet Corruption:** Bit flips caused by noise and low signal-to-noise ratio (SNR).
- **Out-of-Order Delivery & Duplicates:** Multi-path routing, link-layer retransmissions, and duplicate ACKs.
- **Network Outages (Dead Zones):** Extended periods where signal is completely lost (tunnels, valleys, urban canyons).

When designing telemetry transmission protocols, there is a fundamental trade-off between **reliability** (ensuring all packets arrive) and **timeliness/freshness** (ensuring the tracking screen displays current vehicle coordinates).

### 1.2 The Three Delivery Strategies Evaluated
BusTrack was engineered as a discrete-event simulation platform to benchmark and visualize three distinct transport strategies under identical channel conditions:

1. **`none` (Unreliable Datagram / UDP-like Best Effort):**
   - Transmits telemetry packets once with no acknowledgments (ACK) or retransmissions.
   - Packets corrupted or lost are dropped immediately.
   - **Trade-off:** Minimal protocol overhead ($0.75\times$), but under packet loss, tracking data becomes stale until the next successful transmission.
2. **`inorder` (Reliable In-Order Stream / TCP-like Go-Back-N):**
   - Guarantees complete, gapless sequence delivery in strict order.
   - If packet $k$ is dropped, all subsequent packets ($k+1, k+2, \dots$) must be buffered and cannot update the display until packet $k$ is successfully retransmitted and acknowledged.
   - **Trade-off:** High packet delivery completeness, but suffers severe **Head-of-Line (HoL) Blocking**. During burst losses or dead zones, displayed data age explodes (data age $>180\text{ s}$), causing massive tracking errors.
3. **`selective` (Selective Freshness / Sliding Window ARQ with Obsolescence Pruning):**
   - Senses packet arrival, tracks sequence numbers, and selectively retransmits only required updates while discarding obsolete telemetry once a newer update arrives.
   - If an older packet arrives after a newer packet has already updated the bus position, the older packet is ignored.
   - **Trade-off:** Balances protocol overhead while guaranteeing that the display always reflects the freshest available state, virtually eliminating HoL blocking latency.

---

## 2. System Architecture & Tech Stack

```
+-----------------------------------------------------------------------------------+
|                                 React SPA Frontend                                |
|  (Vite, React Router, ReplayContext, Canvas/SVG Schematic Map, Responsive Design)  |
+----------------------------------------+------------------------------------------+
                                         | HTTP / JSON REST APIs
                                         v
+-----------------------------------------------------------------------------------+
|                               Flask Backend Service                               |
|       (Modular Blueprints: health, routes, runs, alerts; Port 5000)               |
+-------------------+-----------------------------------+---------------------------+
                    |                                   |
                    v                                   v
+-----------------------------------+   +-------------------------------------------+
|          SQLite Database          |   |          Engine Adapter Layer             |
|          (bustrack.db)            |   |       (ENGINE_MODE: 'python' | 'cpp')     |
| - routes, stops, route_points     |   +---------------------+---------------------+
| - runs, buses, packets, alerts    |                         |
| - run_results (shown, ageS)       |            +------------+------------+
+-----------------------------------+            |                         |
                                                 v                         v
                                       +--------------------+   +-------------------+
                                       |   Python Engine    |   |    C++ Engine     |
                                       | (python_engine.py) |   | (bus_engine.exe)  |
                                       +--------------------+   +-------------------+
```

### 2.1 Backend Architecture
- **Framework:** Python Flask with modular blueprints (`app/routes/health.py`, `app/routes/routes.py`, `app/routes/runs.py`, `app/routes/alerts.py`).
- **Database:** SQLite relational store with schema defined in `backend/schema.sql`, managed via `backend/app/db.py`.
- **Dual-Engine Adapter (`engine_adapter.py`):**
  - Seamlessly toggles between the native Python engine (`python_engine.py`) and high-performance compiled C++ binary (`bus_engine.exe`).
  - Standardized JSON contract over `stdin` and `stdout` adhering to `docs/engine-interface.md`.
  - Configurable execution timeouts, subprocess process management, and standardized error mapping (HTTP 400 for bad input, HTTP 502 for engine failure).
- **PRNG Determinism:** All runs accept a `seed` parameter guaranteeing identical pseudo-random packet drops, corruption patterns, and delay jitter across runs for fair comparisons.

### 2.2 Frontend Architecture
- **Tooling:** Vite + React (JavaScript, JSX).
- **Styling & Design Tokens:** Pure CSS variables (`tokens.css`, `base.css`, `components.css`) supporting system-wide dark and light themes without external CDN dependencies.
- **Key Modules & Pages:**
  - `LivePage.jsx`: Live route schematic visualization (`RouteView`), bus marker animations, stop countdown display (`StopBoard`), and replay scrubbing controls (`ReplayControls`).
  - `LabPage.jsx`: Interactive simulation parameter configuration (`LinkControls`), live simulation runner, delivery strategy comparison table (`StrategyTable`), and telemetry age distribution chart (`AgeChart`).
  - `ControlPage.jsx`: Transit fleet dispatch operations dashboard, live vehicle health telemetry table, dynamic KPI status cards, and real-time network incident alerts (`AlertList`).
  - `HistoryPage.jsx`: Audit log of previous simulation runs with timezone-corrected timestamps, run detail inspection, and deletion management.
  - `AboutPage.jsx`: Pedagogical documentation explaining the network models, delivery strategies, and academic context.
- **Global Replay State (`ReplayContext.jsx`):**
  - Implements a global background ticker and replay engine.
  - Simulation replay state (play/pause, tick rate, scrubbing position, timeline data) persists across navigation, ensuring background simulation runs continuously when switching between views.

---

## 3. Key Issues Investigated, Root Causes & Fixes Applied

During the development, testing, and verification phases, several complex engineering challenges were systematically diagnosed and resolved:

### 3.1 Issue 1: Hardcoded vs. Dynamic Simulation Data
- **Problem:** Ambiguity regarding whether the frontend telemetry, stop arrivals, and packet counts were derived from static hardcoded JSON files.
- **Investigation & Finding:** Code inspection revealed that data is **100% dynamically generated**. Runs are created via `POST /api/runs`, passed through the simulation engine (Python or C++), persisted in the SQLite database (`runs`, `packets`, `run_results`, `alerts`), and delivered via REST endpoints (`/timeline`, `/board`, `/alerts`).

### 3.2 Issue 2: Live View Play Button & Scrubbing Synchronization
- **Problem:** Clicking the "Play" button in the Live view failed to animate the buses or advance the clock; scrubbing occasionally locked the replay clock.
- **Root Cause:** Replay state handlers were tied to local component state in `LivePage.jsx` and `useReplay.js` where state setter closures desynchronized interval timers.
- **Fix:** Architected `ReplayContext.jsx`, wrapping the entire application. Centralized `toggle()`, `setSpeed()`, `setTick()`, and `reset()` with immutable functional state transitions and clean `requestAnimationFrame`/`setInterval` lifecycle hooks.

### 3.3 Issue 3: Staggered Bus 2 Telemetry Starvation (Age ~210s at Tick 119)
- **Problem:** In Live view for Run #12 (0% loss), Bus 2 displayed a telemetry age of 210 seconds at tick 119, appearing as if transmissions ceased around tick 77.
- **Investigation:**
  1. Extracted Run #12 parameters from the SQLite database: Bus 1 started at tick 0; Bus 2 had a staggered start at tick 4 (`startTick: 4`).
  2. Inspected engine inputs: Bus 2 was configured for 116 packets starting at tick 4 up to tick 120.
  3. Inspected engine source code in both `services/python_engine.py` and `engine/src/simulator.cpp`.
- **Root Cause Identified:**
  - The telemetry age formula was written as:
    $$\text{age} = (t - \text{seq}) \times \text{tickSeconds}$$
  - For a bus starting at `startTick = 4`, packet sequence 0 is transmitted at tick 4. When evaluated at tick $t$, the elapsed time since generation was falsely calculated without the `startTick` offset. The engine also terminated the packet generation loop at `ticks - startTick` rather than continuing until the final tick of the trip.
- **Resolution:**
  - Fixed formula in both engines to:
    $$\text{age} = (t - (\text{startTick} + \text{seq})) \times \text{tickSeconds}$$
  - Ensured all buses continue transmitting until the trip termination tick ($t = \text{ticks}$).
  - Created an automated regression test in `tests/test_staggered_bus_age.py` verifying that two staggered buses (one starting at tick 4, 0% loss, no outage) both conclude with telemetry age $< 20\text{ s}$.

### 3.4 Issue 4: Stop Arrival Board Mechanics & ETA Differentiation
- **Problem:** Stop board needed to accurately display live passenger countdowns, sort multiple buses cleanly, and eliminate confusion between clock time and arrival countdowns.
- **Enhancements Implemented:**
  1. **Replay Mid-Trip Default:** Set initial replay tick for the board to mid-trip (~50% of the trip) and ensured it dynamically follows the replay clock in real-time.
  2. **Multi-Bus Ordering:** Added a dedicated "Bus" column and sorted rows primarily by stop sequence along the route, and secondarily by Bus ID.
  3. **Countdown Formatting:** Rendered `Actual` and `Predicted` as minutes:seconds (`m:ss`).
  4. **Signed Difference Clarification:** Rendered Difference with explicit sign and label:
     - `+m:ss late`: Prediction estimate is delayed/lagging behind real-time vehicle position due to network latency/packet staleness.
     - `-m:ss early`: Real-world bus is arriving earlier than estimated.
     - Documented that `Actual` represents the physical countdown to arrival (0:00 = bus at stop), not the current clock time.

### 3.5 Issue 5: History View Timezone Discrepancy
- **Problem:** History run table displayed proper dates but incorrect hours (shifted by the user's UTC offset, +5:30 IST).
- **Root Cause:** Backend saved UTC timestamps without an explicit `'Z'` suffix (e.g. `YYYY-MM-DD HH:MM:SS`), causing browser JavaScript `new Date()` to parse it as local time rather than UTC.
- **Fix:** Standardized backend timestamps to ISO 8601 UTC with `'Z'` suffix in `runs.py`, and updated frontend `formatDateTime()` in `src/lib/format.js` to perform proper locale-aware conversion.

### 3.6 Issue 6: Background Replay Continuation Across Tab Navigation
- **Problem:** Switching from Live view to Control dashboard or Lab paused the replay, requiring the user to restart playback.
- **Fix:** Converted `useReplay` into a top-level React Context (`ReplayContext.jsx`). The replay ticker now runs persistently in the background. Navigating between Live, Control, Lab, History, and About views preserves replay continuity, bus movement, and alert generation.

### 3.7 Issue 7: Control Dashboard Premature Packet Drop Display
- **Problem:** Upon opening the Control dashboard, the "Packets Dropped" KPI card and the fleet table "Packets Lost" column displayed final full-trip drops (e.g., 30 drops) immediately at tick 0 before the buses had even begun moving.
- **Root Cause:** In `ControlPage.jsx`, metrics were calculated from `runDetail.packetStatus`, which was a post-simulation static SQL aggregate (`GROUP BY status`) across all 120 ticks.
- **Fix:**
  - Extended backend `GET /api/runs/<id>` to include individual packet transmission event logs (`sentTick`, `arrivalTick`, `status`) per bus.
  - Updated `ControlPage.jsx` to dynamically filter packets up to `currentTick`:
    $$\text{liveLost} = \sum [p.\text{sentTick} \le \text{currentTick} \land (p.\text{status} \in \{\text{'lost'}, \text{'corrupted'}\})]$$
  - Drops now start at 0 at tick 0 and accumulate in real time as the replay progresses through loss and outage windows.

### 3.8 Issue 8: Alert Message Duplication ("Bus Bus") & Redundant Outage Alerts
- **Problem:** Active alerts in Control view displayed duplicated words: `"Bus Bus 2 silent for 6 ticks"` and `"Bus Bus 1 loss 50%"`, along with duplicate channel outage alerts.
- **Root Cause:** In `backend/app/routes/runs.py`, `bus['name']` was already formatted as `"Bus 1"`. The alert generator interpolated `f"Bus {bus['name']}"`, yielding `"Bus Bus 1"`. Furthermore, channel-wide outage alerts were inserted inside the bus iteration loop.
- **Fix:**
  - Sanitized string construction: `bus_name = bus['name'] if bus['name'].startswith('Bus') else f"Bus {bus['name']}"`.
  - Added frontend fallback regex in `AlertList.jsx` to ensure clean rendering.
  - Executed a database migration script updating 51 historical alert records in `backend/bustrack.db`.

---

## 4. Empirical Evaluation & Simulation Results Matrix

To rigorously benchmark the three delivery strategies, an automated matrix runner (`website/backend/scripts/run_matrix.py`) executed 6 standardized simulations with 3 buses over 120 ticks ($5\text{ s/tick}$, total trip duration $600\text{ s}$, seed 42, delay 2 ticks, jitter 3 ticks, corrupt 2%, duplicate 1%).

### 4.1 Master Results Table

| Run ID | Link Loss | Outage Window | Strategy | Avg Data Age (`avgAgeS`) | Max Data Age (`maxAgeS`) | Tracking Error (`errorM`) | Delivery Pct (`deliveryPct`) | Overhead |
| :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **#20** | **0%** | **Off** | `none` | 51.36 s | 310.00 s | 513.61 m | 68% | 0.75x |
| | | | `inorder` | 50.00 s | 310.00 s | 500.00 m | 53% | 0.82x |
| | | | **`selective`** | **47.58 s** | **310.00 s** | **475.83 m** | 59% | 0.76x |
| **#21** | **0%** | **Ticks 40–60** | `none` | 68.51 s | 325.00 s | 685.14 m | 63% | 0.75x |
| | | | `inorder` | 128.10 s | 355.00 s | 1280.97 m | 34% | 0.82x |
| | | | **`selective`** | **56.34 s** | **325.00 s** | **563.47 m** | 50% | 0.84x |
| **#22** | **10%** | **Off** | `none` | 52.28 s | 310.00 s | 522.78 m | 67% | 0.75x |
| | | | `inorder` | 56.03 s | 310.00 s | 560.28 m | 43% | 0.82x |
| | | | **`selective`** | **47.97 s** | **310.00 s** | **479.72 m** | 57% | 0.79x |
| **#23** | **10%** | **Ticks 40–60** | `none` | 65.65 s | 325.00 s | 656.53 m | 60% | 0.75x |
| | | | `inorder` | 135.18 s | 365.00 s | 1351.81 m | 30% | 0.82x |
| | | | **`selective`** | **56.55 s** | **325.00 s** | **565.56 m** | 50% | 0.83x |
| **#24** | **30%** | **Off** | `none` | 66.08 s | 335.00 s | 660.83 m | 58% | 0.75x |
| | | | `inorder` | 159.75 s | 355.00 s | 1597.50 m | 16% | 0.82x |
| | | | **`selective`** | **52.31 s** | **325.00 s** | **523.06 m** | 46% | 0.85x |
| **#25** | **30%** | **Ticks 40–60** | `none` | 65.75 s | 345.00 s | 657.50 m | 49% | 0.75x |
| | | | `inorder` | 189.23 s | 415.00 s | 1892.22 m | 14% | 0.82x |
| | | | **`selective`** | **58.20 s** | **325.00 s** | **581.94 m** | 41% | 0.83x |

### 4.2 Key Analytical Insights

1. **Selective Strategy Dominance in Freshness:**
   - In **every single test case** (100% of runs), `selective` achieved the **lowest average data age (`avgAgeS`)** and consequently the **lowest spatial tracking error (`errorM`)**.
   - Under heavy loss (30%) and a 20-tick outage (Run #25), `selective` maintained an average data age of **58.20 s** ($581.9\text{ m}$ tracking error), compared to **189.23 s** ($1,892.2\text{ m}$ tracking error) for `inorder`—a **$3.25\times$ improvement in telemetry freshness**.

2. **The Head-of-Line Blocking Failure of In-Order Delivery:**
   - While `inorder` attempts to provide reliability, its strict sequence enforcement is disastrous for live tracking over intermittent networks.
   - When the network undergoes an outage between ticks 40 and 60, `inorder` stalls the arrival timeline because missing packets from tick 40 prevent subsequent received packets from being applied. Even after the outage ends at tick 60, the display stays frozen until older packets are resolved, resulting in average data age soaring over **189 seconds**.

3. **Overhead vs. Freshness Trade-off:**
   - `none` consistently had the lowest transmission overhead ($0.75\times$) because it never retransmits.
   - However, `selective` delivers significantly fresher data (lower `avgAgeS`) with only a nominal overhead increase ($0.76\times$ to $0.85\times$), proving to be the optimal protocol architecture for live vehicular tracking.

---

## 5. Verification & Acceptance Testing Summary

### 5.1 C++ Engine Acceptance Checks (per `engine-interface.md` §8)

| Check | Objective | Input / Condition | Key Result Observed | Status |
| :---: | :--- | :--- | :--- | :---: |
| **Check 1** | Determinism | Identical input with seed 42 executed twice | Byte-for-byte identical JSON output hash | **PASS** |
| **Check 2** | Zero Loss Delivery | Loss 0%, delay 0, corrupt 0 | 100% packet delivery across all strategies; data age reflects transmission interval | **PASS** |
| **Check 3** | Corrupted Packets | Corrupt 20%, CRC/bit-check enabled | Corrupted packets marked in event log; never applied to shown position | **PASS** |
| **Check 4** | Duplicate Rejection | Duplicate 20% | Duplicate sequence numbers rejected; delivery percentage capped at 100% | **PASS** |
| **Check 5** | Staggered Bus Offset | 2 buses, Bus 2 `startTick: 4` | Telemetry ages for both buses conclude $<20\text{ s}$; no premature starvation | **PASS** |
| **Check 6** | Strategy Ordering | Loss 30%, outage on | $\text{avgAgeS}(\text{selective}) < \text{avgAgeS}(\text{none}) \ll \text{avgAgeS}(\text{inorder})$ | **PASS** |

### 5.2 System & API Test Cases (per `tasks.md`)

| # | Test Case Description | Test Input | Expected Behavior | Actual Verified Result | Status |
| :-: | :--- | :--- | :--- | :--- | :-: |
| **1** | Normal Link | Loss 0, no outage | All strategies show low data age | Low age for all (none 13.8s, inorder 12.3s, selective 12.3s; 100% delivery) | **PASS** |
| **2** | Moderate Loss | Loss 10, jitter 3 | Selective age lower than in-order | Selective age 16.9s < inorder 25.6s (none 22.8s) | **PASS** |
| **3** | Heavy Loss | Loss 30, outage on | Selective age much lower than in-order | Selective age 29.0s vs inorder 182.4s; selective delivery 36% > none 28% | **PASS** |
| **4** | Outage Window | Outage ticks 40 to 60 | Telemetry age rises; offline alert triggered | Age rose from 25s (tick 40) to 110s (tick 60); offline & outage alerts logged | **PASS** |
| **5** | Corruption Integrity | Corrupt 10% | Corrupted packets discarded | Corrupted packets counted in `packetStatus` and rejected by CRC check | **PASS** |
| **6** | Duplicate Handling | Duplicate 10% | No duplicate inflation | Duplicates dropped; delivery percentage capped at 100% | **PASS** |
| **7** | PRNG Determinism | Identical seed twice | Identical results | Byte-identical JSON; identical API summaries (16.08s vs 16.08s) | **PASS** |
| **8** | Input Validation | Loss 200% | HTTP 400 error | HTTP 400: `"loss must be between 0 and 60"` | **PASS** |
| **9** | Engine Failover | Invalid engine path | HTTP 502 error; site healthy | HTTP 502 with code `engine_failed`; `/api/health` remains 200 OK | **PASS** |
| **10**| Empty History | Brand new database | Clean empty state | `GET /api/runs` returns `[]`; frontend renders EmptyState component | **PASS** |
| **11**| Live Replay UI | Live view replay controls | Buses animate, stop board updates | Replay scrubber moves; countdown board tracks live clock; pause works | **PASS** |
| **12**| Responsive UI | 375 px mobile viewport | Responsive layout without spill | Responsive flex/grid reflow; zero horizontal scrolling at 375 px | **PASS** |

### 5.3 Automated Backend Pytest Suite
- **Command:** `pytest tests/ -v`
- **Result:** **29 passed in 4.09 seconds** (100% pass rate).
- **Test Modules:**
  - `tests/test_engine_adapter.py`: Determinism, zero loss, corrupt rejection, duplicate handling, adapter fallback, invalid engine handling.
  - `tests/test_runs.py`: CRUD operations, determinism, input validation boundaries (buses, ticks, loss, corrupt, jitter), route validation, timeline shape, stop board calculations.
  - `tests/test_staggered_bus_age.py`: Regression verification for multi-bus staggered starts.

### 5.4 Frontend Build Verification
- **Command:** `npm run build` (Vite production bundle)
- **Result:** **Built in 11.01 seconds** with zero compilation errors.

---

## 6. How to Run the Complete Project

### 6.1 Prerequisites
- Python 3.10+ (Standard library, `pip`, `venv`)
- Node.js 18+ and `npm`
- (Optional) C++17 compiler (GCC/Clang/MSVC) for building `engine/build/bus_engine.exe`

### 6.2 Running in Production Mode (Unified Single-Port Deployment)
```bash
# 1. Build Frontend Static Assets
cd website/frontend
npm install
npm run build

# 2. Seed Database & Launch Flask Backend
cd ../backend
python seed.py
python run.py
```
Open **`http://127.0.0.1:5000`** in your browser. Flask serves both the REST API endpoints (`/api/...`) and the production React frontend bundle from `website/frontend/dist`.

### 6.3 Running in Development Mode
```bash
# Terminal 1: Backend
cd website/backend
python seed.py
python run.py

# Terminal 2: Frontend
cd website/frontend
npm install
npm run dev
```
Open **`http://localhost:5173`** (Vite Dev Server with Hot Module Replacement).

### 6.4 Enabling the Compiled C++ Engine
```bash
# Windows PowerShell
$env:ENGINE_MODE="cpp"
$env:ENGINE_PATH="..\engine\build\bus_engine.exe"
python run.py

# Linux / macOS Bash
export ENGINE_MODE="cpp"
export ENGINE_PATH="../engine/build/bus_engine"
python run.py
```

---

## 7. Deliverables & File Manifest

| Path | Purpose |
| :--- | :--- |
| `website/backend/app/` | Flask web application source (routes, database utilities, config) |
| `website/backend/services/` | `python_engine.py` (simulator) and `engine_adapter.py` (engine bridge) |
| `website/backend/bustrack.db` | SQLite database storing simulation runs, packets, and results |
| `website/backend/tests/` | Comprehensive Pytest test suite (29 tests) |
| `website/frontend/src/pages/` | React pages (`LivePage`, `LabPage`, `ControlPage`, `HistoryPage`, `AboutPage`) |
| `website/frontend/src/context/`| `ReplayContext.jsx` persistent background simulation engine |
| `website/report/results.csv` | Raw numeric matrix benchmark output across all 6 runs |
| `website/report/results.md` | Formatted markdown comparative tables and findings |
| `website/report/report.md` | This master implementation dossier for final academic report creation |
| `website/docs/` | Complete architectural, API, and technical specifications |
