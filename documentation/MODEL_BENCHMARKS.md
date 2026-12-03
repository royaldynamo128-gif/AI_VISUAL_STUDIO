# Phase 6 Model Benchmarks — RTX 3050 Laptop (6 GB VRAM)

All benchmarks were executed live on the local workstation (`NVIDIA GeForce RTX 3050 6GB Laptop GPU`, 6144 MiB VRAM, Arch Linux, CUDA 13.4, ComfyUI `--lowvram --disable-smart-memory`) using the identical dark-fantasy horror scene (`benchmark_chen_ge_toilet` in `first_floor_toilet` with `black_phone`, anchored to `characters/main_character_001/master_origin.png`, `1024x576` output).

## Measured Quantitative & Visual Results

| Candidate Workflow | Models / Precision | Status | Elapsed (s) | Post-Free VRAM (Used / Free) | CLIP Sim vs Origin | Mean Lum (%) | Contrast RMS | Visual & Prompt Assessment |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **`flux2_klein_ref` (Selected Primary)** | `FLUX.2-klein-4B-Q4_K_M.gguf` + `Qwen3-4B-Q4_K_M.gguf` + `flux2-vae.safetensors` + `ReferenceLatent` | **PASS** | **27.54s** *(~19s warm)* | **898 / 4951 MiB** | 0.6042 | 17.32% | 45.04 | Sharp mature anime linework; obeys bathroom, cracked mirror, candle, and black smartphone doorway-app details accurately while preserving Chen Ge's jacket, tousled hair, and face without studio background bleed. |
| **`flux2_klein_t2i` (Zero-Ref & World Primary)** | Same FLUX.2-klein-4B stack without `ReferenceLatent` | **PASS** | **20.17s** | **898 / 4951 MiB** | 0.6068 | 15.65% | 42.76 | Fast, faithful dark-fantasy environment/object generation for 0-character establishing shots and `world/` location plates. |
| **`flux2_klein_2ref` (Two-Character Action)** | Same FLUX.2-klein-4B stack chained `ReferenceLatent` × 2 | **PASS** | ~28s | ~900 / 4950 MiB | 0.50+ (dual) | ~18% | ~45 | Preserves two distinct character identities simultaneously in one 16:9 composition. |
| **`sdxl_ipadapter_scene` (Fallback Only)** | `animagine-xl-4.0-opt.safetensors` + `ip-adapter-plus_sdxl_vit-h.safetensors` (`weight=0.65`) + `CLIP-ViT-H` | Visual Fail for Scenes | 37.90s | 1737 / 4112 MiB | 0.7691 *(misleading)* | 36.22% | 31.42 | High CLIP similarity occurred only because IP-Adapter Plus overwhelmed the scene prompt—retaining the grey standing studio backdrop, cutting off the top of the character's head, and failing to render the bathroom/candle/phone scene. Also ~38% slower and ~2x post-free VRAM. Kept as optional SDXL workflow (requires danbooru tag prompts + lower weight `~0.35` or ControlNet Union). |
| `z_image_turbo` | `leejet/z_image_turbo-Q4_K.gguf` | **FAIL** | — | — | — | — | — | `UnetLoaderGGUF` failed at load time with `NextDiT x_pad_token` tensor shape mismatch (`[3840]` vs `[1, 3840]`). Uninstalled broken GGUF weight. |
| Qwen-Image-Edit (20B) | `Qwen2.5-VL-7B` text encoder alone >16.5 GB | Skipped (VRAM/RAM) | — | — | — | — | — | Impractical for responsive local batch generation on 6 GB VRAM / 23 GB host RAM. |

## Production Architecture Decision

1. **Primary Scene & Character Turnaround Engine**: `FLUX.2-klein-4B-GGUF` (`Q4_K_M`) with `ReferenceLatent` (`flux2_klein_ref.json` / `flux2_klein_2ref.json` / `flux2_klein_t2i.json`), achieving ~13–28s/frame safely within 6 GB VRAM.
2. **Framing-Matched Multi-Reference Discipline**:
   - Full-body & 16:9 narrative scenes anchor on `master_origin.png` or `front.png`.
   - Tight portraits and all 8 facial expressions anchor on `face/front.png` (collarbone crop) with explicit iris-color and hair-style locks.
   - Multi-character scenes supply up to 2 character references cleanly (`character_memory.py` caps `max_refs_per_character=1` in multi-character prompts).
3. **LoRA Status**: Deferred cloud SDXL/FLUX LoRA training because single- and dual-character `ReferenceLatent` identity retention + CLIP consistency gate passed pilot validation (`12/12` generated scenes accepted) with zero per-character training overhead; LoRA hooks (`LoraLoaderModelOnly`) can be attached seamlessly in `ComfyUI/workflows/` if future multi-dozen-chapter scaling warrants dedicated weights.
