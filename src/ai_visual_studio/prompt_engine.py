"""Novel-to-Image Prompt Engine with canonical style bible & character identity injection."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ai_visual_studio.character_memory import CharacterMemory


SEMI_REALISTIC_ANIME_POSITIVE = (
    "clean high-end anime illustration with subtle painterly details (80% expressive anime aesthetics, 20% soft painterly rendering), "
    "clean controlled delicate linework, slightly larger expressive anime eyes with luminous multi-tone iris catchlights and crisp lashes, "
    "dainty stylized anime nose and soft illustrated lips, smooth illustrated anime skin shading with soft natural blush, "
    "stylized glossy hair strands with silky ribbon highlights, crisp anime clothing folds with subtle woven texture, "
    "cinematic directional lighting and atmospheric depth, 16:9 widescreen framing"
)
# Backwards-compatible alias for legacy callers
DARK_FANTASY_ANIME_POSITIVE = SEMI_REALISTIC_ANIME_POSITIVE

DARK_FANTASY_ANIME_NEGATIVE = (
    "photorealistic, realistic human portrait, skin pores, hyperrealistic skin texture, photographic lighting, "
    "heavy western comic crosshatching, plastic 3D CGI, chibi, moe blob, low detail, blurry, deformed anatomy, "
    "extra fingers, fused fingers, missing fingers, bad hands, veiny monstrous hands, opaque bright pink nail polish, "
    "bright neon pastel colors, text, watermark, signature, logo, YouTube player UI, "
    "speech bubble, comic panel grid, split screen, character turnaround sheet, multiple views"
)

CAMERA_MAP = {
    "wide_cinematic_shot": "wide establishing cinematic shot, deep foreground-to-background perspective",
    "medium_shot": "cinematic medium shot, rule-of-thirds composition",
    "medium_closeup": "tight medium close-up, shallow depth of field, intense focus on facial expression",
    "low_angle_shot": "dramatic low-angle cinematic shot emphasizing tension and scale",
    "over_shoulder_shot": "over-the-shoulder suspense shot with dark foreground framing",
    "pov_insert_shot": "dramatic close-up insert shot with moody chiaroscuro spotlighting",
    "dutch_angle_shot": "unsettling tilted Dutch angle suspense composition",
}

LIGHTING_MAP = {
    "twilight_amusement_park": "dim bruised-violet twilight sky with warm dying sunset rim light and long shadows",
    "harsh_workbulb": "overhead bare work light casting stark chiaroscuro shadows across clutter",
    "attic_dust_shafts": "narrow pale dusty light shafts cutting through pitch-black attic haze",
    "candlelight_mirror_dark": "single flickering warm amber candle flame against enveloping midnight blackness and cold blue moonlight",
    "cold_phone_glow": "eerie pale-cyan and blood-red smartphone screen illuminating face from below in pitch darkness",
    "daylight_overcast": "muted cold overcast daylight with desaturated slate tones and deep building shadows",
    "dim_vanity_glow": "dim amber vanity bulbs reflecting in dark mirror amidst icy shadows",
    "pale_funeral_lantern": "swaying pale white funerary lantern casting ghostly cool illumination across darkness",
    "cctv_monitor_glow": "cold desaturated blue-grey glow of surveillance monitors in a dark control room",
}


@dataclass
class ComposedPrompt:
    positive: str
    negative: str
    character_descriptors: list[str]
    location_prompt: str


class PromptEngine:
    """Converts structured scene JSON + CharacterMemory + WorldRegistry into detailed prompts."""

    def __init__(self, memory: CharacterMemory | None = None) -> None:
        self.memory = memory or CharacterMemory()

    def compose_scene_prompt(
        self,
        scene: dict[str, Any],
        *,
        chapter_num: int | None = None,
    ) -> ComposedPrompt:
        char_ids: list[str] = list(scene.get("characters", []))
        char_exprs: dict[str, str] = scene.get("character_expressions", {})
        outfit_overrides: dict[str, str] = scene.get("character_outfits", {})

        char_descs: list[str] = []
        scene_objs = set(scene.get("objects", []))
        for cid in char_ids:
            try:
                char = self.memory.get_character(cid)
                expr_key = char_exprs.get(cid)
                expr_spec = self.memory.get_expression_spec(expr_key) if expr_key else None
                desc = char.build_visual_descriptor(
                    chapter_num=chapter_num,
                    outfit_id=outfit_overrides.get(cid),
                    expression=expr_key,
                    expression_cues=expr_spec.get("prompt_cues") if expr_spec else None,
                    include_accessories=bool(scene_objs & {"black_phone"}),
                )
                char_descs.append(desc)
            except KeyError:
                char_descs.append(cid)

        loc_id = str(scene.get("location", ""))
        loc_info = self.memory.get_location(loc_id)
        loc_prompt = loc_info["visual_prompt"] if loc_info else loc_id.replace("_", " ")

        obj_descs: list[str] = []
        for oid in scene.get("objects", []):
            obj = self.memory.get_object(oid)
            if obj:
                obj_descs.append(obj["visual_prompt"])
            else:
                obj_descs.append(str(oid).replace("_", " "))

        camera_key = str(scene.get("camera", "medium_shot"))
        if len(char_ids) == 1 and camera_key == "over_shoulder_shot":
            camera_key = "medium_closeup"
        camera_desc = CAMERA_MAP.get(camera_key, camera_key.replace("_", " "))

        lighting_key = str(scene.get("lighting", "candlelight_mirror_dark"))
        lighting_desc = LIGHTING_MAP.get(lighting_key, lighting_key.replace("_", " "))

        raw_action = str(scene.get("visual_action") or scene.get("action", ""))
        action_head, _, action_tail = raw_action.partition("—")
        cleaned_tail = re.sub(r'[“"][^”"]*[”"]', "", action_tail).strip(" -—:,")
        has_dialogue_leak = bool(re.search(r'[“”"]', action_tail)) or bool(
            re.search(r"\b(I|I'm|I've|I'll|I'd|We|We're|We've|You|You're)\b", cleaned_tail)
        )
        safe_action = action_head if (not cleaned_tail or has_dialogue_leak) else f"{action_head} {cleaned_tail}"
        action_desc = re.sub(r"\s+", " ", safe_action.replace("_", " ")).strip(" -—:,")
        if action_desc == "intense dialogue exchange":
            action_desc = "character speaking expressively in tense dark atmosphere"
        mood_desc = str(scene.get("mood", "dark_fantasy_horror")).replace("_", " ")

        segments = [
            DARK_FANTASY_ANIME_POSITIVE,
            f"Camera: {camera_desc}",
        ]
        if char_descs:
            segments.append("Characters in scene: " + " | ".join(char_descs))
            if len(char_ids) == 1:
                segments.append(
                    "Composition rule: depict only this single character clearly without duplicate copies; "
                    "any theatrical puppets or mannequins must look distinctly wooden, stiff, and inanimate"
                )
        if action_desc:
            segments.append(f"Action & Pose: {action_desc}")
        if loc_prompt:
            segments.append(f"Environment: {loc_prompt}")
        if obj_descs:
            segments.append("Key Props: " + "; ".join(obj_descs))
        segments.append(
            f"Lighting & Atmosphere: {lighting_desc}, mood: {mood_desc}. "
            "No readable signage, no background letters, zero subtitles, and zero bottom captions"
        )

        positive = ". ".join(s.strip().rstrip(".") for s in segments if s.strip()) + "."
        return ComposedPrompt(
            positive=positive,
            negative=DARK_FANTASY_ANIME_NEGATIVE,
            character_descriptors=char_descs,
            location_prompt=loc_prompt,
        )
