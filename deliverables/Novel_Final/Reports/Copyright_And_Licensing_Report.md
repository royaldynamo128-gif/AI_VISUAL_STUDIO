# Copyright, Licensing & YouTube Monetization Risk Report

**Subject:** *My House of Horrors* (Chapters 1–10 Hinglish Animated Novel-Explanation Series)  
**Assessment Date:** 2026-12-04  
**Publishing Clearance Verdict:** **BLOCKED FOR COMMERCIAL / PUBLIC YOUTUBE MONETIZATION** (commercial adaptation license not obtained / not documented)

---

## 1. Literary Source Provenance & Ownership Check

Inspection of the local source extraction scripts and project metadata establishes:
- **Source Text Origin:** `/home/rai/Projects/my-house-of-horrors-hinglish/scripts/extract_chapters.py` states `"Extract clean, complete chapter text (Chapters 1-10) from Webnovel JSON payload"`, parsing Webnovel payload keys (`"chapterIndex"`, `"chapterName"`, `"vipStatus": 0`, `"price": 0`) into `/home/rai/Projects/my-house-of-horrors-hinglish/source_chapters/chapter_01.txt` – `chapter_10.txt`.
- **Engine Metadata (`/home/rai/Projects/audiobook-engine/audiobook_engine/projects/my_house_of_horrors/metadata.json`):** Records `"title": "My House of Horrors"`, `"source_language": "en"`, `"narration_language": "hinglish"`, `"source_origin": ""`.
- **Public Domain / Commercial Rights Status:**
  - *My House of Horrors* is a modern serialized commercial webnovel published on Webnovel / China Literature (Qidian) — it is **NOT** in the public domain.
  - **Zero documented commercial adaptation, translation, audiovisual, or distribution license agreements exist in this repository.**
  - Following user clarification prior to Chapter 2–10 production, this missing rights grant is explicitly flagged here as a **hard YouTube publishing and monetization blocker**. Do **not** label this series copyright-cleared or rely on an assumption that Hinglish explanation or AI visuals alone cure underlying literary adaptation copyright.

---

## 2. Component-by-Component Origination Audit

| Layer | Origination / License Status | Risk Assessment |
|---|---|---|
| **Underlying Plot, Characters & Dialogue (Chapters 1–10)** | Sourced from Webnovel serialized novel *My House of Horrors* (`vipStatus: 0`, free sample chapters on platform, **copyrighted work**); no license on file. | **HIGH BLOCKER:** Full sequential chapter-by-chapter retelling/adaptation without written license from China Literature / Qidian / Webnovel risks Content ID claims, DMCA takedowns, and YouTube Partner Program disapproval. |
| **Audio Narration Voice & Speech** | Synthesized locally using `k2-fsa/OmniVoice` synthetic design anchor (`seed=29`, `narrator_default.json`: `"synthetic OmniVoice design anchor (seed 29); never clones real individuals without permission"`). | **CLEAR (Voice Layer):** Zero copyrighted actor voices, zero cloned human voice talent, original Hinglish script rendering. |
| **Music & Sound Effects** | **Zero external music tracks, zero copyrighted anime OSTs, and zero third-party SFX libraries** (`assemble_chapter_video.py` muxes narration track only; `combine_chapters.py` uses FFmpeg `anullsrc` silence for 2.0s chapter title cards). | **CLEAR (Audio Track):** Zero third-party music Content ID matches possible. |
| **Visual Artwork (`587` Scenes)** | 100% locally generated original 2D anime illustrations via `FLUX.2-klein-4B-GGUF` + `Qwen3-4B-Q4_K_M` (`127.0.0.1:8188`). Original internal character plates (`Character_References/*.png`); zero copied anime screenshots, zero scraped artwork, zero imitation of any specific named living artist. | **LOW VISUAL MATCH RISK / DERIVATIVE STORY DEPICTIONS:** No automated visual Content ID match against third-party anime, though visuals depict copyrighted characters/plot events from *My House of Horrors*. |

---

## 3. Transformative Elements Present vs. Legal Boundary

- **Transformative Effort Applied:**
  - Bilingual English→Hinglish narrative adaptation (`concise_mode=true`) paired with custom burned English subtitles (`481` cues).
  - Original bespoke 587-scene visual direction, camera blocking, and color scripting across 86.4 minutes of synchronized 1080p animation.
- **Why That Does Not Equal Legal Clearance:**
  - Because the series adapts Chapters 1–10 sequentially as a substitute/full narrative retelling of the underlying copyrighted chapters rather than short critical commentary or review excerpts, fair-use / fair-dealing protection is **uncertain and unverified** for commercial monetization on YouTube.

---

## 4. Required Actions Before Public / Monetized Upload

1. **Obtain Written Commercial Adaptation / Audiovisual License** from China Literature / Webnovel / Qidian covering English/Hinglish derivative video & audio distribution of *My House of Horrors* **before** publishing publicly or enabling monetization.
2. **Alternatively (If Unlicensed):** Keep deliverables strictly private / internal reference only, **or** restructure scripts into brief analytical review/critique commentary using minimal plot summary rather than full sequential chapter narration.
3. **If Adding Music Later:** Use only verified royalty-free tracks with documented commercial sync licenses (and log track titles, artists, and license URLs/receipts here). Currently, zero external music/SFX is embedded.
