import json
import os
import re
import requests

FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-3-flash-preview",
    "gemini-2.0-flash",
]

def _discover_models(key: str) -> list[str]:
    """Auto-discovers live generateContent models on this API key so model renames never break the repo."""
    try:
        r = requests.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={key}", timeout=20)
        if r.status_code != 200:
            print(f"[Gemini] List models HTTP {r.status_code}: {r.text[:200]}")
            return FALLBACK_MODELS
        found = []
        for m in r.json().get("models", []):
            methods = m.get("supportedGenerationMethods") or []
            name = (m.get("name") or "").replace("models/", "")
            if "generateContent" in methods and "gemini" in name and "embedding" not in name and "tts" not in name and "image" not in name and "vision" not in name:
                found.append(name)
        # Prefer flash models first (generous free tier), newest versions first
        flash = sorted([x for x in found if "flash" in x], reverse=True)
        other = sorted([x for x in found if "flash" not in x], reverse=True)
        ordered = flash + other
        if ordered:
            print(f"[Gemini] Live models discovered: {ordered[:6]}")
            return ordered[:8]
    except Exception as exc:
        print(f"[Gemini] Model discovery warning: {exc}")
    return FALLBACK_MODELS

def call_gemini_json(prompt: str, api_key: str | None = None) -> dict:
    key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing. Add your free Google AI Studio key in GitHub Secrets.")

    models = _discover_models(key)
    last_err = None
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "responseMimeType": "application/json",
            },
        }
        try:
            r = requests.post(url, json=payload, timeout=50)
            if r.status_code != 200:
                last_err = f"{model}: HTTP {r.status_code} {r.text[:220]}"
                print(f"[Gemini] {last_err}")
                continue
            data = r.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
            print(f"[Gemini] Success using {model}")
            return json.loads(text)
        except Exception as exc:
            last_err = f"{model}: {exc}"
            print(f"[Gemini] {last_err}")
    raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")
