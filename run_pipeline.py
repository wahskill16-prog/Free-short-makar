"""Master 5-Agent Competitor-Spy Free Cloud Shorts Autopilot Runner."""
import argparse
import json
import os
from datetime import datetime, timezone

from agents.agent1_analyzer import analyze_trends
from agents.agent2_scripter import write_script
from agents.agent3_media import generate_assets
from agents.agent4_editor import build_video
from agents.agent5_uploader import upload_youtube, upload_instagram

def pick_style(cfg: dict, history: dict, requested: str, brief: dict) -> tuple[str, dict]:
    styles = cfg["styles"]
    names = list(styles.keys())
    if requested == "auto_match":
        rec = brief.get("recommended_style", "")
        if rec in styles:
            return rec, styles[rec]
    if requested and requested not in ("auto_rotate", "auto_match") and requested in styles:
        return requested, styles[requested]
    last = history.get("last_style", "")
    idx = (names.index(last) + 1) % len(names) if last in names else 0
    chosen = names[idx]
    return chosen, styles[chosen]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", default="", help="hinglish_viral | hinglish_story | hinglish_gaming | english_facts")
    p.add_argument("--style", default="", help="auto_match | auto_rotate | paper_cutout | neon_cyberpunk | 2d_vector | 3d_pixar | anime_manga | dark_noir")
    p.add_argument("--competitors", default="", help="Comma-separated competitor YouTube handles or URLs (e.g. @FactsMine,@CrazyXYZ)")
    p.add_argument("--topic", default="", help="Optional custom topic")
    p.add_argument("--dry-run", action="store_true", help="Render video only, skip upload")
    p.add_argument("--demo", action="store_true", help="Offline demo run without Gemini API key")
    args = p.parse_args()

    with open("config.json", encoding="utf-8") as f:
        cfg = json.load(f)

    mode_name = args.mode or os.environ.get("CHANNEL_MODE") or cfg["channel_mode"]
    mode_cfg = cfg["modes"][mode_name]

    hist_path = "data/history.json"
    history = json.load(open(hist_path, encoding="utf-8")) if os.path.exists(hist_path) else {"used_topics": []}

    raw_comp = args.competitors or os.environ.get("COMPETITOR_CHANNELS", "")
    competitors = [c.strip() for c in raw_comp.split(",") if c.strip()] if raw_comp.strip() else cfg.get("competitor_channels", [])

    print(f"=== Running 5-Agent Competitor-Spy Autopilot ({mode_name} | competitors={competitors}) ===")
    brief = analyze_trends(mode_cfg, history["used_topics"], competitor_channels=competitors, custom_topic=args.topic, demo=args.demo)
    print(f"[Agent 1] Competitor insight -> Topic: {brief.get('topic')} | Ref: {brief.get('competitor_reference')}")

    style_req = args.style or os.environ.get("VIDEO_STYLE") or cfg.get("style", "auto_match")
    style_name, style_cfg = pick_style(cfg, history, style_req, brief)
    print(f"[Style Engine] Using visual style: {style_name}")

    script_data = write_script(brief, mode_cfg, style_cfg, demo=args.demo)
    print(f"[Agent 2] Original Script ready: {script_data['title']}")

    work_dir = "work"
    out_dir = "output"
    os.makedirs(out_dir, exist_ok=True)
    out_mp4 = os.path.join(out_dir, "short.mp4")

    assets = generate_assets(script_data, mode_cfg, style_cfg, work_dir)
    build_video(assets, script_data, mode_cfg, style_cfg, work_dir, out_mp4)

    with open(os.path.join(out_dir, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump({"mode": mode_name, "style": style_name, "competitors": competitors, "brief": brief, "script": script_data}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(out_dir, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(f"TITLE:\n{script_data['title']}\n\nYOUTUBE DESCRIPTION:\n{script_data['description']}\n\nINSTAGRAM CAPTION:\n{script_data['ig_caption']}\n")

    yt_url, ig_url = None, None
    if not args.dry_run and not args.demo:
        yt_url = upload_youtube(out_mp4, script_data, privacy=cfg.get("youtube_privacy", "public"))
        ig_url = upload_instagram(os.environ.get("PUBLIC_VIDEO_URL", "") or out_mp4, script_data.get("ig_caption", ""))

    if not args.demo:
        if brief["topic"] not in history["used_topics"]:
            history["used_topics"].append(brief["topic"])
        history["last_style"] = style_name
        history["last_run_utc"] = datetime.now(timezone.utc).isoformat()
        with open(hist_path, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

    print("=== DONE ===", json.dumps({"mp4": out_mp4, "style": style_name, "youtube": yt_url, "instagram": ig_url}))

if __name__ == "__main__":
    main()
