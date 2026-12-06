#!/usr/bin/env python3
"""Chapters 11-20 video assembly: replicates the repo's own VideoAssembler
(Ken Burns camera motion, crossfade-in, ASS subtitle burn, unmodified narration
audio muxed as AAC 192k stereo, QC contact sheet + report) using local ffmpeg.

Uses libx264 (sandbox has no h264_nvenc) at the same 1920x1080@30fps target.
Per-clip cache mirrors videos/**/clips_* semantics (gitignored).

Usage: python3 assemble_video.py <chapter>
Input : storyboards/my_house_of_horrors/chapter_0NN_aligned.json
        generated_images/my_house_of_horrors/chapter_0NN/<scene_id>.png
        deliverables/Novel_Final/Audio/Chapter_NN_Final.mp3 (NEVER modified)
Output: videos/my_house_of_horrors/chapter_0NN.mp4 (gitignored)
        videos/my_house_of_horrors/chapter_0NN_contact_sheet.jpg
        videos/my_house_of_horrors/chapter_0NN_qc_report.md
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageStat

REPO = Path(__file__).resolve().parents[2]


def _ken_burns_filter(duration: float, motion: str, *, fps: int = 30,
                      width: int = 1920, height: int = 1080, crossfade_in: bool = False) -> str:
    frames = max(1, int(round(duration * fps)))
    if motion == "zoom_in":
        z = f"1.0+0.12*(0.5-0.5*cos(in/{frames}*PI))"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif motion == "zoom_out":
        z = f"1.12-0.12*(0.5-0.5*cos(in/{frames}*PI))"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif motion == "pan_left":
        z = "1.08"
        x = f"iw*0.07*(1.0-in/{frames})"
        y = "ih/2-(ih/zoom/2)"
    elif motion == "pan_right":
        z = "1.08"
        x = f"iw*0.07*(in/{frames})"
        y = "ih/2-(ih/zoom/2)"
    else:
        z = "1.0"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"

    super_w = max(width * 2, 1920)
    parts = [
        f"scale={super_w}:-1",
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps={fps}",
        "eq=contrast=1.04:saturation=0.96",
    ]
    if crossfade_in and duration >= 1.2:
        parts.append("fade=t=in:st=0:d=0.30")
    parts.append("format=yuv420p")
    return ",".join(parts)


def _file_sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main(chapter: int) -> int:
    novel_slug = "my_house_of_horrors"
    out_dir = REPO / "videos" / novel_slug
    clips_dir = out_dir / f"clips_ch_{chapter:03d}"
    clips_dir.mkdir(parents=True, exist_ok=True)

    aligned = json.loads((REPO / "storyboards" / novel_slug / f"chapter_{chapter:03d}_aligned.json").read_text(encoding="utf-8"))
    audio_path = REPO / "deliverables/Novel_Final/Audio" / f"Chapter_{chapter:02d}_Final.mp3"
    ass_path = Path(aligned.get("subtitles_ass", ""))
    if not ass_path.is_absolute():
        ass_path = REPO / ass_path
    scenes = aligned["scenes"]

    width, height, fps = 1920, 1080, 30
    codec, preset = "libx264", "medium"

    clip_paths: list[Path] = []
    reused = rendered = 0
    for sc in scenes:
        img_path = REPO / sc["illustration_path"]
        if not img_path.exists():
            print(f"MISSING IMAGE: {img_path}", file=sys.stderr)
            return 2
        dur = max(0.5, float(sc["duration_sec"]))
        motion = str(sc.get("camera_motion", "zoom_in"))
        crossfade_in = sc.get("transition") == "crossfade"
        clip_path = clips_dir / f"{sc['scene_id']}_{width}x{height}.mp4"
        meta_path = clips_dir / f"{sc['scene_id']}_{width}x{height}.cache.json"
        sig = hashlib.sha256(
            f"{_file_sha16(img_path)}|{dur:.3f}|{motion}|{crossfade_in}|{width}x{height}@{fps}".encode()
        ).hexdigest()[:16]
        if clip_path.exists() and meta_path.exists():
            try:
                cached = json.loads(meta_path.read_text(encoding="utf-8"))
                if cached.get("sig") == sig:
                    clip_paths.append(clip_path)
                    reused += 1
                    continue
            except Exception:
                pass
        vf = _ken_burns_filter(dur, motion, fps=fps, width=width, height=height, crossfade_in=crossfade_in)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
            "-loop", "1", "-i", str(img_path), "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", codec, "-preset", preset, str(clip_path),
        ], check=True)
        meta_path.write_text(json.dumps({"sig": sig, "image": str(img_path), "duration": dur}) + "\n", encoding="utf-8")
        clip_paths.append(clip_path)
        rendered += 1
        print(f"clip {sc['scene_id']} dur={dur:.2f}s mot={motion}")

    concat_file = clips_dir / f"concat_{width}x{height}.txt"
    concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in clip_paths), encoding="utf-8")

    final_mp4 = out_dir / f"chapter_{chapter:03d}.mp4"
    escaped = str(ass_path.resolve()).replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-i", str(audio_path),
        "-vf", f"ass='{escaped}'", "-c:v", codec, "-preset", preset,
        "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(final_mp4),
    ]
    subprocess.run(cmd, check=True)

    # QC: probe + sampled frames -> luminance + contact sheet
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(final_mp4)],
        capture_output=True, text=True, check=True).stdout)
    v_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {})
    dur = float(probe.get("format", {}).get("duration", 0.0))

    tmp_frames = out_dir / f"_qc_frames_{final_mp4.stem}"
    tmp_frames.mkdir(parents=True, exist_ok=True)
    n_frames = 10
    interval = max(0.5, dur / n_frames)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-i", str(final_mp4),
                    "-vf", f"fps=1/{interval:.3f}", "-vframes", str(n_frames),
                    str(tmp_frames / "f_%03d.png")], check=True)
    lums, thumbs = [], []
    tw, th = 480, 270
    for fp in sorted(tmp_frames.glob("*.png")):
        with Image.open(fp) as im:
            rgb = im.convert("RGB")
            r, g, b = ImageStat.Stat(rgb).mean[:3]
            lums.append((0.299 * r + 0.587 * g + 0.114 * b) / 255.0 * 100.0)
            thumbs.append(rgb.resize((tw, th), Image.Resampling.LANCZOS))
        fp.unlink()
    try:
        tmp_frames.rmdir()
    except OSError:
        pass
    sheet = out_dir / f"chapter_{chapter:03d}_contact_sheet.jpg"
    cols, rows = 5, max(1, (len(thumbs) + 4) // 5)
    grid = Image.new("RGB", (cols * tw, rows * th), (15, 18, 24))
    for idx, t in enumerate(thumbs):
        grid.paste(t, ((idx % cols) * tw, (idx // cols) * th))
    grid.save(sheet, quality=92)

    avg_lum = round(sum(lums) / max(1, len(lums)), 2)
    min_lum = round(min(lums) if lums else 0.0, 2)
    max_shot = max(float(s["duration_sec"]) for s in scenes)
    checks = [
        ("resolution", v_stream.get("width") == width and v_stream.get("height") == height, f"{width}x{height}", f"{v_stream.get('width')}x{v_stream.get('height')}"),
        ("audio_stream", bool(a_stream), "aac stereo present", f"{a_stream.get('codec_name')} {a_stream.get('channels')}ch"),
        ("mean_luminance", 14.0 <= avg_lum <= 85.0, "14.0-85.0%", f"{avg_lum}% (min {min_lum}%)"),
        ("max_shot_duration", max_shot <= 12.0, "<= 12.0s", f"{max_shot:.2f}s"),
    ]
    overall = all(c[1] for c in checks)
    qc_path = out_dir / f"chapter_{chapter:03d}_qc_report.md"
    lines = [f"# Video QC Audit — chapter_{chapter:03d}.mp4", f"- **Verdict**: {'PASS' if overall else 'FAIL'}", f"- **Duration**: {dur:.2f}s", f"- **Contact Sheet**: `{sheet}`", "", "| Check | Status | Expected | Actual |", "|---|---|---|---|"]
    for name, ok, exp, act in checks:
        lines.append(f"| `{name}` | {'PASS' if ok else 'FAIL'} | {exp} | {act} |")
    qc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"final: {final_mp4} ({dur:.2f}s, reused {reused}/{rendered + reused} clips) QC={'PASS' if overall else 'FAIL'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1])))
