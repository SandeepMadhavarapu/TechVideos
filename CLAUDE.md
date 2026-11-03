# Byte & Glitch — animated tech-story Reels

Pipeline: `write_story.py` (news → story JSON via Claude) → `fact_check.py` (Claude verifies every line against the sources) → `make_video.py` (voices + music + animation → MP4 + cover) → `queue_draft.py` (schedules into queue/) → `publish_queue.py` (posts due items via the Graph API). `insights.py` writes weekly reports and `insights/learnings.md`, which the writer reads.
GitHub Actions run all of this: daily-draft (opens a PR), rerender-draft, publish-queue, weekly-report. Merging a draft PR = approval.

## Making a new video
1. `python write_story.py --topic "<topic>"` (or no topic to auto-pick from RSS). Writes `stories/<slug>.json`.
2. Check every fact in the JSON against its sources. Rumors must be labeled as rumors.
3. `python make_video.py stories/<slug>.json --preview` for a 6s check, then without `--preview` for the full render.
4. `python queue_draft.py stories/<slug>.json` then commit; `publish_queue.py` posts it at the slot.

## Story JSON rules (see stories/2026-11-03-ep1-ai-bill-ate-my-rent.json)
- Tell a story, not a news read: Glitch has a personal problem -> Byte brings the news -> Glitch reacts -> plot twist -> cliffhanger.
- 10–14 scenes. Each: speaker, set, prop, mood {glitch, byte}, sticker, optional stat/stat_label, optional source id, sfx, voice_prompt (with ElevenLabs tags), text (clean).
- Every fact scene points to `sources[]` with the real outlet, url, date and headline. Rumors get `"rumor": true` and Byte must say so.
- `cover` block makes the thumbnail: 2-line ALL-CAPS curiosity headline + sub line.
- Original characters only: no real people, no company logos.

## Voices
ElevenLabs: Byte = "EJ Calm" (wfDOIda26ysF4KJAAUlG), Glitch = "Kai - Energetic Anime Hero" (S0ypc51SmsvcKXTWvjqJ), model eleven_v4.
Lines live in `voices/<episode>/01.mp3 ...`; missing ones are generated with ELEVENLABS_API_KEY, else Kokoro fallback.
`tempo` in the story speeds voices up slightly (1.08 keeps it snappy).

## Design
All drawing lives in `pipeline/render.py` (palette at the top). Voices are set in `pipeline/tts.py` `DEFAULT_VOICES` or per story with a `"voices"` key.

## Never
- Commit `.env` or put tokens in code.
- Post without the user's go-ahead on the first few videos.
- Log in to Instagram with a password or use browser automation; only the Graph API.
