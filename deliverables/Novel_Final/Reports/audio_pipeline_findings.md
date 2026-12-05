# Audio Pipeline Findings (*My House of Horrors* — Chapters 1–10)

**Primary Audio Output Folder:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/`  
**Engine Codebase Used:** `/home/rai/Projects/audiobook-engine/` (consolidated Dec 5 into `/home/rai/Projects/novel-explain/`, with identical voice profile, dictionaries, and audio DSP logic)  
**Generation Scripts:**
- Ch 01: `/home/rai/Anti-Gravity/scripts/build_ch01_audio.py`
- Ch 02–10: `/home/rai/Anti-Gravity/scripts/build_chapter_audio.py`
- Python environments (`config.py:57-58`): TTS `/home/rai/Development/Envs/granite-env/bin/python` (`torch 2.12.1+cu130`, `omnivoice`); ASR QA `/home/rai/Development/Envs/venv/bin/python` (`faster-whisper-large-v3`)

*(Note: An earlier Dec 3 pre-`concise_mode` run also exists at `/home/rai/Projects/my-house-of-horrors-hinglish/output_v2/` and `/home/rai/output/My_House_of_Horrors_Hinglish/`. The active narrated-video pipeline consumes `Novel_Final`.)*

---

## 1. TTS Engine / Model / API / Library
- **Engine & Model:** Local `k2-fsa/OmniVoice` via `OmniVoiceAdapter` (`metadata.json:6-7`, `narrator_default.json:3-4`, `omnivoice_adapter.py:148,162-167`)
- **Precision & Device:** `device="cuda:0"`, `dtype="float16"`, `local_files_only=True`, native model sampling rate `24000 Hz` (`narrator_default.json:18-20`, `omnivoice_adapter.py:138,155,168`)
- **Strict Engine Guard:** `TTSManager.create(..., strict=True)` refuses fallback to any other TTS engine (`config.py:59`, `manager.py:95-120`)

## 2. Voice Name / ID, Language, Accent
- **Voice Profile ID:** `narrator_default` (`metadata.json:8`, `narrator_default.json:2`)
- **Synthetic Voice Anchor (zero human cloning):**
  - Anchor WAV: `/home/rai/Projects/audiobook-engine/audiobook_engine/voice_profiles/assets/narrator_anchor_v2.wav` (`narrator_default.json:10`)
  - Cached prompt tensor: `/home/rai/Projects/audiobook-engine/audiobook_engine/voice_profiles/assets/narrator_prompt_v2.pt` (`narrator_default.json:11`, loaded via `VoiceClonePrompt.load()` at `omnivoice_adapter.py:175-176`)
  - Anchor design metadata: `anchor_seed=29`, `anchor_instruct="male, elderly, very low pitch"` (`narrator_default.json:7-9`)
- **Language & Accent:** `language="hi"` (`narrator_default.json:5`), Indian English loanwords rendered via phonetic Devanagari mapping rather than raw Latin (`narrator_default.json:45-46`, `omnivoice_adapter.py:312`)
- **Verified Voice Fingerprint:** `0aca029e971da715` across all 10 chapters (`Chapter_01..10/audio_work/qa_report.json`, computed in `omnivoice_adapter.py:287-302`)

## 3. Speed, Pitch, Style & Generation Parameters
- **Inference Instruct:** `"male, middle-aged, very low pitch"` (`narrator_default.json:6`, `omnivoice_adapter.py:238`)
- **Speed:** `1.06` (`narrator_default.json:12`, `omnivoice_adapter.json:224,240`)
- **Pitch Shift:** `-0.7` semitones (`narrator_default.json:13`), applied post-decode via FFmpeg `librubberband` (`rubberband=pitch=0.960372...:pitchq=quality:formant=preserved:transients=crisp:phase=laminar`, fallback `librosa.effects.pitch_shift`) (`omnivoice_adapter.py:25-94,268-275`)
- **Diffusion / Guidance:** `num_step=48`, `guidance_scale=2.5`, `normalize_text=False`, `pad_duration=0.0`, `fade_duration=0.0` (`narrator_default.json:14-16`, `omnivoice_adapter.py:241-245`)
- **Deterministic Seed per Chunk:** `seed = 142 + chunk_global_idx * 10` (`processor.py:361`) plus `+ attempt` on retries (`omnivoice_adapter.py:234`)

## 4. Text Pre-Processing & Chunk Splitting Rules
1. **Source Extraction (Ch 01–10):** `extract_chapters.py:29-106` extracted Webnovel JSON payloads (`chapterIndex`, `chapterName`, `contents`), normalized `< p>` tags to `\n\n`, stripped `<annotations>`, collapsed `\xa0`/whitespace, removed spaces before punctuation, replaced `‽` -> `?!`, and wrote `Chapter N: Title\n\n<body>` to `source_chapters/chapter_NN.txt` + `manifest.json`.
2. **Hinglish Script Stage:** Pre-translated Romanized Hinglish chapters in `chapters/hinglish/chapter_NN.txt` (zero Devanagari, zero YouTuber filler; `pipeline.py:166-195`, `translator.py:166-186`).
3. **Narration Length Optimization (`concise_mode=True`):** `narration_policy.json:3-13` + `NarrationScriptOptimizer.optimize()` (`optimizer.py:159-275`, called at `build_chapter_audio.py:116`) drops meta-filler (`_META_FILLER_RE`, `L17-28`), tightens verbose Hinglish phrases (`_VERBOSE_REPLACEMENTS`, `L31-62`), removes near-duplicate non-dialogue explanations (`SequenceMatcher >= 0.86`, `L133-157`), and verifies all chapter entities remain present -> writes `optimized_hinglish_chNN.txt`.
4. **Pronunciation Normalization (`PronunciationProcessor.process()`, `processor.py:212-281`):**
   - Strips enclosing single quotes while preserving `'s` possessives (`L215`).
   - Pre-lexicon normalization (`normalizer.py:176-183`): `‽` -> `?!`, Indian time/timer expansion (`8:30 am`, `25:14`), percentages, decimals, and Indian integers (`lakh`/`crore` via `number_to_hindi_words()`, `L43-167`).
   - Longest-first multi-word phrase overrides (`_apply_phrase_overrides`, `processor.py:93-108`) using novel phrases (`113`) then global phrases (`20`).
   - Token classification (`LanguageDetector.detect()`, `detector.py:249-293`) + resolution (`_pronounce_token()`, `processor.py:153-210`): context rules (`22` global), novel overrides (`117`) / vocabulary (`230`), uppercase acronym spelling (`26` global + letter phonetics), proper-noun G2P, global English (`732`) + G2P fallback, global Hindi (`2057`) + translit fallback.
   - Post-lexicon cleanup (`normalizer.py:185-224`): `ज़िरो->ज़ीरो`, `फाइव->फ़ाइव`, em-dash/spaced-hyphen -> `", "`, trailing ASCII `.` after Devanagari -> `।`, standalone `यह->ये` / `वह->वो`, strips `'*#_<>`, normalizes spaces around `,।?!`.
   - Hard gate: `validate_tts_script()` enforces `leftover_ascii == []`, no `[‽<>*_#[]]`, and exact `\n\n` block parity (`validator.py:71-108`, `build_chapter_audio.py:128-134`) -> writes `tts_script_chNN.txt`.
