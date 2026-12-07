#!/usr/bin/env python3
"""Partial chapter assembler for Chapters 11-20: assembles a preview video from
whatever scene images currently exist (skipping missing ones), so any chapter can
be previewed at any point during image generation.

Usage: python3 scripts/ch11_20/assemble_partial.py <chapter>
Output: videos/my_house_of_horrors/chapter_0NN_partial.mp4 (+ report line)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NOVEL = "my_house_of_horrors"


def _ken_burns_filter(duration: float, motion: str, *, fps: int = 30,
                      width: int = 1920, height: int = 1080) -> str:
    frames = max(1, int(round(duration * fps)))
    if motion == "zoom_in":
        z = f"1.0+0.12*(0.5-0.5*cos(in/{frames}*PI))"
    elif motion == "zoom_out":
        z = f"1.12-0.12*(0.5-0.5*cos(in/{frames}*PI))"
    elif motion == "pan_left":
        z, x = "1.08", f"iw*0.07*(1.0-in/{frames})"
    elif motion == "pan_right":
        z, x = "1.08", f"iw*0.07*(in/{frames})"
    else:
        z, x = "1.0", "iw/2-(iw/zoom/2)"
    if motion in ("zoom_in", "zoom_out", "static") or not motion:
        x = "iw/2-(iw/zoom/2)"
    y = "ih/2-(ih/zoom/2)"
    return (f"scale={max(width * 2, 1920)}:-1,"
            f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps={fps},"
            "eq=contrast=1.04:saturation=0.96,format=yuv420p")


def main(chapter: int) -> int:
    out_dir = REPO / "videos" / NOVEL
    clips_dir = out_dir / f"clips_partial_{chapter:03d}"
    clips_dir.mkdir(parents=True, exist_ok=True)

    aligned = json.loads((REPO / "storyboards" / NOVEL / f"chapter_{chapter:03d}_aligned.json").read_text(encoding="utf-8"))
    audio_path = REPO / "deliverables/Novel_Final/Audio" / f"Chapter_{chapter:02d}_Final.mp3"
    ass_path = out_dir / f"chapter_{chapter:03d}_subtitles.ass"
    scenes = aligned["scenes"]

    have = [sc for sc in scenes if (REPO / sc["illustration_path"]).exists()]
    missing = len(scenes) - len(have)
    if not have:
        print(f"ch{chapter}: no scene images exist yet — nothing to assemble")
        return 2

    clip_paths = []
    for sc in have:
        img = REPO / sc["illustration_path"]
        dur = max(0.5, float(sc["duration_sec"]))
        motion = str(sc.get("camera_motion", "zoom_in"))
        vf = _ken_burns_filter(dur, motion)
        clip = clips_dir / f"{sc['scene_id']}_p.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                        "-loop", "1", "-i", str(img), "-vf", vf, "-t", f"{dur:.3f}",
                        "-c:v", "libx264", "-preset", "medium", str(clip)], check=True)
        clip_paths.append(clip)

    concat_file = clips_dir / "concat.txt"
    concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in clip_paths), encoding="utf-8")

    final = out_dir / f"chapter_{chapter:03d}_partial.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
           "-f", "concat", "-safe", "0", "-i", str(concat_file), "-i", str(audio_path)]
    if ass_path.exists():
        escaped = str(ass_path.resolve()).replace(":", "\\:")
        cmd += ["-vf", f"ass='{escaped}'"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-map", "0:v:0", "-map", "1:a:0",
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(final)]
    subprocess.run(cmd, check=True)
    print(f"partial: {final.name} ({len(have)}/{len(scenes)} scenes, {missing} skipped) — preview only, NOT the final chapter video")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1])))
