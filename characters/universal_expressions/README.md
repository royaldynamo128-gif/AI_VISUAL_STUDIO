# Universal Expression Library (`semi_realistic_anime_v2`)

A gender-agnostic, reusable emotional expression library built for *My House of Horrors* and all future novel illustration projects.

## Design Philosophy
- **One shared system, not redundant per-character expression spam.**
- **11 Core Universal Expressions** (`neutral`, `happy`, `angry`, `sad`, `shocked`, `embarrassed`, `fearful`, `confident`, `sarcastic`, `painful`, `serious`) + **2 Supernatural/Horror Archetype Expressions** (`eerie_unsettling`, `emotionless_cold`).
- Both **male** (`male/`) and **female** (`female/`) canonical visual reference boards/plates demonstrate every expression in the exact `Ref 1 + Ref 2` semi-realistic anime style.
- Each character's `character.json` selects **only the subset of expressions matching their personality, role, and story beats** (`selected_universal_expressions`).

## Files
- `expression_library.json` — Structured anatomical facial/muscle/posture specs and reusable prompt cues for all 13 expressions.
- `male/` — Male expression reference plates + `universal_expressions_male_board.png`.
- `female/` — Female expression reference plates + `universal_expressions_female_board.png`.
