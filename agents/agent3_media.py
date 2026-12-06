"""Agent 3: Neural voiceover (optional Cartesia Hindi "Rohan" via free API key -> Edge-TTS free fallback) + Free AI Visual Art."""
import asyncio
import base64
import os
import random
import subprocess
import time
import urllib.parse
import requests
import edge_tts

def get_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        text=True,
    ).strip()
    return max(1.5, float(out))

async def _synth_edge(text: str, voice: str, rate: str, out_mp3: str):
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(out_mp3)

def synth_cartesia(text: str, out_mp3: str, lang: str = "hi") -> bool:
    api_key = os.environ.get("CARTESIA_API_KEY", "").strip()
    voice_id = os.environ.get("CARTESIA_VOICE_ID", "").strip()
    if not (api_key and voice_id):
        return False
    try:
        r = requests.post(
            "https://api.cartesia.ai/tts/bytes",
            headers={
                "X-API-Key": api_key,
                "Cartesia-Version": "2024-06-10",
                "Content-Type": "application/json",
            },
            json={
                "model_id": "sonic-multilingual",
                "transcript": text,
                "voice": {"mode": "id", "id": voice_id},
                "language": lang,
                "output_format": {"container": "mp3", "bit_rate": 128000, "sample_rate": 44100},
            },
            timeout=45,
        )
        if r.status_code == 200 and len(r.content) > 2000:
            with open(out_mp3, "wb") as f:
                f.write(r.content)
            return True
        print(f"[Agent 3] Cartesia HTTP {r.status_code}: {r.text[:160]} — falling back to Edge-TTS")
    except Exception as exc:
        print(f"[Agent 3] Cartesia error: {exc} — falling back to Edge-TTS")
    return False

def gen_cloudflare_flux(full_prompt: str, out_img: str) -> str | None:
    acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    tok = os.environ.get("CF_API_TOKEN", "").strip()
    if not (acc and tok):
        return None
    try:
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell"
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {tok}"},
            json={"prompt": full_prompt, "num_steps": 4},
            timeout=60,
        )
        r.raise_for_status()
        b64 = r.json().get("result", {}).get("image")
        if b64:
            with open(out_img, "wb") as f:
                f.write(base64.b64decode(b64))
            return out_img
    except Exception as exc:
        print(f"[Agent 3] Cloudflare AI warning: {exc}")
    return None

def gen_pollinations_art(full_prompt: str, out_img: str, seed: int) -> str | None:
    encoded = urllib.parse.quote(full_prompt[:320])
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=580&height=1024&seed={seed}"
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            ctype = r.headers.get("content-type", "")
            if r.status_code == 200 and "image" in ctype and len(r.content) > 5000:
                with open(out_img, "wb") as f:
                    f.write(r.content)
                return out_img
            if r.status_code in (402, 429):
                print(f"[Agent 3] Pollinations free-tier cooldown — waiting 47s (attempt {attempt + 1}/3)...")
                time.sleep(47)
                continue
            time.sleep(8)
        except Exception as exc:
            print(f"[Agent 3] Pollinations error: {exc}")
            time.sleep(8)
    return None

def generate_assets(script_data: dict, mode_cfg: dict, style_cfg: dict, work_dir: str, skip_art: bool = False) -> list[dict]:
    os.makedirs(work_dir, exist_ok=True)
    voice = mode_cfg.get("voice", "hi-IN-MadhurNeural")
    rate = mode_cfg.get("voice_rate", "+6%")
    lang = mode_cfg.get("cartesia_language", "hi" if "hi-" in voice else "en")
    prefix = style_cfg.get("art_prompt_prefix", "")
    has_cf = bool(os.environ.get("CF_ACCOUNT_ID", "").strip() and os.environ.get("CF_API_TOKEN", "").strip())

    assets = []
    base_seed = random.randint(100, 99999)
    for idx, sc in enumerate(script_data["scenes"], start=1):
        mp3_path = os.path.join(work_dir, f"scene_{idx:02d}.mp3")
        used_cartesia = synth_cartesia(sc["spoken"], mp3_path, lang=lang)
        if not used_cartesia:
            asyncio.run(_synth_edge(sc["spoken"], voice, rate, mp3_path))
        dur = get_duration(mp3_path)

        art_path = None
        if not skip_art:
            img_out = os.path.join(work_dir, f"art_{idx:02d}.jpg")
            full_prompt = f"{prefix} {sc.get('image_prompt', sc.get('headline', ''))}".strip()
            if has_cf:
                art_path = gen_cloudflare_flux(full_prompt, img_out)
            if not art_path:
                if idx > 1 and not has_cf:
                    print("[Agent 3] Pacing 46s for free zero-key AI art...")
                    time.sleep(46)
                art_path = gen_pollinations_art(full_prompt, img_out, seed=base_seed + idx)

        assets.append({
            "index": idx,
            "scene": sc,
            "audio": mp3_path,
            "duration": round(dur + 0.30, 2),
            "art_image": art_path,
        })
        vsrc = "cartesia" if used_cartesia else "edge-tts"
        print(f"[Agent 3] Scene {idx}: {dur:.2f}s ({vsrc}), visual={'ai_art' if art_path else 'fallback'}")
    return assets
