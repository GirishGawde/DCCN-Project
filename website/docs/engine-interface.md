# Engine Interface (C++ DCCN Engine)

This is the contract between the backend and the C++ engine. The engine implements the data communication logic. The website only runs it and displays the results. Until the engine is ready, the backend uses the Python fallback (`ENGINE_MODE=python`), which follows the same contract.

## 1. How it is called

- Executable: `bus_engine` (`bus_engine.exe` on Windows), built from C++17
- The backend writes one JSON document to **stdin** and reads one JSON document from **stdout**
- Errors and logs go to **stderr**
- Exit code `0` means success, `2` means invalid input, any other value means an internal failure
- The same input and seed must always produce the same output (deterministic)

## 2. Input

```json
{
  "version": 1,
  "ticks": 120,
  "tickSeconds": 5,
  "routeKm": 6.0,
  "seed": 42,
  "maxAge": 5,
  "buses": [{ "id": 1, "startTick": 0 }, { "id": 2, "startTick": 4 }],
  "link": {
    "loss": 0.10,
    "delayTicks": 2,
    "jitterTicks": 3,
    "corrupt": 0.02,
    "duplicate": 0.01,
    "outage": { "enabled": true, "startTick": 40, "endTick": 60 }
  },
  "strategies": ["none", "inorder", "selective"]
}
```

`loss`, `corrupt`, and `duplicate` are fractions here (0.10 means 10%); the backend converts from percentages.

## 3. Packet format

Each bus sends one position packet per tick.

| Field | Size | Meaning |
|---|---|---|
| Bus ID | 2 bytes | Sender |
| Sequence number | 4 bytes | Increases by 1 per packet, starts at 0 |
| Timestamp | 4 bytes | Tick when the packet was created |
| Latitude | 4 bytes | Signed, microdegrees |
| Longitude | 4 bytes | Signed, microdegrees |
| Speed | 2 bytes | Centimeters per second |
| Checksum | 2 bytes | CRC-16/CCITT over all preceding fields |

Total: 22 bytes. A corrupted packet has one or more bits flipped and must fail the checksum. Packet bytes are built and verified inside the engine; the JSON output only carries the results.

## 4. Link model

For each transmission attempt of a packet:
1. Lost if a random draw is below `loss`, or if the send tick is inside the outage window
2. Otherwise arrives at `send tick + delayTicks + a random 0 to jitterTicks`
3. Corrupted if a random draw is below `corrupt` (bits flipped before the checksum check)
4. Duplicated if a random draw is below `duplicate` (a second copy arrives one or more ticks later)

Use a random generator seeded from `(seed, bus id, sequence number, attempt number)`, so that all three strategies face exactly the same network conditions for the first attempt.

## 5. Strategies

| Key | Behavior |
|---|---|
| `none` | UDP-like. Uses whatever arrives. No checksum action beyond dropping unusable packets, no retransmission. The position shown is the last packet to arrive, even if it is older than one already shown. |
| `inorder` | TCP-like. Lost or corrupted packets are resent after a timeout of `2 * delayTicks + 2` ticks until delivered. The app only shows packets in sequence, so one missing packet blocks all later ones (head-of-line blocking). |
| `selective` | Proposed. Verifies the checksum, drops duplicates, orders by sequence number, and shows the newest accepted packet. When a newer packet arrives and an older one is missing, it requests a resend only if the gap is no more than `maxAge` ticks old. Older gaps are skipped. |

## 6. Output

```json
{
  "version": 1,
  "engine": "bus_engine 1.0",
  "results": {
    "1": {
      "none": {
        "shown": [null, 0, 1, 1, 3],
        "ageS": [5, 5, 5, 10, 5],
        "metrics": { "avgAgeS": 27.0, "maxAgeS": 105, "errorM": 270, "deliveryPct": 74, "overhead": 1.0 }
      },
      "inorder": { "...": "same shape" },
      "selective": { "...": "same shape" }
    }
  },
  "packets": {
    "1": [{ "seq": 0, "sentTick": 0, "arrivalTick": 2, "status": "accepted" }]
  }
}
```

- `shown[t]` is the sequence number displayed at tick `t`, or `null` before the first usable packet
- `ageS[t]` is the data age at tick `t` in seconds: `(t - shown[t]) * tickSeconds`, or `(t + 1) * tickSeconds` if `shown[t]` is null
- `packets` records the **selective** strategy's decision for every packet: `accepted`, `recovered`, `lost`, `corrupted`, `duplicate`, or `skipped`
- Results are keyed by bus id (as a string)

## 7. Metrics definitions

| Metric | Definition |
|---|---|
| `avgAgeS` | Mean of `ageS` over all ticks |
| `maxAgeS` | Largest value in `ageS` |
| `errorM` | `mean(age in ticks) * (1 / ticks) * routeKm * 1000`, the average map error in meters |
| `deliveryPct` | Percent of packets usable by the app (`inorder` is 100 unless the run ends first) |
| `overhead` | Total transmissions (first attempts plus resends) divided by `ticks` |

## 8. Acceptance checks

Run the engine on a test input and confirm:

1. **Deterministic:** two runs with the same input give byte-identical output
2. **Zero loss and no outage:** every strategy shows `deliveryPct` of 100 and `avgAgeS` close to the link delay
3. **At 30% loss with an outage:** `selective` has lower `avgAgeS` than `inorder`, higher `deliveryPct` than `none`, and `overhead` below `inorder`
4. **Checksum:** a packet with a flipped bit is never accepted
5. **Duplicates:** a duplicate sequence number is never counted twice
6. **Bad input:** a missing or out-of-range field exits with code 2 and a message on stderr

The Python fallback's results at the default seed are a reference for the direction of the differences. Exact numbers will differ because the random generators differ.

## 9. Build and test

```
cd engine
g++ -std=c++17 -O2 -o build/bus_engine src/*.cpp
echo { ... } | build/bus_engine > out.json
```

Keep a few sample inputs in `engine/tests/` and their expected outputs for the report's test cases.
