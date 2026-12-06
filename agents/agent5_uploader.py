"""Agent 5: Free auto-uploader for YouTube Shorts (Data API v3) and Instagram Reels (Graph API + free temp HTTPS staging)."""
import os
import time
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

def upload_youtube(mp4_path: str, script_data: dict, privacy: str = "public") -> str | None:
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        print("[Agent 5] YouTube secrets not configured — skipping YouTube upload.")
        return None

    creds = Credentials(
        token=None,
        refresh_token=rtok,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=cid,
        client_secret=csec,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": (script_data.get("title") or "Daily Viral Short #shorts")[:98],
            "description": script_data.get("description") or "#shorts",
            "tags": script_data.get("tags") or ["shorts", "viral"],
            "categoryId": "22",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(mp4_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = req.execute()
    vid = resp.get("id")
    url = f"https://youtube.com/shorts/{vid}" if vid else None
    print(f"[Agent 5] Uploaded YouTube Short: {url}")
    return url

def _stage_public_mp4_url(mp4_path: str) -> str | None:
    """Uploads short.mp4 to a free HTTPS host so Instagram Graph API can pull it."""
    # Try catbox.moe first (direct HTTPS mp4 link)
    try:
        with open(mp4_path, "rb") as f:
            r = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": ("short.mp4", f, "video/mp4")},
                timeout=60,
            )
        if r.status_code == 200 and r.text.strip().startswith("https://"):
            return r.text.strip()
    except Exception as exc:
        print(f"[Agent 5] catbox staging warning: {exc}")
    # Fallback: tmpfiles.org (direct download URL uses /dl/)
    try:
        with open(mp4_path, "rb") as f:
            r = requests.post("https://tmpfiles.org/api/v1/upload", files={"file": ("short.mp4", f, "video/mp4")}, timeout=60)
        if r.status_code == 200:
            u = r.json().get("data", {}).get("url", "")
            if "tmpfiles.org/" in u:
                return u.replace("http://", "https://").replace("tmpfiles.org/", "tmpfiles.org/dl/", 1)
    except Exception as exc:
        print(f"[Agent 5] tmpfiles staging warning: {exc}")
    return None

def upload_instagram(mp4_path_or_url: str, caption: str) -> str | None:
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (ig_id and token):
        print("[Agent 5] Instagram secrets not configured — skipping IG Reels upload.")
        return None

    public_url = mp4_path_or_url if mp4_path_or_url.startswith("http") else _stage_public_mp4_url(mp4_path_or_url)
    if not public_url:
        print("[Agent 5] Could not stage public HTTPS URL for Instagram — skipping IG upload.")
        return None
    print(f"[Agent 5] Staged IG Reel URL: {public_url}")

    r = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media",
        data={"media_type": "REELS", "video_url": public_url, "caption": caption, "access_token": token},
        timeout=45,
    )
    r.raise_for_status()
    creation_id = r.json()["id"]
    for _ in range(24):
        st = requests.get(
            f"https://graph.facebook.com/v21.0/{creation_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=20,
        ).json()
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"IG Reel processing error: {st}")
        time.sleep(5)

    pub = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    )
    pub.raise_for_status()
    media_id = pub.json().get("id")
    print(f"[Agent 5] Published Instagram Reel ID: {media_id}")
    return f"ig:{media_id}"
