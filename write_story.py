"""AI story writer: picks today's best tech story and writes a Byte & Glitch episode.

    python write_story.py                       # auto-pick from the feeds
    python write_story.py --topic "Apple's new chips"
    python write_story.py --africa              # force an African tech story

Prints the path of the new stories/<slug>.json. Needs ANTHROPIC_API_KEY.
Facts are written ONLY from the fetched source articles; run fact_check.py next.
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from pipeline import news  # noqa: E402

EXAMPLE = os.path.join(ROOT, "stories", "2026-11-03-ep2-part1-the-heist.json")

STYLE = """You write ~30 second animated Instagram Reel episodes for the account VerifyTech, starring:
- Glitch: chaotic, broke indie-app-builder hexagon AI. He has a PERSONAL stake in the news (his money, his app, his groceries...).
- Byte: calm, dry-humoured boxy robot who brings the facts.

STORY SHAPE (this is what keeps people watching):
1. Frame-one hook: Glitch's first line is the most shocking true fact + why it hurts HIM. 6-14 words.
2. Byte explains with ONE fact per line. Glitch reacts emotionally between facts (short lines, jokes).
3. Show facts visually with "insert" cutaways (see list). Use 2-3 inserts per episode.
4. One plot twist or escalation near the end.
5. End on a cliffhanger, a callback joke, or a follow line. Total 7-9 scenes, ~25-35 seconds of speech.

