# Chapters 11–20 Visual Assembly Kit (for Antigravity)

**Repo**: `royaldynamo128-gif/AI_VISUAL_STUDIO` · **Branch**: `chapters-11-20-visuals` (PR #1 → `main`)
**Goal**: produce `videos/my_house_of_horrors/chapters_11_20_combined.mp4` — 1920×1080 h264 yuv420p @30fps, AAC 192k stereo, English lower-third subtitles burned in, 2.0s chapter title cards — matching the Chapters 1–10 videos of *My House of Horrors* (Hinglish narration).

## Production status (2026-12-06)

| Piece | Status |
|---|---|
| English sources ch11–20 (`novels/my_house_of_horrors/chapters/english/`) | done, on branch |
| Location overrides (`storyboards/my_house_of_horrors/chapter_0NN_overrides.json`) | done, on branch |
| Storyboards + aligned timelines + ASS subtitles, all 10 chapters (660 shots) | regenerated & verified in-sandbox; deterministically regenerable via `build_storyboard_alignment.py` (see below) |
| Narration MP3s ch11–20 (`deliverables/Novel_Final/Audio/Chapter_NN_Final.mp3`) | done, on branch — **never modify** |
| Scene images (660 × 1920×1080) | **pending** — image-generation API was rate-limited (HTTP 429) at production time. See Step 1 options |
| Per-chapter MP4s + combined MP4 | **pending** — Steps 2–3 |

Verified scene counts (aligned, incl. >11.7s shot splits): ch11 71, ch12 64, ch13 59, ch14 70, ch15 62, ch16 66, ch17 67, ch18 62, ch19 67, ch20 72 — **660 shots total**. Audio durations (ffprobe): 469.79 / 423.71 / 435.15 / 448.50 / 433.42 / 438.28 / 466.50 / 431.10 / 437.26 / 496.25 s.

## Fast start

```bash
git clone https://github.com/royaldynamo128-gif/AI_VISUAL_STUDIO
cd AI_VISUAL_STUDIO
git checkout chapters-11-20-visuals

# prerequisites: python3 (3.10+), ffmpeg+ffprobe, Pillow
# 1) regenerate the big JSONs + subtitles (idempotent, deterministic — verified 660/660):
for nn in 11 12 13 14 15 16 17 18 19 20; do
  python3 scripts/ch11_20/build_storyboard_alignment.py $nn
done
```

Each run rewrites, per chapter:
- `storyboards/my_house_of_horrors/chapter_0NN_storyboard.json`
- `storyboards/my_house_of_horrors/chapter_0NN_aligned.json` ← **the key file**: per-scene `prompt`, `negative_prompt`, `duration_sec`, `camera_motion`, `transition`, `illustration_path`
- `videos/my_house_of_horrors/chapter_0NN_subtitles.ass`

## Step 1 — scene images (660)

Every scene needs a PNG at its `illustration_path` (`generated_images/my_house_of_horrors/chapter_0NN/chapter_0NN_scene_XXX.png`), finalized to the studio canon.

**Option A — generate in your environment (e.g. Antigravity's image tooling).** For each scene in the aligned JSONs use the scene's `prompt` (respect `negative_prompt`), generate at 1344×768, then run the studio finalize step to the 1920×1080 canon:

```bash
# raw 1344x768 -> center-crop 16:9 -> LANCZOS upscale -> luminance calibration (16–42%)
python3 scripts/ch11_20/finalize_image.py <raw.png> generated_images/my_house_of_horrors/chapter_011/chapter_011_scene_001.png
```

**Option B — take pre-generated images from Google Drive** (folder `AI_VISUAL_STUDIO_Ch11_20`, subfolder `images_chapter_0NN/`) if present: copy them into `generated_images/my_house_of_horrors/chapter_0NN/` and skip generation.

**Option C — Z.ai sandbox batch generator** (same service used for ch1–10):

```bash
node scripts/ch11_20/gen_all.mjs            # all 10 chapters, resumable, patient 429 backoff
node scripts/ch11_20/gen_all.mjs --chapters 11 --concurrency 2
```

Style anchors (match chapters 1–10): `deliverables/Novel_Final/Character_References/MASTER_STYLE_ANCHOR_xu_wan.png`, the character master sheets in the same folder, and the 20 reference PNGs in `generated_images/my_house_of_horrors/chapter_001/`. Style is `anime_painterly_v3` — 75–80% anime + 20–25% painterly, dark fantasy; the `prompt` field in each aligned scene already encodes it (composed by the repo's own PromptEngine with location + character consistency).

## Step 2 — per-chapter videos

```bash
python3 scripts/ch11_20/assemble_video.py 11    # -> videos/my_house_of_horrors/chapter_011.mp4 (+ QC report + contact sheet)
```

Ken Burns clips (camera_motion from the aligned scene), concat, ASS subtitle burn-in, unmodified narration MP3 muxed as AAC 192k stereo, QC gates (resolution / audio / mean luminance 14–85% / max shot ≤ 12.0s). Clip caches (`videos/my_house_of_horrors/clips_ch_NNN/`) are git-ignored; delete them after assembly to save disk.

## Step 3 — combined video

```bash
python3 scripts/ch11_20/build_combined.py
```

→ `chapters_11_20_combined.mp4` (+ `.srt`, `_timeline.json`, `_qc.md`). Layout: `[2.0s "Chapter NN" card] + chapter_0NN.mp4` for NN = 11…20. Card text/font are configurable via `CARD_TEXT_TMPL` / `CARD_FONT` env vars (default: "Chapter 11", DejaVu Sans Bold; adjust to match your ch1–10 card design if it differs).

## Fully automated

```bash
python3 scripts/ch11_20/supervise.py   # watches images -> assembles chapters -> builds combined
```

## Hard rules (unchanged)

1. Chapters 1–10 assets are complete and **must not be touched**.
2. Narration MP3s are **never modified** (muxed read-only).
3. No invented audio/text/characters/style — everything derives from the repo's own engines and the English sources.
4. Video spec gates: 1920×1080 @30fps h264 yuv420p, AAC 192k stereo, mean luminance 14–85%, max shot ≤ 12.0s, no unexpected black frames.
