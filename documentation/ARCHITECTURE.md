# AI Visual Studio — System Architecture & Workflow Documentation

## 1. End-to-End Pipeline Architecture

1. **Multi-Novel Configuration (`src/ai_visual_studio/config.py`, `novels/<slug>/novel.json`)**
   - `StudioConfig` resolves workspace paths (`characters/`, `world/`, `novels/`, `models/`, `workflows/`, `storyboards/`, `generated_images/`, `videos/`), ComfyUI endpoints (`127.0.0.1:8188`), and strict visual/video thresholds (`1920x1080`, `30 fps`, `max_shot_sec = 12.0`, luminance `[14.0%, 85.0%]`, minimum contrast RMS `18.0`).
   - `NovelConfig.load(novel_slug)` points to existing source chapters, Hinglish/TTS scripts, `work`/`work_v2` synthesis manifests, completed narration MP3 directories, and optional ASR Python environment without touching or overwriting source narration audio.

2. **Permanent Character & World Memory (`character_memory.py`, `character_extractor.py`, `world/world_registry.json`)**
   - `CharacterMemory` loads `characters/character_registry.json` and per-character `character.json` records with permanent character IDs (`main_character_001`, `supporting_character_001`..), appearance metadata, chapter-dependent outfit versions, and reference plate paths (`master_origin.png`, `master_sheet.png`, `front.png`, `face/`, `expressions/`, `outfits/`).
   - `resolve_scene_references()` automatically retrieves the matching character/outfit reference plates while capping per-character references cleanly for multi-character `ReferenceLatent` workflows.
   - `extract_character_candidates()` / `onboard_novel_characters()` scans new novels' chapter texts for recurring proper-noun characters and physical descriptors.

3. **Prompt Engineering & Storyboard Generation (`prompt_engine.py`, `storyboard_engine.py`)**
   - `StoryboardEngine` segments chapters into visual beats (`max_words=22`), infers active characters, canonical locations, objects, actions, camera shots, mood, and lighting, and detects outfit continuity transitions by chapter range.
   - `PromptEngine` expands every character ID into full physical + outfit + expression descriptors (`DARK_FANTASY_ANIME_POSITIVE` style bible), injects anti-duplication guards on single-character scenes, forbids stray background signage, and pairs matching negative prompts (`NEGATIVE_PROMPT_DEFAULT`).

4. **Local ComfyUI Execution & Identity Gate (`comfy_client.py`, `scene_generator.py`, `consistency_validator.py`)**
   - `ComfyClient` auto-starts `ComfyUI/main.py` (`--listen 127.0.0.1 --port 8188 --lowvram --disable-smart-memory`) and bypasses local shell `HTTP_PROXY`/`HTTPS_PROXY` variables cleanly for localhost HTTP/WebSocket API calls.
   - `SceneGenerator` routes workflows automatically (`flux2_klein_t2i.json` for 0 references, `flux2_klein_ref.json` for 1 reference, `flux2_klein_2ref.json` for 2+ references) and retries failed seeds automatically up to `max_retries`.
   - `ConsistencyValidator` scores every frame for resolution/corruption, mean luminance (`14%–85%`), RMS contrast, dHash uniqueness against recent scenes, and CPU OpenCLIP (`ViT-B-32`) cosine similarity against character references, recording provenance in `generated_images/generation_ledger.json`.

5. **Narration Synchronization & Video Assembly (`audio_aligner.py`, `video_assembler.py`)**
   - `AudioAligner` aligns storyboard beats against exact TTS chunk manifests (`work`/`work_v2` + pause schedule) or Whisper timestamps, infers exact duration ratios matching `ffprobe` MP3 length, enforces the `<= 12.0s` shot ceiling via automatic sub-beat camera splits, and writes English-only lower-third `.ass` subtitles (`Alignment: 2`, max 2 lines, `MarginV`).
   - `VideoAssembler` renders subtle Ken Burns camera motions into `h264_nvenc` MP4 clips with per-clip `.cache.json` SHA hashes (`image_sha16`, duration, motion, crossfade, geometry) so manual single-image edits re-encode only the changed clip, burns `.ass` subtitles, muxes unmodified original narration audio (AAC 192k stereo), generates a multi-frame QC contact sheet, and writes a Markdown QC report.

## 2. Optional Canva MCP Setup Note

Canva's hosted MCP (`https://mcp.canva.com/mcp`) was not configured in this CLI environment (`<mcp_servers>` had no `canva` server at runtime). To enable Canva MCP in future interactive sessions:
1. Register the remote Canva MCP server in `~/.gemini/antigravity/mcp_config.json` (using `https://mcp.canva.com/mcp` with Canva OAuth client authentication) and restart the CLI session.
2. Save approved Canva origin plates as `characters/<character_id>/master_origin.png`, then run `.venv/bin/python scripts/generate_character_library.py --character-ids <id>` to generate all local turnarounds, face views, expressions, and `master_sheet.png`.
