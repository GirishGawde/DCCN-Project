# BusTrack: Live Bus Tracking over Unreliable Wireless Links

> **CMP-303 Data Communication and Computer Networks (DCCN) Project**  
> A full-stack transit simulation platform benchmarking transport protocols (`none`, `inorder`, `selective`) across lossy, jittery wireless channels with real-time visualization, fleet dispatch dashboard, and dual-engine architecture.

---

## 🚌 Overview

Public transit tracking systems depend on timely GPS telemetry sent over cellular and wireless channels. These channels introduce random packet drop, variable delay/jitter, bit-flip corruption, and complete signal blackouts (tunnels, urban canyons).

BusTrack investigates the fundamental trade-off between **reliability** (ensuring all packets arrive) and **timeliness/freshness** (ensuring display coordinates reflect current vehicle location). It implements and compares three data delivery strategies:

1. **`none` (Unreliable Datagram / UDP-like):**
   - Transmits telemetry packets once without ACKs or retransmissions. Corrupted or dropped packets are permanently lost.
   - **Trade-off:** Minimal overhead ($0.75\times$), but tracking data becomes stale under heavy network loss until the next transmission.
2. **`inorder` (Reliable In-Order Stream / TCP-like Go-Back-N):**
   - Enforces strict sequence delivery. If packet $k$ is dropped, subsequent packets are held back until packet $k$ is retransmitted and acknowledged.
   - **Trade-off:** High packet delivery completeness, but causes severe **Head-of-Line (HoL) Blocking**. Under outages, data age explodes ($>180\text{ s}$), leading to massive tracking errors.
3. **`selective` (Selective Freshness / Sliding Window ARQ with Obsolescence Pruning):**
   - Senses packet arrival, tracks sequence numbers, and selectively retransmits only required updates while discarding obsolete telemetry once newer coordinates arrive.
   - **Trade-off:** Minimizes average data age and tracking error across all channel conditions while keeping protocol overhead low ($0.76\times - 0.85\times$).

---

## 📂 Repository Structure

```
Live_Bus/
├── README.md               # Master project overview & setup guide (this file)
├── .gitignore              # Git ignore rules (node_modules, .venv, build, etc.)
├── bus_network.pkt         # Cisco Packet Tracer network topology file
├── engine/                 # Standalone C++17 simulation engine
│   ├── src/                # C++ source (framing, CRC-16, RNG, strategies, JSON I/O)
│   ├── tests/              # Benchmark input test vectors
│   ├── CMakeLists.txt      # Build configuration for C++ binary
│   └── README.md           # Engine architecture and build instructions
├── packet-tracer/          # Packet Tracer assets and network topology diagrams
├── report/                 # Simulation benchmarks and project documentation
│   ├── results.csv         # Matrix test results across 6 network conditions
│   ├── results.md          # Formatted Markdown benchmark tables
│   └── report.md           # Comprehensive technical dossier for final submission
└── website/                # Web application platform
    ├── backend/            # Flask REST API service
    │   ├── app/            # Modular blueprints (health, routes, runs, alerts)
    │   ├── services/       # Python simulator & dual-engine adapter
    │   ├── tests/          # Pytest suite (29 automated unit & regression tests)
    │   ├── schema.sql      # SQLite relational schema
    │   ├── seed.py         # Database seeding script (route, stops, buses)
    │   └── run.py          # Unified entry point (API + static SPA hosting)
    ├── frontend/           # React SPA frontend (Vite, CSS tokens, SVG map)
    │   ├── src/pages/      # Live, Lab, Control, History, and About views
    │   ├── src/context/    # Persistent ReplayContext for background replay
    │   └── package.json    # Frontend dependencies and scripts
    └── docs/               # Detailed technical specifications and API contracts
```

---

## ⚡ Quickstart Guide

### 1. Prerequisites
- **Python 3.10+**
- **Node.js 18+** & `npm`
- *(Optional)* C++17 compiler (GCC, Clang, or MSVC) for the native C++ engine

---

### 2. Run as a Single Application (Recommended)

You can build the frontend once and have Flask serve both the API and the React SPA on a single port (`http://127.0.0.1:5000`):

```bash
# Step A: Build Frontend Static Bundle
cd website/frontend
npm install
npm run build

# Step B: Setup Backend & Launch
cd ../backend
python -m venv .venv

# Activate virtual environment:
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Windows (Command Prompt):
# .venv\Scripts\activate.bat
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
python seed.py
python run.py
```

