import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean

import requests


BASE_URL = os.getenv("RECSYS_SERVICE_BASE_URL", "http://127.0.0.1:8000")
TOTAL_USERS = int(os.getenv("RECSYS_LOAD_USERS", "100"))
TOP_K = int(os.getenv("RECSYS_LOAD_TOP_K", "5"))
STRATEGY = os.getenv("RECSYS_LOAD_STRATEGY", "auto")
TIMEOUT_SECONDS = int(os.getenv("RECSYS_LOAD_TIMEOUT", "15"))
MAX_WORKERS = int(os.getenv("RECSYS_LOAD_WORKERS", "20"))
START_USER_ID = int(os.getenv("RECSYS_LOAD_START_USER_ID", "1"))


def percentile(sorted_values: list[float], q: float) -> float:
    if not sorted_values:
        return 0.0
    idx = int((len(sorted_values) - 1) * q)
    return sorted_values[idx]


def make_request(visitor_id: int) -> dict:
    url = f"{BASE_URL}/predict"
    params = {"visitorid": visitor_id, "k": TOP_K, "strategy": STRATEGY}
    started = time.perf_counter()
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
        elapsed = (time.perf_counter() - started) * 1000
        ok = response.status_code == 200
        payload = response.json() if ok else {}
        return {
            "visitorid": visitor_id,
            "ok": ok,
            "status": response.status_code,
            "latency_ms": elapsed,
            "n_recs": len(payload.get("recommendations", [])) if ok else 0,
        }
    except Exception:
        elapsed = (time.perf_counter() - started) * 1000
        return {
            "visitorid": visitor_id,
            "ok": False,
            "status": -1,
            "latency_ms": elapsed,
            "n_recs": 0,
        }


def main() -> None:
    visitor_ids = list(range(START_USER_ID, START_USER_ID + TOTAL_USERS))
    print(
        f"Load test started: users={TOTAL_USERS}, workers={MAX_WORKERS}, "
        f"strategy={STRATEGY}, base_url={BASE_URL}"
    )

    test_start = time.perf_counter()
    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(make_request, visitor_id) for visitor_id in visitor_ids]
        for future in as_completed(futures):
            results.append(future.result())

    total_elapsed = time.perf_counter() - test_start
    total = len(results)
    success = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]]
    latencies = sorted(r["latency_ms"] for r in results)

    print("\n=== Load test report ===")
    print(f"Total requests: {total}")
    print(f"Successful: {len(success)}")
    print(f"Failed: {len(failed)}")
    print(f"Total time: {total_elapsed:.3f} sec")
    print(f"RPS: {total / total_elapsed:.2f}")
    print(f"Latency avg: {mean(latencies):.2f} ms")
    print(f"Latency p50: {percentile(latencies, 0.50):.2f} ms")
    print(f"Latency p95: {percentile(latencies, 0.95):.2f} ms")
    print(f"Latency p99: {percentile(latencies, 0.99):.2f} ms")

    if failed:
        by_status = {}
        for row in failed:
            by_status[row["status"]] = by_status.get(row["status"], 0) + 1
        print(f"Failures by status: {by_status}")


if __name__ == "__main__":
    main()

