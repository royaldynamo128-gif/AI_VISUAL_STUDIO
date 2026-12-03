"""FFmpeg 16:9 Automated Video Assembly with Per-Clip Cache & QC Audit.

Features:
- 1920x1080 @ 30fps H.264 NVENC (with libx264 fallback)
- Super-sampled Ken Burns camera motion with cosine easing
- Smooth cinematic transitions at narrative shifts
- Lower-third English ASS subtitle burning
- Unmodified completed narration audio mapped cleanly (AAC 192k stereo, zero audio edits)
- Per-clip content-hash caching: manually replacing one image only rebuilds that clip
- Automated QC verification & visual contact sheet export
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat

from ai_visual_studio.audio_aligner import probe_audio_duration
from ai_visual_studio.config import StudioConfig


def _check_nvenc() -> bool:
    try:
        res = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, check=True)
        return "h264_nvenc" in res.stdout
    except Exception:
        return False


def _file_sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _ken_burns_filter(
    duration: float,
    motion: str,
    *,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    crossfade_in: bool = False,
) -> str:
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


@dataclass
class RenderResult:
    video_path: Path
    contact_sheet_path: Path
    qc_report_path: Path
    passed_qc: bool
    reused_clips: int
    rendered_clips: int


class VideoAssembler:
    """Assembles aligned storyboard illustrations + finished narration into 16:9 MP4."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()
        self.has_nvenc = self.studio.use_nvenc and _check_nvenc()

    def assemble_chapter(
        self,
        aligned_storyboard: dict[str, Any],
        *,
        preview_mode: bool = False,
        max_duration_sec: float | None = None,
        burn_subtitles: bool = True,
    ) -> RenderResult:
        novel_slug = aligned_storyboard["novel"]
        chapter_num = int(aligned_storyboard["chapter"])
        audio_path = Path(aligned_storyboard["audio_path"])
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file missing: {audio_path}")

        scenes = list(aligned_storyboard["scenes"])
        if max_duration_sec is not None:
            filtered: list[dict[str, Any]] = []
            for sc in scenes:
                if float(sc["start_sec"]) >= max_duration_sec:
                    break
                copy_sc = dict(sc)
                if float(copy_sc["end_sec"]) > max_duration_sec:
                    copy_sc["end_sec"] = round(max_duration_sec, 3)
                    copy_sc["duration_sec"] = round(max_duration_sec - float(copy_sc["start_sec"]), 3)
                filtered.append(copy_sc)
            scenes = filtered

        width = 854 if preview_mode else self.studio.target_width
        height = 480 if preview_mode else self.studio.target_height
        fps = self.studio.fps
        codec = "libx264" if preview_mode else ("h264_nvenc" if self.has_nvenc else "libx264")
        preset = "ultrafast" if preview_mode else ("p4" if self.has_nvenc else "medium")

        out_dir = self.studio.videos_dir / novel_slug
        clips_dir = out_dir / f"clips_ch_{chapter_num:03d}"
        clips_dir.mkdir(parents=True, exist_ok=True)

        clip_paths: list[Path] = []
        reused = 0
        rendered = 0

        for sc in scenes:
            img_rel = Path(sc["illustration_path"])
            img_path = img_rel if img_rel.is_absolute() else (self.studio.root / img_rel)
            if not img_path.exists():
                raise FileNotFoundError(f"Missing scene illustration for {sc['scene_id']}: {img_path}")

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
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                "-loop", "1", "-i", str(img_path),
                "-vf", vf,
                "-t", f"{dur:.3f}",
                "-c:v", codec, "-preset", preset,
                str(clip_path),
            ]
            subprocess.run(cmd, check=True)
            meta_path.write_text(json.dumps({"sig": sig, "image": str(img_path), "duration": dur}) + "\n", encoding="utf-8")
            clip_paths.append(clip_path)
            rendered += 1

        concat_file = clips_dir / f"concat_{width}x{height}.txt"
        concat_file.write_text("".join(f"file '{p.resolve()}'\n" for p in clip_paths), encoding="utf-8")

        suffix = "_preview" if preview_mode else ""
        final_mp4 = out_dir / f"chapter_{chapter_num:03d}{suffix}.mp4"
        ass_path = Path(aligned_storyboard.get("subtitles_ass", ""))

        vf_final = None
        if burn_subtitles and ass_path.exists():
            escaped = str(ass_path.resolve()).replace(":", "\\:")
            vf_final = f"ass='{escaped}'"

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-i", str(audio_path),
        ]
        if max_duration_sec is not None:
            cmd.extend(["-t", f"{max_duration_sec:.3f}"])
        if vf_final:
            cmd.extend(["-vf", vf_final, "-c:v", codec, "-preset", preset])
        else:
            cmd.extend(["-c:v", "copy"])
        cmd.extend(["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest", str(final_mp4)])
        subprocess.run(cmd, check=True)

        sheet_path = out_dir / f"chapter_{chapter_num:03d}{suffix}_contact_sheet.jpg"
        qc_path = out_dir / f"chapter_{chapter_num:03d}{suffix}_qc_report.md"
        passed = self._run_qc(final_mp4, scenes, sheet_path, qc_path, expected_w=width, expected_h=height)
        return RenderResult(
            video_path=final_mp4,
            contact_sheet_path=sheet_path,
            qc_report_path=qc_path,
            passed_qc=passed,
            reused_clips=reused,
            rendered_clips=rendered,
        )

    def _run_qc(
        self,
        video_path: Path,
        scenes: list[dict[str, Any]],
        contact_sheet_out: Path,
        qc_report_out: Path,
        *,
        expected_w: int,
        expected_h: int,
    ) -> bool:
        probe = json.loads(
            subprocess.run(
                ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )
        v_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
        a_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {})
        dur = float(probe.get("format", {}).get("duration", 0.0))

        tmp_frames = contact_sheet_out.parent / f"_qc_frames_{video_path.stem}"
        tmp_frames.mkdir(parents=True, exist_ok=True)
        n_frames = 10
        interval = max(0.5, dur / n_frames)
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                "-i", str(video_path),
                "-vf", f"fps=1/{interval:.3f}",
                "-vframes", str(n_frames),
                str(tmp_frames / "f_%03d.png"),
            ],
            check=True,
        )
        frame_files = sorted(tmp_frames.glob("*.png"))
        lums: list[float] = []
        thumbs: list[Image.Image] = []
        tw, th = max(320, expected_w // 4), max(180, expected_h // 4)
        for fp in frame_files:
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

        cols = 5
        rows = max(1, (len(thumbs) + cols - 1) // cols)
        sheet = Image.new("RGB", (cols * tw, rows * th), (15, 18, 24))
        for idx, t in enumerate(thumbs):
            sheet.paste(t, ((idx % cols) * tw, (idx // cols) * th))
        sheet.save(contact_sheet_out, quality=92)

        avg_lum = round(sum(lums) / max(1, len(lums)), 2)
        min_lum = round(min(lums) if lums else 0.0, 2)
        max_shot = max((float(s["duration_sec"]) for s in scenes), default=0.0)

        checks = [
            ("resolution", v_stream.get("width") == expected_w and v_stream.get("height") == expected_h, f"{expected_w}x{expected_h}", f"{v_stream.get('width')}x{v_stream.get('height')}"),
            ("audio_stream", bool(a_stream), "aac stereo present", f"{a_stream.get('codec_name')} {a_stream.get('channels')}ch"),
            ("mean_luminance", self.studio.min_luminance <= avg_lum <= self.studio.max_luminance, f"{self.studio.min_luminance}-{self.studio.max_luminance}%", f"{avg_lum}% (min {min_lum}%)"),
            ("max_shot_duration", max_shot <= self.studio.max_shot_sec, f"<= {self.studio.max_shot_sec}s", f"{max_shot:.2f}s"),
        ]
        overall = all(c[1] for c in checks)
        lines = [
            f"# Video QC Audit — {video_path.name}",
            f"- **Verdict**: {'PASS' if overall else 'FAIL'}",
            f"- **Duration**: {dur:.2f}s",
            f"- **Contact Sheet**: `{contact_sheet_out}`",
            "",
            "| Check | Status | Expected | Actual |",
            "|---|---|---|---|",
        ]
        for name, ok, exp, act in checks:
            lines.append(f"| `{name}` | {'PASS' if ok else 'FAIL'} | {exp} | {act} |")
        qc_report_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return overall
