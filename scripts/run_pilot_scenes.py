"""Phase 11 Pilot: Generate 12 diverse Chen Ge scenes across poses, angles, locations & lighting."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.prompt_engine import PromptEngine
from ai_visual_studio.scene_generator import SceneGenerator


PILOT_SPECS = [
    ("pilot_01_exterior_flyers", "haunted_house_exterior", [], "wide_cinematic_shot", "twilight_amusement_park", "sad", "standing outside the gloomy haunted house gate holding advertisement flyers watching students ride away on motorbikes"),
    ("pilot_02_smoking_twilight", "haunted_house_exterior", [], "medium_shot", "twilight_amusement_park", "sad", "leaning beside rusted park gate lighting a cigarette silently in bruised sunset twilight"),
    ("pilot_03_maintenance_repair", "maintenance_room", [], "medium_shot", "harsh_workbulb", "serious", "dragging a broken theatrical puppet in the dim cluttered workshop wearing night_maintenance outfit with flashlight"),
    ("pilot_04_attic_dust", "third_floor_attic", [], "wide_cinematic_shot", "attic_dust_shafts", "serious", "pushing open creaking wooden attic door peering into hazy sawdust shafts and stacked childhood props"),
    ("pilot_05_attic_doll_box", "third_floor_attic", ["patchwork_doll", "black_phone"], "medium_closeup", "cold_phone_glow", "shocked", "kneeling beside open keepsake wooden box holding the button-eyed patchwork doll as the matte black phone suddenly lights up"),
    ("pilot_06_phone_blood_text", "third_floor_attic", ["black_phone"], "pov_insert_shot", "cold_phone_glow", "determined", "holding the matte black phone close in pitch darkness, eerie crimson text reflecting across his sharp calm eyes"),
    ("pilot_07_toilet_corridor_walk", "first_floor_toilet", [], "over_shoulder_shot", "candlelight_mirror_dark", "serious", "entering cramped dark bathroom at 2am carrying unlit white candle and heavy flashlight"),
    ("pilot_08_candle_mirror_chant", "first_floor_toilet", [], "medium_closeup", "candlelight_mirror_dark", "determined", "standing before dark bathroom mirror with eyes closed, flickering candle flame lighting his sharp jawline from below"),
    ("pilot_09_cold_draft_shiver", "first_floor_toilet", [], "dutch_angle_shot", "candlelight_mirror_dark", "fearful", "standing frozen in dark bathroom as freezing draft circles him, fists clenched tightly with veins showing"),
    ("pilot_10_cracked_mirror_terror", "first_floor_toilet", ["patchwork_doll"], "low_angle_shot", "candlelight_mirror_dark", "shocked", "shining flashlight onto the shattered spiderweb-cracked bathroom mirror where the patchwork doll stands guard"),
    ("pilot_11_control_room_cctv", "control_room", [], "over_shoulder_shot", "cctv_monitor_glow", "serious", "sitting intently before glowing multi-camera surveillance monitors in pitch-dark control room"),
    ("pilot_12_park_crisis_sprint", "haunted_house_exterior", [], "low_angle_shot", "daylight_overcast", "determined", "pushing open heavy haunted house iron gate into overcast morning park crowd with sharp composed confidence"),
]


def main() -> None:
    studio = StudioConfig()
    mem = CharacterMemory(studio)
    pe = PromptEngine(mem)
    gen = SceneGenerator(studio)

    out_dir = studio.generated_images_dir / "pilot_chen_ge"
    out_dir.mkdir(parents=True, exist_ok=True)
    wf_path = studio.workflows_dir / "flux2_klein_ref.json"

    results = []
    for idx, (sid, loc, objs, cam, light, expr, action_text) in enumerate(PILOT_SPECS, start=1):
        outfit = "night_maintenance" if sid == "pilot_03_maintenance_repair" else "default_proprietor"
        refs = mem.resolve_scene_references(["main_character_001"], outfit_overrides={"main_character_001": outfit})
        scene = {
            "scene_id": sid,
            "scene_index": idx,
            "characters": ["main_character_001"],
            "character_outfits": {"main_character_001": outfit},
            "character_expressions": {"main_character_001": expr},
            "location": loc,
            "objects": objs,
            "action": action_text,
            "visual_action": action_text,
            "camera": cam,
            "lighting": light,
            "mood": "dark_fantasy_horror",
            "references": refs,
        }
        composed = pe.compose_scene_prompt(scene, chapter_num=1 if idx <= 6 else 4)
        scene["prompt"] = composed.positive
        scene["negative_prompt"] = composed.negative

        dest = out_dir / f"{sid}.png"
        outcome = gen.generate_single_scene(scene, workflow_path=wf_path, output_path=dest, max_retries=3)
        rep = outcome["report"]
        results.append({
            "scene_id": sid,
            "accepted": outcome["accepted"],
            "clip_sim": rep.clip_similarity if rep else None,
            "lum": rep.mean_luminance if rep else None,
            "contrast": rep.contrast_rms if rep else None,
            "min_hamming": rep.min_hamming_to_existing if rep else None,
            "path": str(dest),
        })
        print(f"[{idx:02d}/12] {sid}: accepted={outcome['accepted']} clip={rep.clip_similarity if rep else None} lum={rep.mean_luminance if rep else None}%")

    # Assemble 4x3 pilot contact grid for visual verification
    cols, rows = 4, 3
    tw, th = 480, 270
    grid = Image.new("RGB", (cols * tw, rows * (th + 30)), (14, 16, 22))
    draw = ImageDraw.Draw(grid)
    for idx, item in enumerate(results):
        p = Path(item["path"])
        if not p.exists():
            continue
        with Image.open(p) as im:
            thumb = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x = (idx % cols) * tw
        y = (idx // cols) * (th + 30)
        grid.paste(thumb, (x, y))
        draw.text((x + 8, y + th + 6), f"{item['scene_id']} (CLIP={item['clip_sim']})", fill=(220, 225, 235))

    grid_path = out_dir / "pilot_consistency_grid.jpg"
    grid.save(grid_path, quality=92)
    (out_dir / "pilot_results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Pilot grid saved: {grid_path}")


if __name__ == "__main__":
    main()
