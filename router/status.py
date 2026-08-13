#!/usr/bin/env python3
"""
check_9router_status.py
Cek status semua provider aktif di 9router:
- List model per provider
- Test token validity via /api/providers/{id}/test
"""

import json
import sys
import requests
from collections import defaultdict

ROUTER_URL = "http://localhost:20128"
ROUTER_KEY = "sk-8667f902fe52ef48-nal0yx-ae9d815d"
PASSWORD = "123456"

# provider name -> owned_by alias di /v1/models
# openai-compatible pakai providerSpecificData.prefix (deteksi otomatis)
ALIAS_MAP = {
    "antigravity": "ag",
    "cloudflare-ai": "cf",
    "kimchi": "kimchi",
    "kiro": "kr",
}


def get_session():
    s = requests.Session()
    r = s.post(f"{ROUTER_URL}/api/auth/login", json={"password": PASSWORD}, timeout=10)
    r.raise_for_status()
    return s


def get_connections(session):
    r = session.get(f"{ROUTER_URL}/api/providers", timeout=10)
    r.raise_for_status()
    data = r.json()
    return data.get("connections", data) if isinstance(data, dict) else data


def get_models():
    r = requests.get(
        f"{ROUTER_URL}/v1/models",
        headers={"Authorization": f"Bearer {ROUTER_KEY}"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json().get("data", [])


def test_connection(session, conn_id):
    try:
        r = session.post(f"{ROUTER_URL}/api/providers/{conn_id}/test", timeout=15)
        data = r.json()
        valid = data.get("valid", data.get("success", False))
        err = data.get("error") or ""
        return valid, err
    except Exception as e:
        return False, str(e)


def main():
    print("=" * 60)
    print("9ROUTER STATUS CHECK")
    print("=" * 60)

    session = get_session()
    connections = get_connections(session)
    models = get_models()

    # Build owned_by -> model list
    models_by_alias = defaultdict(list)
    for m in models:
        models_by_alias[m["owned_by"]].append(m["id"])

    # Group connections by provider
    conns_by_provider = defaultdict(list)
    for c in connections:
        if c.get("isActive", True):
            conns_by_provider[c["provider"]].append(c)

    print(f"\nTotal providers : {len(conns_by_provider)}")
    print(f"Total models    : {len(models)}")
    print(f"Total connections: {len(connections)}\n")

    for provider, conns in sorted(conns_by_provider.items()):
        alias = ALIAS_MAP.get(provider)
        # For openai-compatible, use providerSpecificData.prefix
        if alias is None:
            prefix = conns[0].get("providerSpecificData", {}).get("prefix")
            alias = prefix or provider

        model_list = models_by_alias.get(alias, [])

        print("-" * 60)
        print(f"Provider  : {provider}")
        print(f"Alias     : {alias}")
        print(f"Accounts  : {len(conns)}")
        print(f"Models    : {len(model_list)}")
        for m in model_list[:5]:
            print(f"  - {m}")
        if len(model_list) > 5:
            print(f"  ... +{len(model_list)-5} more")

        # Test first connection (representative)
        conn = conns[0]
        ts = conn.get("testStatus", "")
        ok, err = test_connection(session, conn["id"])
        status = "[OK]" if ok else "[FAIL]"
        detail = err[:80] if err else (ts if ts else "")
        print(f"Token     : {status} {detail}")

    print("\n" + "=" * 60)
    print("Done.")


if __name__ == "__main__":
    main()
