"""AI fact-checker: verifies every line of an episode against its source articles.

    python fact_check.py stories/<slug>.json

Writes output/<slug>_FACTCHECK.md and exits with code 1 if any claim is
unsupported or contradicted, so the draft gets flagged for a human.
Needs ANTHROPIC_API_KEY. Each source needs a full "link".
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from pipeline import news  # noqa: E402
from write_story import claude, parse_json  # noqa: E402

SYSTEM = """You are a strict fact-checker for a tech-news cartoon whose brand promise is "every fact verified".
For EVERY line in the script (spoken lines, stickers, stats, insert labels, cover text, caption bullets), decide:
- "supported": the source text clearly says it (paraphrase is fine)
- "overstated": the source says something weaker or hedged (e.g. "most of it" vs "all of it", "analysts say" vs fact)
- "unsupported": not in any source
- "contradicted": a source says otherwise
- "opinion/joke": not a factual claim (character reactions, jokes, original haiku) - fine
Be literal about numbers, dates, places and who said what. Return ONLY JSON:
{"verdict": "pass" | "fix", "items": [{"where": "scene 3 text", "claim": "...", "status": "...", "evidence": "short quote or 'none'", "fix": "suggested rewrite or ''"}]}"""


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    cfg = json.load(open(os.path.join(ROOT, "config", "settings.json")))
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--out", default=os.path.join(ROOT, "output"))
    ap.add_argument("--model", default=os.environ.get("CLAUDE_MODEL", cfg["claude_model"]))
    args = ap.parse_args()
    story = json.load(open(args.story, encoding="utf-8"))
    os.makedirs(args.out, exist_ok=True)

    src_text = []
    for s in story.get("sources", []):
        link = s.get("link")
        body = news.article_text(link) if link else "[no link given - cannot verify]"
        src_text.append(f"=== {s['id']} | {s['outlet']} | {s.get('date')} | {s.get('headline')} | {link}\n{body}")

    script = {
        "cover": story.get("cover"),
        "caption": story.get("caption"),
        "scenes": [{k: sc.get(k) for k in ("speaker", "text", "sticker", "stat", "stat_label", "insert", "source")}
                   for sc in story["scenes"]],
    }
    res = parse_json(claude(SYSTEM, f"SCRIPT:\n{json.dumps(script, indent=1, ensure_ascii=False)}\n\nSOURCES:\n" + "\n\n".join(src_text),
                            args.model, 6000))

    bad = [i for i in res.get("items", []) if i.get("status") in ("unsupported", "contradicted", "overstated")]
    icon = {"supported": "✅", "overstated": "⚠️", "unsupported": "❌", "contradicted": "❌", "opinion/joke": "💬"}
    lines = [f"# Fact-check: {story.get('title', story.get('slug'))}", "",
             f"**Verdict: {'PASS ✅' if not bad else f'NEEDS FIXES ❌ ({len(bad)} issue(s))'}**", "",
             "| | Where | Claim | Evidence | Suggested fix |", "|---|---|---|---|---|"]
    for i in res.get("items", []):
        cell = lambda x: str(x or "").replace("|", "/").replace("\n", " ")[:220]  # noqa: E731
        lines.append(f"| {icon.get(i.get('status'), '?')} | {cell(i.get('where'))} | {cell(i.get('claim'))} | {cell(i.get('evidence'))} | {cell(i.get('fix'))} |")
    lines += ["", "Sources checked:"] + [f"- [{s['outlet']}: {s.get('headline')}]({s.get('link', '')}) ({s.get('date')})" for s in story.get("sources", [])]
    path = os.path.join(args.out, f"{story['slug']}_FACTCHECK.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(path)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
