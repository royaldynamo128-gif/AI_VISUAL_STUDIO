"""Scene Illustration Generator with ComfyUI workflow injection & retry validation."""

from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance, ImageStat

from ai_visual_studio.comfy_client import ComfyClient
from ai_visual_studio.config import StudioConfig
from ai_visual_studio.consistency_validator import ConsistencyValidator


def _postprocess_16x9(
    src_path: Path,
    dest_path: Path,
    *,
    target_w: int = 1920,
    target_h: int = 1080,
    min_lum: float = 16.0,
    max_lum: float = 42.0,
) -> Path:
    """Normalize aspect ratio to 16:9, upscale cleanly to 1920x1080, and calibrate dark-fantasy luminance."""
    with Image.open(src_path) as raw:
        im = raw.convert("RGB")
        w, h = im.size
        target_ratio = target_w / float(target_h)
        cur_ratio = w / float(h)
        if abs(cur_ratio - target_ratio) > 0.03:
            if cur_ratio > target_ratio:
                nw = int(round(h * target_ratio))
                left = (w - nw) // 2
                im = im.crop((left, 0, left + nw, h))
            else:
                nh = int(round(w / target_ratio))
                top = (h - nh) // 2
                im = im.crop((0, top, w, top + nh))

        if im.size != (target_w, target_h):
            im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)

        r, g, b = ImageStat.Stat(im).mean[:3]
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0 * 100.0
        if lum < min_lum:
            factor = min(1.85, (min_lum + 2.0) / max(lum, 5.0))
            im = ImageEnhance.Brightness(im).enhance(factor)
        elif lum > max_lum:
            factor = max(0.65, (max_lum - 4.0) / lum)
            im = ImageEnhance.Brightness(im).enhance(factor)

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest_path, format="PNG")
    return dest_path


def inject_workflow_params(
    template: dict[str, Any],
    *,
    positive_prompt: str,
    negative_prompt: str,
    seed: int,
    width: int,
    height: int,
    ref_images: list[str],
    filename_prefix: str = "scene",
) -> dict[str, Any]:
    """Inject runtime parameters into tagged or standard ComfyUI API-format workflows."""
    wf = copy.deepcopy(template)
    meta = wf.pop("_studio_bindings", None)

    if isinstance(meta, dict):
        if "positive_node" in meta:
            nid, fld = meta["positive_node"]
            wf[nid]["inputs"][fld] = positive_prompt
        if "negative_node" in meta and negative_prompt:
            nid, fld = meta["negative_node"]
            wf[nid]["inputs"][fld] = negative_prompt
        if "seed_node" in meta:
            nid, fld = meta["seed_node"]
            wf[nid]["inputs"][fld] = seed
        if "size_nodes" in meta:
            for nid, wf_key, hf_key in meta["size_nodes"]:
                wf[nid]["inputs"][wf_key] = width
                wf[nid]["inputs"][hf_key] = height
        if "prefix_node" in meta:
            nid, fld = meta["prefix_node"]
            wf[nid]["inputs"][fld] = filename_prefix
        if "ref_image_nodes" in meta and ref_images:
            for idx, (nid, fld) in enumerate(meta["ref_image_nodes"]):
                chosen = ref_images[idx] if idx < len(ref_images) else ref_images[0]
                wf[nid]["inputs"][fld] = chosen
        return wf

    # Generic fallback binding by node class_type
    ref_idx = 0
    for _nid, node in wf.items():
        ctype = node.get("class_type", "")
        inputs = node.get("inputs", {})
        if ctype == "CLIPTextEncode":
            t = str(inputs.get("text", "")).lower()
            if "negative" in t or "childish" in t or "bad" in t:
                inputs["text"] = negative_prompt
            else:
                inputs["text"] = positive_prompt
        elif ctype in {"RandomNoise", "KSampler", "KSamplerAdvanced"}:
            if "noise_seed" in inputs:
                inputs["noise_seed"] = seed
            elif "seed" in inputs:
                inputs["seed"] = seed
        elif ctype in {"EmptyFlux2LatentImage", "EmptyLatentImage", "EmptySD3LatentImage"}:
            inputs["width"] = width
            inputs["height"] = height
        elif ctype == "LoadImage" and ref_images:
            inputs["image"] = ref_images[min(ref_idx, len(ref_images) - 1)]
            ref_idx += 1
        elif ctype == "SaveImage":
            inputs["filename_prefix"] = filename_prefix
    return wf