HARD RULES:
- Every factual claim must come from the SOURCE TEXTS provided. Never add numbers, dates or names that are not in them.
- If the sources hedge ("reportedly", "analysts say"), Byte must hedge too. Rumors: say it's unconfirmed and set "rumor": true on that source.
- Each fact scene sets "source" to a sources[].id. Each source has: id, outlet, url (short display text), link (full URL), date, headline (the article's real headline).
- Never depict or voice real people. Companies and products are fine.
- "text" is the clean spoken line (numbers spelled as spoken). "voice_prompt" = same line with ElevenLabs emotion tags like [panicked] [whispering] [laughs].
- stickers/stats use digits and are max ~3 words.

ALLOWED VALUES:
set: bedroom_night | server_room | city_night | sunrise | wall_street | stakeout | vault | supermarket | space
prop: bill | coins | price_drop | speed | swarm | ticker | searchlight | laptop | heat | satellite | ""
mood.glitch: neutral panic sad suspicious listening shocked shocked_happy scheming hyped whisper determined
mood.byte: neutral calm smirk proud happy serious hidden   (byte "hidden" in scene 1, then "enter": "byte" in scene 2)
shot: two | close_glitch | close_byte   (optional; the renderer cuts automatically)
sfx: whoosh ding pop coins alarm hit
insert types (full-screen motion graphics, set "insert" + "insert_at": beat index or "all"):
  {"type":"counter","value":6.3,"label":"..."}  money/number counter with coins (value in billions, shown as $X.XB)
  {"type":"timer","minutes":20,"label":"..."}
  {"type":"laptop"}   hacked laptop terminal
  {"type":"phone","title":"...","sub":"..."}  phone app screen with a red status
  {"type":"thermo","value":50}
  {"type":"map","pins":["FRANCE","BELGIUM","LUXEMBOURG","SWEDEN","ESTONIA"],"label":"..."}  (only these pins exist)
  {"type":"satellite","label":"..."} | {"type":"uplink"} | {"type":"downlink","label":"PLACE"}
  {"type":"haiku","lines":["5","7","5"],"by":"— Glitch"}
music_mood: tense | absurd | dreamy
Also write: "cover" {headline: 2 short ALL-CAPS lines with "\\n", sub: curiosity line, set, prop, glitch mood, byte mood},
"caption" (hook line, 2-4 emoji bullet facts each with outlet+date, a question to drive comments, a 'send this to...' line),
"hashtags" (6-10).
Return ONLY the JSON object, same schema as the example."""


def claude(system, user, model, max_tokens=6000):
    from anthropic import Anthropic
    msg = Anthropic().messages.create(model=model, max_tokens=max_tokens, system=system,
                                      messages=[{"role": "user", "content": user}])
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def parse_json(text):
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def next_episode():
    nums = []
    for f in os.listdir(os.path.join(ROOT, "stories")):
        m = re.search(r"-ep(\d+)", f)
        if m:
            nums.append(int(m.group(1)))
    return max(nums or [0]) + 1


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    cfg = json.load(open(os.path.join(ROOT, "config", "settings.json")))
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic")
    ap.add_argument("--africa", action="store_true")
    ap.add_argument("--model", default=os.environ.get("CLAUDE_MODEL", cfg["claude_model"]))
    args = ap.parse_args()

    africa = args.africa or random.random() < cfg.get("africa_share", 0)
    feeds = cfg["feeds"]["africa"] if africa else cfg["feeds"]["global"] + cfg["feeds"]["africa"]
    cands = news.candidates(feeds)
    if not cands:
        raise SystemExit("No feed items fetched")
    listing = "\n".join(f"[{i}] {c['outlet']} | {c['published']} | {c['title']} | {c['link']}\n    {c['summary'][:240]}"
                        for i, c in enumerate(cands))
    learn_path = os.path.join(ROOT, "insights", "learnings.md")
    learnings = open(learn_path, encoding="utf-8").read() if os.path.exists(learn_path) else "(no data yet)"
    today = dt.date.today().isoformat()

    # 1) pick the story
    pick = parse_json(claude(
        "You are the editor of a viral tech-news cartoon on Instagram. Pick stories that are surprising, concrete "
        "(numbers, stakes) and explainable in 30 seconds. Avoid politics-only stories and anything about real people's private lives.",
        f"Today is {today}. {'Topic requested: ' + args.topic if args.topic else ''}\n"
        f"{'Prefer an African tech/fintech story.' if africa else ''}\n"
        f"What has worked on our account so far:\n{learnings}\n\nCandidates:\n{listing}\n\n"
        'Return JSON: {"pick": [indices of 1-3 items that cover ONE story], "angle": "one-line story angle", "why": "..."}',
        args.model, 1000))
    chosen = [cands[i] for i in pick["pick"] if i < len(cands)]
    print("picked:", [c["title"] for c in chosen], "|", pick.get("angle"), file=sys.stderr)

    # 2) read the actual articles
    sources_text = "\n\n".join(
        f"=== SOURCE {k} ===\noutlet: {c['outlet']}\nheadline: {c['title']}\nlink: {c['link']}\npublished: {c['published']}\n"
        f"text:\n{news.article_text(c['link'])}" for k, c in enumerate(chosen))

    # 3) write the episode
    ep = next_episode()
    example = open(EXAMPLE, encoding="utf-8").read()
    story = parse_json(claude(
        STYLE,
        f"Today is {today}. Write episode EP.{ep}. Angle: {pick.get('angle')}\n\n"
        f"What has worked on our account:\n{learnings}\n\nSOURCE TEXTS:\n{sources_text}\n\nEXAMPLE (schema + tone):\n{example}",
        args.model, 8000))
    slug_title = re.sub(r"[^a-z0-9]+", "-", story.get("title", "episode").lower()).strip("-")[:40]
    story["slug"] = f"{today}-ep{ep}-{slug_title}"
    story["episode"] = f"EP.{ep}"
    story["series"] = "BYTE & GLITCH"
    story["voice_dir"] = f"voices/ep{ep}"
    story.setdefault("voices", json.load(open(EXAMPLE, encoding="utf-8"))["voices"])
    path = os.path.join(ROOT, "stories", f"{story['slug']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(story, f, indent=2, ensure_ascii=False)
    print(path)


if __name__ == "__main__":
    main()
