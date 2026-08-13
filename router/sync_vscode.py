#!/usr/bin/env python3
"""
sync_vscode_models.py
Sync semua model aktif dari 9router ke VSCode chatLanguageModels.json
"""

import json
import requests
import shutil
from datetime import datetime
from pathlib import Path

ROUTER_URL = "http://localhost:20128"
ROUTER_KEY = "sk-8667f902fe52ef48-nal0yx-ae9d815d"
VSCODE_LM_FILE = Path(r"C:\Users\K24\AppData\Roaming\Code\User\chatLanguageModels.json")

PROVIDER_NAME = "9router"
PROVIDER_URL = "http://127.0.0.1:20128/v1"
SKIP_KINDS = {"tts", "image", "embedding", "stt", "imageToText", "video", "webSearch", "webFetch"}


def fetch_models():
    r = requests.get(
        f"{ROUTER_URL}/v1/models",
        headers={"Authorization": f"Bearer {ROUTER_KEY}"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json().get("data", [])


def build_model_entry(model: dict) -> dict:
    mid = model["id"]
    caps = model.get("capabilities") or {}
    return {
        "id": mid,
        "name": mid,
        "url": PROVIDER_URL,
        "apiType": "chat-completions",
        "toolCalling": bool(caps.get("tools", True)),
        "vision": bool(caps.get("vision", False)),
        "maxInputTokens": caps.get("contextWindow") or 128000,
        "maxOutputTokens": caps.get("maxOutput") or 16000,
        "requestHeaders": {
            "Authorization": f"Bearer {ROUTER_KEY}"
        },
    }


def main():
    print("Fetching models from 9router...")
    all_models = fetch_models()

    llm_models = [
        m for m in all_models
        if m.get("kind") not in SKIP_KINDS
        and m.get("object") == "model"
        and "/" in m.get("id", "")
    ]

    print(f"  Total: {len(all_models)}, LLM: {len(llm_models)}")

    from collections import Counter
    for p, count in sorted(Counter(m["id"].split("/")[0] for m in llm_models).items()):
        print(f"  {p}: {count} models")

    model_entries = [build_model_entry(m) for m in llm_models]

    if VSCODE_LM_FILE.exists():
        with open(VSCODE_LM_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        backup = VSCODE_LM_FILE.with_suffix(f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        shutil.copy2(VSCODE_LM_FILE, backup)
        print(f"Backup: {backup.name}")
    else:
        existing = []

    other_providers = [p for p in existing if p.get("name") != PROVIDER_NAME]

    result = [{
        "name": PROVIDER_NAME,
        "vendor": "customendpoint",
        "apiKey": "${input:chat.lm.secret.2b956b39}",
        "apiType": "chat-completions",
        "models": model_entries,
    }] + other_providers

    with open(VSCODE_LM_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, indent="\t", ensure_ascii=False)

    print(f"\nDone: {len(model_entries)} models written to {VSCODE_LM_FILE.name}")
    print("Reload VSCode (Ctrl+Shift+P > Developer: Reload Window) untuk apply.")


if __name__ == "__main__":
    main()
