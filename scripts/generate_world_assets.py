"""Generate canonical visual plates for key world locations and important objects."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.prompt_engine import DARK_FANTASY_ANIME_POSITIVE
from ai_visual_studio.scene_generator import inject_workflow_params


def generate_world_plates(
    *,
    novel_slug: str | None = None,
    force: bool = False,
) -> dict[str, list[str]]:
    studio = StudioConfig()
    reg_path = studio.root / "world/world_registry.json"
    data = json.loads(reg_path.read_text(encoding="utf-8"))
    if novel_slug and data.get("novel") and data["novel"] != novel_slug:
        raise ValueError(f"world_registry.json is bound to {data['novel']}, not {novel_slug}")

    client = ComfyClient(studio)
    client.ensure_server()
    tmpl = json.loads((studio.workflows_dir / "flux2_klein_t2i.json").read_text(encoding="utf-8"))

    generated: dict[str, list[str]] = {"locations": [], "important_objects": []}

    for idx, (loc_id, loc) in enumerate(data.get("locations", {}).items(), start=1):
        out_dir = studio.root / "world/locations"
        out_dir.mkdir(parents=True, exist_ok=True)
        dest = out_dir / f"{loc_id}.png"
        if not dest.exists() or force:
            prompt = (
                f"{DARK_FANTASY_ANIME_POSITIVE}. Wide cinematic environmental establishing plate of {loc['visual_prompt']}. "
                "Moody atmospheric depth, architectural realism, zero people, zero characters, no readable text or watermarks."
            )
            wf = inject_workflow_params(
                tmpl,
                positive_prompt=prompt,
                negative_prompt="",
                seed=8100 + idx * 13,
                width=1024,
                height=576,
                ref_images=[],
                filename_prefix=f"world_loc_{loc_id}",
            )
            res = client.run_workflow(
                wf,
                out_dir,
                filename_prefix=loc_id,
                workflow_name="flux2_klein_t2i",
                seed=8100 + idx * 13,
            )
            if res.output_paths[0] != dest:
                res.output_paths[0].replace(dest)
            print(f"[GEN ] world/locations/{loc_id}.png ({res.elapsed_sec}s)")
        else:
            print(f"[KEEP] world/locations/{loc_id}.png")
        loc["reference_image"] = f"world/locations/{loc_id}.png"
        generated["locations"].append(loc["reference_image"])

    for idx, (obj_id, obj) in enumerate(data.get("important_objects", {}).items(), start=1):
        out_dir = studio.root / "world/important_objects"
        out_dir.mkdir(parents=True, exist_ok=True)
        dest = out_dir / f"{obj_id}.png"
        if not dest.exists() or force:
            prompt = (
                f"{DARK_FANTASY_ANIME_POSITIVE}. Detailed dramatic prop concept sheet close-up of {obj['visual_prompt']}. "
                "Dark weathered table in oppressive chiaroscuro lighting, crisp silhouette, zero people, zero text."
            )
            wf = inject_workflow_params(
                tmpl,
                positive_prompt=prompt,
                negative_prompt="",
                seed=8500 + idx * 17,
                width=1024,
                height=576,
                ref_images=[],
                filename_prefix=f"world_obj_{obj_id}",
            )
            res = client.run_workflow(
                wf,
                out_dir,
                filename_prefix=obj_id,
                workflow_name="flux2_klein_t2i",
                seed=8500 + idx * 17,
            )
            if res.output_paths[0] != dest:
                res.output_paths[0].replace(dest)
            print(f"[GEN ] world/important_objects/{obj_id}.png ({res.elapsed_sec}s)")
        else:
            print(f"[KEEP] world/important_objects/{obj_id}.png")
        obj["reference_image"] = f"world/important_objects/{obj_id}.png"
        generated["important_objects"].append(obj["reference_image"])

    reg_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return generated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--novel", default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    out = generate_world_plates(novel_slug=args.novel, force=args.force)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
