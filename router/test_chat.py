#!/usr/bin/env python3
"""
test_chat_completions.py
Test real chat completion ke semua provider aktif di 9router
"""

import json
import requests
from collections import defaultdict

ROUTER_URL = "http://localhost:20128"
ROUTER_KEY = "sk-8667f902fe52ef48-nal0yx-ae9d815d"

HEADERS = {
    "Authorization": f"Bearer {ROUTER_KEY}",
    "Content-Type": "application/json",
}

TEST_MESSAGE = "Halo, jawab dengan satu kata saja."


def get_models():
    r = requests.get(f"{ROUTER_URL}/v1/models", headers=HEADERS, timeout=10)
    r.raise_for_status()
    return r.json().get("data", [])


def test_model(model_id):
    try:
        r = requests.post(
            f"{ROUTER_URL}/v1/chat/completions",
            headers=HEADERS,
            json={
                "model": model_id,
                "messages": [{"role": "user", "content": TEST_MESSAGE}],
                "max_tokens": 20,
                "stream": False,
            },
            timeout=30,
        )
        if r.status_code == 200:
            data = r.json()
            reply = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return True, reply[:60]
        else:
            err = r.json().get("error", {}).get("message", r.text[:100])
            return False, err[:100]
    except Exception as e:
        return False, str(e)[:100]


def main():
    print("=" * 60)
    print("9ROUTER REAL CHAT TEST")
    print("=" * 60)

    models = get_models()

    # Pick one representative model per provider prefix
    seen_prefix = set()
    test_models = []
    for m in models:
        prefix = m["id"].split("/")[0]
        if prefix not in seen_prefix:
            seen_prefix.add(prefix)
            test_models.append(m["id"])

    print(f"Testing {len(test_models)} providers...\n")

    results = {"ok": [], "fail": []}
    for model_id in test_models:
        print(f"Testing {model_id}...", end=" ", flush=True)
        ok, msg = test_model(model_id)
        if ok:
            print(f"[OK] {msg}")
            results["ok"].append(model_id)
        else:
            print(f"[FAIL] {msg}")
            results["fail"].append((model_id, msg))

    print(f"\n{'='*60}")
    print(f"OK    : {len(results['ok'])}")
    print(f"FAILED: {len(results['fail'])}")
    if results["fail"]:
        print("\nFailed models:")
        for mid, msg in results["fail"]:
            print(f"  {mid}: {msg}")


if __name__ == "__main__":
    main()
