# VerifyTech · Byte & Glitch

<!-- atlas:overview -->
![Story / fact check / human review](docs/overview-flow.svg)

[**Project guide ↗**](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/atlas/#0/15) · [Evidence](README.md) · [Other projects](https://sandeepmadhavarapu.github.io/SandeepMadhavarapu/atlas/)

<details>
<summary>Move a news idea through an animation pipeline.</summary>

Story preparation and fact checks precede human review.

**Evidence** — An approval step separates generation from publishing.

**Limits** — Review sources and permissions before publishing.

**Try it** — Read the local workflow and review a story offline.

</details>
<!-- /atlas:overview -->

Story-driven animated tech-news Reels, made and posted by an AI pipeline with a human approval step.
Glitch (a broke, chaotic hexagon AI) gets into trouble, and Byte (his calm robot mentor) explains the news. Every fact has an on-screen source.

## How it works (no laptop needed day to day)

```
Mon/Wed/Sat 08:07  🤖 AI picks the best story → writes episode → fact-checks it → renders video + cover
                    → opens a Pull Request on GitHub (you both get an email)
You (or your partner) watch it in the PR  →  Merge = approve   ·   Close = skip   ·   Edit the story JSON = auto re-render
21:00              📤 Publish queue posts approved Reels via the official Instagram API
Sunday 09:13       📊 Weekly report → GitHub issue, and learnings fed back into the AI writer
```
All times are Nairobi (set in `config/settings.json`).

## One-time setup

**1. GitHub**
- Add your partner: repo → Settings → Collaborators → Add people.
- Settings → Actions → General → *Workflow permissions*: select **Read and write**, and tick **Allow GitHub Actions to create and approve pull requests**.
- Settings → Secrets and variables → Actions → *New repository secret* for each:

| Secret | What it is |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key (console.anthropic.com), used for writing, fact-checking and reports |
| `IG_USER_ID` | Instagram professional account ID |
| `IG_ACCESS_TOKEN` | Long-lived Instagram Graph API token (expires ~60 days, so set a reminder to refresh it) |
| `SUPABASE_URL` / `SUPABASE_SERVICE_KEY` | Supabase project with a **public** storage bucket named `reels` (Instagram downloads the video from there) |
| `ELEVENLABS_API_KEY` | Optional. Real character voices. Without it, the free built-in voices are used |

**2. Instagram**: the account must be Professional (Creator/Business) and linked to a Facebook Page, with a Meta app that has the Instagram Graph API (content publishing + insights).

## Daily use

- **Approve:** open the PR → *Files changed* → `queue/<slug>/video.mp4` → *View file* to watch. Read the fact-check table in the PR description. Merge to schedule.
- **Fix a line:** edit `stories/<slug>.json` in the PR (pencil icon). The video re-renders automatically and the bot comments when done.
- **Skip:** close the PR.
- **Make one now / pick the topic:** Actions → *Daily draft* → *Run workflow* → type a topic or tick "African tech story".
- **Post at a custom time / post an old video:** locally run `python queue_draft.py stories/<slug>.json --at "2026-11-07 18:00"`, then commit and push.

> ⚠️ Anything in `queue/` on the main branch **will post** at its time. Only merge what you want live.

## Run locally (Windows PowerShell, one command per line)
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python get_models.py
copy .env.example .env
```
ffmpeg: `winget install Gyan.FFmpeg`

```
python write_story.py --topic "your topic"
python fact_check.py stories/<slug>.json
python make_video.py stories/<slug>.json
python queue_draft.py stories/<slug>.json
python publish_queue.py --dry-run
python insights.py
```

## Files
- `stories/`: episode scripts (JSON), the single source of truth
- `pipeline/`: renderer (sets, characters, inserts, captions), voices, music, SFX, news fetcher
- `queue/`: approved Reels waiting to post · `posted/`: log of what went live
- `insights/`: weekly reports + `learnings.md` (read by the AI writer)
- `branding/`: profile pictures