5. **Chunk Splitting (`split_paragraph_for_tts()`, `processor.py:133-183`):**
   - Splits `tts_script_chNN.txt` by `\n\n` into blocks (`L305`).
   - `max_chunk_chars = 240` (`narrator_default.json:27`).
   - Collapses whitespace; splits by sentence boundary `SENTENCE_END_RE` (`[।?!]` or non-ellipsis `.`, `L21`), then `;`, `...`, `,`, then word boundary, and greedily packs parts up to `240` chars.

## 5. How Chunks Are Joined (Silence / Pause Cadence)
Implemented in `AudioProcessor.synthesize_chapter()` (`processor.py:321-326,396-416`, values from `narrator_default.json:28-33`):
- **Between sub-chunks in same block:** `pause_sentence_sec = 0.18s`; if current sub-chunk is dramatic (`is_dramatic_text()`: ends with `...`, `…`, `?!`, `!?`, `!`, or short `<=75` chars dialogue/question at `L33-43`), `min(0.56, round(0.18 * 1.65, 3)) = 0.297s` (`L322-326,396-398`).
- **After block 0 (chapter title):** `pause_title_sec = 0.60s` (`L321,399-400`).
- **Between body blocks (`classify_block_pause()`, `L46-54`):**
  - Scene divider (`***`, `---`, `[SCENE_BREAK]`) or scene-opener next block -> `pause_scene_sec = 0.64s`
  - Dramatic current block -> `pause_dramatic_sec = 0.56s`
  - Standard paragraph -> `pause_paragraph_sec = 0.38s`
