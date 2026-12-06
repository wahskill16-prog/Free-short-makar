# Free 5-Agent Cloud Shorts Autopilot (GitHub Actions)

Runs 100% free in the cloud on GitHub Actions — works right from your phone, no laptop or paid AI needed.

## The 5 Agents
1. **Agent 1 (`agents/agent1_analyzer.py`)**: Scans free trending RSS feeds & picks the best unused viral topic via Gemini free tier.
2. **Agent 2 (`agents/agent2_scripter.py`)**: Writes a tight 5-scene Short script, on-screen headlines, captions & hashtags.
3. **Agent 3 (`agents/agent3_media.py`)**: Generates free neural voiceover (`edge-tts`) + optional free Pexels vertical clips.
4. **Agent 4 (`agents/agent4_editor.py`)**: Composites 1080x1920 30fps safe-zone kinetic typography video with royalty-free ambient audio (`-14 LUFS`).
5. **Agent 5 (`agents/agent5_uploader.py`)**: Auto-uploads to YouTube Shorts (free Data API v3 quota) + optional Instagram Reels, and always saves the MP4 as a downloadable GitHub Artifact.

For free Instagram Comment + DM auto-replies, see `docs/MANYCHAT_DM_GUIDE.md`.

## Required Free Secret (Minimum to start)
- `GEMINI_API_KEY`: Get free at https://aistudio.google.com/apikey (no credit card).

## Optional Free Secrets
- `PEXELS_API_KEY`: Free stock B-roll from https://www.pexels.com/api/ (if omitted, uses sleek dark cinematic typography automatically).
- `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`: Free YouTube Data API v3 auto-upload.
- `IG_USER_ID`, `IG_ACCESS_TOKEN`: Optional Instagram Graph API Reels upload.
