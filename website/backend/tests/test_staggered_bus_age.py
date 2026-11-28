"""
Regression test: two buses, one with startTick=4, loss=0, no outage.
Both must end (at tick=ticks-1) with data age < 20 s under all three strategies.

This test specifically guards against the bug where ageS was computed as
(t - seq) * tickSeconds instead of (t - (startTick + seq)) * tickSeconds,
which caused falsely large ages for staggered buses.
"""
import sys, os

# Allow running from either backend/ or backend/tests/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.services import python_engine

TICKS = 60
TICK_SECONDS = 5
MAX_AGE_S = 20   # both buses must be fresher than this at the last tick

ENGINE_INPUT = {
    "version": 1,
    "ticks": TICKS,
    "tickSeconds": TICK_SECONDS,
    "routeKm": 6.0,
    "seed": 1,
    "maxAge": 5,
    "buses": [
        {"id": 1, "startTick": 0},
        {"id": 2, "startTick": 4},
    ],
    "link": {
        "loss": 0.0,
        "delayTicks": 2,
        "jitterTicks": 1,
        "corrupt": 0.0,
        "duplicate": 0.0,
        "outage": {"enabled": False, "startTick": 0, "endTick": 0}
    },
    "strategies": ["none", "inorder", "selective"]
}


def test_staggered_bus_low_age():
    """Both buses must have ageS < 20 s at the last tick under all strategies."""
    out = python_engine.run(ENGINE_INPUT)

    failures = []
    last_tick = TICKS - 1

    for bus_cfg in ENGINE_INPUT["buses"]:
        bid = str(bus_cfg["id"])
        start_tick = bus_cfg["startTick"]
        for strategy in ("none", "inorder", "selective"):
            strat_data = out["results"].get(bid, {}).get(strategy, {})
            age_s_list = strat_data.get("ageS", [])
            shown_list = strat_data.get("shown", [])

            if len(age_s_list) <= last_tick:
                failures.append(f"Bus {bid} {strategy}: ageS list too short ({len(age_s_list)})")
                continue

            age_at_end = age_s_list[last_tick]
            shown_at_end = shown_list[last_tick]

            # Sanity check: shown should not be None for bus with 0% loss after startTick
            if bus_cfg["startTick"] < last_tick and shown_at_end is None:
                failures.append(
                    f"Bus {bid} {strategy}: shown[{last_tick}] is None "
                    f"(expected a valid seq with 0% loss after startTick={start_tick})"
                )

            # Main regression check
            if age_at_end >= MAX_AGE_S:
                # Compute the expected correct age for the best case (most recent seq)
                expected_max_seq = TICKS - start_tick - 1
                expected_min_age = (TICKS - 1 - (start_tick + expected_max_seq)) * TICK_SECONDS
                failures.append(
                    f"Bus {bid} {strategy}: ageS[{last_tick}]={age_at_end} s "
                    f">= {MAX_AGE_S} s threshold. shown_seq={shown_at_end}. "
                    f"If using (t - seq)*ts instead of (t - (startTick+seq))*ts, "
                    f"age would be {(last_tick - shown_at_end) * TICK_SECONDS if shown_at_end is not None else 'N/A'} s. "
                    f"Correct minimum age = {expected_min_age} s"
                )

    if failures:
        print("FAIL - staggered bus age regression test:")
        for f in failures:
            print(f"  {f}")
        sys.exit(1)
    else:
        print(f"PASS - staggered bus age regression test: "
              f"all buses have ageS < {MAX_AGE_S} s at tick {last_tick} under all strategies")
        # Print summary
        for bus_cfg in ENGINE_INPUT["buses"]:
            bid = str(bus_cfg["id"])
            for strategy in ("none", "inorder", "selective"):
                age = out["results"][bid][strategy]["ageS"][last_tick]
                shown = out["results"][bid][strategy]["shown"][last_tick]
                print(f"  Bus {bid} (startTick={bus_cfg['startTick']}) {strategy}: "
                      f"ageS[{last_tick}]={age} s, shown_seq={shown}")


if __name__ == "__main__":
    test_staggered_bus_low_age()
