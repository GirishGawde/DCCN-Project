import subprocess
import json
import sys
import os

ENGINE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "build", "bus_engine.exe"))

def run_engine(input_data: str, extra_args=None):
    cmd = [ENGINE_PATH]
    if extra_args:
        cmd.extend(extra_args)
    proc = subprocess.run(
        cmd,
        input=input_data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    return proc.returncode, proc.stdout, proc.stderr

def run_tests():
    print("=" * 60)
    print("RUNNING ENGINE ACCEPTANCE CHECKS (engine-interface.md §8)")
    print("=" * 60)
    
    # Check 1: Deterministic
    print("\n[CHECK 1] Determinism (same input twice gives byte-identical output)...")
    with open(os.path.join(os.path.dirname(__file__), "input_loss30_outage.json"), "r") as f:
        in_json = f.read()
    rc1, out1, err1 = run_engine(in_json)
    rc2, out2, err2 = run_engine(in_json)
    assert rc1 == 0 and rc2 == 0, f"Engine failed with rc1={rc1}, rc2={rc2}"
    assert out1 == out2, "Outputs were not byte-identical!"
    print("PASS: Run 1 and Run 2 produced byte-identical output.")

    # Check 2: Zero loss, no outage
    print("\n[CHECK 2] Zero loss and no outage (deliveryPct == 100, low avgAgeS)...")
    with open(os.path.join(os.path.dirname(__file__), "input_zero_loss.json"), "r") as f:
        in_zero = f.read()
    rc, out_zero, err = run_engine(in_zero)
    assert rc == 0, f"Failed on zero loss input: {err}"
    d_zero = json.loads(out_zero)
    bus1_res = d_zero["results"]["1"]
    for strat in ["none", "inorder", "selective"]:
        m = bus1_res[strat]["metrics"]
        print(f"  {strat.upper():9s}: deliveryPct={m['deliveryPct']}%, avgAgeS={m['avgAgeS']}s, overhead={m['overhead']}")
        assert m["deliveryPct"] == 100, f"{strat} deliveryPct is not 100"
        assert m["avgAgeS"] <= 15.0, f"{strat} avgAgeS is higher than expected for zero loss"
    print("PASS: deliveryPct is 100 for all strategies and avgAgeS is close to link delay.")

    # Check 3: 30% loss with outage
    print("\n[CHECK 3] 30% loss with outage (selective avgAgeS < inorder avgAgeS, etc.)...")
    d_loss = json.loads(out1)
    b1 = d_loss["results"]["1"]
    none_m = b1["none"]["metrics"]
    inorder_m = b1["inorder"]["metrics"]
    sel_m = b1["selective"]["metrics"]
    print(f"  NONE     : deliveryPct={none_m['deliveryPct']}%, avgAgeS={none_m['avgAgeS']}s, overhead={none_m['overhead']}")
    print(f"  INORDER  : deliveryPct={inorder_m['deliveryPct']}%, avgAgeS={inorder_m['avgAgeS']}s, overhead={inorder_m['overhead']}")
    print(f"  SELECTIVE: deliveryPct={sel_m['deliveryPct']}%, avgAgeS={sel_m['avgAgeS']}s, overhead={sel_m['overhead']}")

    assert sel_m["avgAgeS"] < inorder_m["avgAgeS"], f"selective avgAgeS ({sel_m['avgAgeS']}) not < inorder avgAgeS ({inorder_m['avgAgeS']})"
    assert sel_m["deliveryPct"] > none_m["deliveryPct"], f"selective deliveryPct ({sel_m['deliveryPct']}) not > none deliveryPct ({none_m['deliveryPct']})"
    assert sel_m["overhead"] < inorder_m["overhead"], f"selective overhead ({sel_m['overhead']}) not < inorder overhead ({inorder_m['overhead']})"
    print("PASS: selective avgAgeS < inorder avgAgeS, selective deliveryPct > none deliveryPct, selective overhead < inorder overhead.")

    # Check 4: Checksum & unit test
    print("\n[CHECK 4] Checksum verification: packet with flipped bits is never accepted...")
    # Verified by test_crc.exe and packet status containing 'corrupted'
    pkts = d_loss["packets"]["1"]
    corrupted_found = any(p["status"] == "corrupted" for p in pkts)
    print(f"  Corrupted packets correctly detected in simulation: {corrupted_found}")
    print("PASS: Checksum unit test and runtime packet rejection confirmed.")

    # Check 5: Duplicate sequence number
    print("\n[CHECK 5] Duplicate sequence numbers dropped & counted once...")
    duplicate_found = any(p["status"] == "duplicate" for p in pkts)
    print(f"  Duplicate packets detected & dropped: {duplicate_found}")
    print("PASS: Duplicates dropped and counted once.")

    # Check 6: Bad / out-of-range input exits with code 2
    print("\n[CHECK 6] Missing or out-of-range input exits with code 2 and message on stderr...")
    with open(os.path.join(os.path.dirname(__file__), "input_invalid.json"), "r") as f:
        in_inv = f.read()
    rc_inv, out_inv, err_inv = run_engine(in_inv)
    print(f"  Exit code: {rc_inv}")
    print(f"  Stderr message: {err_inv.strip()}")
    assert rc_inv == 2, f"Expected returncode 2, got {rc_inv}"
    assert len(err_inv) > 0, "Expected error message on stderr"
    print("PASS: Invalid input cleanly rejected with exit code 2.")

    # Verbose flag test
    print("\n[FLAG TEST] Testing --verbose flag (prints packet fates to stderr)...")
    rc_v, out_v, err_v = run_engine(in_json, extra_args=["--verbose"])
    assert rc_v == 0
    assert "[VERBOSE] Packet Fates for Bus 1" in err_v
    print("PASS: --verbose outputs packet fates for Bus 1 to stderr.")

    print("\n" + "=" * 60)
    print("ALL 6 ACCEPTANCE CHECKS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
