"""Agent 1: Competitor Viral Spy (scans competitor YouTube Shorts via yt-dlp, ranks by views, analyzes hook/style) + RSS fallback."""
import json
import subprocess
import xml.etree.ElementTree as ET
import requests
from agents.gemini_client import call_gemini_json

def _normalize_channel_shorts_url(entry: str) -> str:
    s = entry.strip()
    if not s:
        return ""
    if s.startswith("http://") or s.startswith("https://"):
        return s.rstrip("/") if "/shorts" in s else s.rstrip("/") + "/shorts"
    if not s.startswith("@"):
        s = "@" + s
    return f"https://www.youtube.com/{s}/shorts"

def scan_competitors(channels: list[str], max_per_channel: int = 12) -> list[dict]:
    """Pulls real titles + view counts of recent Shorts from competitor channels (zero API key, zero media download)."""
    found = []
    for ch in channels:
        url = _normalize_channel_shorts_url(ch)
        if not url:
            continue
        try:
            cmd = [
                "yt-dlp",
                "--flat-playlist",
                "--playlist-end", str(max_per_channel),
                "--dump-json",
                "--no-warnings",
                url,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            for line in res.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                    title = (item.get("title") or "").strip()
                    views = int(item.get("view_count") or 0)
                    vid_id = item.get("id") or ""
                    if title and vid_id:
                        found.append({
                            "channel": ch.strip(),
                            "video_id": vid_id,
                            "title": title,
                            "views": views,
                            "duration": item.get("duration") or 0,
                        })
                except Exception:
                    continue
        except Exception as exc:
            print(f"[Agent 1] Competitor scan warning for {ch}: {exc}")
    found.sort(key=lambda x: x["views"], reverse=True)
    return found

def fetch_rss_trends(feeds: list[str], limit: int = 12) -> list[str]:
    titles = []
    for url in feeds:
        try:
            r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            root = ET.fromstring(r.content)
            for item in root.findall(".//item/title")[:limit]:
                t = (item.text or "").strip()
                if t and t not in titles:
                    titles.append(t)
        except Exception:
            pass
    return titles[:limit]

def analyze_trends(mode_cfg: dict, used_topics: list[str], competitor_channels: list[str] | None = None, custom_topic: str = "", demo: bool = False) -> dict:
    if demo:
        return {
            "topic": "Offline AI Phone Features 2026",
            "angle": "Shocking mobile AI trick that works even in airplane mode",
            "hook_idea": "Kya aapko pata hai ab aapka phone bina internet ke bhi live AI chala sakta hai?",
            "competitor_reference": "Demo viral tech format (1.2M views pattern)",
            "viral_formula": "2-second curiosity shock -> quick reveal -> mind-blown payoff -> comment CTA",
            "recommended_style": "neon_cyberpunk",
            "why_viral": "High curiosity hook + relatable everyday smartphone topic",
        }

    comp_videos = scan_competitors(competitor_channels or [])
    if comp_videos:
        print(f"[Agent 1] Scanned {len(comp_videos)} competitor Shorts. Top hit: {comp_videos[0]['title'][:60]} ({comp_videos[0]['views']:,} views)")
    rss_titles = fetch_rss_trends(mode_cfg.get("rss_feeds", []))

    comp_block = json.dumps(comp_videos[:15], indent=2, ensure_ascii=False) if comp_videos else "None supplied."
    rss_block = "\n".join(f"- {h}" for h in rss_titles[:12]) if rss_titles else "None."
    avoid = ", ".join(used_topics[-30:]) if used_topics else "None yet"

    if custom_topic:
        topic_instruction = f"User requested this exact topic: {custom_topic}. Use the competitor viral patterns below ONLY for hook/pacing inspiration."
    else:
        topic_instruction = (
            "Analyze the top-performing competitor Shorts below (by views) and pick ONE winning viral pattern/angle "
            "that is NOT in the already-used list. Create a 100% ORIGINAL fresh topic/story inspired by why that competitor video went viral — NEVER copy their script word-for-word."
        )

    prompt = f"""
You are Agent 1 (Competitor Viral Spy & Trend Analyst) for a short-form channel.
Niche: {mode_cfg["niche"]}
Language/Tone: {mode_cfg["language"]}

Top Competitor Shorts (real view counts):
{comp_block}

Today's Trending Headlines (bonus context):
{rss_block}

Already used topics (DO NOT REPEAT):
{avoid}

Task:
{topic_instruction}

Return strictly valid JSON with keys:
- "topic": concise original topic name
- "competitor_reference": which competitor video & view count inspired this structure (or "Trending News" if none)
- "viral_formula": exact hook + pacing + retention structure extracted from the winning competitor video
- "recommended_style": best matching visual style from ["paper_cutout", "neon_cyberpunk", "2d_vector", "3d_pixar", "anime_manga", "dark_noir"]
- "angle": fresh original viral storytelling angle
- "hook_idea": killer first 2-second hook in the target language
- "why_viral": 1-sentence explanation of why viewers will watch to 100% and comment
"""
    return call_gemini_json(prompt)
