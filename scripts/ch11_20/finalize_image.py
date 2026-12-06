#!/usr/bin/env python3
"""Postprocess generated raw scene images to the studio's 1920x1080 canon:
center-crop to 16:9 -> LANCZOS upscale -> dark-fantasy luminance calibration (16-42%).
Reuses the repo's own scene_generator._postprocess_16x9 logic verbatim.
Usage: python3 finalize_image.py <raw.png> <final.png>
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from ai_visual_studio.scene_generator import _postprocess_16x9  # noqa: E402


def main(raw: str, final: str) -> int:
    out = _postprocess_16x9(Path(raw), Path(final))
    from PIL import Image, ImageStat

    with Image.open(out) as im:
        r, g, b = ImageStat.Stat(im.convert("RGB")).mean[:3]
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0 * 100.0
    print(f"finalized {out} ({im.size[0]}x{im.size[1]}, lum {lum:.1f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
