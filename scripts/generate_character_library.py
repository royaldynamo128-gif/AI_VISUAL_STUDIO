"""Generate complete Phase 4 character reference library locally using ComfyUI FLUX.2 Klein ReferenceLatent."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.prompt_engine import DARK_FANTASY_ANIME_POSITIVE
from ai_visual_studio.reference_sheet_builder import build_master_reference_sheet
from ai_visual_studio.scene_generator import inject_workflow_params


EXPRESSIONS = {
    "neutral": "neutral calm composed expression, relaxed mouth, steady observant gaze, {eye_color}",
    "happy": "subtle warm genuine smile, relaxed brow, lightness in {eye_color}",
    "angry": "sharp angry scowl, furrowed brows, clenched jaw, fierce piercing {eye_color}",
    "sad": "quiet sorrowful expression, slightly lowered gaze, heavy brow, solemn downturned lips, {eye_color}",
    "shocked": "shocked expression, widened eyes preserving exact {eye_color}, raised brows, slightly parted lips",
    "serious": "intense focused analytical expression, narrowed {eye_color}, firm composed mouth",
    "determined": "steely resolute determined expression, narrowed focused {eye_color}, firm set jaw",
    "fearful": "tense fearful expression, slightly dilated pupils keeping exact {eye_color}, cold sweat bead, tight lips",
}


def generate_missing_views_for_character(
    character_id: str,
    *,
    force_views: set[str] | None = None,
    include_turnaround: bool = True,
) -> Path:
    studio = StudioConfig()
    mem = CharacterMemory(studio)
    char = mem.get_character(character_id)
    cdir = char.directory
    client = ComfyClient(studio)
    client.ensure_server()

    tmpl_ref = json.loads((studio.workflows_dir / "flux2_klein_ref.json").read_text(encoding="utf-8"))
    tmpl_t2i = json.loads((studio.workflows_dir / "flux2_klein_t2i.json").read_text(encoding="utf-8"))

    desc = char.build_visual_descriptor(include_accessories=False)
    def _clean_trait(raw: str) -> str:
        return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", raw).split(";")[0]).strip()

    eye_color = _clean_trait(char.raw.get("face_and_eyes", {}).get("eye_color", "deep dark brown eyes"))
    hair_info = char.raw.get("hair", {})
    hair_summary = _clean_trait(f"{hair_info.get('color', 'dark')} {hair_info.get('style', 'hair')}")
    origin_path = cdir / "master_origin.png"

    # Step 1: If no master_origin.png exists yet, generate one locally via FLUX.2 Klein T2I
    if not origin_path.exists():
        prompt = (
            f"{DARK_FANTASY_ANIME_POSITIVE}. Clean full-body standing character concept art of {desc}. "
            "Neutral standing pose head-to-toe on a clean dark slate-charcoal studio backdrop, subtle chiaroscuro rim lighting, "
            "crisp outfit and facial details, zero text, zero labels, no multi-panel grid."
        )
        wf = inject_workflow_params(
            tmpl_t2i,
            positive_prompt=prompt,
            negative_prompt="",
            seed=4100 + abs(hash(character_id)) % 500,
            width=672,
            height=1008,
            ref_images=[],
            filename_prefix=f"{char.slug}_origin",
        )
        res = client.run_workflow(wf, cdir, filename_prefix="master_origin", workflow_name="flux2_klein_t2i")
        if res.output_paths[0] != origin_path:
            res.output_paths[0].replace(origin_path)

    ref_origin = client.upload_image(origin_path, subfolder=f"char_{char.slug}")

    # Split into Phase A (full-body turnaround, hands, outfits, face/front anchored on master_origin)
    # and Phase B (face angles & 8 expressions anchored on head-and-shoulders face/front.png for crisp framing).
    phase_a_tasks: list[tuple[str, int, int, int, str]] = []
    if include_turnaround:
        phase_a_tasks.extend([
            ("front.png", 672, 1008, 610, f"{DARK_FANTASY_ANIME_POSITIVE}. Full-body straight-on front-view A-pose turnaround of {desc} matching the exact reference image, arms slightly away from body, full head-to-toe, clean dark slate-charcoal studio backdrop, zero text."),
            ("back.png", 672, 1008, 611, f"{DARK_FANTASY_ANIME_POSITIVE}. Full-body 180-degree rear back view turnaround of {desc} matching the exact reference image, facing directly away from camera, showing back of hair and outfit seams head-to-toe, clean dark slate-charcoal studio backdrop, zero text."),
            ("left_side.png", 672, 1008, 612, f"{DARK_FANTASY_ANIME_POSITIVE}. Full-body strict 90-degree left side profile turnaround of {desc} matching the exact reference image, facing left head-to-toe, clean dark slate-charcoal studio backdrop, zero text."),
            ("right_side.png", 672, 1008, 613, f"{DARK_FANTASY_ANIME_POSITIVE}. Full-body strict 90-degree right side profile turnaround of {desc} matching the exact reference image, facing right head-to-toe, clean dark slate-charcoal studio backdrop, zero text."),
            ("hands/hands_and_props.png", 1024, 688, 614, f"{DARK_FANTASY_ANIME_POSITIVE}. High-detail character details plate matching {char.canonical_name} from reference: left and right hands dorsal and palm views with realistic creases, fabric texture close-up, and character accessories on clean dark slate-charcoal backdrop, zero text."),
        ])

    phase_a_tasks.append(
        ("face/front.png", 768, 768, 620, f"{DARK_FANTASY_ANIME_POSITIVE}. Tight head-and-shoulders straight-on symmetrical front portrait cropped at upper chest/collarbone of {desc} matching reference, neutral calm expression, exact {eye_color}, clean dark slate-charcoal studio backdrop, zero text.")
    )

    outfits = char.raw.get("clothing_and_armor", {}).get("outfits", {})
    for idx, (oid, odata) in enumerate(outfits.items()):
        odesc = odata.get("description", "")
        phase_a_tasks.append((
            f"outfits/{oid}.png",
            672,
            1008,
            650 + idx,
            f"{DARK_FANTASY_ANIME_POSITIVE}. Full-body character variation plate of {char.canonical_name} matching exact face and hair from reference image, wearing [{oid}]: {odesc}. Clean dark slate-charcoal studio backdrop, zero text.",
        ))

    force = force_views or set()
    for rel, w, h, seed, prompt in phase_a_tasks:
        dest = cdir / rel
        if dest.exists() and rel not in force:
            print(f"[KEEP] {character_id}/{rel}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        wf = inject_workflow_params(
            tmpl_ref,
            positive_prompt=prompt,
            negative_prompt="",
            seed=seed,
            width=w,
            height=h,
            ref_images=[ref_origin],
            filename_prefix=f"{char.slug}_{Path(rel).stem}",
        )
        res = client.run_workflow(
            wf,
            dest.parent,
            filename_prefix=dest.stem,
            workflow_name="flux2_klein_ref",
            seed=seed,
        )
        if res.output_paths[0] != dest:
            res.output_paths[0].replace(dest)
        print(f"[GEN ] {character_id}/{rel} ({res.elapsed_sec}s)")

    face_front = cdir / "face" / "front.png"
    ref_face = client.upload_image(face_front if face_front.exists() else origin_path, subfolder=f"char_{char.slug}")

    phase_b_tasks: list[tuple[str, int, int, int, str]] = [
        ("face/three_quarter.png", 768, 768, 724, f"{DARK_FANTASY_ANIME_POSITIVE}. Close-up head-and-shoulders three-quarter portrait cropped strictly at upper collarbone with face filling upper center of square frame, looking 45 degrees toward camera-left, of {desc} matching the exact face in reference image, calm observant gaze, exact {eye_color}, dark slate-charcoal studio backdrop, single portrait only, zero full-body view, zero text."),
        ("face/side_profile.png", 768, 768, 722, f"{DARK_FANTASY_ANIME_POSITIVE}. Tight head-and-shoulders strict 90-degree side profile portrait cropped at collarbone of {desc} matching the exact person in reference image, facing completely left, crisp nose ridge, lips, chin and ear contour, clean dark slate-charcoal studio backdrop, single portrait, zero text."),
        ("face/closeup.png", 768, 768, 723, f"{DARK_FANTASY_ANIME_POSITIVE}. Macro close-up facial features study cropped tightly from forehead to mouth of {desc} matching the reference image, intense sharp focus on {eye_color}, eyelashes, nose bridge and cheekbones, clean dark slate-charcoal studio backdrop, zero text."),
    ]
    for idx, (ename, edesc_tmpl) in enumerate(EXPRESSIONS.items()):
        edesc = edesc_tmpl.format(eye_color=eye_color)
        phase_b_tasks.append((
            f"expressions/{ename}.png",
            768,
            768,
            730 + idx,
            f"{DARK_FANTASY_ANIME_POSITIVE}. Tight head-and-shoulders portrait cropped at collarbone of the exact character in the reference image ({char.canonical_name}), showing {edesc}. Preserve exact {eye_color}, exact {hair_summary}, and exact upper outfit neckline from reference. Clean dark slate-charcoal studio backdrop, single person, zero text.",
        ))

    for rel, w, h, seed, prompt in phase_b_tasks:
        dest = cdir / rel
        if dest.exists() and rel not in force:
            print(f"[KEEP] {character_id}/{rel}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        wf = inject_workflow_params(
            tmpl_ref,
            positive_prompt=prompt,
            negative_prompt="",
            seed=seed,
            width=w,
            height=h,
            ref_images=[ref_face],
            filename_prefix=f"{char.slug}_{Path(rel).stem}",
        )
        res = client.run_workflow(
            wf,
            dest.parent,
            filename_prefix=dest.stem,
            workflow_name="flux2_klein_ref",
            seed=seed,
        )
        if res.output_paths[0] != dest:
            res.output_paths[0].replace(dest)
        print(f"[GEN ] {character_id}/{rel} ({res.elapsed_sec}s)")

    sheet = build_master_reference_sheet(cdir, char.canonical_name, char.character_id)
    char.raw["status"] = "completed"
    mem.save_registry()
    print(f"[DONE] Master sheet: {sheet}")
    return sheet


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--character-ids", nargs="+", required=True)
    parser.add_argument("--force", nargs="*", default=[])
    args = parser.parse_args()
    force_set = set(args.force)
    for cid in args.character_ids:
        generate_missing_views_for_character(cid, force_views=force_set)


if __name__ == "__main__":
    main()
