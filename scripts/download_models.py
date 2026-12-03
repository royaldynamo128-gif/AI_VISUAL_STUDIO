"""Download quantized ComfyUI models into AI_VISUAL_STUDIO/models/ for 6 GB VRAM."""

from __future__ import annotations

import argparse
from pathlib import Path
from huggingface_hub import hf_hub_download

MODELS_DIR = Path("/home/rai/Projects/AI_VISUAL_STUDIO/models")

MODEL_PACKS = {
    "flux2_klein": [
        ("unsloth/FLUX.2-klein-4B-GGUF", "flux-2-klein-4b-Q4_K_M.gguf", "diffusion_models/flux-2-klein-4b-Q4_K_M.gguf"),
        ("unsloth/Qwen3-4B-GGUF", "Qwen3-4B-Q4_K_M.gguf", "text_encoders/Qwen3-4B-Q4_K_M.gguf"),
        ("Comfy-Org/flux2-klein", "split_files/vae/flux2-vae.safetensors", "vae/flux2-vae.safetensors"),
    ],
    "flux2_klein_fp4_te": [
        ("Comfy-Org/flux2-klein", "split_files/text_encoders/qwen_3_4b_fp4_flux2.safetensors", "text_encoders/qwen_3_4b_fp4_flux2.safetensors"),
    ],
    "z_image_turbo": [
        ("leejet/Z-Image-Turbo-GGUF", "z_image_turbo-Q4_K.gguf", "diffusion_models/z_image_turbo-Q4_K.gguf"),
        ("Comfy-Org/z_image_turbo", "split_files/vae/ae.safetensors", "vae/ae.safetensors"),
    ],
    "sdxl_anime_ipadapter": [
        ("cagliostrolab/animagine-xl-4.0", "animagine-xl-4.0-opt.safetensors", "checkpoints/animagine-xl-4.0-opt.safetensors"),
        ("h94/IP-Adapter", "sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors", "ipadapter/ip-adapter-plus_sdxl_vit-h.safetensors"),
        ("h94/IP-Adapter", "models/image_encoder/model.safetensors", "clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors"),
        ("xinsir/controlnet-union-sdxl-1.0", "diffusion_pytorch_model_promax.safetensors", "controlnet/controlnet-union-sdxl-1.0-promax.safetensors"),
    ],
}


def download_pack(pack_name: str) -> None:
    specs = MODEL_PACKS[pack_name]
    for repo_id, filename, rel_dest in specs:
        dest = MODELS_DIR / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"[SKIP] Already exists: {dest} ({dest.stat().st_size / 1e9:.2f} GB)")
            continue
        print(f"[GET ] {repo_id}/{filename} -> {dest}")
        cached = hf_hub_download(repo_id=repo_id, filename=filename)
        # Symlink or copy? Create relative/hard link or symlink inside models/
        if dest.exists() or dest.is_symlink():
            dest.unlink()
        dest.symlink_to(Path(cached).resolve())
        print(f"[OK  ] Linked {dest} -> {cached}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packs", nargs="+", choices=list(MODEL_PACKS.keys()), required=True)
    args = parser.parse_args()
    for p in args.packs:
        download_pack(p)


if __name__ == "__main__":
    main()
