import json
import os
import time

import requests

BASE = "https://api.groq.com/openai/v1"
PREFERRED = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
]
SKIP = ("whisper", "guard", "safeguard", "tts", "orpheus", "playai", "compound", "embed", "allam")
_MODEL = None


def load_key():
    key = os.environ.get("GROQ_API_KEY")
    if key:
        return key
    if os.path.exists(".env"):
        with open(".env", encoding="utf-8") as f:
            for line in f:
                if line.startswith("GROQ_API_KEY="):
                    return line.split("=", 1)[1].strip()
    raise RuntimeError("GROQ_API_KEY not found. Save it in the .env file first.")


def headers():
    return {
        "Authorization": "Bearer " + load_key(),
        "Content-Type": "application/json",
        "User-Agent": "ec-agents/1.0",
    }


def list_models():
    r = requests.get(BASE + "/models", headers=headers(), timeout=30)
    r.raise_for_status()
    return sorted(m["id"] for m in r.json()["data"])


def pick_model(models):
    wanted = os.environ.get("GROQ_MODEL")
    if wanted and wanted in models:
        return wanted
    for name in PREFERRED:
        if name in models:
            return name
    for name in models:
        if not any(s in name for s in SKIP):
            return name
    raise RuntimeError("No chat model found")


def get_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = pick_model(list_models())
    return _MODEL


def chat(prompt, system=None, model=None, max_tokens=800, temperature=0.4, retries=6):
    """Sends one message and returns (answer, response headers). Waits and retries when the rate limit is hit."""
    model = model or get_model()
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if model.startswith("openai/gpt-oss"):
        payload["reasoning_effort"] = "low"
    for _ in range(retries):
        r = requests.post(BASE + "/chat/completions", headers=headers(), json=payload, timeout=90)
        if r.status_code == 400 and "reasoning_effort" in payload:
            payload.pop("reasoning_effort")
            continue
        if r.status_code == 429:
            try:
                wait = float(r.headers.get("retry-after", 20))
            except ValueError:
                wait = 20
            print("  (rate limit reached, waiting", int(wait) + 1, "seconds)")
            time.sleep(min(wait + 1, 70))
            continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"] or "", r.headers
    raise RuntimeError("Groq did not answer after several tries (rate limit?). Try again in a few minutes.")


def parse_json(text):
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON found in the answer")
    return json.loads(text[start:end + 1])


def chat_json(prompt, system=None, max_tokens=800, temperature=0.3):
    """Like chat(), but returns parsed JSON. Tries once more if the first answer is not valid JSON."""
    text, _ = chat(prompt, system=system, max_tokens=max_tokens, temperature=temperature)
    try:
        return parse_json(text)
    except ValueError:
        text, _ = chat(prompt + "\n\nIMPORTANT: answer with valid JSON only, nothing else.",
                       system=system, max_tokens=max_tokens, temperature=0.1)
        return parse_json(text)