- **End of chapter:** `pause_chapter_end_sec = 0.32s` (`L413-415`).
- Concatenated directly as `float32` mono `24000 Hz` arrays -> `chapter_NN_raw.wav` (`pcm_s16le`, `24000 Hz`, mono; verified via `ffprobe`).

## 6. Audio Post-Processing
1. **Per-chunk edge trim & micro-fade (`trim_and_fade()`, `omnivoice_adapter.py:97-122`):** trims leading/trailing silence below `-48.0 dB`, pads `trim_lead_sec = 0.015s` / `trim_trail_sec = 0.035s` (`narrator_default.json:34-35`), applies `15 ms` linear fade-in/fade-out. Applied both before and after pitch shift (`omnivoice_adapter.py:248-275`), with peak clamped at `0.98` after rubberband (`L74-75`).
2. **Per-chunk internal pause compression (`compress_internal_pauses()`, `processor.py:57-130,371-378`):** 10 ms RMS frames `< -45.0 dB`, runs `>= 180 ms` scaled by `0.62x`, clamped to `[112 ms, 380 ms]` (or `500 ms` for dramatic chunks) with `8 ms` linear micro-crossfade across cut midpoints.
3. **Two-pass Chapter Mastering (`AudioProcessor.master_to_mp3()`, `processor.py:213-257`):**
   - Pass 1: `ffmpeg -af "highpass=f=70,loudnorm=I=-16.0:TP=-1.5:LRA=9.0:print_format=json" -f null -` (`narrator_default.json:23-26`).
   - Pass 2: `highpass=f=70` + `loudnorm` with measured pass-1 stats and `linear=true` (`L237-241`).

## 7. Output Format (Code-Specified + `ffprobe` / `loudnorm` Verified on Ch 01–10)
- **Code target (`narrator_default.json:20-26`, `processor.py:247-251`):** `libmp3lame`, `.mp3`, `44100 Hz`, `2` channels (stereo), `256k`.
- **Verified directly on `Novel_Final/Audio/Chapter_01_Final.mp3` – `Chapter_10_Final.mp3`:**
  - `codec_name=mp3`, `format_name=mp3`, `sample_rate=44100`, `channels=2` (`stereo`), `bit_rate=256020–256042 bps` (`256 kbps`)
  - Measured `ffmpeg -af loudnorm=I=-16.0:TP=-1.5:LRA=9.0:print_format=summary`: **every chapter Ch 01–10 = `-16.2 LUFS` integrated**, **`-4.5 dBTP` true peak**, `LRA 2.8–3.6 LU` (`volumedetect` mean `-18.8` to `-19.0 dB`, peak `-4.5 dB` in `qa_report.json`).
  - Baseline rate across Ch 01–10: `16.28–16.67` chars/sec (TTS Devanagari script) and `18.23–18.79` chars/sec (optimized Hinglish).

