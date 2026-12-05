# Reusable Prompt Library — Anime-Painterly System (`anime_painterly_v3`)

Anchored to [MASTER_STYLE_ANCHOR_xu_wan.png](../reference_assets/style_references/MASTER_STYLE_ANCHOR_xu_wan.png) (**75–80% anime illustration aesthetics + 20–25% subtle painterly details**).

## 1. Master Style Core Tokens

### Character & Reference Prompt Core
> `clean high-end anime illustration with subtle painterly shading (80% expressive anime aesthetics, 20% soft painterly polish), clean controlled delicate linework, slightly larger expressive anime eyes with luminous multi-tone iris catchlights, dainty stylized anime nose and soft illustrated lips, smooth illustrated anime skin shading with soft natural gradients, stylized glossy hair locks with silky highlights, clean anime clothing folds with subtle woven fabric texture, soft balanced studio lighting on a neutral dark slate-charcoal background (#1D222C)`

### Scene Illustration Prompt Core
> `clean high-end anime film illustration with subtle painterly depth (80% expressive anime aesthetics, 20% soft painterly rendering), expressive anime characters with clean controlled linework and luminous anime eyes, smooth illustrated skin shading, detailed anime clothing folds, cinematic directional lighting and atmospheric mist, 16:9 widescreen composition, zero text, zero watermarks`

### Standard Negative Constraints
> `photorealistic, realistic human portrait, skin pores, realistic skin texture, hyperrealistic, photographic lighting, heavy western comic crosshatching, 3d cgi render, plastic glossy 3d, chibi, moe blob, deformed hands, extra fingers, fused fingers, missing fingers, bright opaque pink nail polish, text, watermark, logo, YouTube player UI, signature, split screen`

## 2. Character Origin Portrait Template (`master_origin.png`)
Conditioned onto `MASTER_STYLE_ANCHOR_xu_wan.png` via `ReferenceLatent` (`0.35 MP`):
```text
Match the exact anime illustration art style, clean delicate linework, expressive anime eye proportions, smooth illustrated skin shading, and subtle painterly polish of the style reference image. {ANIME_STYLE_CORE}.
Full-body head-to-toe standing anime character design of {CANONICAL_NAME}: {AGE_AND_BUILD}, {FACE_AND_EYES}, {HAIR}, {SKIN_TONE}, wearing {DEFAULT_OUTFIT_AND_PALETTE}. {HAND_AND_NAIL_SPEC}.
Clean neutral dark slate-charcoal studio backdrop (#1D222C), single character only, zero text.
```

## 3. Gender-Differentiated Hand Study Templates
- **Female Hand Study:**
  `{ANIME_STYLE_CORE}. Clean anime hand illustration close-up (three-quarter dorsal view from lower sleeve cuff to fingertips) showing an elegant young female hand with slender softly contoured fingers, gentle smooth joints, preserved skin tone {SKIN_TONE}, and naturally shaped nails with subtle translucent very light rosy-pinkish nail beds (no bright opaque polish). Clean dark slate backdrop, zero text.`
- **Male Hand Study:**
  `{ANIME_STYLE_CORE}. Clean anime hand illustration close-up (three-quarter dorsal view from lower sleeve cuff to fingertips) showing a proportional male hand with slightly broader palm and fingers, more defined angular knuckles, preserved skin tone {SKIN_TONE}, and clean naturally shaped neutral skin-toned nails (no pink tint). Clean dark slate backdrop, zero text.`

## 4. Universal Expression Prompt Template
```text
Match the exact anime illustration style, eye proportions, delicate linework, and smooth illustrated shading of the reference character. {ANIME_STYLE_CORE}. Tight head-and-shoulders anime portrait cropped at collarbone preserving exact face, eyes, hair, skin tone, and collar.
Emotion ({EXPRESSION_LABEL}): {ANIME_EXPRESSION_CUES}. Expressive anime eyebrows, eyes, mouth, and natural head tilt, single portrait, zero text.
```
