# Complete Character & World Master Sheet — *My House of Horrors* (Chapters 1–10)

> **Internal Production Anchor Only:** All reference sheets in `/home/rai/Projects/AI_VISUAL_STUDIO/characters/` and `Character_References/` are visual consistency guides for anime scene generation. Never insert turnaround sheets directly into final narrative video frames.
> **Art Direction (`anime_painterly_v3`):** 75–80% clean expressive anime illustration + 20–25% soft painterly lighting/shading, anchored to `MASTER_STYLE_ANCHOR_xu_wan.png`.

---

## 1. Canonical Character Cast (Chapters 1–10)

| ID | Canonical Name | Gender / Age | Skin Tone (`Hex`) | Hair & Eyes | Chapter Outfit Progression | Master Sheet |
|---|---|---|---|---|---|---|
| `main_character_001` | **Chen Ge** (*Boss*, *Xiao Chen*) | Male, 22–24 (`177 cm`) | Pale warm ivory (`#EAD8C8`) | Jet black tousled medium-short bangs; sharp dark obsidian-brown almond eyes, faint tired under-eye shadows | `default_proprietor` (Ch 1–10); `night_maintenance` (Ch 1–2 prop repair) | `main_character_001_master_sheet.png` |
| `supporting_character_001` | **Xu Wan** (*Xiao Wan*) | Female, 19–21 (`162 cm`) | Warm apricot-ivory (`#F2D6C3`); `#EAE8EE` under Mortician's Make-up | Glossy deep black long mid-back straight hair; lively dark brown-black almond eyes | `zombie_nurse` (Ch 1); `casual_daily` olive cropped jacket + pleated skirt + backpack (Ch 5, early Ch 6); `minghun_ghost_bride` crimson-and-white silk bridal robe + mortician makeup + hidden Bluetooth earpiece (Ch 6–10) | `supporting_character_001_master_sheet.png` |
| `supporting_character_002` | **Gao Ru Xue** (*Senior*) | Female, 22–24 (`170 cm`) | Fair porcelain-ivory (`#F1DCD0`) | Sleek long espresso brown-black hair; cool crisp dark espresso-black phoenix-almond eyes | `composed_entrance` white sun hat, tailored white knee-length belted dress, black heels, black leather handbag (Ch 7–9); `traumatized_breakdown` hat lost, disheveled hair, wrinkled dress, tear-streaked blanched face, clear water bottle (Ch 10) | `supporting_character_002_master_sheet.png` |
| `supporting_character_003` | **He San** (*Xiao San*) | Male, 19–21 (`173 cm`) | Medium warm beige (`#DFBFAA`) | Short black crew cut; warm dark brown rounded-almond eyes, thick bushy eyebrows | `college_casual` dark navy-slate cotton windbreaker over grey tee, indigo jeans, casual sneakers (Ch 7–10) | `supporting_character_003_master_sheet.png` |
| `supporting_character_004` | **Uncle Xu** (*Park Manager*) | Male, 45–55 (`174 cm`) | Weathered warm tan (`#D3AC8F`) | Short neat salt-and-pepper hair with silver temples; deep-set steady dark brown eyes | `park_manager_uniform` dark navy New Century Park zip jacket with green/gold emblem, navy trousers, brown leather shoes (Ch 1, Ch 10) | `supporting_character_004_master_sheet.png` |
| `supporting_character_005` | **Tao Ming** | Male, 25–28 (`175 cm`) | Warm tan-ivory (`#DEC1AC`) | Tidy short dark brown-black hair; calm tired dark brown eyes | `former_staff` slate-olive overshirt over off-white tee, dark charcoal trousers (Ch 1–2 letter/flashback) | `supporting_character_005_master_sheet.png` |
| `supporting_character_006` | **Xiao Wei** | Male, 20–23 (`172 cm`) | Light warm ivory (`#E8CEBC`) | Tousled dark chestnut bangs; dark chestnut almond eyes | `former_staff` dark charcoal hoodie over burgundy tee, canvas shoulder bag (Ch 1–2 letter/flashback) | `supporting_character_006_master_sheet.png` |
| `supporting_character_007` | **Ping Jianghou** | Female, 55–65 (`163 cm`) | Pale alabaster-ivory (`#E6D6CA`) | Silver-streaked black formal chignon with carved jade hairpin; cold obsidian-slate phoenix eyes | `aristocratic_matriarch` deep plum-black Chinese silk robes with tarnished-gold brocade borders & jade pendant (Ch 7 folklore flashback) | `supporting_character_007_master_sheet.png` |
| `supporting_character_008` | **Minghun Ghost Bride** | Female, 19–22 (`165 cm`) | Spectral moonlight porcelain (`#ECE8EE`) | Waist-length raven hair with antique silver floral hairpins & pearl tassels; sorrowful abyssal dark eyes | `folklore_bridal_specter` blood-crimson embroidered Minghun bridal silk layered with pale funereal white sash/collar & pale white paper lantern (Ch 7 folklore flashback) | `supporting_character_008_master_sheet.png` |
| `supporting_character_009` | **Another You in the Mirror** | Male, 22–24 (`177 cm`) | Cold desaturated moonlight ivory (`#D8DCE2`) | Jet black tousled medium-short hair with icy cyan-silver rim highlights; unblinking cold obsidian-steel eyes | `mirror_reflection` dark slate-charcoal utility jacket over grey Henley inside cracking mirror surface (Ch 3–5) | `supporting_character_009_master_sheet.png` |

---

## 2. Mandatory Hand, Finger & Anatomy Standards (Section 3)

- **Male Hands (`Chen Ge`, `He San`, `Uncle Xu`, `Tao Ming`, `Xiao Wei`, `Mirror Chen Ge`):** Proportional male anime hands with slightly broader palms, defined angular knuckles, exact character skin tone, clean neutral skin-toned nails (zero pink tint), exactly 5 distinct articulated fingers (1 thumb + 4 fingers).
- **Female Hands (`Xu Wan`, `Gao Ru Xue`, `Ping Jianghou`, `Minghun Ghost Bride`):** Slightly slender tapered fingers, smooth delicate joints, exact character skin tone, naturally shaped nails with subtle translucent very light rosy-pinkish nail beds (no opaque bright pink polish), exactly 5 distinct articulated fingers (1 thumb + 4 fingers).
- **Framing & Grip Rules:**
  - Every character scene explicitly declares arm/hand positions and object grips (Black Phone, heavy flashlight, toolbox, makeup brush, blush palette, wooden coffin lid, plastic water bottle, white lantern).
  - Single-character scenes strictly forbid duplicate copies; dual-character scenes strictly match spatial left/right ordering to reference conditioning `[left_char, right_char]`.
  - Zero-character environmental/horror scenes omit character face tokens entirely.

---

## 3. Canonical Locations & Key Props Across Chapters 1–10

- **Locations:** `haunted_house_exterior` (Ch 1, 5, 6, 7, 10), `maintenance_room` (Ch 1, 2, 6), `third_floor_attic` (Ch 1), `first_floor_toilet` (Ch 3, 4, 5), `makeup_room` (Ch 6), `control_room` (Ch 7, 10), `minghun_siheyuan_courtyard` (Ch 8, 9), `left_ear_house` (Ch 8), `main_house_coffin_hall` (Ch 8, 9), `west_house_bridal_chamber` (Ch 9, 10).
- **Important Objects:** `black_phone` (Ch 1–5), `patchwork_doll` (Ch 1, 4, 5), `paper_mannequins` (Ch 6, 8, 9, 10), `twin_bronze_mirrors` (Ch 9, 10).
