# Visual Quality & Hand-Anatomy Report — Chapters 1–10

**Generated Scenes Directory:** `/home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Generated_Scenes/Chapter_01` – `Chapter_10`  
**Character References:** [Character_Master_Sheet_Full.md](file:///home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Character_References/Character_Master_Sheet_Full.md) and `Character_References/*.png`

---

## 1. Image Generation Stack & Art Direction

All 587 final scene images (`108` in reference Chapter 1 + `479` across Chapters 2–10) were rendered locally (`127.0.0.1:8188`) at full **`1920×1080` (16:9)** resolution using the studio's GGUF workflow family (`workflows/flux2_klein_t2i.json`, `flux2_klein_ref.json`, `flux2_klein_2ref.json`):
- **UNet:** `flux-2-klein-4b-Q4_K_M.gguf` (`UnetLoaderGGUF`)
- **Text Encoder:** `Qwen3-4B-Q4_K_M.gguf` (`CLIPLoaderGGUF`, `type="flux2"`)
- **VAE:** `flux2-vae.safetensors`
- **Sampler:** `euler`, `Flux2Scheduler` (`steps=4`, `CFGGuider cfg=1.0`), `ConditioningZeroOut` negative conditioning
- **Art Style Baseline:** `anime_painterly_v3` anchored to [MASTER_STYLE_ANCHOR_xu_wan.png](file:///home/rai/Projects/AI_VISUAL_STUDIO/deliverables/Novel_Final/Character_References/MASTER_STYLE_ANCHOR_xu_wan.png) (75–80% crisp dark-mystery anime linework + 20–25% painterly atmospheric lighting, matching Chapter 1).

---

## 2. Character & Continuity Enforcement

- **`main_character_001` (Chen Ge):** Maintained tousled jet-black hair, obsidian-brown eyes, worn dark charcoal multi-pocket utility jacket over dark grey Henley, dark cargo trousers, and Matte Black Cell Phone (`Ch 1–5+`).
- **`supporting_character_001` (Xu Wan):** Locked to `zombie_nurse` bloodstained nurse dress in `Ch 1`, then transitioned consistently to her approved `casual_daily` olive jacket / dark pleated skirt / canvas backpack look in `Ch 2+` (grounded to `MASTER_STYLE_ANCHOR_xu_wan.png`).
- **`supporting_character_002` (Gao Ru Xue):** White wide-brimmed sun hat, long straight dark hair, belted tailored white wrap coat-dress, small dark shoulder strap bag (`Ch 7, 10`).
- **`supporting_character_003` (He San):** Short crew cut, thick bushy eyebrows, navy windbreaker jacket (`Ch 7, 10`).
- **`supporting_character_004` (Uncle Xu):** Salt-and-pepper temples, weathered square jaw, navy New Century Park manager jacket with green-gold patch (`Ch 1, 10`).
- **`supporting_character_007` (Ping Jianghou / Old Woman in 101):** Silver-streaked chignon with jade hairpin, dark plum-black robes (`Ch 7, 8`).
- **`supporting_character_008` (Zhang Ya / Minghun Ghost Bride):** Waist-length raven black hair, crimson-and-gold embroidered bridal kimono/hanfu silk with white inner collar, stark pale complexion (`Ch 5, 7, 10`).
- **`supporting_character_009` (Another You in the Mirror):** Desaturated pale-moonlight reflection of Chen Ge (`Ch 10`).

Reference turnarounds and plates were used exclusively for ComfyUI `ReferenceLatent` conditioning (`flux2_klein_ref` / `flux2_klein_2ref`) and were never composited onto scene backgrounds.

---

## 3. Hand, Finger & Anatomy Control Methodology

Because `flux2_klein_*` workflows use `ConditioningZeroOut` (zero negative prompt conditioning), putting negative phrases such as `"no second bag"` or `"no extra arm"` inside positive prompts directly injects undesired tokens. To prevent five-finger errors, extra arms, fused limbs, and duplicate objects on the first pass:

1. **Positive Limb & Grip Anchoring:** Every character prompt explicitly assigns what each left and right arm/hand is doing (e.g., `"left hand resting on hip, right hand gripping phone"`), avoiding free-floating ambiguous hands.
2. **Knee-Rest Conflict Avoidance:** Seated knee-resting descriptions paired with raised actions were eliminated because they trigger phantom 3rd arms; inactive limbs were anchored cleanly to hip, coat pocket, handlebar, or crossed arms.
3. **Two-Character Spatial Separation:** Multi-character scenes (`flux2_klein_2ref`) avoid overlapping princess-carry poses and anchor explicit left-vs-right composition (`LEFT / RIGHT`), preventing torso fusion and head cloning.
4. **Two-Stage Visual Inspection Gate (`3×3` + `2×2` Hand Crops):** For every chapter, every generated frame was reviewed on `3×3` contact sheets and zoomed `2×2` hand-region crop sheets (`make_hand_crops.py`), followed by full-resolution `1920×1080` inspection for suspect poses and every regenerated frame.

---

## 4. Per-Chapter Visual QC & Targeted Regeneration Log

Every final `generation_ledger.json` records `100%` `passed=true` (`failed=0`) across all 587 scenes:

| Ch | Accepted Scenes | QC Contact / Crop Inspection | Targeted Regenerations & Root Causes Fixed |
|---:|---:|---|---|
| 01 | 108 / 108 | 6 contact sheets + full-res swaps | 27 initial regens + 2 dual-ref swaps (`037, 047`) per Chapter 1 reference report |
| 02 | 55 / 55 | Contact sheets + zoomed hand strips + full-res | **6 regens** (`036, 038, 040, 050, 051, 054`) fixing hand/pose framing & anatomy |
| 03 | 55 / 55 | Contact sheets + zoomed hand strips + full-res | **6 regens** (`026, 028, 032, 033, 034, 035`) fixing limb/hand anatomy & framing |
| 04 | 55 / 55 | Contact sheets + zoomed hand strips + full-res | **6 scenes** (`035, 037, 041, 042, 043, 050`, + 2nd pass on `043`) |
| 05 | 49 / 49 | 6 `3×3` sheets + 10 `2×2` hand strips + `char_2x2_08` + full-res | **3 regens** (`007` mirror reflection clone, `027` sleeve logo/phone hand, `030` 3rd arm removed) |
| 06 | 56 / 56 | 7 `3×3` sheets + 13 `2×2` hand strips + 6 char strips + full-res | **5 scenes** (`035, 041, 053, 054, 055`, + 2nd pass on `035, 054`) |
| 07 | 52 / 52 | 6 `3×3` sheets + 13 `2×2` hand strips + 2 char strips + full-res | **11 scenes** (`003, 009, 015, 017, 019, 021, 031, 032, 033, 040, 043`, follow-ups on `019, 031, 033`, plus 3rd-arm lantern ref removal on `040`) |
| 08 | 53 / 53 | 6 `3×3` sheets + 12 `2×2` hand strips + 2 char strips | **0 regens (`53/53` accepted on 1st attempt)** after hardened positive-only hand/pose templates |
| 09 | 51 / 51 | 6 `3×3` sheets + 13 `2×2` hand strips + 5 char strips + full-res | **4 scenes** (`002, 011, 015, 035`, with extra stance refinements on `035`) |
| 10 | 53 / 53 | 6 `3×3` sheets + 14 `2×2` hand strips + 2 char strips + 8 full-res | **8 regens** (`020` double handbags, `030–032` fused carry/3-head separation, `043` missing finger, `050–052` duplicate water bottles -> eliminated negative object tokens) |

---

## 5. Video Encoding & Visual Continuity Gate

All 10 chapter MP4s (`Chapters/Chapter_01..10/Chapter_NN_Final.mp4`) and the combined video passed automated FFmpeg luminance, shot duration, resolution (`1920x1080`, `yuv420p`, `30 fps`), and `blackdetect` verification:
- **Zero stretched images or black gaps:** `blackdetect=d=0.4:pix_th=0.05` reported `0` hits per chapter; `blackdetect=d=0.5:pix_th=0.05` reported `ZERO_BLACK_HITS` across the entire `5184.58s` combined video.
- **Luminance Compliance:** All 10 chapters fall strictly inside the studio `14.0% – 85.0%` target window (`18.69% – 30.75%` chapter means; `min` frame luminance `>= 15.03%`).
- **Max Shot Duration:** Every scene stays `<= 12.0s` (`max 11.62s` across all 587 scenes) with smooth `ease` Ken Burns motion and lower-third English subtitles.
