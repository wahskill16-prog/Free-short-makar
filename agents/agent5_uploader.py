"""Agent 5: Uploads finished Short to YouTube (Data API v3, free quota) & optional Instagram Reels."""
import os
import time
import requests

def upload_youtube(mp4_path: str, script_data: dict, privacy: str = "public") -> str | None:
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        print("[Agent 5] YouTube secrets not set — skipping YT upload (MP4 saved as GitHub Artifact).")
        return None

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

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
            "title": script_data["title"][:98],
            "description": script_data.get("description", ""),
            "tags": script_data.get("tags", []),
            "categoryId": "20",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(mp4_path, chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    url = f"https://youtube.com/shorts/{resp['id']}"
    print(f"[Agent 5] YouTube LIVE: {url}")
    return url

def upload_instagram(public_video_url: str, caption: str) -> str | None:
    ig_id = os.environ.get("IG_USER_ID", "").strip()
    ig_tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (ig_id and ig_tok and public_video_url):
        print("[Agent 5] Instagram secrets or PUBLIC_VIDEO_URL not set — skipping IG upload.")
        return None

    base = f"https://graph.facebook.com/v21.0/{ig_id}"
    r = requests.post(
        f"{base}/media",
        data={
            "media_type": "REELS",
            "video_url": public_video_url,
            "caption": caption,
            "access_token": ig_tok,
        },
        timeout=30,
    )
    r.raise_for_status()
    creation_id = r.json()["id"]
    print(f"[Agent 5] IG container created: {creation_id}")

    for _ in range(30):
        st = requests.get(
            f"https://graph.facebook.com/v21.0/{creation_id}",
            params={"fields": "status_code", "access_token": ig_tok},
            timeout=15,
        ).json()
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"IG processing error: {st}")
        time.sleep(10)

    pub = requests.post(
        f"{base}/media_publish",
        data={"creation_id": creation_id, "access_token": ig_tok},
        timeout=30,
    )
    pub.raise_for_status()
    media_id = pub.json()["id"]
    perm = requests.get(
        f"https://graph.facebook.com/v21.0/{media_id}",
        params={"fields": "permalink", "access_token": ig_tok},
        timeout=15,
    ).json().get("permalink")
    print(f"[Agent 5] Instagram LIVE: {perm}")
    return perm
