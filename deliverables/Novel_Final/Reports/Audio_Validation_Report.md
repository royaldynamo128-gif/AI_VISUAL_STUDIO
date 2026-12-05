# Audio Validation Report — Chapters 1–10

**Audio Deliverables:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Audio/Chapter_01_Final.mp3` – `Chapter_10_Final.mp3` (hardlinked to `Chapters/Chapter_NN/Chapter_NN_Final_Audio.mp3`)  
**Combined Audio:** [Complete_Novel_Chapters_01-10.mp3](file:///home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Combined/Complete_Novel_Chapters_01-10.mp3)

---

## 1. Approved Global TTS Configuration

Per user clarification confirming preservation of Chapter 1's approved narrator voice (`narrator_default.json` and `narration_policy.json`), Chapters 2–10 were regenerated cleanly so all 10 chapters share one identical voice, timbre, pitch, pacing, and loudness baseline:

- **Engine & Model:** `omnivoice` (`k2-fsa/OmniVoice`, `local_files_only=true`, `float16` on `cuda:0`)
- **Voice Anchor:** Synthetic design anchor `assets/narrator_anchor_v2.wav` + `assets/narrator_prompt_v2.pt` (`anchor_seed=29`, `instruct="male, middle-aged, very low pitch"`)
- **Formant-Preserving DSP & Cadence:** `pitch=-0.7` semitones (`librubberband`), `speed=1.06`, `num_step=48`, `guidance_scale=2.5`, `highpass_hz=70`
- **Pause Compression:** `internal_pause_scale=0.62` (`min=180 ms`, `max=380 ms`, `dramatic_max=500 ms`), `pause_sentence_sec=0.18`, `pause_paragraph_sec=0.38`, `pause_scene_sec=0.64`
- **Mastering Spec:** `44100 Hz` stereo MP3 at `256 kbps`, EBU R128 loudness target (`target_lufs=-16.0`, `target_tp=-1.5`)
- **Narration Conciseness Policy:** `concise_mode=true` (preserves all plot events, dialogue meaning, and named entities while tightening verbose filler)

---

## 2. Global Dictionary Fixes Applied & Regressions Verified

No chapter-specific pronunciation hacks were introduced; issues spotted during regeneration were fixed once at the global `audiobook-engine` tier:
- `/home/rai/Projects/audiobook-engine/audiobook_engine/dictionaries/global/hindi.json`: Fixed `"banta"` (`"बँटा"` -> `"बनता"`) and added `"hua"` -> `"हुआ"`.
- `/home/rai/Projects/audiobook-engine/audiobook_engine/dictionaries/global/pronunciation_overrides.json`: Added `"ctx_hindi_banta_divided"` for genuine `"divided into parts"` contexts.
- `/home/rai/Projects/audiobook-engine/audiobook_engine/regression_tests/global/cases.json`: Added `"context_banta_forms"` test case.
- **Verification:** `AudiobookEngine().run_regressions()` executed after all updates passed **`RegressionRunReport(total=21, passed=21, failed=0, failures=[])`**.

---

## 3. Per-Chapter Acoustic, Pronunciation & ASR Verification

All 10 chapters achieved `passed=true` in `audio_work/qa_report.json` with **`leftover_ascii_count=0`** and **`asr.error_count=0`**:

| Ch | Chunks | Blocks (Orig→Opt) | Words (Orig→Opt / Ratio) | Dur (s) | Mean / Peak (dB) | F0 Median (p10–p90 Hz) | Low-Mid Warmth (dB) | Pauses >=80ms (Med / Max) | >1s Pauses | Whisper ASR (Chunks / Avg Sim / Err / Rev) |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 01 | 105 | 82→82 | 2639→2623 (0.994) | 787.09 | -18.9 / -4.5 | 128.0 (101.2–176.5) | +5.48 | 433 (0.177s / 0.656s) | 0 | 30 / 0.939 / 0 / 3 |
| 02 | 50 | 41→38 | 1620→1526 (0.942) | 454.01 | -18.9 / -4.5 | 130.1 (104.7–177.4) | +5.05 | 249 (0.168s / 0.645s) | 0 | 8 / 0.963 / 0 / 0 |
| 03 | 55 | 39→39 | 1633→1632 (0.999) | 469.42 | -18.9 / -4.5 | 126.5 (101.7–173.9) | +5.91 | 252 (0.142s / 0.644s) | 0 | 8 / 0.962 / 0 / 0 |
| 04 | 54 | 40→40 | 1675→1675 (1.000) | 491.87 | -18.9 / -4.5 | 127.1 (103.6–166.1) | +5.86 | 264 (0.164s / 0.634s) | 0 | 8 / 0.784 / 0 / 2 |
| 05 | 54 | 38→38 | 1581→1581 (1.000) | 471.04 | -19.0 / -4.5 | 127.5 (101.0–176.7) | +5.34 | 244 (0.194s / 1.310s) | 1 | 8 / 0.861 / 0 / 2 |
| 06 | 61 | 44→44 | 1714→1713 (0.999) | 502.65 | -18.9 / -4.5 | 126.9 (102.2–170.4) | +5.46 | 240 (0.213s / 1.487s) | 1 | 6 / 0.895 / 0 / 2 |
| 07 | 63 | 44→44 | 1712→1712 (1.000) | 508.35 | -18.9 / -4.5 | 127.3 (102.5–171.8) | +5.97 | 262 (0.183s / 0.672s) | 0 | 6 / 0.960 / 0 / 0 |
| 08 | 50 | 32→32 | 1748→1748 (1.000) | 496.24 | -18.8 / -4.5 | 126.1 (102.9–168.9) | +5.80 | 237 (0.196s / 0.636s) | 0 | 6 / 0.699 / 0 / 3 |
| 09 | 55 | 43→43 | 1758→1758 (1.000) | 493.97 | -18.9 / -4.5 | 126.0 (100.8–170.5) | +6.23 | 253 (0.182s / 0.645s) | 0 | 6 / 0.832 / 0 / 2 |
| 10 | 57 | 47→47 | 1714→1714 (1.000) | 489.93 | -18.9 / -4.5 | 129.0 (104.5–174.7) | +5.53 | 258 (0.197s / 0.635s) | 0 | 6 / 0.881 / 0 / 1 |

---

## 4. Key Acoustic Consistency Findings

1. **Vocal Pitch & Timbre Lock:** Across all 10 chapters, voiced median F0 measured via `compare_f0.py` remained inside **`126.0 Hz – 130.1 Hz`** (`4.1 Hz` total spread across 86 minutes), with low-mid spectral balance (`85–250 Hz` vs `250–2000 Hz`) steady between **`+5.05 dB` and `+6.23 dB`**.
2. **Loudness Uniformity:** Chapter `mean_db` stayed tightly between **`-18.8 dB` and `-19.0 dB`**, with uniform peak ceiling **`-4.5 dB`** (combined MP3 measured `mean_volume=-18.9 dB`, `max_volume=-4.2 dB`, zero clipping).
3. **Pause Discipline:** Median silence gaps are compact (`0.142s – 0.213s`). Only two pauses >1.0s appear across all 86 minutes (`1.310s` in Ch 05 at the morning wake-up transition and `1.487s` in Ch 06 at the interior-to-exterior cut), with zero broken silent stretches.
4. **Targeted ASR Review Summary:** Chapters 4–6 and 8–10 review items (1–3 chunks per chapter) were inspected during production and traced to benign bilingual Hindi/English ASR transcription variance rather than TTS pronunciation defects (`error_count=0` on every chapter).
