#!/usr/bin/env python3
"""
website/backend/scripts/run_matrix.py

Executes a test matrix of 6 simulation runs via POST /api/runs on http://127.0.0.1:5000:
  - Loss: 0%, 10%, 30%
  - Outage: Off, On (ticks 40 to 60)
  - Fixed: buses=3, ticks=120, seed=42, delayTicks=2, jitterTicks=3, corrupt=2, duplicate=1, routeId=1

For each run it fetches GET /api/runs/{id} and writes:
  - report/results.csv: one row per run and strategy with avgAgeS, maxAgeS, errorM, deliveryPct, overhead
  - report/results.md: a markdown table per run and a short factual summary of which strategy had
    the lowest avgAgeS, highest deliveryPct, and lowest overhead in each case.
"""

import os
import sys
import json
import time
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:5000")

MATRIX_CONFIGS = [
    {"loss": 0,  "outage": False, "label": "Run 1: Loss 0%, Outage Off"},
    {"loss": 0,  "outage": True,  "label": "Run 2: Loss 0%, Outage On (ticks 40-60)"},
    {"loss": 10, "outage": False, "label": "Run 3: Loss 10%, Outage Off"},
    {"loss": 10, "outage": True,  "label": "Run 4: Loss 10%, Outage On (ticks 40-60)"},
    {"loss": 30, "outage": False, "label": "Run 5: Loss 30%, Outage Off"},
    {"loss": 30, "outage": True,  "label": "Run 6: Loss 30%, Outage On (ticks 40-60)"},
]

STRATEGIES = ["none", "inorder", "selective"]


def ensure_server(base_url: str):
    """Check if the backend server is responding; if not, spawn it in background."""
    try:
        req = urllib.request.Request(f"{base_url}/api/health")
        with urllib.request.urlopen(req, timeout=2) as resp:
            if resp.status == 200:
                print(f"[OK] Backend server is reachable at {base_url}")
                return None
    except Exception:
        pass

    print(f"Backend server not responding at {base_url}. Starting it...")
    backend_dir = Path(__file__).resolve().parent.parent
    proc = subprocess.Popen(
        [sys.executable, str(backend_dir / "run.py")],
        cwd=str(backend_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Wait for server up to 15 seconds
    for _ in range(30):
        time.sleep(0.5)
        try:
            req = urllib.request.Request(f"{base_url}/api/health")
            with urllib.request.urlopen(req, timeout=1) as resp:
                if resp.status == 200:
                    print(f"[OK] Backend server started successfully (PID {proc.pid})")
                    return proc
        except Exception:
            pass

    raise RuntimeError("Backend server failed to start within 15 seconds")


def post_run(base_url: str, config: dict) -> dict:
    """Send POST /api/runs to create a run."""
    payload = {
        "routeId": 1,
        "buses": 3,
        "ticks": 120,
        "seed": 42,
        "link": {
            "loss": config["loss"],
            "delayTicks": 2,
            "jitterTicks": 3,
            "corrupt": 2,
            "duplicate": 1,
            "outage": {
                "enabled": config["outage"],
                "startTick": 40,
                "endTick": 60,
            },
        },
    }

    url = f"{base_url}/api/runs"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})

    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status != 201:
            raise RuntimeError(f"POST /api/runs failed with status {resp.status}")
        return json.loads(resp.read().decode("utf-8"))


def get_run_detail(base_url: str, run_id: int) -> dict:
    """Send GET /api/runs/{id} to fetch full run details."""
    url = f"{base_url}/api/runs/{run_id}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})

    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status != 200:
            raise RuntimeError(f"GET /api/runs/{run_id} failed with status {resp.status}")
        return json.loads(resp.read().decode("utf-8"))


def compute_average_metrics(run_detail: dict, post_summary: dict = None) -> dict:
    """Compute run-level metrics for each strategy averaged over all buses."""
    results = run_detail.get("results", {})
    bus_ids = [b["id"] for b in run_detail.get("buses", [])]
    summary = {}

    for strat in STRATEGIES:
        metrics_list = []
        for bid in bus_ids:
            bid_str = str(bid)
            if bid_str in results and strat in results[bid_str]:
                metrics_list.append(results[bid_str][strat])

        if metrics_list:
            summary[strat] = {
                "avgAgeS": round(sum(m["avgAgeS"] for m in metrics_list) / len(metrics_list), 2),
                "maxAgeS": round(max(m["maxAgeS"] for m in metrics_list), 2),
                "errorM": round(sum(m["errorM"] for m in metrics_list) / len(metrics_list), 2),
                "deliveryPct": round(sum(m["deliveryPct"] for m in metrics_list) / len(metrics_list)),
                "overhead": round(sum(m["overhead"] for m in metrics_list) / len(metrics_list), 3),
            }
        elif post_summary and strat in post_summary:
            summary[strat] = post_summary[strat]

    return summary


