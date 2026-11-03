"""Post every queued Reel whose post_at time has arrived.

    python publish_queue.py            # post what's due
    python publish_queue.py --dry-run  # just list what would post

Runs hourly on GitHub Actions (only on the main branch, so only
APPROVED/merged drafts can ever post). After posting, the item moves to
posted/<slug>.json and its queue folder is deleted.
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max", type=int, default=1, help="max posts per run (avoids bursts)")
    args = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    due = []
    for p in sorted(glob.glob(os.path.join(ROOT, "queue", "*", "post.json"))):
        meta = json.load(open(p))
        if dt.datetime.fromisoformat(meta["post_at"]) <= now:
            due.append((meta, os.path.dirname(p)))
    if not due:
        print("nothing due")
        return
    from publish_instagram import publish
    os.makedirs(os.path.join(ROOT, "posted"), exist_ok=True)
    for meta, folder in due[: args.max]:
        caption = open(os.path.join(folder, "caption.txt"), encoding="utf-8").read().strip()
        print("posting:", meta["slug"])
        if args.dry_run:
            continue
        media_id = publish(os.path.join(folder, "video.mp4"), caption, os.path.join(folder, "cover.jpg"),
                           name_prefix=meta["slug"] + "_")
        meta.update({"media_id": media_id, "posted_at": now.isoformat()})
        json.dump(meta, open(os.path.join(ROOT, "posted", f"{meta['slug']}.json"), "w"), indent=2)
        shutil.rmtree(folder)
        print("posted", meta["slug"], media_id)


if __name__ == "__main__":
    main()
