"""Pluggable, free-first LLM layer (stdlib only — uses urllib).

Providers:
  - ollama : local, free, private  (default if reachable)
  - groq   : free hosted API (set GROQ_API_KEY)
  - gemini : free hosted API (set GEMINI_API_KEY)
  - offline: deterministic profile answers (always works)

provider="auto" picks the first that is actually usable.
"""
import json
import os
import urllib.request
import urllib.error

from .paths import load_config
from .persona import system_prompt, offline_answer


def _post_json(url: str, payload: dict, headers: dict, timeout: int = 60) -> dict:
    data = json.dumps(payload).encode("utf-8")
    # A real User-Agent is required: Groq/Cloudflare returns 403 to urllib's default UA.
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json",
        "User-Agent": "Kohinoor-Bot/1.0",
        **headers,
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _ollama_up(host: str) -> bool:
    try:
        urllib.request.urlopen(host + "/api/tags", timeout=2)
        return True
    except Exception:
        return False


def _chat_ollama(cfg, messages):
    host = cfg["host"].rstrip("/")
    out = _post_json(host + "/api/chat", {
        "model": cfg["model"], "messages": messages, "stream": False,
    }, {}, timeout=120)
    return out["message"]["content"]


def _key(cfg):
    """Key from saved config (cfg['api_key']) or env var — config wins if set."""
    return cfg.get("api_key") or os.environ.get(cfg.get("api_key_env", ""), "")


def _chat_groq(cfg, messages):
    key = _key(cfg)
    out = _post_json("https://api.groq.com/openai/v1/chat/completions", {
        "model": cfg["model"], "messages": messages,
    }, {"Authorization": f"Bearer {key}"}, timeout=60)
    return out["choices"][0]["message"]["content"]


def _chat_gemini(cfg, messages):
    key = _key(cfg)
    # Gemini wants a single combined prompt; fold system + history in.
    parts = []
    for msg in messages:
        prefix = {"system": "[Instructions]\n", "user": "User: ", "assistant": "Kohinoor: "}.get(msg["role"], "")
        parts.append(prefix + msg["content"])
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{cfg['model']}:generateContent?key={key}")
    out = _post_json(url, {"contents": [{"parts": [{"text": "\n\n".join(parts)}]}]}, {}, timeout=60)
    return out["candidates"][0]["content"]["parts"][0]["text"]


def resolve_provider(config: dict) -> str:
    llm = config["llm"]
    prov = llm.get("provider", "auto")
    if prov != "auto":
        return prov
    if _ollama_up(llm["ollama"]["host"].rstrip("/")):
        return "ollama"
    if _key(llm["groq"]):
        return "groq"
    if _key(llm["gemini"]):
        return "gemini"
    return "offline"


def chat(user_message: str, history: list, owner_mode: bool = False) -> dict:
    """history: list of {role, content} (user/assistant turns, no system).
    Returns {reply, provider}."""
    config = load_config()
    provider = resolve_provider(config)
    messages = [{"role": "system", "content": system_prompt(owner_mode)}]
    messages += history[-12:]  # keep context small for local models
    messages.append({"role": "user", "content": user_message})

    try:
        if provider == "ollama":
            reply = _chat_ollama(config["llm"]["ollama"], messages)
        elif provider == "groq":
            reply = _chat_groq(config["llm"]["groq"], messages)
        elif provider == "gemini":
            reply = _chat_gemini(config["llm"]["gemini"], messages)
        else:
            reply = offline_answer(user_message, owner_mode)
            provider = "offline"
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, TimeoutError, Exception) as e:
        # Never crash the chat — degrade gracefully to offline answers.
        reply = offline_answer(user_message, owner_mode)
        reply += f"\n\n_(Note: the {provider} backend was unreachable, answered offline.)_"
        provider = "offline"

    return {"reply": reply.strip(), "provider": provider}
