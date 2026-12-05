# Chapter 1 Validation Report — *My House of Horrors: Dying House of Horrors*

**Production Directory:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/chapter_01_final/`  
**Completion Date:** 2026-12-04  

---

## 1. Original Assets Preserved (Untouched)

All legacy/existing audio and video files were left untouched on disk:
- `/home/rai/output/My_House_of_Horrors_Hinglish/Chapter_01.mp3` (Dec 3 14:47, `913.53s`) — preserved untouched.
- `/home/rai/Projects/audiobook-engine/audiobook_engine/output/my_house_of_horrors/Chapter_01.mp3` (Dec 3 14:47, `913.53s`) — preserved untouched.
- `/home/rai/Projects/my-house-of-horrors-hinglish/output_v2/Chapter_01.mp3` (Dec 3 12:21, `914.96s`) — preserved untouched.
- `/home/rai/Projects/AI_VISUAL_STUDIO/videos/my_house_of_horrors/chapter_001.mp4` (Dec 3 18:22, `126.00s` partial sample) — preserved untouched.

---

## 2. Narration Audit, Global Fixes & Chapter 1 Audio Regeneration

### Why Existing Chapter 1 Audio Was Regenerated
- Cache-signature and metadata inspection confirmed existing `Chapter_01.mp3` (`913.53s`, `4ba33535a22314e3520687f8`) predated the Dec 3 15:34–15:44 `audiobook-engine` updates in `/home/rai/Projects/audiobook-engine/audiobook_engine/voice_profiles/narrator_default.json` and `narration_policy.json` (`concise_mode=true`, `pitch=-0.7` semitones via librubberband DSP, `speed=1.06`, tightened paragraph/sentence/internal pause scales).
- **Voice Clarified:** Confirmed via user clarification that `narrator_default.json`'s male baritone (`"male, middle-aged, very low pitch"`, `pitch=-0.7`, `speed=1.06`) is the active project profile.

### Permanent Global Pronunciation Updates Applied
- Removed stale unverified Chapter 1 override artifacts (`"jeete-ji": "जीट जी"`, `"unlock hone waale scenarios": "अनलॉक होन वैऐल सिनारियोज़"`) from `audiobook_engine/projects/my_house_of_horrors/pronunciation_overrides.json` and `vocabulary.json`.
- Recorded reusable global lexicon & context rules in `audiobook-engine` (`hone` -> `होने`, `waale` -> `वाले`, `jeete` -> `जीते`, `jeete-ji` -> `जीते जी`, `baant-te` -> `बाँटते`, `ajeeb-o-gareeb` -> `अजीब ओ ग़रीब`, plus 4 global `door` context disambiguation rules distinguishing English `"door"` [`डोर`] from Hindi `"door"`/`"far"` [`दूर`]).
- Verified `AudiobookEngine().run_regressions()`: **`total=18, passed=18, failed=0`**.
- Verified Chapter 1 pronunciation script: `82/82` blocks, `leftover_ascii_count=0`, `word_ratio=0.994` (`2639 -> 2623` words across `concise_mode=true`), zero stale corrupted forms in `tts_script_ch01.txt`.

### Regenerated Audio QA & Acoustic Comparison (`Chapter_01_Final_Audio.mp3`)
- **Build Result:** `105` chunks (`787.09s` / `13.12 min`), `44100 Hz` stereo, `256 kbps` MP3, `mean_db=-18.9`, `peak_db=-4.5`.
- **QA Gate (`audio_work/qa_report.json`):** `passed=True` (`script_ok=True`, `acoustic_ok=True`, `asr_checked=True`, `mp3_ok=True`).
- **Whisper Hindi ASR Check (`30` chunks):** `avg_hi_similarity=0.939`, `error_count=0`, `review_count=3` (all 3 inspected: benign ASR cross-language rendering of `"haunted"`, `"props"`, and echo-word `"भूत वूत"` -> `"भूत-भूत"`).
- **Old (`913.53s`) vs New (`787.09s`) Measured Comparison:**
  - Total duration reduced by **`126.44s` (`13.8%`)** without cutting any story event.
  - Sample voiced median F0 lowered from `134.23 Hz` (IQR `122.62–150.61 Hz`) to **`130.11 Hz`** (IQR `118.89–145.46 Hz`, `-0.54` semitones; `apply_pitch_shift` synthetic verification on `200 Hz` confirmed exact length-preserving shift at `-0.7` semitones).
  - Pauses `>= 80ms` dropped from `388` (`median=0.368s`, `p90=0.672s`, `max=1.072s`, `8` pauses `> 1.0s`, speech ratio `0.832`) to **`288`** (`median=0.200s`, `p90=0.400s`, `max=0.624s`, **`0` pauses `> 1.0s`**, speech ratio **`0.911`**).

---

## 3. Character Consistency & Art Direction Verification

- **Master Sheet (`Character_Master_Sheet.md`):** Documented stable character IDs, faces, hair, eyes, skin tones, proportions, hand anatomy specs, outfits, and approved reference plates for `main_character_001` (Chen Ge), `supporting_character_001` (Xu Wan in `zombie_nurse`, locking her approved backpack-girl likeness from `MASTER_STYLE_ANCHOR_xu_wan.png`), `supporting_character_004` (Uncle Xu in `park_manager_uniform`), `supporting_character_005` (Tao Ming), `supporting_character_006` (Xiao Wei), and Chapter 1 world props/locations.
- **Tooling Check:** Connected `canva_canva` MCP returned `not signed in to MCP server canva_canva with the current account`; all 108 scene illustrations were generated locally via `FLUX.2-klein-4B-GGUF` (`127.0.0.1:8188`, `steps=4`) in `anime_painterly_v3` aesthetic with integrated scene lighting, perspectives, and environment shadows.
- **AI Studio Unit Tests:** `pytest /home/rai/Projects/AI_VISUAL_STUDIO/tests -v` passed (**`7 passed in 1.07s`**).

---

## 4. Storyboard, Visual QC & Iterative Refinement

- **Storyboard & Subtitles (`Chapter_01_Storyboard.md`, `Chapter_01_Aligned.json`, `Chapter_01_Subtitles.srt/.ass`):**
  - `108` sequential visual scenes spanning `0.000s – 787.086s`, covering all `82/82` narrative blocks with zero black gaps (`min_dur=2.165s`, `max_dur=11.482s <= 12.0s`, `avg_dur=7.29s`).
  - Diverse camera direction (`wide_cinematic_shot`, `medium_shot`, `medium_closeup`, `over_shoulder_shot`, `low_angle_shot`, `high_angle_shot`, `side_profile_shot`, `dutch_angle_shot`, `pov_insert_shot`); zero consecutive duplicate frames or repeated camera/visual descriptions.
  - Corrected continuity flaws found in the legacy sample: Uncle Xu (`supporting_character_004`) appears strictly during his scene (`blocks 24–33`, scenes `033–047`), and Xu Wan (`supporting_character_001`) wears her distressed bloodstained `zombie_nurse` dress across all 11 of her scenes.
  - `144` non-overlapping lower-third English subtitle cues (`max_chars_per_line <= 52`, `short_cues_lt_1s=0`, `overlaps=0`).
- **Two-Stage Visual Contact-Sheet Inspection:**
  1. Inspected representative test scene `scene_012.png` (`clip=0.5853`, `lum=29.53%`) before launching the full 107-scene pass (`accepted=108, flagged=0`).
  2. Manually inspected all 6 contact sheets (`sheet_01`–`sheet_06`), caught 27 defective frames (duplicate characters on `009`/`015`/`090`, 3-person framing on `037`, archway signage artifacts on `036`, comic panel splits on `043`/`046`/`047`/`056`/`060`/`064`/`066`, location prompt bleed on `097`/`098`/`100`/`102`, near-duplicate framing on `054`, and unwanted human face traits triggered by shared style prompts on environment/object scenes `031`/`055`/`057`/`058`/`076`/`081`/`094`/`105`/`106`/`107`), separated environment prompts from character face tokens, rebuilt cleanly, and regenerated all 27 scenes (`accepted=27, flagged=0`).
  3. Re-inspected all 6 updated sheets and full-res `scene_037.png` / `scene_047.png`; caught and fixed a dual-reference left/right swap between Uncle Xu and Chen Ge on `037` and `047` by reordering `[supporting_character_004, main_character_001]`, then re-verified both full-resolution PNGs cleanly.

---

## 5. Final Video Production & End-to-End Validation (`Chapter_01_Final.mp4`)

- **Video Encoding (`h264_nvenc`, 108 Ken Burns clips + burned lower-third ASS):**
  - Container/Duration: `96.79 MB`, **`787.086s`** (`0.000s` difference vs `Chapter_01_Final_Audio.mp3`).
  - Video Stream: `h264` (`High`), **`1920×1080`**, `30/1 fps`, `yuv420p`, `838.3 kbps`.
  - Audio Stream: `aac`, `44100 Hz`, `2ch` stereo, `184.6 kbps`, `mean_volume=-19.0 dB`, `max_volume=-4.4 dB` (no clipping).
- **Automated QC & Frame Checks:**
  - `video_qc/Chapter_01_Video_QC.md`: **`PASS`** (`resolution=1920x1080`, `audio_stream=aac 2ch`, `mean_luminance=25.29% (min 18.51%)`, `max_shot_duration=11.48s`).
  - `ffmpeg blackdetect=d=0.4:pix_th=0.05`: **`0` black gap segments**.
  - Sampled extracted frames (`70s`, `248s`, `784s`) and the 10-frame video contact sheet (`video_qc/Chapter_01_Video_Contact_Sheet.jpg`) visually inspected and verified for crisp subtitles, sharp linework, and continuous playback from start to finish.

---

## 6. Deliverable Index

1. `Chapter_01_Final.mp4` — Finished 1080p 30fps YouTube-ready explanation video with Ken Burns motion, burned English subtitles, and synchronized Hinglish narration.
2. `Chapter_01_Final_Audio.mp3` — Newly synthesized Chapter 1 narration (`787.09s`, `narrator_default.json`).
3. `Chapter_01_Subtitles.srt` (+ `Chapter_01_Subtitles.ass`) — Timed English subtitles (`144` cues).
4. `Chapter_01_Storyboard.md` (+ `Chapter_01_Aligned.json`) — Complete 108-scene storyboard with timestamps, cast, environments, camera angles/motions, and visual action.
5. `Character_Master_Sheet.md` — Internal visual reference guide with stable IDs and Chapter 1 outfit continuity rules.
6. `scenes/` — `scene_001.png` through `scene_108.png` + `generation_ledger.json`.
7. `Chapter_01_Validation_Report.md` — This validation report (`audio_work/` and `video_qc/` preserved alongside for auditability).
