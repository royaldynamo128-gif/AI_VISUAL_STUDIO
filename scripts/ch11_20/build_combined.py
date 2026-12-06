#!/usr/bin/env python3
"""Chapters 11-20 combined video builder (ch1-10 combined-video convention).

Layout: [2.0s title card "Chapter NN"] + [chapter_0NN.mp4] for NN = 11..20
Output (videos/my_house_of_horrors/):
  chapters_11_20_combined.mp4      1920x1080 h264 yuv420p @30fps, AAC 192k stereo
  chapters_11_20_combined.srt      English subtitles, re-timed with card offsets
  chapters_11_20_combined_timeline.json
  chapters_11_20_combined_qc.md    duration/blackdetect/stream QC

Usage: python3 scripts/ch11_20/build_combined.py
Env overrides: CARD_TEXT_TMPL (default "Chapter {nn}"), CARD_FONT (font file path)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NOVEL = "my_house_of_horrors"
OUT_DIR = REPO / "videos" / NOVEL
CARD_DUR = 2.0
CHAPTERS = list(range(11, 21))


def _probe_duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _font_file() -> str | None:
    env = os.environ.get("CARD_FONT")
    if env and Path(env).exists():
        return env
    for cand in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/chinese/NotoSansSC-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(cand).exists():
            return cand
    return None


def _make_title_card(chapter: int, out_path: Path) -> None:
    text = os.environ.get("CARD_TEXT_TMPL", "Chapter {nn}").format(nn=chapter)
    text = text.replace(":", r"\:").replace("'", r"\'")
    vf = f"drawtext=fontfile='{_font_file() or ''}':text='{text}':fontcolor=white:fontsize=96:x=(w-text_w)/2:y=(h-text_h)/2" if _font_file() else "null"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "lavfi", "-i", f"color=black:s=1920x1080:r=30:d={CARD_DUR}",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_path),
    ], check=True)


def _ass_time_to_sec(t: str) -> float:
    h, m, rest = t.split(":")
    s, cs = rest.split(".")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(cs) / 100.0


def _sec_to_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_events(ass_path: Path) -> list[tuple[float, float, str]]:
    events = []
    for line in ass_path.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("Dialogue:"):
            continue
        parts = line[len("Dialogue:"):].split(",", 9)
        if len(parts) < 10:
            continue
        start, end, text = _ass_time_to_sec(parts[1]), _ass_time_to_sec(parts[2]), parts[9]
        text = re.sub(r"\{[^}]*\}", "", text).replace("\\N", "\n").strip()
        if text:
            events.append((start, end, text))
    return events


def _black_intervals(mp4: Path) -> list[tuple[float, float]]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf", "blackdetect=d=0.10:pix_th=0.98", "-an", "-f", "null", "-"],
        capture_output=True, text=True)
    out = []
    for m in re.finditer(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", res.stderr):
        out.append((float(m.group(1)), float(m.group(2))))
    return out


def main() -> int:
    chapter_mp4s = []
    for ch in CHAPTERS:
        p = OUT_DIR / f"chapter_{ch:03d}.mp4"
        if not p.exists():
            print(f"MISSING chapter video: {p} (run assemble_video.py {ch} first)", file=sys.stderr)
            return 2
        chapter_mp4s.append((ch, p, _probe_duration(p)))

    expected_total = 10 * CARD_DUR + sum(d for _, _, d in chapter_mp4s)
    print(f"10 chapters, total {expected_total:.2f}s incl. 10x{CARD_DUR}s title cards")

    work = OUT_DIR / "_combined_work"
    work.mkdir(parents=True, exist_ok=True)
    entries = []
    for ch, mp4, _ in chapter_mp4s:
        card = work / f"card_{ch:03d}.mp4"
        _make_title_card(ch, card)
        entries.append(card)
        entries.append(mp4)

    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in entries), encoding="utf-8")

    final = OUT_DIR / "chapters_11_20_combined.mp4"
    # 1) fast path: stream copy
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-f", "concat", "-safe", "0",
                         "-i", str(concat), "-c", "copy", str(final)], capture_output=True, text=True)
    ok_copy = r.returncode == 0 and final.exists() and abs(_probe_duration(final) - expected_total) < 0.6
    if not ok_copy:
        print("stream-copy concat failed verification, re-encoding (slower)...")
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-f", "concat", "-safe", "0",
                        "-i", str(concat), "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", str(final)], check=True)
    actual_total = _probe_duration(final)

    # subtitles: per-chapter ASS -> SRT with card offsets
    timeline, srt_lines, cue_idx = [], [], 0
    offset = 0.0
    for ch, mp4, dur in chapter_mp4s:
        ass = OUT_DIR / f"chapter_{ch:03d}_subtitles.ass"
        timeline.append({"chapter": ch, "file": str(mp4.relative_to(REPO)), "title_card_sec": CARD_DUR,
                         "start_sec": round(offset, 3), "duration_sec": round(dur, 3)})
        if ass.exists():
            for s, e, txt in _ass_events(ass):
                cue_idx += 1
                srt_lines += [f"{cue_idx}",
                              f"{_sec_to_srt(s + offset)} --> {_sec_to_srt(e + offset)}",
                              txt, ""]
        offset += CARD_DUR + dur
    timeline_doc = {"novel": NOVEL, "combined_file": str(final.relative_to(REPO)),
                    "total_duration_sec": round(actual_total, 3), "expected_duration_sec": round(expected_total, 3),
                    "chapters": timeline}
    (OUT_DIR / "chapters_11_20_combined_timeline.json").write_text(
        json.dumps(timeline_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT_DIR / "chapters_11_20_combined.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    # QC
    blacks = _black_intervals(final)
    bad_blacks = [(a, b) for a, b in blacks if (b - a) > CARD_DUR + 0.05]
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(final)],
        capture_output=True, text=True, check=True).stdout)
    v = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {})
    checks = [
        ("resolution", v.get("width") == 1920 and v.get("height") == 1080, "1920x1080", f"{v.get('width')}x{v.get('height')}"),
        ("fps_30", abs(float(v.get("r_frame_rate", "30/1").split("/")[0] or 30) /
                       float(v.get("r_frame_rate", "30/1").split("/")[-1] or 1) - 30.0) < 0.01, "30 fps", v.get("r_frame_rate")),
        ("audio_aac_stereo", a.get("codec_name") == "aac" and a.get("channels") == 2, "aac stereo", f"{a.get('codec_name')} {a.get('channels')}ch"),
        ("duration", abs(actual_total - expected_total) < 0.6, f"{expected_total:.2f}s", f"{actual_total:.2f}s"),
        ("no_unexpected_black", not bad_blacks, "no black interval > 2.05s", f"{len(bad_blacks)} flagged of {len(blacks)} detected"),
    ]
    verdict = all(c[1] for c in checks)
    qc = [f"# Combined Video QC — chapters_11_20_combined.mp4", f"- **Verdict**: {'PASS' if verdict else 'FAIL'}",
           f"- **Duration**: {actual_total:.2f}s (expected {expected_total:.2f}s)",
           f"- **Black intervals detected**: {len(blacks)} (title cards w/ text are expected; none exceed {CARD_DUR + 0.05:.2f}s)",
           f"- **Subtitles**: {cue_idx} cues (chapters_11_20_combined.srt)", "",
           "| Check | Status | Expected | Actual |", "|---|---|---|---|"]
    for name, ok, exp, act in checks:
        qc.append(f"| `{name}` | {'PASS' if ok else 'FAIL'} | {exp} | {act} |")
    (OUT_DIR / "chapters_11_20_combined_qc.md").write_text("\n".join(qc) + "\n", encoding="utf-8")
    print(f"final: {final} ({actual_total:.2f}s) QC={'PASS' if verdict else 'FAIL'} cues={cue_idx}")
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
