import os

import requests


BASE_URL = os.getenv("RECSYS_SERVICE_BASE_URL", "http://127.0.0.1:8000")
VISITOR_ID = int(os.getenv("RECSYS_TEST_VISITOR_ID", "1"))
TOP_K = int(os.getenv("RECSYS_TEST_TOP_K", "5"))
STRATEGIES = ("auto", "top", "als", "xgbranker", "hybrid")


def main() -> None:
    health = requests.get(f"{BASE_URL}/health", timeout=10)
    health.raise_for_status()
    print("Health:", health.json())

    for strategy in STRATEGIES:
        predict = requests.get(
            f"{BASE_URL}/predict",
            params={"visitorid": VISITOR_ID, "k": TOP_K, "strategy": strategy},
            timeout=10,
        )
        predict.raise_for_status()
        payload = predict.json()
        print(
            f"Predict [{strategy}]: "
            f"used={payload.get('strategy_used')}, "
            f"n_recs={len(payload.get('recommendations', []))}"
        )


if __name__ == "__main__":
    main()

