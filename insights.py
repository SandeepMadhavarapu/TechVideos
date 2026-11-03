"""Weekly performance report: pulls Reels insights and teaches the story writer.

    python insights.py              # writes insights/reports/<date>.md and updates insights/learnings.md
    python insights.py --no-ai      # numbers only, no Claude summary

Needs IG_USER_ID + IG_ACCESS_TOKEN (and ANTHROPIC_API_KEY for the summary).
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
API = "https://graph.facebook.com/v21.0"
# Metric names change between API versions; each one is requested separately and skipped if unsupported.
METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "follows", "reels_skip_rate"]


def get(path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.get(f"{API}/{path}", params=params, timeout=30)
    return r.json()


def media_insights(mid):
    out = {}
    for m in METRICS:
        res = get(f"{mid}/insights", metric=m)
        try:
            out[m] = res["data"][0]["values"][0]["value"]
        except (KeyError, IndexError, TypeError):
            pass
    return out


def story_meta():
    """media_id -> our story info (hook line, sets, title) from posted/ + stories/."""
    meta = {}
    for p in glob.glob(os.path.join(ROOT, "posted", "*.json")):
        info = json.load(open(p))
        sp = os.path.join(ROOT, "stories", f"{info['slug']}.json")
        st = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
        sc = st.get("scenes", [{}])
        meta[str(info.get("media_id"))] = {
            "slug": info["slug"], "title": st.get("title"), "hook": sc[0].get("text") if sc else None,
            "cover": (st.get("cover") or {}).get("headline"), "scenes": len(sc), "mood": st.get("music_mood")}
    return meta


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ai", action="store_true")
    ap.add_argument("--days", type=int, default=28)
    args = ap.parse_args()

    uid = os.environ["IG_USER_ID"]
    acct = get(uid, fields="username,followers_count,media_count")
    media = get(f"{uid}/media", fields="id,caption,media_product_type,timestamp,permalink", limit=50).get("data", [])
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    ours = story_meta()
    rows = []
    for m in media:
        ts = dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
        if ts < since or m.get("media_product_type") != "REELS":
            continue
        ins = media_insights(m["id"])
        rows.append({"id": m["id"], "posted": ts.date().isoformat(), "permalink": m.get("permalink"),
                     "caption": (m.get("caption") or "")[:90].replace("\n", " "), **ours.get(m["id"], {}), **ins})

    today = dt.date.today().isoformat()
    cols = ["posted", "views", "reach", "ig_reels_avg_watch_time", "reels_skip_rate", "shares", "saved", "likes", "comments", "follows"]
    lines = [f"# Weekly report: {today}", "",
             f"**@{acct.get('username')}**: {acct.get('followers_count')} followers · {acct.get('media_count')} posts", "",
             "| Reel | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for r in sorted(rows, key=lambda x: x.get("views", 0) or 0, reverse=True):
        name = r.get("title") or r["caption"][:40]
        lines.append(f"| [{name}]({r.get('permalink')}) | " + " | ".join(str(r.get(c, "–")) for c in cols) + " |")

    summary = ""
    if rows and not args.no_ai and os.environ.get("ANTHROPIC_API_KEY"):
        from write_story import claude
        cfg = json.load(open(os.path.join(ROOT, "config", "settings.json")))
        summary = claude(
            "You analyse Instagram Reels performance for a small animated tech-news account (VerifyTech, characters Byte & Glitch). "
            "Judge by rates, not raw views: skip rate (lower is better), average watch time vs length, shares and saves per reach, follows. "
            "Be concrete and honest; small samples are noisy, say so.",
            "Data (JSON):\n" + json.dumps(rows, indent=1, ensure_ascii=False) +
            "\n\nWrite markdown with two parts:\n## What happened\n3-6 bullets.\n"
            "## Learnings for the writer\n3-6 short, durable, actionable rules for future episodes (hooks, topics, length, moods). "
            "These get fed straight into the AI story writer.",
            os.environ.get("CLAUDE_MODEL", cfg["claude_model"]), 2000)
        lines += ["", summary]

    os.makedirs(os.path.join(ROOT, "insights", "reports"), exist_ok=True)
    rep = os.path.join(ROOT, "insights", "reports", f"{today}.md")
    open(rep, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    if "## Learnings for the writer" in summary:
        learn = summary.split("## Learnings for the writer", 1)[1].strip()
        open(os.path.join(ROOT, "insights", "learnings.md"), "w", encoding="utf-8").write(
            f"_Updated {today} from {len(rows)} reels._\n\n{learn}\n")
    print(rep)


if __name__ == "__main__":
    main()
