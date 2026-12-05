# AI Visual Studio — Architecture & Operator Guide

## Directory Layout
```text
AI_VISUAL_STUDIO/
├── characters/
│   ├── character_registry.json       # Permanent character memory DB (schema_version 3.0.0)
│   ├── character_registry.yaml       # YAML mirror of character registry
│   ├── universal_expressions/        # Shared male & female expression library + contact boards
│   └── <character_id>/               # Per-character folder (master_origin, master_sheet, views, outfits, character.json/.yaml)
├── reference_assets/
│   ├── style_references/             # Master art style anchor (MASTER_STYLE_ANCHOR_xu_wan.png) & uploaded refs
│   └── samples/                      # Approved style & hand/nail validation samples
├── documentation/                    # Art style guide, prompt library, QC checklist, architecture & usage docs
├── world/
│   └── world_registry.json           # Locations, environments, objects
├── novels/
│   └── <novel_slug>/novel.json       # Multi-novel chapter & audio pointers
├── ComfyUI/                          # Local ComfyUI server (--lowvram)
├── models/                           # Shared diffusion, text encoder, VAE, LoRA, ControlNet weights
├── workflows/                        # Parameterized API-format ComfyUI JSON workflows (flux2_klein_t2i/ref/2ref)
├── storyboards/                      # Extracted & audio-aligned chapter storyboards + ASR caches
├── generated_images/                 # Scene illustrations + generation_ledger.json
├── videos/                           # Rendered 16:9 MP4 chapters, English ASS subtitles, contact sheets, QC reports
├── scripts/
│   ├── generate_character_library.py # Rebuild/update anime_painterly_v3 character turnarounds & master sheets
│   └── run_visual_pipeline.sh        # Top-level automation runner
├── src/ai_visual_studio/             # Core Python package
└── tests/                            # Automated unit tests
```

## Quick Start

### Rebuild or refresh character sheets (`anime_painterly_v3`)
```bash
.venv/bin/python scripts/generate_character_library.py --character-ids main_character_001 supporting_character_001
```
Pass `--force <relative_path>` (e.g., `--force front.png`) to regenerate specific views and automatically rebuild `master_sheet.png`.

### Run full chapter visual pipeline
```bash
./run_visual_pipeline.sh --chapter chapter_001
```

### Run on another novel
1. Add `novels/<slug>/novel.json` pointing to `source_chapters_dir` and `audio_output_dir`.
2. Extract recurring characters:
   `.venv/bin/python -m ai_visual_studio.cli extract-characters --novel <slug>`
3. Generate master reference sheets for the new characters, then run:
   `./run_visual_pipeline.sh --novel <slug> --chapter chapter_001`

### Replace one illustration manually without rebuilding the entire chapter
1. Replace `generated_images/<novel>/chapter_001/chapter_001_scene_007.png` with your updated artwork.
2. Re-render using cached unchanged clips:
   `.venv/bin/python -m ai_visual_studio.cli render --novel <novel> --chapter chapter_001`
   Only the replaced scene clip is re-encoded; all unchanged clips are reused automatically.
