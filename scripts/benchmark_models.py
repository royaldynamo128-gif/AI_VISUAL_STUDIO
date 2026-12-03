"""Benchmark candidate ComfyUI models on 6 GB VRAM (RTX 3050 Laptop)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.consistency_validator import ConsistencyValidator
from ai_visual_studio.prompt_engine import PromptEngine
from ai_visual_studio.scene_generator import inject_workflow_params


def _gpu_vram_mb() -> dict[str, int]:
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.used,memory.free,memory.total", "--format=csv,noheader,nounits"],
        text=True,
    ).strip()
    used, free, total = [int(x.strip()) for x in out.split(",")]
    return {"used_mb": used, "free_mb": free, "total_mb": total}


def main() -> None:
    studio = StudioConfig()
    client = ComfyClient(studio)
    client.ensure_server()

    mem = CharacterMemory(studio)
    pe = PromptEngine(mem)
    validator = ConsistencyValidator(studio, ledger_path=studio.models_dir / "benchmark_ledger.json")

    chen_ref = studio.root / "characters/main_character_001/master_origin.png"
    uploaded_ref = client.upload_image(chen_ref, subfolder="bench_refs")

    test_scene = {
        "scene_id": "benchmark_chen_ge_toilet",
        "scene_index": 1,
        "characters": ["main_character_001"],
        "character_expressions": {"main_character_001": "serious"},
        "location": "first_floor_toilet",
        "objects": ["black_phone"],
        "action": "examining_black_phone_by_candlelight",
        "camera": "medium_shot",
        "lighting": "candlelight_mirror_dark",
        "mood": "oppressive_gothic_mystery",
    }
    composed = pe.compose_scene_prompt(test_scene, chapter_num=3)

    bench_dir = studio.models_dir / "benchmarks"
    bench_dir.mkdir(parents=True, exist_ok=True)
    results = []

    candidates = [
        ("flux2_klein_ref", studio.workflows_dir / "flux2_klein_ref.json", [uploaded_ref]),
        ("flux2_klein_t2i", studio.workflows_dir / "flux2_klein_t2i.json", []),
        ("sdxl_ipadapter_scene", studio.workflows_dir / "sdxl_ipadapter_scene.json", [uploaded_ref]),
    ]

    for name, wf_path, refs in candidates:
        client.free_memory()
        template = json.loads(wf_path.read_text(encoding="utf-8"))
        wf = inject_workflow_params(
            template,
            positive_prompt=composed.positive,
            negative_prompt=composed.negative,
            seed=2026,
            width=1024,
            height=576,
            ref_images=refs,
            filename_prefix=f"bench_{name}",
        )
        print(f"Running benchmark: {name}...")
        try:
            gen = client.run_workflow(wf, bench_dir, filename_prefix=f"bench_{name}", workflow_name=name, seed=2026)
            vram = _gpu_vram_mb()
            rep = validator.validate_scene_image(
                gen.output_paths[0],
                scene_id=f"bench_{name}",
                reference_paths=[chen_ref],
                min_clip_sim=0.30,
                check_uniqueness=False,
            )
            results.append(
                {
                    "workflow": name,
                    "success": True,
                    "elapsed_sec": gen.elapsed_sec,
                    "output_image": str(gen.output_paths[0]),
                    "clip_similarity_to_origin": rep.clip_similarity,
                    "mean_luminance": rep.mean_luminance,
                    "contrast_rms": rep.contrast_rms,
                    "vram_after_mb": vram,
                }
            )
        except Exception as exc:
            results.append({"workflow": name, "success": False, "error": str(exc)})

    out_json = studio.models_dir / "model_benchmarks.json"
    out_json.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
