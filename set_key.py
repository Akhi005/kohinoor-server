#!/usr/bin/env python3
"""Save a free AI API key so Kohinoor can chat about ANY topic.

Usage:
  python3 set_key.py groq   gsk_xxxxxxxx...
  python3 set_key.py gemini AIza...........

Get a free Groq key:   https://console.groq.com/keys  (sign in, "Create API Key")
Get a free Gemini key: https://aistudio.google.com/app/apikey
"""
import sys
from bot.paths import load_config, save_json, CONFIG_PATH


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("groq", "gemini"):
        print(__doc__)
        return
    provider, key = sys.argv[1], sys.argv[2].strip()
    cfg = load_config()
    cfg["llm"][provider]["api_key"] = key
    cfg["llm"]["provider"] = provider   # use this provider from now on
    save_json(CONFIG_PATH, cfg)
    print(f"✅ Saved {provider} key and set it as the active brain.")
    print("   Restart the app (./run.sh) and chat about anything!")
    print("   Note: the key is stored in data/config.json — keep that file private,")
    print("   and don't commit it to a public repo.")


if __name__ == "__main__":
    main()