class SceneGenerator:
    """Generates and validates scene illustrations using local ComfyUI workflows."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()
        self.client = ComfyClient(self.studio)
        self.validator = ConsistencyValidator(self.studio)

    def generate_single_scene(
        self,
        scene: dict[str, Any],
        *,
        workflow_path: Path,
        output_path: Path,
        gen_width: int = 1024,
        gen_height: int = 576,
        max_retries: int = 3,
        base_seed: int = 1000,
    ) -> dict[str, Any]:
        import json

        ref_rel_paths = [Path(r) for r in scene.get("references", [])]
        abs_refs = [p if p.is_absolute() else (self.studio.root / p) for p in ref_rel_paths]
        existing_refs = [p for p in abs_refs if p.exists()]

        effective_wf = workflow_path
        if workflow_path.name in {"flux2_klein_ref.json", "flux2_klein_2ref.json", "flux2_klein_t2i.json"}:
            if len(existing_refs) >= 2 and (self.studio.workflows_dir / "flux2_klein_2ref.json").exists():
                effective_wf = self.studio.workflows_dir / "flux2_klein_2ref.json"
            elif len(existing_refs) == 1 and (self.studio.workflows_dir / "flux2_klein_ref.json").exists():
                effective_wf = self.studio.workflows_dir / "flux2_klein_ref.json"
            elif not existing_refs and (self.studio.workflows_dir / "flux2_klein_t2i.json").exists():
                effective_wf = self.studio.workflows_dir / "flux2_klein_t2i.json"

        template = json.loads(effective_wf.read_text(encoding="utf-8"))

        self.client.ensure_server()
        uploaded_refs: list[str] = []
        for rp in existing_refs[:2]:
            uploaded_refs.append(self.client.upload_image(rp, subfolder="studio_refs"))

        tmp_dir = output_path.parent / "_raw"
        tmp_dir.mkdir(parents=True, exist_ok=True)

        best_report = None
        last_err = ""
        for attempt in range(max_retries):
            seed = base_seed + scene.get("scene_index", 1) * 37 + attempt * 997
            prompt = scene["prompt"]
            if attempt > 0:
                prompt = f"{prompt} Emphasize sharp dark-fantasy anime character clarity and dramatic chiaroscuro lighting."

            wf = inject_workflow_params(
                template,
                positive_prompt=prompt,
                negative_prompt=scene.get("negative_prompt", ""),
                seed=seed,
                width=gen_width,
                height=gen_height,
                ref_images=uploaded_refs,
                filename_prefix=f"{scene['scene_id']}_try{attempt}",
            )
            try:
                res = self.client.run_workflow(
                    wf,
                    tmp_dir,
                    filename_prefix=f"{scene['scene_id']}_try{attempt}",
                    workflow_name=effective_wf.stem,
                    seed=seed,
                )
                raw_img = res.output_paths[0]
                _postprocess_16x9(
                    raw_img,
                    output_path,
                    target_w=self.studio.target_width,
                    target_h=self.studio.target_height,
                )
                report = self.validator.validate_scene_image(
                    output_path,
                    scene_id=scene["scene_id"],
                    reference_paths=existing_refs,
                    min_clip_sim=0.38,
                )
                self.validator.record_generation(
                    report,
                    prompt=prompt,
                    negative_prompt=scene.get("negative_prompt", ""),
                    model_name=effective_wf.stem,
                    seed=seed,
                    references=[str(p) for p in existing_refs],
                    elapsed_sec=res.elapsed_sec,
                )
                best_report = report
                if report.passed:
                    scene["status"] = "accepted"
                    scene["seed"] = seed
                    scene["workflow"] = effective_wf.name
                    return {"accepted": True, "report": report}
                last_err = "; ".join(report.rejection_reasons)
            except Exception as exc:
                last_err = str(exc)
                time.sleep(1.0)

        scene["status"] = "needs_review" if best_report else "failed"
        scene["validation_error"] = last_err
        return {"accepted": False, "report": best_report, "error": last_err}

    def generate_chapter_scenes(
        self,
        aligned_storyboard: dict[str, Any],
        *,
        workflow_path: Path,
        max_scenes: int | None = None,
        max_retries: int = 3,
        skip_existing: bool = True,
    ) -> dict[str, Any]:
        scenes = aligned_storyboard.get("scenes", [])
        if max_scenes is not None:
            scenes = scenes[:max_scenes]

        passed_count = 0
        failed_count = 0
        for sc in scenes:
            out_rel = Path(sc["illustration_path"])
            out_abs = out_rel if out_rel.is_absolute() else (self.studio.root / out_rel)
            if skip_existing and out_abs.exists() and sc.get("status") == "accepted":
                passed_count += 1
                continue
            outcome = self.generate_single_scene(
                sc,
                workflow_path=workflow_path,
                output_path=out_abs,
                max_retries=max_retries,
            )
            if outcome["accepted"]:
                passed_count += 1
            else:
                failed_count += 1
        return {"processed": len(scenes), "accepted": passed_count, "flagged": failed_count}