Open your browser at **`http://127.0.0.1:5000`**.

---

### 3. Run in Development Mode (Two Terminals)

For hot-reloading on both frontend and backend:

**Terminal 1 (Backend API):**
```bash
cd website/backend
python -m venv .venv
.venv\Scripts\Activate.ps1    # or source .venv/bin/activate
pip install -r requirements.txt
python seed.py
python run.py
```
*Backend runs on `http://127.0.0.1:5000`.*

**Terminal 2 (Frontend with Hot-Reload):**
```bash
cd website/frontend
npm install
npm run dev
```
*Frontend runs on `http://localhost:5173` (requests to `/api/*` are proxied to port 5000).*

---

### 4. Enable Native C++ Simulation Engine (Optional)

By default, the backend runs the built-in Python simulation engine (`ENGINE_MODE=python`). To switch to the high-performance compiled C++ binary:

1. **Compile the engine:**
   ```bash
   cd engine
   mkdir build
   cd build
   cmake ..
   cmake --build . --config Release
   ```
   *(Or with GCC: `g++ -std=c++17 -O2 -o build/bus_engine.exe src/*.cpp`)*

2. **Configure environment variables and start:**
   ```bash
   # Windows PowerShell:
   $env:ENGINE_MODE="cpp"
   $env:ENGINE_PATH="..\engine\build\bus_engine.exe"
   cd website/backend
   python run.py
   ```

---

## 🧪 Testing & Verification

### Run Backend Automated Tests
The backend test suite covers API endpoints, input validation, PRNG determinism, strategy ordering, and regression cases:

```bash
cd website/backend
python -m pytest tests/ -v
```
*(All 29 tests pass with zero warnings/errors).*

### Run C++ Engine Acceptance Checks
Verify the C++ binary against the standard test inputs:

```bash
cd engine
./build/bus_engine < tests/input_loss0.json
./build/bus_engine --verbose < tests/input_loss30_outage.json
```

### Reproduce Simulation Matrix Benchmarks
To run the automated 6-run benchmark matrix:
```bash
cd website/backend
python scripts/run_matrix.py
```
Results are saved to `report/results.csv` and `report/results.md`.

---

## 📊 Benchmark Summary (The 6 Standard Runs)

| Run | Loss | Outage Window | Lowest Data Age (`avgAgeS`) | Highest Delivery | Lowest Overhead |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **0%** | Off | **`selective` (47.58 s)** | `none` (68%) | `none` (0.75x) |
| **#2** | **0%** | Ticks 40–60 | **`selective` (56.34 s)** | `none` (63%) | `none` (0.75x) |
| **#3** | **10%** | Off | **`selective` (47.97 s)** | `none` (67%) | `none` (0.75x) |
| **#4** | **10%** | Ticks 40–60 | **`selective` (56.55 s)** | `none` (60%) | `none` (0.75x) |
| **#5** | **30%** | Off | **`selective` (52.31 s)** | `none` (58%) | `none` (0.75x) |
| **#6** | **30%** | Ticks 40–60 | **`selective` (58.20 s)** | `none` (49%) | `none` (0.75x) |

**Key Finding:** `selective` consistently outperforms `inorder` under lossy conditions, maintaining average data age under **59 seconds** even during outages, whereas `inorder` explodes past **189 seconds** due to Head-of-Line blocking.

---

## 📑 Detailed Documentation

- **[Master Technical Dossier](report/report.md):** Complete project summary, mathematical formulations, bug investigations, and results analysis.
- **[Benchmark Results](report/results.md):** Detailed tables for all 6 simulation runs.
- **[System Architecture](website/docs/architecture.md):** Architectural diagrams and data flow.
- **[API Specification](website/docs/api.md):** REST endpoints, parameter ranges, and JSON responses.
- **[Engine Interface Contract](website/docs/engine-interface.md):** Binary framing, CRC-16, and JSON schema.
- **[C++ Engine Guide](engine/README.md):** C++ engine module breakdown and CLI flags.

---

## 👥 Authors & Academic Context
- **Course:** CMP-303 Data Communication and Computer Networks (DCCN)
- **Institution:** Department of Computer Science & Engineering
- **Date:** November 2026
