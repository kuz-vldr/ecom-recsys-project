import os
import json

import requests


BASE_URL = os.getenv("RECSYS_SERVICE_BASE_URL", "http://127.0.0.1:8000")
REQUEST_TIMEOUT = float(os.getenv("RECSYS_SERVICE_TIMEOUT", "30"))
TOP_K = int(os.getenv("RECSYS_TEST_TOP_K", "5"))
STRATEGIES = ("auto", "top", "i2i", "als", "als_base", "als_feature_enhanced")


def _print_response(title: str, response: requests.Response) -> None:
    print("=" * 70)
    print(title)
    print("status:", response.status_code)
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except Exception:
        print(response.text)


def resolve_visitor_id(base_url: str, top_k: int) -> int:
    env_value = os.getenv("RECSYS_TEST_VISITOR_ID")
    if env_value:
        return int(env_value)

    max_probe = int(os.getenv("RECSYS_TEST_PROBE_MAX_ID", "10000"))
    for vid in range(1, max_probe + 1):
        try:
            resp = requests.get(
                f"{base_url}/predict",
                params={"visitorid": vid, "k": top_k, "strategy": "auto"},
                timeout=REQUEST_TIMEOUT,
            )
            if resp.status_code == 200 and len(resp.json().get("recommendations", [])) > 0:
                return vid
        except requests.RequestException:
            continue

    return 1


def main() -> None:
    visitor_id = resolve_visitor_id(base_url=BASE_URL, top_k=TOP_K)
    print(f"Using visitor_id={visitor_id}")

    health = requests.get(f"{BASE_URL}/health", timeout=REQUEST_TIMEOUT)
    health.raise_for_status()
    _print_response("HEALTHCHECK", health)

    for strategy in STRATEGIES:
        predict = requests.get(
            f"{BASE_URL}/predict",
            params={"visitorid": visitor_id, "k": TOP_K, "strategy": strategy},
            timeout=REQUEST_TIMEOUT,
        )
        predict.raise_for_status()
        _print_response(f"GET /predict ({strategy})", predict)


if __name__ == "__main__":
    main()

