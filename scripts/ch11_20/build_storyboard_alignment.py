#!/usr/bin/env python3
"""Chapters 11-20 visual production: sandbox path adapter for the repo pipeline.

Runs the repo's own StoryboardEngine + AudioAligner against in-repo assets:
- English source chapters: novels/my_house_of_horrors/chapters/english/chapter_NN.txt
- Audio: deliverables/Novel_Final/Audio/Chapter_NN_Final.mp3 (NEVER modified)
- Chunk manifests: deliverables/Novel_Final/Chapters/Chapter_NN/audio_work/ch_NN/manifest.json

Outputs (repo conventions):
- storyboards/my_house_of_horrors/chapter_0NN_storyboard.json
- storyboards/my_house_of_horrors/chapter_0NN_aligned.json
- videos/my_house_of_horrors/chapter_0NN_subtitles.ass
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from ai_visual_studio.config import NovelConfig, StudioConfig  # noqa: E402
from ai_visual_studio.audio_aligner import AudioAligner  # noqa: E402
from ai_visual_studio.storyboard_engine import StoryboardEngine  # noqa: E402


class SandboxNovel(NovelConfig):
    """NovelConfig bound to in-repo paths for Chapters 11-20."""

    def __init__(self) -> None:
        raw = json.loads((REPO / "novels/my_house_of_horrors/novel.json").read_text(encoding="utf-8"))
        super().__init__(
            slug=raw["slug"],
            title=raw.get("title", raw["slug"]),
            genre=raw.get("genre", "dark_fantasy"),
            style_preset=raw.get("style_preset", "dark_fantasy_anime"),
            source_chapters_dir=REPO / "novels/my_house_of_horrors/chapters/english",
            audio_output_dir=REPO / "deliverables/Novel_Final/Audio",
            audiobook_work_dirs=[],
            asr_python=Path("/nonexistent-asr-python"),
            chapters=20,
        )

    def resolve_audio_file(self, chapter_num: int) -> Path | None:
        p = REPO / "deliverables/Novel_Final/Audio" / f"Chapter_{chapter_num:02d}_Final.mp3"
        return p if p.exists() else None

    def resolve_work_manifest(self, chapter_num: int) -> Path | None:
        m = (
            REPO / "deliverables/Novel_Final/Chapters" / f"Chapter_{chapter_num}"
            / "audio_work" / f"ch_{chapter_num}" / "manifest.json"
        )
        return m if m.exists() else None


def _install_novel_patch() -> None:
    def patched_load(novel_slug: str, studio: StudioConfig | None = None) -> NovelConfig:
        return SandboxNovel()

    NovelConfig.load = staticmethod(patched_load)


def _probe_audio(chapter: int) -> float:
    import subprocess

    mp3 = REPO / "deliverables/Novel_Final/Audio" / f"Chapter_{chapter:02d}_Final.mp3"
    res = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp3)],
        capture_output=True, text=True, check=True,
    )
    return float(res.stdout.strip())


def main(chapter: int, target_shot_sec: float = 9.0) -> int:
    _install_novel_patch()
    studio = StudioConfig(root=REPO)

    src = REPO / "novels/my_house_of_horrors/chapters/english" / f"chapter_{chapter}.txt"
    if not src.exists():
        print(f"ENGLISH SOURCE MISSING: {src}", file=sys.stderr)
        return 2

    audio_dur = _probe_audio(chapter)
    target_scenes = max(45, min(65, round(audio_dur / target_shot_sec)))
    print(f"audio {audio_dur:.2f}s -> target_scenes {target_scenes}")

    engine = StoryboardEngine(studio)
    storyboard = engine.extract_chapter_storyboard("my_house_of_horrors", chapter, target_scenes=target_scenes, save=True)
    print(f"storyboard: {storyboard['total_scenes']} scenes -> storyboards/my_house_of_horrors/chapter_{chapter:03d}_storyboard.json")

    aligner = AudioAligner(studio)
    aligned = aligner.align_chapter("my_house_of_horrors", chapter, storyboard, save=True)
    print(f"aligned: {aligned['total_scenes']} scenes, method={aligned['alignment_method']}, dur={aligned['audio_duration_sec']}s")
    print(f"subtitles: {Path(aligned['subtitles_ass']).name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1])))
