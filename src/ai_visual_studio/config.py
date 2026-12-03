"""Configuration models and studio path management."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_STUDIO_ROOT = Path("/home/rai/Projects/AI_VISUAL_STUDIO")


@dataclass
class StudioConfig:
    """Paths and runtime tuning parameters for AI Visual Studio."""

    root: Path = DEFAULT_STUDIO_ROOT
    comfy_host: str = "127.0.0.1"
    comfy_port: int = 8188
    vram_gb: float = 6.0
    target_width: int = 1920
    target_height: int = 1080
    fps: int = 30
    use_nvenc: bool = True
    min_luminance: float = 14.0
    max_luminance: float = 85.0
    max_shot_sec: float = 12.0
    target_shot_sec: float = 6.5
    default_backend: str = "flux2_klein"

    @property
    def characters_dir(self) -> Path:
        return self.root / "characters"

    @property
    def character_registry_path(self) -> Path:
        return self.characters_dir / "character_registry.json"

    @property
    def world_dir(self) -> Path:
        return self.root / "world"

    @property
    def world_registry_path(self) -> Path:
        return self.world_dir / "world_registry.json"

    @property
    def models_dir(self) -> Path:
        return self.root / "models"

    @property
    def comfy_dir(self) -> Path:
        return self.root / "ComfyUI"

    @property
    def workflows_dir(self) -> Path:
        return self.root / "workflows"

    @property
    def storyboards_dir(self) -> Path:
        return self.root / "storyboards"

    @property
    def generated_images_dir(self) -> Path:
        return self.root / "generated_images"

    @property
    def videos_dir(self) -> Path:
        return self.root / "videos"

    @property
    def novels_dir(self) -> Path:
        return self.root / "novels"

    @property
    def comfy_url(self) -> str:
        return f"http://{self.comfy_host}:{self.comfy_port}"


@dataclass
class NovelConfig:
    """Per-novel chapter and audio source pointers."""

    slug: str
    title: str
    genre: str
    style_preset: str
    source_chapters_dir: Path
    hinglish_chapters_dir: Path | None = None
    tts_scripts_dir: Path | None = None
    audio_output_dir: Path | None = None
    audiobook_work_dirs: list[Path] = field(default_factory=list)
    asr_model: str = "Systran/faster-whisper-large-v3"
    asr_python: Path = Path("/home/rai/Development/Envs/venv/bin/python")
    chapters: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, novel_slug: str, studio: StudioConfig | None = None) -> "NovelConfig":
        cfg = studio or StudioConfig()
        path = cfg.novels_dir / novel_slug / "novel.json"
        if not path.exists():
            raise FileNotFoundError(f"Novel config not found: {path}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            slug=raw["slug"],
            title=raw.get("title", raw["slug"]),
            genre=raw.get("genre", "dark_fantasy"),
            style_preset=raw.get("style_preset", "dark_fantasy_anime"),
            source_chapters_dir=Path(raw["source_chapters_dir"]),
            hinglish_chapters_dir=Path(raw["hinglish_chapters_dir"]) if raw.get("hinglish_chapters_dir") else None,
            tts_scripts_dir=Path(raw["tts_scripts_dir"]) if raw.get("tts_scripts_dir") else None,
            audio_output_dir=Path(raw["audio_output_dir"]) if raw.get("audio_output_dir") else None,
            audiobook_work_dirs=[Path(p) for p in raw.get("audiobook_work_dirs", [])],
            asr_model=raw.get("asr_model", "Systran/faster-whisper-large-v3"),
            asr_python=Path(raw.get("asr_python", "/home/rai/Development/Envs/venv/bin/python")),
            chapters=int(raw.get("chapters", 0)),
            extra=raw.get("extra", {}),
        )

    def resolve_source_chapter(self, chapter_num: int) -> Path:
        for name in (f"chapter_{chapter_num:02d}.txt", f"chapter_{chapter_num}.txt", f"Chapter_{chapter_num:02d}.txt"):
            p = self.source_chapters_dir / name
            if p.exists():
                return p
        raise FileNotFoundError(f"Source chapter {chapter_num} not found in {self.source_chapters_dir}")

    def resolve_audio_file(self, chapter_num: int) -> Path | None:
        if not self.audio_output_dir:
            return None
        for name in (f"Chapter_{chapter_num:02d}.mp3", f"chapter_{chapter_num:02d}.mp3", f"Chapter_{chapter_num}.mp3"):
            p = self.audio_output_dir / name
            if p.exists():
                return p
        return None

    def resolve_work_manifest(self, chapter_num: int) -> Path | None:
        for wdir in self.audiobook_work_dirs:
            for sub in (f"ch_{chapter_num:02d}", f"ch_{chapter_num}"):
                m = wdir / sub / "manifest.json"
                if m.exists():
                    return m
        return None
