# Chapters 11-20 Visual Production — Progress & Resume Protocol

Branch: `chapters-11-20-visuals` (base: `main` @ 3376a00)
Novel: *My House of Horrors* (my_house_of_horrors), style `anime_painterly_v3` (75-80% anime + 20-25% painterly)
Hard rules: Chapters 1-10 assets untouched; narration MP3s NEVER modified; no invented audio/text/characters/style.

## Completed (committed on branch)

| Commit | Content |
|---|---|
| 6ee75df | English sources ch11-12 + location overrides |
| 4367de5 | Pipeline scripts 1/3 (storyboard adapter, image generator, finalize) |
| 42e4a92..f2a7500 | English sources ch13-17 + overrides |
| f59ce68 | MCP push probe removed |
| 645f279 | English sources ch18-20 + location overrides for ALL chapters (incl. default_location fallback) |
| 73313c8 | Override-aware storyboard adapter + Ping An world locations (ping_an_apartments, western_countryside_road, ping_an_third_floor) |

- English source chapters 11-20: `novels/my_house_of_horrors/chapters/english/chapter_NN.txt`
  (1-to-1 paragraph structure with the TTS chunk manifests — verified for all 10 chapters).
- Scene location overrides: `storyboards/my_house_of_horrors/chapter_0NN_overrides.json`
  (0-based scene index → location id, plus `default_location` fallback).
- World registry extended with 3 new canonical locations for the Ping An arc.

## Completed (local working state, regenerable)

- Storyboards + aligned timelines + English lower-third ASS subtitles for ALL chapters 11-20:
  `storyboards/my_house_of_horrors/chapter_0NN_storyboard.json`, `chapter_0NN_aligned.json`,
  `videos/my_house_of_horrors/chapter_0NN_subtitles.ass`
- Scene counts (storyboard → aligned incl. >11.7s shot splits):
  ch11 52→71, ch12 47→64, ch13 48→59, ch14 50→70, ch15 48→62, ch16 49→66,
  ch17 52→67, ch18 48→62, ch19 49→67, ch20 55→72 (total 660 shots)
- Audio durations (ffprobe): 469.79 / 423.71 / 435.15 / 448.50 / 433.42 / 438.28 / 466.50 / 431.10 / 437.26 / 496.25 s.

## Blocked / In Progress

- Image generation API is rate-limited (HTTP 429, continuous 07:40 UTC through the 2026-12-06 later
  session — 4h+ outage; every endpoint rejected). All 660 scene images still pending.
- Per-chapter MP4s and the combined MP4 pending on those images.

## Session log — 2026-12-06 (later session)

- Sandbox was recycled (local repo copy lost). Re-cloned from GitHub; branch intact up to cd0ce99.
- Fixed a committed syntax typo in `build_storyboard_alignment.py` line 130 (stray `'` in the
  aligned-summary f-string) — regeneration now runs clean on Python 3.12.
- Regenerated and re-verified ALL storyboards + aligned timelines + ASS subtitles for ch11-20 via the
  repo's own engines: scene counts match the recorded values exactly (660/660; per-chapter 71/64/59/
  70/62/66/67/62/67/72; durations match ffprobe to 0.01s). Deterministic — regenerable any time.
- Added `gen_all.mjs` (resumable batch image generator, patient 429 backoff), `build_combined.py`
  (2.0s title cards + combined SRT + timeline JSON + blackdetect QC), `supervise.py` (auto-assemble),
  `ANTIGRAVITY_ASSEMBLY.md` (root-level assembly kit instructions for the user's agent).
- `assemble_video.py`: added ASS path fallback (aligned JSONs embed sandbox-absolute paths).
- Kit pushed to the branch; bulky regenerated JSONs + subtitles delivered via Google Drive
  (folder `AI_VISUAL_STUDIO_Ch11_20`) — they are too large for MCP tool-call transport and are
  regenerable deterministically anyway.

## Resume Protocol

1. `python3 scripts/ch11_20/build_storyboard_alignment.py <NN>` — regenerate storyboard/alignment/subtitles (idempotent).
2. Pre-flight: generate images for chapter_011_scene_001/002/003 with
   `node scripts/ch11_20/gen_image.mjs --out <raw>.png --prompt-file /tmp/<sid>_prompt.txt`
   then `python3 scripts/ch11_20/finalize_image.py <raw>.png <final>.png`.
   Compare style vs chapter_001 references + MASTER_STYLE_ANCHOR_xu_wan.png before mass production.
3. Per chapter NN in 11→20:
   a. Generate all scene images (prompt from aligned JSON `prompt` field; 1344x768 → finalize 1920x1080).
   b. `python3 scripts/ch11_20/assemble_video.py NN` — Ken Burns clips + concat + ASS burn + audio mux + QC.
   c. Commit per chapter: images (LFS if oversized), storyboard/aligned/subtitles, QC report. MP4s stay local (gitignored).
4. Combined video: concat 10 chapter MP4s with 2.0s chapter title cards (ch1-10 combined-video convention).
5. Video spec gates: 1920x1080@30fps h264 yuv420p, AAC 192k stereo, mean luminance 14-85%, max shot <= 12.0s, no black hits.
