"""Publish a rendered Reel via the official Instagram Graph API.

    python publish_instagram.py output/<slug>.mp4 --video-url https://<public-url>/<slug>.mp4

Instagram must be able to download the video from a PUBLIC URL (e.g. Supabase
Storage public bucket). Needs IG_USER_ID and IG_ACCESS_TOKEN in .env.
Use --dry-run to print what would be posted without posting.
"""
import argparse
import os
import time

import requests
from dotenv import load_dotenv

API = "https://graph.facebook.com/v21.0"


def upload_to_supabase(path, content_type="video/mp4", name=None):
    """Upload to a public Supabase bucket and return its URL."""
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_KEY"]
    bucket = os.environ.get("SUPABASE_BUCKET", "reels")
    name = name or os.path.basename(path)
    with open(path, "rb") as f:
        r = requests.post(f"{url}/storage/v1/object/{bucket}/{name}",
                          headers={"Authorization": f"Bearer {key}", "Content-Type": content_type, "x-upsert": "true"},
                          data=f)
    r.raise_for_status()
    return f"{url}/storage/v1/object/public/{bucket}/{name}"


def publish(video, caption, cover=None, video_url=None, name_prefix=""):
    """Publish one Reel. Returns the Instagram media id."""
    ig_user = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    video_url = video_url or upload_to_supabase(video, name=name_prefix + os.path.basename(video))
    data = {"media_type": "REELS", "video_url": video_url, "caption": caption,
            "share_to_feed": "true", "access_token": token}
    if cover and os.path.exists(cover) and os.environ.get("SUPABASE_URL"):
        data["cover_url"] = upload_to_supabase(cover, "image/jpeg", name=name_prefix + os.path.basename(cover))

    r = requests.post(f"{API}/{ig_user}/media", data=data)
    r.raise_for_status()
    container = r.json()["id"]
    print("container:", container)
    for _ in range(60):
        st = requests.get(f"{API}/{container}", params={"fields": "status_code,status", "access_token": token}).json()
        print("status:", st.get("status_code"))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(5)
    else:
        raise RuntimeError("Timed out waiting for Instagram to process the video")
    r = requests.post(f"{API}/{ig_user}/media_publish", data={"creation_id": container, "access_token": token})
    r.raise_for_status()
    media_id = r.json()["id"]
    print("published media id:", media_id)
    return media_id


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--video-url", help="public URL of the mp4 (skips Supabase upload)")
    ap.add_argument("--caption-file")
    ap.add_argument("--cover", help="cover image (defaults to <video>_cover.jpg next to the mp4)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cap_file = args.caption_file or args.video.replace(".mp4", "_caption.txt")
    caption = open(cap_file, encoding="utf-8").read().strip() if os.path.exists(cap_file) else ""
    if args.dry_run:
        print("DRY RUN\nvideo:", args.video, "\ncaption:\n", caption)
        return
    publish(args.video, caption, args.cover or args.video.replace(".mp4", "_cover.jpg"), args.video_url)


if __name__ == "__main__":
    main()
