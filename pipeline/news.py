"""Fetch candidate stories from RSS feeds and the text of source articles."""
import html
import re

import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; VerifyTechBot/1.0)"}


def candidates(feeds, per_feed=8):
    import feedparser
    out = []
    for url in feeds:
        try:
            parsed = feedparser.parse(url)
        except Exception as e:  # noqa: BLE001
            print("feed failed:", url, e)
            continue
        for e in parsed.entries[:per_feed]:
            summary = re.sub("<[^>]+>", " ", e.get("summary", ""))
            out.append({
                "title": html.unescape(e.get("title", "")).strip(),
                "link": e.get("link", ""),
                "published": e.get("published", ""),
                "outlet": parsed.feed.get("title", url),
                "summary": html.unescape(re.sub(r"\s+", " ", summary)).strip()[:500],
            })
    return out


def article_text(url, limit=12000):
    """Plain text of a web page (good enough for an LLM to read and fact-check)."""
    try:
        r = requests.get(url, headers=UA, timeout=20)
        r.raise_for_status()
    except Exception as e:  # noqa: BLE001
        return f"[could not fetch {url}: {e}]"
    t = r.text
    t = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    return t[:limit]
