"""Render an Instagram-ready Reel (+ cover) from a story JSON.

    python make_video.py stories/<slug>.json
    python make_video.py stories/<slug>.json --preview      # first 8s only
    python make_video.py stories/<slug>.json --frame 120    # one PNG
    python make_video.py stories/<slug>.json --cover-only

Voices: put takes in the story's voice_dir as 01.mp3, 02.mp3 ... (one per scene),
or set ELEVENLABS_API_KEY to generate missing lines; anything still missing
falls back to the free offline Kokoro voice.

Output (output/):  <slug>.mp4  <slug>_cover.jpg  <slug>_caption.txt
"""
import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from pipeline import music, sfx, tts  # noqa: E402
from pipeline.render import H, W, Renderer, render_cover  # noqa: E402

FPS = 30


def main():
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(ROOT, ".env"))
    except ImportError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--out", default=os.path.join(ROOT, "output"))
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--frame", type=int, nargs="*")
    ap.add_argument("--cover-only", action="store_true")
    args = ap.parse_args()

    story = json.load(open(args.story, encoding="utf-8"))
    slug = story.get("slug") or os.path.splitext(os.path.basename(args.story))[0]
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()

    cover = render_cover(story, os.path.join(args.out, f"{slug}_cover.jpg"))
    print("cover ->", cover)
    if args.cover_only:
        return

    voice, timing, used = tts.synthesize(story, ROOT)
    total = len(voice) / tts.SR
    print(f"voices: {used.count('file')} from files, {used.count('kokoro')} kokoro fallback, {used.count('silent')} silent beats  ({total:.1f}s)")

    r = Renderer(story, timing, tts.mouth_envelope(voice, timing, FPS, "byte"),
                 tts.mouth_envelope(voice, timing, FPS, "glitch"), FPS, total)

    if args.frame:
        for f in args.frame:
            p = os.path.join(args.out, f"{slug}_frame{f}.png")
            r.frame(f).save(p)
            print("frame ->", p)
        return

    fx = np.zeros_like(voice)
    for name, at in r.sfx_events():
        sfx.place(fx, name, at, 0.55)
    bed = music.generate(total, bpm=100, seed=sum(map(ord, slug)) % 1000, mood=story.get("music_mood"))
    audio = music.mix(voice + fx, bed, music_gain=0.14)
    wav = os.path.join(args.out, f"{slug}.wav")
    sf.write(wav, audio, tts.SR)

    n = int(total * FPS)
    if args.preview:
        n = min(n, 8 * FPS)
    mp4 = os.path.join(args.out, f"{slug}{'_preview' if args.preview else ''}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.1",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest", mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(n):
        proc.stdin.write(r.frame(fi).tobytes())
        if fi % 300 == 0:
            print(f"   frame {fi}/{n}  ({time.time() - t0:.0f}s)", flush=True)
    proc.stdin.close()
    proc.wait()

    with open(os.path.join(args.out, f"{slug}_caption.txt"), "w", encoding="utf-8") as f:
        f.write(story.get("caption", "") + "\n\n" + " ".join(story.get("hashtags", [])) + "\n")
    print(f"done -> {mp4}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