## 8. Output Folder Structure & Naming Pattern
Per `build_chapter_audio.py:91-148`:
```text
/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/
├── Audio/
│   └── Chapter_NN_Final.mp3                    # hardlinked to Chapters/Chapter_NN/Chapter_NN_Final_Audio.mp3
├── _shared_chunk_cache/
│   └── <sha24>.wav                             # 24-char SHA-256 cached chunk WAVs
└── Chapters/
    └── Chapter_NN/
        ├── Chapter_NN_Final_Audio.mp3
        └── audio_work/
            ├── _chunk_cache -> ../../_shared_chunk_cache
            ├── optimized_hinglish_chNN.txt
            ├── tts_script_chNN.txt
            ├── qa_report.json
            ├── ch_NN/
            │   ├── chunk_0001.wav ... chunk_XXXX.wav
            │   ├── chapter_NN_raw.wav
            │   └── manifest.json
            └── mp3_build/
                └── Chapter_NN.mp3
```

## 9. Per-Chapter Metadata Produced Alongside Audio (Video Stage Dependencies)
Consumed directly by `/home/rai/Anti-Gravity/scripts/novel_storyboard_utils.py:234-281` and `ai_visual_studio/audio_aligner.py:97-120`:
- `audio_work/ch_NN/manifest.json` — ordered JSON array of `{"idx", "block_idx", "cache_key", "duration_sec", "text", "wav_path"}` (`processor.py:386-394,412`). Used by `_compute_block_timeline_from_manifest()` to align storyboard scenes and `.ass`/`.srt` subtitles to exact block timestamps.
- `audio_work/optimized_hinglish_chNN.txt` — `\n\n` blocks matched 1-to-1 with storyboard `block_indices` (`build_chapter_audio.py:120-121`, `novel_storyboard_utils.py:242,270-276`).
- `audio_work/tts_script_chNN.txt` — `\n\n` phonetic Devanagari blocks (`build_chapter_audio.py:125-126`).
- `audio_work/qa_report.json` — `voice_profile`, `voice_fingerprint`, `optimization`, `pronunciation_stats`, `build_result`, and `qa_report` (including `faster-whisper-large-v3` bilingual ASR QA across up to 30 chunks, `build_chapter_audio.py:161-179`).

## 10. Retry / Rate-Limit / API-Key / Resumability Handling
- **API Keys / Rate Limits:** None for TTS (`k2-fsa/OmniVoice` runs locally offline with `local_files_only=True`; `narrator_default.json:19`). No remote TTS API or rate limits exist.
- **Chunk Duration Retry:** `OmniVoiceAdapter.synthesize_chunk()` retries up to `max_attempts=4` (`omnivoice_adapter.py:204,232-257`) with incremented seed (`seed + attempt`) if generated audio falls outside `[min_dur, max_dur]` or peak amplitude `<= 0.02`. Note: it does **not** catch runtime/CUDA exceptions with backoff.
- **Resumability:** `AudioProcessor.synthesize_chapter()` computes `ckey = sha256(f"{v_fp}|{pause_cfg_sig}|dram={int(dramatic_chunk)}|{text_chunk}")[:24]` (`processor.py:186-189,344-345`) and immediately saves each finished chunk WAV to `_shared_chunk_cache/<ckey>.wav` and `ch_NN/chunk_XXXX.wav` (`L380-381`). On re-run (`force=False`), cached chunks are reused (`L347-358`). Note: `manifest.json` is written only at chapter end (`L412`).

---

## Phase 1 Blockers Identified (Before Generation Can Start)
1. **Missing Source Text for Chapters 11–20:** Only Chapters 01–10 exist in `/home/rai/Projects/my-house-of-horrors-hinglish/source_chapters/` and `/home/rai/Projects/audiobook-engine/audiobook_engine/projects/my_house_of_horrors/chapters/{source,hinglish}/`. No Chapters 11–20 source text or Hinglish scripts exist anywhere on disk (original Ch 01–10 came from prior Webnovel JSON session captures referenced in `extract_chapters.py:10-24`).
2. **Translation Step for Chapters 11–20:** Ch 01–10 used pre-translated Romanized Hinglish files in `chapters/hinglish/chapter_NN.txt`, and `ollama list` currently shows no local models installed (nor is an `.env` LLM key configured). Once source text for Ch 11–20 is supplied, either pre-translated Hinglish scripts or translation instructions/endpoint confirmation are needed before running `build_chapter_audio`.
