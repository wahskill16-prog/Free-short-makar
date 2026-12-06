import json
import os
import re
import requests

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]

def call_gemini_json(prompt: str, api_key: str | None = None) -> dict:
    key = api_key or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing. Add your free Google AI Studio key in GitHub Secrets.")

    last_err = None
    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "responseMimeType": "application/json",
            },
        }
        try:
            r = requests.post(url, json=payload, timeout=45)
            if r.status_code == 404:
                last_err = f"{model}: 404"
                continue
            r.raise_for_status()
            data = r.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
            return json.loads(text)
        except Exception as exc:
            last_err = f"{model}: {exc}"
    raise RuntimeError(f"All Gemini models failed: {last_err}")