def run_matrix():
    server_proc = ensure_server(BASE_URL)

    matrix_results = []

    try:
        print("\n" + "=" * 65)
        print("RUNNING 6-CASE SIMULATION MATRIX VIA API")
        print("=" * 65)

        for i, cfg in enumerate(MATRIX_CONFIGS, 1):
            print(f"\n[{i}/6] Executing {cfg['label']}...")
            created = post_run(BASE_URL, cfg)
            run_id = created["id"]
            post_summary = created.get("summary", {})

            # Fetch run detail
            detail = get_run_detail(BASE_URL, run_id)
            avg_metrics = compute_average_metrics(detail, post_summary)

            matrix_results.append({
                "runId": run_id,
                "config": cfg,
                "summary": avg_metrics,
            })
            print(f"     Run #{run_id} complete. Summary fetched.")

    finally:
        if server_proc:
            print("\nShutting down temporary backend server...")
            server_proc.terminate()
            server_proc.wait()

    # Determine report directories (both repo root report/ and website/report/)
    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parents[2]
    report_dirs = [
        repo_root / "report",
        repo_root / "website" / "report",
    ]

    for rd in report_dirs:
        rd.mkdir(parents=True, exist_ok=True)

    # 1. Write CSV
    csv_rows = ["run_id,loss_pct,outage_enabled,strategy,avgAgeS,maxAgeS,errorM,deliveryPct,overhead\n"]
    for res in matrix_results:
        rid = res["runId"]
        loss = res["config"]["loss"]
        outage = "true" if res["config"]["outage"] else "false"
        for strat in STRATEGIES:
            m = res["summary"].get(strat, {})
            row = (
                f"{rid},{loss},{outage},{strat},"
                f"{m.get('avgAgeS', 0)},{m.get('maxAgeS', 0)},{m.get('errorM', 0)},"
                f"{m.get('deliveryPct', 0)},{m.get('overhead', 0)}\n"
            )
            csv_rows.append(row)

    csv_content = "".join(csv_rows)
    for rd in report_dirs:
        csv_file = rd / "results.csv"
        csv_file.write_text(csv_content, encoding="utf-8")
        print(f"[WROTE] {csv_file}")

    # 2. Write Markdown
    md_lines = [
        "# Simulation Results Matrix\n\n",
        "Benchmark across 6 network conditions (3 buses, 120 ticks, seed 42, 5 s/tick).\n\n",
    ]

    for res in matrix_results:
        rid = res["runId"]
        cfg = res["config"]
        s = res["summary"]

        md_lines.append(f"## {cfg['label']} (Run #{rid})\n\n")
        md_lines.append("| Strategy | avgAgeS | maxAgeS | errorM | deliveryPct | overhead |\n")
        md_lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |\n")

        for strat in STRATEGIES:
            m = s.get(strat, {})
            md_lines.append(
                f"| **{strat}** | {m.get('avgAgeS', 0):.2f} s | {m.get('maxAgeS', 0):.2f} s | "
                f"{m.get('errorM', 0):.2f} m | {m.get('deliveryPct', 0)}% | {m.get('overhead', 0):.2f}x |\n"
            )
        md_lines.append("\n")

        # Factual summary per run
        lowest_age_strat = min(STRATEGIES, key=lambda st: s.get(st, {}).get("avgAgeS", 9999))
        highest_del_strat = max(STRATEGIES, key=lambda st: s.get(st, {}).get("deliveryPct", -1))
        lowest_ovh_strat = min(STRATEGIES, key=lambda st: s.get(st, {}).get("overhead", 9999))

        md_lines.append(f"- **Lowest avgAgeS:** `{lowest_age_strat}` ({s[lowest_age_strat]['avgAgeS']:.2f} s)\n")
        md_lines.append(f"- **Highest deliveryPct:** `{highest_del_strat}` ({s[highest_del_strat]['deliveryPct']}%)\n")
        md_lines.append(f"- **Lowest overhead:** `{lowest_ovh_strat}` ({s[lowest_ovh_strat]['overhead']:.2f}x)\n\n")

    # Overall Comparative Analysis
    md_lines.append("## Overall Comparative Summary\n\n")
    md_lines.append("| Run | Loss | Outage | Lowest avgAgeS | Highest deliveryPct | Lowest overhead |\n")
    md_lines.append("| :---: | :---: | :---: | :---: | :---: | :---: |\n")
    for res in matrix_results:
        cfg = res["config"]
        s = res["summary"]
        rid = res["runId"]
        lowest_age = min(STRATEGIES, key=lambda st: s.get(st, {}).get("avgAgeS", 9999))
        highest_del = max(STRATEGIES, key=lambda st: s.get(st, {}).get("deliveryPct", -1))
        lowest_ovh = min(STRATEGIES, key=lambda st: s.get(st, {}).get("overhead", 9999))
        outage_str = "Yes (40-60)" if cfg["outage"] else "No"
        md_lines.append(
            f"| #{rid} | {cfg['loss']}% | {outage_str} | "
            f"`{lowest_age}` ({s[lowest_age]['avgAgeS']}s) | "
            f"`{highest_del}` ({s[highest_del]['deliveryPct']}%) | "
            f"`{lowest_ovh}` ({s[lowest_ovh]['overhead']}x) |\n"
        )
    md_lines.append("\n")

    md_content = "".join(md_lines)
    for rd in report_dirs:
        md_file = rd / "results.md"
        md_file.write_text(md_content, encoding="utf-8")
        print(f"[WROTE] {md_file}")

    print("\n" + "=" * 65)
    print("MARKDOWN TABLES & FACTUAL SUMMARY:")
    print("=" * 65)
    print(md_content)

    return matrix_results


if __name__ == "__main__":
    run_matrix()
