"""Put a rendered episode into the posting queue at the next free slot.

    python queue_draft.py stories/<slug>.json
    python queue_draft.py stories/<slug>.json --at "2026-11-04 21:00"   # custom time (local tz)

Creates queue/<slug>/ with video.mp4, cover.jpg, caption.txt, post.json
(+ FACTCHECK.md if present). Merging the PR that adds this folder = approval.
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def taken_slots():
    out = set()
    for p in glob.glob(os.path.join(ROOT, "queue", "*", "post.json")):
        out.add(json.load(open(p))["post_at"][:16])
    return out


def next_slot(cfg, now=None):
    tz = ZoneInfo(cfg["timezone"])
    now = now or dt.datetime.now(tz)
    hh, mm = map(int, cfg["post_time"].split(":"))
    taken = taken_slots()
    for add in range(0, 60):
        day = (now + dt.timedelta(days=add)).replace(hour=hh, minute=mm, second=0, microsecond=0)
        if DAYS[day.weekday()] in cfg["post_days"] and day > now + dt.timedelta(minutes=30):
            if day.isoformat()[:16] not in taken:
                return day
    raise RuntimeError("no free slot in the next 60 days")


def main():
    cfg = json.load(open(os.path.join(ROOT, "config", "settings.json")))
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--at", help='local time "YYYY-MM-DD HH:MM"')
    args = ap.parse_args()
    story = json.load(open(args.story, encoding="utf-8"))
    slug = story["slug"]
    out = os.path.join(ROOT, "output")
    tz = ZoneInfo(cfg["timezone"])
    q = os.path.join(ROOT, "queue", slug)
    existing = os.path.join(q, "post.json")
    if args.at:
        when = dt.datetime.strptime(args.at, "%Y-%m-%d %H:%M").replace(tzinfo=tz)
    elif os.path.exists(existing):          # re-render keeps its slot
        when = dt.datetime.fromisoformat(json.load(open(existing))["post_at"])
    else:
        when = next_slot(cfg)

    os.makedirs(q, exist_ok=True)
    shutil.copy(os.path.join(out, f"{slug}.mp4"), os.path.join(q, "video.mp4"))
    shutil.copy(os.path.join(out, f"{slug}_cover.jpg"), os.path.join(q, "cover.jpg"))
    shutil.copy(os.path.join(out, f"{slug}_caption.txt"), os.path.join(q, "caption.txt"))
    fc = os.path.join(out, f"{slug}_FACTCHECK.md")
    if os.path.exists(fc):
        shutil.copy(fc, os.path.join(q, "FACTCHECK.md"))
    json.dump({"slug": slug, "title": story.get("title"), "post_at": when.isoformat()},
              open(os.path.join(q, "post.json"), "w"), indent=2)
    print(when.isoformat())


if __name__ == "__main__":
    main()
