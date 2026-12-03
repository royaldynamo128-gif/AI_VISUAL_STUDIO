"""Assemble individual high-resolution character views into an organized master reference sheet."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for candidate in (
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def _fit_contain(img: Image.Image, target_w: int, target_h: int, bg: tuple[int, int, int]) -> Image.Image:
    canvas = Image.new("RGB", (target_w, target_h), bg)
    ratio = min(target_w / img.width, target_h / img.height)
    new_w = max(1, int(round(img.width * ratio)))
    new_h = max(1, int(round(img.height * ratio)))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    ox = (target_w - new_w) // 2
    oy = (target_h - new_h) // 2
    canvas.paste(resized, (ox, oy))
    return canvas


def build_master_reference_sheet(
    character_dir: Path,
    character_name: str,
    character_id: str,
    *,
    output_path: Path | None = None,
) -> Path:
    """Assemble full-body, face, hand/prop, and expression plates into master_sheet.png."""
    out = output_path or (character_dir / "master_sheet.png")
    bg = (16, 19, 25)
    card_bg = (24, 28, 36)
    border = (64, 72, 88)
    accent = (217, 119, 6)

    sheet_w, sheet_h = 3200, 2100
    sheet = Image.new("RGB", (sheet_w, sheet_h), bg)
    draw = ImageDraw.Draw(sheet)

    title_font = _load_font(44)
    sub_font = _load_font(26)
    label_font = _load_font(22)

    # Header bar
    draw.rectangle([(0, 0), (sheet_w, 105)], fill=(11, 13, 18))
    draw.line([(0, 105), (sheet_w, 105)], fill=accent, width=3)
    draw.text((48, 22), f"{character_name.upper()}  |  CHARACTER MASTER REFERENCE SHEET", fill=(240, 244, 248), font=title_font)
    draw.text((48, 72), f"ID: {character_id}  •  Style: Dark-Fantasy Anime Production Canon", fill=(165, 175, 190), font=sub_font)

    def place_panel(path: Path, label: str, x: int, y: int, w: int, h: int) -> None:
        draw.rectangle([(x, y), (x + w, y + h)], fill=card_bg, outline=border, width=2)
        inner_h = h - 38
        if path.exists():
            with Image.open(path) as im:
                fitted = _fit_contain(im.convert("RGB"), w - 12, inner_h - 10, card_bg)
            sheet.paste(fitted, (x + 6, y + 6))
        else:
            draw.text((x + 20, y + h // 2 - 10), "PENDING", fill=(120, 130, 145), font=label_font)
        draw.rectangle([(x, y + h - 34), (x + w, y + h)], fill=(12, 15, 21))
        draw.text((x + 12, y + h - 29), label, fill=(225, 230, 238), font=label_font)

    # Row 1: Turnaround (4 full-body panels) + Hands/Props panel
    turnaround_specs: Sequence[tuple[Path, str]] = [
        (character_dir / "front.png" if (character_dir / "front.png").exists() else character_dir / "master_origin.png", "FULL BODY — FRONT"),
        (character_dir / "back.png", "FULL BODY — BACK"),
        (character_dir / "left_side.png", "FULL BODY — LEFT SIDE"),
        (character_dir / "right_side.png", "FULL BODY — RIGHT SIDE"),
        (character_dir / "hands" / "hands_and_props.png", "HANDS & KEY PROPS"),
    ]
    pw, ph = 596, 840
    gap = 26
    x0, y0 = 48, 130
    for idx, (p, lbl) in enumerate(turnaround_specs):
        place_panel(p, lbl, x0 + idx * (pw + gap), y0, pw, ph)

    # Row 2 left: Face views (4 panels)
    face_specs: Sequence[tuple[Path, str]] = [
        (character_dir / "face" / "front.png", "FACE — FRONT"),
        (character_dir / "face" / "three_quarter.png", "FACE — 3/4"),
        (character_dir / "face" / "side_profile.png", "FACE — PROFILE"),
        (character_dir / "face" / "closeup.png", "FACE — EYE/DETAIL"),
    ]
    fw, fh = 330, 480
    fy = 1015
    for idx, (p, lbl) in enumerate(face_specs):
        place_panel(p, lbl, 48 + idx * (fw + 18), fy, fw, fh)

    # Row 2 bottom-left: Outfits (dynamic count 1..3 so no false PENDING panels appear)
    outfit_files = sorted((character_dir / "outfits").glob("*.png"))[:3]
    num_outfits = max(1, len(outfit_files))
    total_left_w = 446 * 3 + 18 * 2
    ow = (total_left_w - 18 * (num_outfits - 1)) // num_outfits
    oh = 515
    oy = 1525
    for idx in range(num_outfits):
        if idx < len(outfit_files):
            p = outfit_files[idx]
            lbl = f"OUTFIT — {p.stem.upper()}"
        else:
            p = character_dir / "outfits" / "__missing__.png"
            lbl = "OUTFIT VARIATION"
        place_panel(p, lbl, 48 + idx * (ow + 18), oy, ow, oh)

    # Row 2 right: 8 Expressions (4 cols x 2 rows)
    expr_names = ["neutral", "happy", "angry", "sad", "shocked", "serious", "determined", "fearful"]
    ew, eh = 400, 495
    ex0, ey0 = 1460, 1015
    for idx, ename in enumerate(expr_names):
        r = idx // 4
        c = idx % 4
        p = character_dir / "expressions" / f"{ename}.png"
        place_panel(p, f"EXPR — {ename.upper()}", ex0 + c * (ew + 22), ey0 + r * (eh + 35), ew, eh)

    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, format="PNG")
    return out
