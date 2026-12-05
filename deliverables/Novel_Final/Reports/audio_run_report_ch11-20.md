# Audio Run Report — Chapters 11–20 (*My House of Horrors*)

**Output Directory:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Audio/`  
**Per-Chapter Deliverables:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Chapters/Chapter_11` – `Chapter_20`  
**Total Duration:** `4,479.52s` (`74m 39.5s`) across `520` chunks (`73,882` TTS characters)

## Summary Table

| Chapter | File | Duration | Format match | Loudness match | Status |
|---:|---|---:|---|---|---|
| 11 | `Chapter_11_Final.mp3` | 469.74s (07:49.7) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 12 | `Chapter_12_Final.mp3` | 423.66s (07:03.7) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 13 | `Chapter_13_Final.mp3` | 435.10s (07:15.1) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 14 | `Chapter_14_Final.mp3` | 448.45s (07:28.4) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 15 | `Chapter_15_Final.mp3` | 433.39s (07:13.4) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 16 | `Chapter_16_Final.mp3` | 438.25s (07:18.2) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 17 | `Chapter_17_Final.mp3` | 466.46s (07:46.5) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 18 | `Chapter_18_Final.mp3` | 431.05s (07:11.0) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.3 LUFS`) | PASS |
| 19 | `Chapter_19_Final.mp3` | 437.22s (07:17.2) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |
| 20 | `Chapter_20_Final.mp3` | 496.20s (08:16.2) | YES (`mp3 44100Hz 2ch 256k`) | YES (`-16.2 LUFS`) | PASS |

## Phase 3 Verification Metrics vs Chapters 1–10 Baseline

Chapters 1–10 baseline (`Novel_Final/Audio/Chapter_01..10_Final.mp3`): `mp3`, `44100 Hz`, `2` channels (`stereo`), `256 kbps`, `-16.2 LUFS` (`TP -4.5 dBTP`, `LRA 2.8–3.6 LU`), `16.28–16.67` chars/sec (mean `16.46`), `f0_med 126.0–130.1 Hz`, `low_mid +5.05 to +6.23 dB`.

| Ch | Chunks (Parity) | CPS (dev vs 16.46) | True Peak / LRA | Mean / Max Vol | Max Silence >1.2s | F0 Med / Low-Mid (Ch10: 129.0Hz / 5.53dB) | ASR Sim (`err`/`rev`) | Boundary Amp |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11 | 58 (OK) | 16.46 (+0.0%) | -4.5 dBTP / 3.3 LU | -18.9 / -4.5 dB | None (`0.0s`) | 127.1 Hz / +5.90 dB | 0.941 (`0`/`0`) | 0.000000 |
| 12 | 46 (OK) | 16.38 (-0.5%) | -4.5 dBTP / 3.1 LU | -18.9 / -4.5 dB | None (`0.0s`) | 126.6 Hz / +5.70 dB | 0.914 (`0`/`1`) | 0.000000 |
| 13 | 49 (OK) | 16.42 (-0.2%) | -4.5 dBTP / 3.0 LU | -18.9 / -4.5 dB | None (`0.0s`) | 127.5 Hz / +5.41 dB | 0.918 (`0`/`1`) | 0.000000 |
| 14 | 52 (OK) | 16.31 (-0.9%) | -4.5 dBTP / 3.4 LU | -18.9 / -4.5 dB | None (`0.0s`) | 126.1 Hz / +5.54 dB | 0.960 (`0`/`0`) | 0.000000 |
| 15 | 50 (OK) | 16.77 (+1.9%) | -4.5 dBTP / 2.9 LU | -18.8 / -4.5 dB | None (`0.0s`) | 125.5 Hz / +5.43 dB | 0.919 (`0`/`0`) | 0.000000 |
| 16 | 48 (OK) | 16.77 (+1.9%) | -4.4 dBTP / 3.1 LU | -18.9 / -4.5 dB | None (`0.0s`) | 126.3 Hz / +5.54 dB | 0.870 (`0`/`1`) | 0.000000 |
| 17 | 53 (OK) | 16.58 (+0.7%) | -4.5 dBTP / 3.0 LU | -18.9 / -4.5 dB | None (`0.0s`) | 125.9 Hz / +5.61 dB | 0.947 (`0`/`0`) | 0.000000 |
| 18 | 51 (OK) | 16.48 (+0.1%) | -4.5 dBTP / 3.2 LU | -19.0 / -4.5 dB | None (`0.0s`) | 128.0 Hz / +5.20 dB | 0.958 (`0`/`0`) | 0.000000 |
| 19 | 53 (OK) | 16.32 (-0.8%) | -4.5 dBTP / 3.1 LU | -18.9 / -4.5 dB | None (`0.0s`) | 126.4 Hz / +5.36 dB | 0.885 (`0`/`1`) | 0.000000 |
| 20 | 60 (OK) | 16.44 (-0.1%) | -4.5 dBTP / 2.8 LU | -18.9 / -4.5 dB | None (`0.0s`) | 126.3 Hz / +5.66 dB | 0.824 (`0`/`0`) | 0.000000 |

Full verification JSON saved to `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Reports/verification_ch11-20.json`.

## Settings Used
- Identical pipeline and settings documented in `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Reports/audio_pipeline_findings.md`:
  - Engine/Voice: `k2-fsa/OmniVoice`, `narrator_default` (`voice_fingerprint: 0aca029e971da715`, `language="hi"`, `speed=1.06`, `pitch=-0.7`, `num_step=48`, `guidance_scale=2.5`, `normalize_text=False`).
  - Optimization/Chunking: `concise_mode=True`, `max_chunk_chars=240`, identical trim/fade (`15 ms` fade, `0.015s`/`0.035s` lead/trail), internal pause compression (`0.62x`, `180–380 ms` / `500 ms` dramatic), inter-chunk cadence (`0.18s`/`0.297s`/`0.38s`/`0.56s`/`0.60s`/`0.64s`), and two-pass mastering (`highpass=f=70,loudnorm=I=-16.0:TP=-1.5:LRA=9.0`, `44100 Hz` stereo `256k` MP3).
  - Additive in-memory pronunciation supplement: `/home/rai/Anti-Gravity/scripts/ch11_20_pronunciation_supplement.json` (eliminated all 931 fallback tokens and fixed homograph/override collisions such as `ID`, `I'm`, `so`, `door`, `hat`, `had`, `mana`, `let`, `sun`, `Ping An Apartments`, `Fu An Apartments`, `Wang Da You`, `Death to All Men`, `I'm a Little Green Worm` without modifying any existing disk dictionaries, scripts, configs, or Chapters 1–10 audio).
- Produced all per-chapter metadata side files alongside the audio (`Chapter_NN_Final_Audio.mp3`, `audio_work/optimized_hinglish_chNN.txt`, `audio_work/tts_script_chNN.txt`, `audio_work/qa_report.json`, `audio_work/ch_NN/manifest.json`, `chunk_NNNN.wav`, `chapter_NN_raw.wav`).

## Inferred / Derived Items
- `asr_max_chunks=6` during generation was inferred from existing `Chapter_06..10/audio_work/qa_report.json` (`checked_chunks: 6`), matching the Ch 6–10 ASR check density rather than Ch 1's `30`.
- Source text for Chapters 11–20 (`vipStatus=0`, `price=0`) was fetched from the provided Webnovel book (`my-house-of-horrors_11530348105422805`) into new files `chapters/source/chapter_11..20.txt` and translated 1-to-1 into Romanized Hinglish `chapters/hinglish/chapter_11..20.txt` following the Ch 1–10 format.

## Failed or Skipped Chunks / Chapters
- **Skipped:** None (`0` chapters skipped on final validated state).
- **Retried / Resolved Chunk:** In the initial Ch 13–20 run, Chapter 18 `chunk_0051.wav` passed duration (`9.55s`) and English ASR translation but triggered `missing_words_or_dropped_speech` (`11/34` HI words) in Hindi Whisper ASR. Its cached chunk (`_shared_chunk_cache/94fbc7233415bf342e183ad4.wav`) was regenerated using seed `144` with identical DSP (`compress_internal_pauses`, `PCM_16`, `24000 Hz`) and verified word-for-word in Hindi Whisper, then Chapter 18 was rebuilt cleanly (`dur=431.05s`, `cache_hits=51`, `qa_passed=True`, `avg_hi_similarity=0.958`, `error_count=0`, `review_count=0`).
- **Final Failures:** None (`0` failed chapters, `0` failed chunks).

## Commands to Re-run, Resume, or Verify
```bash
# Dry-run script verification & plan table (Chapters 11-20)
/home/rai/Development/Envs/granite-env/bin/python -u /home/rai/Anti-Gravity/scripts/build_chapters_11_20_audio.py --plan-only

# Resume or skip already-valid chapters (run without --force)
/home/rai/Development/Envs/granite-env/bin/python -u /home/rai/Anti-Gravity/scripts/build_chapters_11_20_audio.py --chapters 11 12 13 14 15 16 17 18 19 20 --asr-max-chunks 6

# Force full regeneration of specific chapter(s)
/home/rai/Development/Envs/granite-env/bin/python -u /home/rai/Anti-Gravity/scripts/build_chapters_11_20_audio.py --chapters 18 --asr-max-chunks 6 --force

# Run Phase 3 verification checks
/home/rai/Development/Envs/granite-env/bin/python /home/rai/Anti-Gravity/scripts/verify_chapters_11_20_audio.py --chapters 11 12 13 14 15 16 17 18 19 20
```
