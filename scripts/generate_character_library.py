"""Generate & rebuild the complete My House of Horrors character library in anime-painterly (80/20) style."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from ai_visual_studio.character_memory import CharacterMemory, load_universal_expressions
from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.prompt_engine import DARK_FANTASY_ANIME_NEGATIVE
from ai_visual_studio.reference_sheet_builder import build_master_reference_sheet
from ai_visual_studio.scene_generator import inject_workflow_params


STUDIO_STYLE_PREFIX = (
    "clean high-end anime illustration with subtle painterly polish (80% expressive anime aesthetics, 20% soft painterly details), "
    "clean controlled delicate anime linework, expressive slightly larger anime eyes with luminous multi-tone iris catchlights and crisp lashes, "
    "dainty stylized anime nose and soft illustrated anime lips, smooth illustrated anime skin shading preserving character skin tone evenly, "
    "stylized glossy anime hair locks with silky highlights, crisp anime clothing folds with subtle woven texture, "
    "soft balanced studio lighting against a clean neutral dark slate-charcoal backdrop (#1D222C)"
)


def _clean_trait(raw: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", raw).split(";")[0]).strip()


def _save_character_prompts(char: Any, expr_lib: dict[str, dict[str, Any]]) -> None:
    cdir = char.directory
    pdir = cdir / "prompts"
    pdir.mkdir(parents=True, exist_ok=True)
    desc = char.build_visual_descriptor(include_accessories=True, include_hands=True)
    master_prompt = (
        f"{STUDIO_STYLE_PREFIX}. Full-body head-to-toe standing anime character origin portrait of {desc}. "
        "Clean dark slate studio backdrop, single character, zero text."
    )

    outfit_prompts: dict[str, str] = {}
    for oid, odata in char.raw.get("clothing_and_armor", {}).get("outfits", {}).items():
        odesc = odata.get("description", "")
        outfit_prompts[oid] = (
            f"{STUDIO_STYLE_PREFIX}. Full-body head-to-toe anime character variation of {char.canonical_name} "
            f"preserving exact anime face, hair, skin tone, and proportions from origin, wearing [{oid}]: {odesc}. "
            "Clean dark charcoal backdrop, zero text."
        )

    expr_prompts: dict[str, str] = {}
    for ename in char.selected_expressions():
        espec = expr_lib.get(ename, {})
        cues = espec.get("prompt_cues", ename)
        expr_prompts[ename] = (
            f"{STUDIO_STYLE_PREFIX}. Tight head-and-shoulders anime portrait cropped at collarbone of {char.canonical_name} "
            f"preserving exact anime face, eye color, hair, skin tone, and collar. Emotion ({ename}): {cues}. Single portrait, zero text."
        )

    (pdir / "master_prompt.txt").write_text(master_prompt + "\n", encoding="utf-8")
    (pdir / "character_prompts.json").write_text(
        json.dumps(
            {
                "character_id": char.character_id,
                "canonical_name": char.canonical_name,
                "style_system": "anime_painterly_v3",
                "master_prompt": master_prompt,
                "negative_prompt": DARK_FANTASY_ANIME_NEGATIVE,
                "outfit_prompts": outfit_prompts,
                "expression_prompts": expr_prompts,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def generate_views_for_character(
    character_id: str,
    *,
    force_views: set[str] | None = None,
    force_all: bool = False,
    include_turnaround: bool = True,
    origins_only: bool = False,
    steps: int = 8,
    client: ComfyClient | None = None,
) -> Path:
    studio = StudioConfig()
    mem = CharacterMemory(studio)
    expr_lib = load_universal_expressions(studio)
    char = mem.get_character(character_id)
    cdir = char.directory
    cdir.mkdir(parents=True, exist_ok=True)

    own_client = client is None
    if client is None:
        client = ComfyClient(studio)
        client.ensure_server()

    try:
        tmpl_ref = json.loads((studio.workflows_dir / "flux2_klein_ref.json").read_text(encoding="utf-8"))
        tmpl_2ref = json.loads((studio.workflows_dir / "flux2_klein_2ref.json").read_text(encoding="utf-8"))
        tmpl_ref["9"]["inputs"]["steps"] = steps
        tmpl_ref["6"]["inputs"]["megapixels"] = 0.45
        tmpl_2ref["9"]["inputs"]["steps"] = steps
        tmpl_2ref["6"]["inputs"]["megapixels"] = 0.22
        tmpl_2ref["21"]["inputs"]["megapixels"] = 0.16

        desc = char.build_visual_descriptor(
            include_accessories=True,
            include_hands=True,
            include_marks=(char.character_id != "supporting_character_001"),
        )
        eye_color = _clean_trait(char.raw.get("face_and_eyes", {}).get("eye_color", "dark brown anime eyes"))
        eye_shape = _clean_trait(char.raw.get("face_and_eyes", {}).get("eye_shape", "expressive anime eyes"))
        hair_info = char.raw.get("hair", {})
        hair_summary = _clean_trait(f"{hair_info.get('color', 'dark')} {hair_info.get('length', '')} {hair_info.get('style', 'anime hair')}")
        skin_tone = _clean_trait(char.raw.get("skin", {}).get("tone", "warm ivory anime skin"))
        hand_spec = char.raw.get("hands_and_nails", {}).get("appearance", "")
        gender = char.raw.get("gender", "female")
        age_app = char.raw.get("age", {}).get("apparent_age", "early 20s")
        accessories = char.raw.get("weapons_and_accessories", [])
        front_desc = char.build_visual_descriptor(
            include_accessories=(char.character_id != "supporting_character_005"),
            include_hands=True,
            include_marks=(char.character_id != "supporting_character_001"),
        )
        key_prop = next(
            (a for a in accessories if "hat" not in a.lower()),
            accessories[0] if accessories else "compact antique silver-framed pocket mirror",
        )

        if gender == "female":
            hand_plate_desc = (
                f"Anime close-up anatomy study from sleeve cuff to fingertips showing ONE single right young female hand emerging from her sleeve on the left in a graceful relaxed downward three-quarter dorsal pose "
                f"(complete five-finger anatomy: clear thumb plus index, middle, ring, and pinky fingers gently separated without crossing or overlapping, slender tapered fingers, soft delicate joints, subtle translucent very light rosy-pinkish nail beds, clean natural nails) "
                f"cleanly separated beside flat-resting unmarked {key_prop} on the right side on open dark studio space, strictly preserving {skin_tone}"
            )
            blush_hint = (
                "cool clean anime shading without pink blush"
                if any(k in char.slug for k in ("ghost", "minghun", "ping", "gao_ru_xue"))
                else "gentle natural anime cheek warmth"
            )
        else:
            hand_plate_desc = (
                f"Anime close-up anatomy study from sleeve cuff to fingertips showing ONE single right {age_app} male hand emerging cleanly from his jacket or shirt sleeve cuff on the left, "
                f"with thumb on the left-upper edge and four distinct fingers (index, middle, ring, and little finger cleanly separated without crossing) resting lightly on or holding unmarked {key_prop} on the right, "
                f"slightly broader male palm and fingers, clearly defined angular knuckles, clean neutral skin-toned nails with zero pink tint, strictly preserving {skin_tone}"
            )
            blush_hint = "cool clean anime shading with zero pink cheek blush"

        _save_character_prompts(char, expr_lib)

        force = force_views or set()
        origin_path = cdir / "master_origin.png"
        seed_base = 7100 + (sum(ord(ch) for ch in character_id) % 400) * 20
        if char.slug in {"tao_ming", "minghun_specter", "mirror_doppelganger"}:
            seed_base += 777

        if not origin_path.exists() or force_all or "master_origin.png" in force:
            r_anchor = client.upload_image(studio.root / "reference_assets" / "style_references" / "MASTER_STYLE_ANCHOR_xu_wan.png", subfolder="style_v3")
            r_ref1 = client.upload_image(studio.root / "reference_assets" / "style_references" / "ref_01_clean_crop.png", subfolder="style_v3")

            chen_origin = studio.characters_dir / "main_character_001" / "master_origin.png"
            if char.slug == "mirror_doppelganger" and chen_origin.exists():
                r_twin = client.upload_image(chen_origin, subfolder="style_v3")
                origin_refs = [r_twin, r_anchor]
                origin_prompt = (
                    f"Preserve the exact anime face, tousled jet-black hair, and dark charcoal utility jacket of the young man in the first reference image, "
                    f"depicting ONLY ONE single standalone male figure standing full-body against a plain dark charcoal studio backdrop (no glass frame, no second person, no phone in hand). "
                    f"{STUDIO_STYLE_PREFIX}. Cold pale moonlight ivory skin (#D8DCE2), pitch-black glassy unblinking obsidian eyes catching eerie cold cyan-silver rim light, "
                    f"chilling unsettling calm faint smirk, both hands relaxed cleanly at sides. Single character only, zero text."
                )
            else:
                origin_refs = [r_anchor, r_ref1]
                origin_prompt = (
                    f"Adopt ONLY the clean 80% anime illustration / 20% subtle painterly rendering style, controlled delicate linework, "
                    f"expressive anime eye proportions, smooth illustrated skin shading, and stylized hair highlights of the style reference artworks "
                    f"while depicting a distinct standalone character: {STUDIO_STYLE_PREFIX}, {blush_hint}. "
                    f"Full-body head-to-toe standing anime character design portrait of {desc}. "
                    f"Natural weight-shifted stance with both five-finger anime hands clearly visible. Single figure only, zero text."
                )

            wf_origin = inject_workflow_params(
                tmpl_2ref,
                positive_prompt=origin_prompt,
                negative_prompt="",
                seed=seed_base,
                width=704,
                height=1056,
                ref_images=origin_refs,
                filename_prefix=f"{char.slug}_origin",
            )
            res = client.run_workflow(wf_origin, cdir, filename_prefix="master_origin", workflow_name="flux2_2ref", seed=seed_base)
            if res.output_paths[0] != origin_path:
                res.output_paths[0].replace(origin_path)
            print(f"[GEN ] {character_id}/master_origin.png ({res.elapsed_sec}s)")

        if origins_only:
            return origin_path

        ref_origin = client.upload_image(origin_path, subfolder=f"char_{char.slug}")

        phase_a: list[tuple[str, int, int, int, str]] = []
        if include_turnaround:
            front_seed_offset = 111 if char.character_id in {"supporting_character_001", "supporting_character_005"} else 11
            hand_seed_offset = {"supporting_character_002": 215, "supporting_character_007": 215, "supporting_character_005": 315, "supporting_character_009": 315}.get(char.character_id, 15)
            phase_a.extend([
                (
                    "front.png",
                    704,
                    1056,
                    seed_base + front_seed_offset,
                    f"{STUDIO_STYLE_PREFIX}. Full-body straight-on front-view A-pose anime turnaround of {front_desc} matching the exact clean anime character in the reference image, pristine unstained clothing as specified, arms angled gently away from body showing five-finger hands clearly, full head-to-toe, clean dark charcoal studio backdrop, zero text.",
                ),
                (
                    "back.png",
                    704,
                    1056,
                    seed_base + 2,
                    f"{STUDIO_STYLE_PREFIX}. Full-body 180-degree rear back view anime turnaround of {char.canonical_name} matching the exact hair length ({hair_summary}), jacket/outfit seams, and silhouette from reference, facing directly away head-to-toe, clean dark charcoal studio backdrop, zero text.",
                ),
                (
                    "left_side.png",
                    704,
                    1056,
                    seed_base + 3,
                    f"{STUDIO_STYLE_PREFIX}. Full-body strict 90-degree left side profile anime turnaround of {char.canonical_name} matching the exact anime nose, jawline, hair, skin tone, and outfit from reference, facing completely left head-to-toe, clean dark charcoal studio backdrop, zero text.",
                ),
                (
                    "right_side.png",
                    704,
                    1056,
                    seed_base + 4,
                    f"{STUDIO_STYLE_PREFIX}. Full-body strict 90-degree right side profile anime turnaround of {char.canonical_name} matching the exact anime nose, jawline, hair, skin tone, and outfit from reference, facing completely right head-to-toe, clean dark charcoal studio backdrop, zero text.",
                ),
                (
                    "hands/hands_and_props.png",
                    896,
                    640,
                    seed_base + hand_seed_offset,
                    f"{STUDIO_STYLE_PREFIX}. {hand_plate_desc}. Matching {char.canonical_name}'s exact cuff/sleeve fabric from reference, clean bare wrist emerging directly from sleeve cuff without jewelry or bands, five distinct non-overlapping complete anime fingers, clean dark charcoal studio backdrop, framing stops below neck, open composition.",
                ),
            ])

        phase_a.append((
            "face/front.png",
            768,
            768,
            seed_base + 6,
            f"{STUDIO_STYLE_PREFIX}, {blush_hint}. Tight head-and-shoulders symmetrical front anime portrait cropped cleanly at collarbone of {char.canonical_name} matching exact anime face, {eye_shape}, {eye_color}, {hair_summary}, {skin_tone}, and collar from reference, calm resting expression, single anime portrait, zero text.",
        ))

        default_oid = char.raw.get("clothing_and_armor", {}).get("default_outfit_id", "")
        outfits = char.raw.get("clothing_and_armor", {}).get("outfits", {})
        for idx, (oid, odata) in enumerate(outfits.items()):
            if oid == default_oid and origin_path.exists():
                import shutil
                dest_o = cdir / f"outfits/{oid}.png"
                dest_o.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin_path, dest_o)
                print(f"[COPY] {character_id}/outfits/{oid}.png <- master_origin.png")
                continue
            odesc = odata.get("description", "")
            phase_a.append((
                f"outfits/{oid}.png",
                704,
                1056,
                seed_base + 20 + idx,
                f"{STUDIO_STYLE_PREFIX}. Full-body head-to-toe anime outfit plate of {char.canonical_name} preserving exact anime face, eye color, hair, skin tone, and proportions from reference, wearing [{oid}]: {odesc}. Five clean anime fingers per hand ({hand_spec}). Clean dark charcoal studio backdrop, zero text.",
            ))

        for rel, w, h, seed, prompt in phase_a:
            dest = cdir / rel
            if dest.exists() and not force_all and rel not in force:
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
            res = client.run_workflow(wf, dest.parent, filename_prefix=dest.stem, workflow_name="flux2_klein_ref", seed=seed)
            if res.output_paths[0] != dest:
                res.output_paths[0].replace(dest)
            print(f"[GEN ] {character_id}/{rel} ({res.elapsed_sec}s)")

        face_front = cdir / "face" / "front.png"
        ref_face = client.upload_image(face_front if face_front.exists() else origin_path, subfolder=f"char_{char.slug}")

        phase_b: list[tuple[str, int, int, int, str]] = [
            (
                "face/three_quarter.png",
                768,
                768,
                seed_base + 40,
                f"{STUDIO_STYLE_PREFIX}, {blush_hint}. Tight head-and-shoulders three-quarter anime portrait cropped at collarbone turning 45 degrees toward camera-left of {char.canonical_name} matching exact anime face, {eye_shape}, {eye_color}, {hair_summary}, {skin_tone}, and collar from reference, single portrait, zero text.",
            ),
            (
                "face/side_profile.png",
                768,
                768,
                seed_base + 41,
                f"{STUDIO_STYLE_PREFIX}, {blush_hint}. Tight head-and-shoulders strict 90-degree side profile anime portrait cropped at collarbone of {char.canonical_name} matching exact anime nose silhouette, lips, jawline, ear, {hair_summary}, and collar from reference, facing completely left, single portrait, zero text.",
            ),
            (
                "face/closeup.png",
                768,
                768,
                seed_base + 42,
                f"{STUDIO_STYLE_PREFIX}, {blush_hint}. Tight anime facial beauty study cropped from brow to chin of {char.canonical_name} matching exact reference, crisp focus on expressive {eye_shape}, {eye_color}, delicate lashes, bright iris catchlights, dainty anime nose, and illustrated lips, single portrait, zero text.",
            ),
        ]

        for idx, ename in enumerate(char.selected_expressions()):
            espec = expr_lib.get(ename, {})
            cues = espec.get("prompt_cues", ename)
            phase_b.append((
                f"expressions/{ename}.png",
                768,
                768,
                seed_base + 60 + idx,
                f"Preserve the exact anime face, eye proportions, {eye_color}, {hair_summary}, {skin_tone}, and collar of {char.canonical_name} from the reference image. {STUDIO_STYLE_PREFIX}. Emotion ({espec.get('label', ename)}): {cues}. Keep the expression clearly anime-styled, attractive, and unmistakable, single portrait, zero text.",
            ))

        for rel, w, h, seed, prompt in phase_b:
            dest = cdir / rel
            if dest.exists() and not force_all and rel not in force:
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
            res = client.run_workflow(wf, dest.parent, filename_prefix=dest.stem, workflow_name="flux2_klein_ref", seed=seed)
            if res.output_paths[0] != dest:
                res.output_paths[0].replace(dest)
            print(f"[GEN ] {character_id}/{rel} ({res.elapsed_sec}s)")

        sheet = build_master_reference_sheet(cdir, char.canonical_name, char.character_id)
        char.raw["status"] = "completed"
        mem.save_registry()
        print(f"[DONE] Master sheet: {sheet}")
        return sheet
    finally:
        if own_client:
            client.stop_server()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--character-ids", nargs="+", required=True)
    parser.add_argument("--force", nargs="*", default=[])
    parser.add_argument("--force-all", action="store_true")
    parser.add_argument("--origins-only", action="store_true")
    parser.add_argument("--steps", type=int, default=8)
    args = parser.parse_args()
    force_set = set(args.force)

    studio = StudioConfig()
    client = ComfyClient(studio)
    client.ensure_server()
    try:
        for cid in args.character_ids:
            generate_views_for_character(
                cid,
                force_views=force_set,
                force_all=args.force_all,
                origins_only=args.origins_only,
                steps=args.steps,
                client=client,
            )
    finally:
        client.stop_server()


if __name__ == "__main__":
    main()
