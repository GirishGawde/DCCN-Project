# DCCN C++ Bus Simulation Engine (`bus_engine`)

The command-line program `bus_engine` implements the Data Communication & Computer Networks (DCCN) transport and link simulation contract specified in `website/docs/engine-interface.md`.

It reads a single JSON document from `stdin`, runs three link-layer and transport delivery strategies (`none`, `inorder`, `selective`) across unreliable wireless channels for multiple buses, and outputs a single JSON document to `stdout`. Diagnostic logs and `--verbose` tracing are emitted to `stderr`.

---

## 1. Architecture & Module Overview

The engine is built in C++17 with clean separation across modules without external library dependencies:

- **`src/main.cpp`**: CLI driver. Parses options (`--verbose`, `--help`), reads JSON from `stdin`, validates the input schema, dispatches to `StrategyRunner`, serializes output to `stdout`, and returns standard exit codes (`0` for success, `2` for invalid/out-of-range input, `1` for execution failure).
- **`src/packet.hpp` / `src/packet.cpp`**: 22-byte big-endian binary framing. Encodes `busId` (2 bytes), `seq` (4 bytes), `timestampTick` (4 bytes), `lat` (4 bytes, signed microdegrees), `lon` (4 bytes, signed microdegrees), `speed` (2 bytes, cm/s), and `checksum` (2 bytes CRC-16).
- **`src/crc16.hpp` / `src/crc16.cpp`**: CRC-16/CCITT-FALSE implementation (polynomial `0x1021`, initial value `0xFFFF`, no reflection, no final XOR). Verifies checksum integrity for all received raw packet byte buffers.
- **`src/rng.hpp`**: Deterministic 64-bit pseudorandom number generator (`DeterministicRng`) using `std::mt19937_64` initialized from a 64-bit Murmur3/SplitMix mix of `(seed, busId, seq, attempt, stream)`. This guarantees that all three strategies face identical first-attempt network conditions.
- **`src/link.hpp` / `src/link.cpp`**: Wireless channel model simulating packet loss (`rng < loss`), blackout outages (`startTick <= t <= endTick`), propagation delay and jitter (`delayTicks + uniform(0, jitterTicks)`), random bit-flip corruption (1 to 3 bits inverted), and duplicate packet arrivals.
- **`src/strategies.hpp` / `src/strategies.cpp`**: Simulates the three transport delivery strategies:
  - **`none` (UDP-like)**: Discards corrupted and duplicate packets. Shows the most recently arrived intact packet without retransmission, even if out of order.
  - **`inorder` (TCP-like)**: Enforces head-of-line blocking (`shown[t] = min missing - 1`). Resends lost or corrupted packets every `rto = 2 * delayTicks + 2` ticks until delivered (cap 60 attempts).
  - **`selective` (DCCN Proposed)**: Verifies CRC, drops duplicate sequence numbers, and immediately displays the newest intact position. When newer packets reveal an older gap, it requests a single retransmission sent at `noticeTick + delayTicks` provided the gap is within `maxAge` ticks. Older gaps are skipped to preserve low latency.
- **`src/metrics.hpp` / `src/metrics.cpp`**: Calculates telemetry performance metrics:
  - `avgAgeS`: Mean data age in seconds $\left(\frac{1}{T}\sum (t - \text{shown}[t]) \cdot \Delta t\right)$.
  - `maxAgeS`: Maximum data staleness experienced during the journey.
  - `errorM`: Map tracking error in meters $\left(\text{mean}(\text{age in ticks}) \cdot \frac{1}{\text{ticks}} \cdot \text{routeKm} \cdot 1000\right)$.
  - `deliveryPct`: Percentage of usable packets delivered.
  - `overhead`: Channel utilization $\left(\frac{\text{total transmissions}}{\text{ticks}}\right)$.
- **`src/json_io.hpp` / `src/json_io.cpp`**: Robust recursive-descent JSON parser and serializer with full schema range validation.

---

## 2. Compilation

### Using CMake
```bash
cd engine
mkdir build && cd build
cmake ..
cmake --build .
```

### Using MinGW `g++` Directly
```bash
cd engine
mkdir build
g++ -std=c++17 -O2 -o build/bus_engine.exe src/*.cpp
```

---

## 3. Usage & CLI Flags

Run the engine by piping JSON into `stdin` and redirecting `stdout`:
```bash
./build/bus_engine < tests/input_loss30_outage.json > output.json
```

### Verbose Mode (`--verbose`)
Prints detailed per-packet fate logs for the first bus to `stderr` (ideal for viva demonstrations):
```bash
./build/bus_engine --verbose < tests/input_loss30_outage.json > output.json
```

Example stderr output:
```
--- [VERBOSE] Packet Fates for Bus 1 ---
Seq 0 | SentTick 0 | ArrivalTick 2 | Status: accepted
Seq 1 | SentTick 1 | ArrivalTick 3 | Status: accepted
Seq 2 | SentTick 2 | ArrivalTick 7 | Status: recovered
Seq 3 | SentTick 3 | ArrivalTick None | Status: corrupted
Seq 4 | SentTick 4 | ArrivalTick None | Status: skipped
...
-----------------------------------------------
```

### Exit Codes
- `0`: Success.
- `2`: Invalid or out-of-range input (with descriptive error on `stderr`).
- `1`: Unrecoverable runtime or execution failure.

---

## 4. Verification & Acceptance Checks

Run the automated test suite and CRC verification:
```bash
g++ -std=c++17 -O2 -o tests/test_crc.exe tests/test_crc.cpp src/crc16.cpp src/packet.cpp
./tests/test_crc.exe
python tests/run_tests.py
```

### Acceptance Checks Summary:
1. **Determinism**: Verified byte-identical output across repeated executions with identical seeds.
2. **Zero Loss & No Outage**: All three strategies achieve `deliveryPct = 100%` and low average data age ($\approx 9.96\,\text{s}$).
3. **30% Loss with Outage**:
   - `selective` average data age ($28.92\,\text{s}$) is significantly lower than `inorder` ($74.08\,\text{s}$).
   - `selective` delivery ($66\%$) outperforms `none` ($55\%$) due to gap recovery.
   - `selective` transmission overhead ($1.30$) is lower than `inorder` retransmission flooding ($1.87$).
4. **Checksum Verification**: Unit tests verify 100% rejection across all 1-bit and multi-bit corruptions. Corrupted frames are never accepted.
5. **Deduplication**: Duplicate sequence copies arriving via multi-path jitter are filtered and counted once.
6. **Input Validation**: Malformed JSON or out-of-range fields exit cleanly with code `2` and an explanatory error message on `stderr`.
