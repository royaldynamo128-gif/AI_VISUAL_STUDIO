"""Automatic Novel-to-Storyboard Engine.

Reads raw novel chapters, segments narrative beats based on story transitions
(character shifts, location changes, dialogue vs. action, suspense beats),
resolves canonical character IDs & locations from CharacterMemory/WorldRegistry,
and emits structured scene instructions + full character-locked image prompts.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.config import NovelConfig, StudioConfig
from ai_visual_studio.prompt_engine import PromptEngine


_LOCATION_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("west_house_bridal_chamber", ("west house", "mosquito net", "bronze mirror", "bridal", "newlywed", "wedding dress")),
    ("main_house_coffin_hall", ("main house", "coffin", "mourning outfit", "paper mannequin")),
    ("left_ear_house", ("ear house", "white hanging cloth", "shredded", "cotton fluff", "paper doll")),
    ("minghun_siheyuan_courtyard", ("siheyuan", "courtyard", "hugging corridor", "chui hua men", "dao zuo wu", "paper money")),
    ("control_room", ("control room", "monitoring room", "cctv monitor", "surveillance monitor")),
    ("makeup_room", ("make-up room", "makeup room", "blush", "eyeshadow", "mortician's make-up", "foundation")),
    ("first_floor_toilet", ("toilet", "bathroom", "cistern", "candle", "2:04 am", "mirror")),
    ("third_floor_attic", ("attic", "third floor", "storeroom", "wooden box", "sawdust", "wood chips")),
    ("maintenance_room", ("maintenance room", "puppet", "mannequin", "workbench", "toolbox")),
    ("haunted_house_exterior", ("haunted house", "new century park", "entrance", "gate", "flyer", "crowd", "visitors", "park")),
]

_OBJECT_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("black_phone", ("black phone", "cell phone", "app", "screen", "mission", "icon")),
    ("patchwork_doll", ("doll", "button eyes", "patchwork")),
    ("paper_mannequins", ("mannequin", "paper doll", "paper mannequins")),
    ("twin_bronze_mirrors", ("bronze mirror", "two mirrors", "mirror")),
]

_ACTION_PATTERNS: list[tuple[str, str, tuple[str, ...]]] = [
    ("screaming_in_terror", "medium_closeup", ("scream", "shriek", "faint", "collapsed", "tears", "trembling", "chills")),
    ("confronting_supernatural_phenomenon", "dutch_angle_shot", ("crack", "grinned", "slammed", "shadow", "ghost", "smiling at her", "creak", "scratch")),
    ("examining_mysterious_object", "pov_insert_shot", ("stared at the screen", "picked up", "inspected", "clicked", "lit up", "recording", "video")),
    ("exploring_dark_corridor", "wide_cinematic_shot", ("walked", "entered", "pushed open", "corridor", "stepped", "wandered", "dragged")),
    ("applying_makeup_or_repair", "medium_shot", ("make-up", "makeup", "brush", "repair", "paint", "fixing")),
    ("intense_dialogue_exchange", "over_shoulder_shot", ('"', "asked", "replied", "yelled", "whispered", "said")),
]


def _infer_location(text: str, prev_location: str) -> str:
    low = text.lower()
    for loc_id, kws in _LOCATION_RULES:
        if any(kw in low for kw in kws):
            return loc_id
    return prev_location


def _infer_objects(text: str) -> list[str]:
    low = text.lower()
    found: list[str] = []
    for oid, kws in _OBJECT_RULES:
        if any(kw in low for kw in kws):
            found.append(oid)
    return found


def _infer_lighting(location: str, text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("phone", "screen", "app")) and "candle" not in low:
        return "cold_phone_glow"
    loc_lighting = {
        "haunted_house_exterior": "daylight_overcast" if any(k in low for k in ("morning", "sun", "8.30", "9 am", "crowd")) else "twilight_amusement_park",
        "maintenance_room": "harsh_workbulb",
        "third_floor_attic": "attic_dust_shafts",
        "first_floor_toilet": "candlelight_mirror_dark",
        "makeup_room": "dim_vanity_glow",
        "control_room": "cctv_monitor_glow",
        "minghun_siheyuan_courtyard": "pale_funeral_lantern",
        "left_ear_house": "pale_funeral_lantern",
        "main_house_coffin_hall": "pale_funeral_lantern",
        "west_house_bridal_chamber": "pale_funeral_lantern",
    }
    return loc_lighting.get(location, "candlelight_mirror_dark")


def _infer_mood(text: str, location: str) -> str:
    low = text.lower()
    if any(k in low for k in ("scream", "blood", "ghost", "coffin", "crack", "chill", "terror", "faint")):
        return "visceral_supernatural_terror"
    if any(k in low for k in ("whisper", "mystery", "parents", "disappeared", "midnight", "candle")):
        return "oppressive_gothic_mystery"
    if "minghun" in location or "ear_house" in location or "bridal" in location:
        return "eerie_chinese_folklore_horror"
    return "dark_fantasy_suspense"


def _infer_action_camera(text: str, is_opening: bool) -> tuple[str, str]:
    if is_opening:
        return "establishing_chapter_atmosphere", "wide_cinematic_shot"
    low = text.lower()
    for action, cam, kws in _ACTION_PATTERNS:
        if any(kw in low for kw in kws):
            return action, cam
    return "tense_character_moment", "medium_shot"


def _infer_expression(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("scream", "shock", "stunned", "wide", "gasped", "eyes")):
        return "shocked"
    if any(k in low for k in ("fear", "pale", "trembl", "shiver", "coward", "faint", "tears")):
        return "fearful"
    if any(k in low for k in ("angry", "gritted", "glare", "cursing", "shouted", "furious")):
        return "angry"
    if any(k in low for k in ("sigh", "sad", "miss", "parents", "despondent", "disappointment")):
        return "sad"
    if any(k in low for k in ("smile", "laugh", "proudly", "grin", "excited")):
        return "happy"
    if any(k in low for k in ("promise", "decided", "must", "focus", "serious")):
        return "determined"
    return "serious"


def _split_long_block_for_beats(block_text: str, max_words: int = 22) -> list[str]:
    """Split dense prose blocks at sentence/clause boundaries so visual beats match 4-10s pacing."""
    words = block_text.split()
    if len(words) <= max_words:
        return [block_text.strip()]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?\"])\s+", block_text.strip()) if s.strip()]
    groups: list[str] = []
    cur = ""
    for sent in sentences:
        if len(sent.split()) > max_words:
            # Split extra-long single sentences at semicolons/commas
            sub_clauses = [c.strip() for c in re.split(r"(?<=[;,—])\s+", sent) if c.strip()]
            for cl in sub_clauses:
                if cur and len((cur + " " + cl).split()) > max_words:
                    groups.append(cur)
                    cur = cl
                else:
                    cur = f"{cur} {cl}".strip() if cur else cl
        elif cur and len((cur + " " + sent).split()) > max_words:
            groups.append(cur)
            cur = sent
        else:
            cur = f"{cur} {sent}".strip() if cur else sent
    if cur:
        groups.append(cur)
    return groups or [block_text.strip()]


class StoryboardEngine:
    """Extracts structured visual scenes from novel chapters with character continuity."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()
        self.memory = CharacterMemory(self.studio)
        self.prompt_engine = PromptEngine(self.memory)

    def extract_chapter_storyboard(
        self,
        novel_slug: str,
        chapter_num: int,
        *,
        target_scenes: int | None = None,
        save: bool = True,
    ) -> dict[str, Any]:
        novel = NovelConfig.load(novel_slug, self.studio)
        src_path = novel.resolve_source_chapter(chapter_num)
        raw_blocks = [b.strip() for b in src_path.read_text(encoding="utf-8").split("\n\n") if b.strip()]

        # Map chapter blocks into granular visual beats (40-55 scenes for 6-9 min chapters; ~65-85 for 15 min)
        beats: list[dict[str, Any]] = []
        for b_idx, block in enumerate(raw_blocks):
            if b_idx == 0 and block.lower().startswith("chapter "):
                # Combine chapter header with opening hook if short, or keep as establishing shot
                beats.append({"block_indices": [b_idx], "text": block, "is_title": True})
                continue
            sub_texts = _split_long_block_for_beats(block, max_words=22)
            for sub in sub_texts:
                beats.append({"block_indices": [b_idx], "text": sub, "is_title": False})

        # Merge tiny consecutive beats (< 9 words) on the same block/tone to avoid hyper-cutting
        merged_beats: list[dict[str, Any]] = []
        for beat in beats:
            if (
                merged_beats
                and not beat["is_title"]
                and not merged_beats[-1]["is_title"]
                and len(beat["text"].split()) < 9
                and len((merged_beats[-1]["text"] + " " + beat["text"]).split()) <= 24
            ):
                merged_beats[-1]["text"] = merged_beats[-1]["text"] + " " + beat["text"]
                merged_beats[-1]["block_indices"].extend(beat["block_indices"])
            else:
                merged_beats.append(beat)

        # Optional cap / consolidation if target_scenes requested
        if target_scenes and len(merged_beats) > target_scenes + 10:
            while len(merged_beats) > target_scenes:
                # Find shortest adjacent non-title pair
                best_idx = min(
                    range(1, len(merged_beats) - 1),
                    key=lambda i: len(merged_beats[i]["text"].split()) + len(merged_beats[i + 1]["text"].split()),
                )
                merged_beats[best_idx]["text"] += " " + merged_beats[best_idx + 1]["text"]
                merged_beats[best_idx]["block_indices"].extend(merged_beats[best_idx + 1]["block_indices"])
                merged_beats.pop(best_idx + 1)

        scenes: list[dict[str, Any]] = []
        prev_loc = "haunted_house_exterior"
        active_chars = ["main_character_001"]

        for s_idx, beat in enumerate(merged_beats, start=1):
            text = beat["text"]
            loc = _infer_location(text, prev_loc)
            prev_loc = loc

            found_chars = self.memory.find_characters_in_text(text, novel=novel_slug)
            if found_chars:
                char_ids = [c.character_id for c in found_chars]
                active_chars = char_ids
            else:
                # Carry active characters into continuation beat unless purely atmospheric
                char_ids = list(active_chars)

            expr = _infer_expression(text)
            char_exprs = {cid: expr for cid in char_ids}

            # Outfit continuity check (e.g. Xu Wan in Ch 6-10 uses minghun_ghost_bride)
            char_outfits: dict[str, str] = {}
            for cid in char_ids:
                ident = self.memory.get_character(cid)
                oid, _ = ident.resolve_outfit(chapter_num=chapter_num)
                char_outfits[cid] = oid

            action, camera = _infer_action_camera(text, is_opening=(s_idx == 1))
            if len(char_ids) == 1 and camera == "over_shoulder_shot":
                camera = "medium_closeup"
            lighting = _infer_lighting(loc, text)
            mood = _infer_mood(text, loc)
            objects = _infer_objects(text)
            refs = self.memory.resolve_scene_references(
                char_ids,
                chapter_num=chapter_num,
                outfit_overrides=char_outfits,
            )

            scene_id = f"chapter_{chapter_num:03d}_scene_{s_idx:03d}"
            # Build concise visual summary of what happens in this beat
            clean_summary = re.sub(r"\s+", " ", text).strip()
            if len(clean_summary) > 190:
                clean_summary = clean_summary[:187].rsplit(" ", 1)[0] + "..."

            scene_dict: dict[str, Any] = {
                "scene_id": scene_id,
                "scene_index": s_idx,
                "chapter": chapter_num,
                "block_indices": sorted(set(beat["block_indices"])),
                "source_text": text,
                "characters": char_ids,
                "character_outfits": char_outfits,
                "character_expressions": char_exprs,
                "location": loc,
                "objects": objects,
                "event": clean_summary,
                "action": action,
                "visual_action": f"{action.replace('_', ' ')} — {clean_summary}",
                "camera": camera,
                "lighting": lighting,
                "mood": mood,
                "references": refs,
                "status": "pending",
            }
            composed = self.prompt_engine.compose_scene_prompt(scene_dict, chapter_num=chapter_num)
            scene_dict["prompt"] = composed.positive
            scene_dict["negative_prompt"] = composed.negative
            scenes.append(scene_dict)

        storyboard = {
            "schema_version": "1.0.0",
            "novel": novel_slug,
            "novel_title": novel.title,
            "chapter": chapter_num,
            "total_scenes": len(scenes),
            "source_file": str(src_path),
            "scenes": scenes,
        }

        if save:
            out_path = self.studio.storyboards_dir / novel_slug / f"chapter_{chapter_num:03d}_storyboard.json"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        return storyboard
