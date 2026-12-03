"""Unified CLI for AI Visual Studio."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ai_visual_studio.audio_aligner import AudioAligner
from ai_visual_studio.character_extractor import onboard_novel_characters
from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import NovelConfig, StudioConfig
from ai_visual_studio.consistency_validator import ConsistencyValidator
from ai_visual_studio.reference_sheet_builder import build_master_reference_sheet
from ai_visual_studio.storyboard_engine import StoryboardEngine
from ai_visual_studio.video_assembler import VideoAssembler


def _parse_chapter_num(raw: str) -> int:
    digits = "".join(ch for ch in raw if ch.isdigit())
    if not digits:
        raise ValueError(f"Could not parse chapter number from: {raw}")
    return int(digits)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Visual Studio Pipeline CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract-characters", help="Scan novel chapters and onboard recurring characters")
    p_ext.add_argument("--novel", default="my_house_of_horrors")
    p_ext.add_argument("--min-mentions", type=int, default=5)

    p_sheet = sub.add_parser("build-sheet", help="Assemble master_sheet.png from individual character reference views")
    p_sheet.add_argument("--character-id", required=True)

    p_sb = sub.add_parser("storyboard", help="Generate structured storyboard JSON + prompts from a chapter")
    p_sb.add_argument("--novel", default="my_house_of_horrors")
    p_sb.add_argument("--chapter", required=True)
    p_sb.add_argument("--target-scenes", type=int, default=None)

    p_al = sub.add_parser("align", help="Align storyboard scenes to finished chapter MP3 and emit English ASS subtitles")
    p_al.add_argument("--novel", default="my_house_of_horrors")
    p_al.add_argument("--chapter", required=True)
    p_al.add_argument("--use-whisper", action="store_true")

    p_ren = sub.add_parser("render", help="Assemble 16:9 video from aligned storyboard + generated images")
    p_ren.add_argument("--novel", default="my_house_of_horrors")
    p_ren.add_argument("--chapter", required=True)
    p_ren.add_argument("--preview", action="store_true")
    p_ren.add_argument("--max-duration", type=float, default=None)
    p_ren.add_argument("--no-subtitles", action="store_true")

    p_run = sub.add_parser("run-chapter", help="End-to-end storyboard -> generation -> validation -> alignment -> video")
    p_run.add_argument("--novel", default="my_house_of_horrors")
    p_run.add_argument("--chapter", required=True)
    p_run.add_argument("--workflow", default="workflows/flux2_klein_ref.json")
    p_run.add_argument("--target-scenes", type=int, default=None)
    p_run.add_argument("--max-scenes", type=int, default=None)
    p_run.add_argument("--max-retries", type=int, default=3)
    p_run.add_argument("--preview", action="store_true")
    p_run.add_argument("--skip-generate", action="store_true")
    p_run.add_argument("--skip-render", action="store_true")
    p_run.add_argument("--use-whisper", action="store_true")

    args = parser.parse_args()
    studio = StudioConfig()

    if args.cmd == "extract-characters":
        created = onboard_novel_characters(args.novel, studio, min_mentions=args.min_mentions)
        print(json.dumps({"novel": args.novel, "newly_created": created}, indent=2))
        return

    if args.cmd == "build-sheet":
        mem = CharacterMemory(studio)
        char = mem.get_character(args.character_id)
        out = build_master_reference_sheet(char.directory, char.canonical_name, char.character_id)
        print(f"Built master reference sheet: {out}")
        return

    if args.cmd == "storyboard":
        ch = _parse_chapter_num(args.chapter)
        sb = StoryboardEngine(studio).extract_chapter_storyboard(
            args.novel, ch, target_scenes=args.target_scenes, save=True
        )
        print(f"Storyboard saved: {sb['total_scenes']} scenes for {args.novel} chapter {ch}")
        return

    if args.cmd == "align":
        ch = _parse_chapter_num(args.chapter)
        sb_path = studio.storyboards_dir / args.novel / f"chapter_{ch:03d}_storyboard.json"
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        aligned = AudioAligner(studio).align_chapter(args.novel, ch, sb, use_whisper=args.use_whisper, save=True)
        print(f"Aligned {aligned['total_scenes']} scenes -> {aligned['audio_duration_sec']}s ({aligned['alignment_method']})")
        return

    if args.cmd == "render":
        ch = _parse_chapter_num(args.chapter)
        al_path = studio.storyboards_dir / args.novel / f"chapter_{ch:03d}_aligned.json"
        aligned = json.loads(al_path.read_text(encoding="utf-8"))
        res = VideoAssembler(studio).assemble_chapter(
            aligned,
            preview_mode=args.preview,
            max_duration_sec=args.max_duration,
            burn_subtitles=not args.no_subtitles,
        )
        print(f"Video: {res.video_path} (QC={'PASS' if res.passed_qc else 'FAIL'}, rendered={res.rendered_clips}, reused={res.reused_clips})")
        return

    if args.cmd == "run-chapter":
        ch = _parse_chapter_num(args.chapter)
        sb = StoryboardEngine(studio).extract_chapter_storyboard(
            args.novel, ch, target_scenes=args.target_scenes, save=True
        )
        aligned = AudioAligner(studio).align_chapter(args.novel, ch, sb, use_whisper=args.use_whisper, save=True)
        if not args.skip_generate:
            from ai_visual_studio.scene_generator import SceneGenerator

            wf_path = studio.root / args.workflow
            SceneGenerator(studio).generate_chapter_scenes(
                aligned,
                workflow_path=wf_path,
                max_scenes=args.max_scenes,
                max_retries=args.max_retries,
            )
            al_path = studio.storyboards_dir / args.novel / f"chapter_{ch:03d}_aligned.json"
            al_path.write_text(json.dumps(aligned, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        if not args.skip_render:
            res = VideoAssembler(studio).assemble_chapter(aligned, preview_mode=args.preview)
            print(f"Final Video: {res.video_path} (QC={'PASS' if res.passed_qc else 'FAIL'})")


if __name__ == "__main__":
    main()

