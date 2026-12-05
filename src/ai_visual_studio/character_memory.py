"""Permanent Character Memory & World Registry lookup and continuity management."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from ai_visual_studio.config import StudioConfig


def load_universal_expressions(studio: StudioConfig | None = None) -> dict[str, dict[str, Any]]:
    """Load shared Universal Expression Library cues for cross-character prompt injection."""
    cfg = studio or StudioConfig()
    lib_path = cfg.characters_dir / "universal_expressions" / "expression_library.json"
    if not lib_path.exists():
        return {}
    data = json.loads(lib_path.read_text(encoding="utf-8"))
    return dict(data.get("expressions", {}))


@dataclass
class CharacterIdentity:
    """Resolved canonical character identity with 15-point visual record and references."""

    character_id: str
    slug: str
    canonical_name: str
    aliases: list[str]
    novel: str
    raw: dict[str, Any]
    directory: Path

    def resolve_outfit(self, chapter_num: int | None = None, outfit_id: str | None = None) -> tuple[str, str]:
        """Select the canon-appropriate outfit version without mutating original identity."""
        clothing = self.raw.get("clothing_and_armor", {})
        outfits: dict[str, Any] = clothing.get("outfits", {})
        if outfit_id and outfit_id in outfits:
            return outfit_id, outfits[outfit_id].get("description", "")

        if chapter_num is not None:
            for change in self.raw.get("appearance_changes", []):
                rng = str(change.get("chapter_range", ""))
                if _chapter_in_range(chapter_num, rng):
                    ver = change.get("version", "")
                    if ver in outfits:
                        return ver, outfits[ver].get("description", "")

        default_id = clothing.get("default_outfit_id", "")
        if default_id in outfits:
            return default_id, outfits[default_id].get("description", "")
        if outfits:
            first_key = next(iter(outfits))
            return first_key, outfits[first_key].get("description", "")
        return "default", ""

    def selected_expressions(self) -> list[str]:
        """Return only personality-appropriate expressions assigned to this character."""
        p_exp = self.raw.get("personality_and_expressions", {})
        sel = p_exp.get("selected_universal_expressions") or p_exp.get("typical_expressions") or ["neutral", "serious"]
        return list(sel)

    def build_visual_descriptor(
        self,
        *,
        chapter_num: int | None = None,
        outfit_id: str | None = None,
        expression: str | None = None,
        expression_cues: str | None = None,
        include_accessories: bool = True,
        include_hands: bool = True,
        include_marks: bool = True,
    ) -> str:
        """Build an exact, canon-locked 15-point identity prompt segment."""
        gender = self.raw.get("gender", "")
        age = self.raw.get("age", {}).get("apparent_age", "")
        build = self.raw.get("height_and_build", {}).get("build", "")
        face = self.raw.get("face_and_eyes", {})
        hair = self.raw.get("hair", {})
        skin = self.raw.get("skin", {}).get("tone", "")
        hands = self.raw.get("hands_and_nails", {}).get("appearance", "")
        resolved_outfit_id, outfit_desc = self.resolve_outfit(chapter_num, outfit_id)

        eye_parts = [p for p in (face.get("eye_shape", ""), face.get("eye_color", "")) if p]
        hair_parts = [p for p in (hair.get("color", ""), hair.get("length", ""), hair.get("style", "")) if p]
        face_parts = [p for p in (face.get("face_shape", ""), face.get("facial_proportions", "")) if p]

        parts = [
            f"{self.canonical_name} ({age} East Asian {gender}, {build})",
            f"face: {', '.join(face_parts)}",
            f"eyes: {', '.join(eye_parts)}",
            f"hair: {', '.join(hair_parts)}",
            f"skin: {skin}",
            f"wearing [{resolved_outfit_id}]: {outfit_desc}",
        ]
        if expression:
            expr_text = f"{expression} ({expression_cues})" if expression_cues else expression
            parts.append(f"expression: {expr_text}")
        elif face.get("distinctive_features"):
            parts.append(f"features: {face['distinctive_features']}")

        if include_hands and hands:
            parts.append(f"hands & nails: {hands}")

        if include_marks:
            marks = self.raw.get("distinguishing_marks", [])
            if resolved_outfit_id == "casual_daily":
                # Keep casual daily sheets free of episode-specific costume bloodstains/mortician makeup.
                marks = [
                    m for m in marks
                    if "zombie" not in m.lower() and "bloodstain" not in m.lower() and "ch 1 only" not in m.lower()
                ]
            if marks:
                parts.append("marks: " + "; ".join(marks[:2]))

        if include_accessories:
            accs = self.raw.get("weapons_and_accessories", [])
            if accs:
                parts.append("accessories: " + "; ".join(accs[:1]))

        return ", ".join(p for p in parts if p and not p.endswith(": "))

    def get_reference_images(self, outfit_id: str | None = None, expression: str | None = None) -> list[Path]:
        """Return existing canonical reference images in priority order."""
        candidates: list[Path] = []
        if outfit_id:
            candidates.append(self.directory / "outfits" / f"{outfit_id}.png")
        candidates.extend([
            self.directory / "master_origin.png",
            self.directory / "front.png",
            self.directory / "face" / "front.png",
            self.directory / "face" / "three_quarter.png",
            self.directory / "master_sheet.png",
        ])
        if expression:
            candidates.append(self.directory / "expressions" / f"{expression}.png")
        return [p for p in candidates if p.exists()]


def _chapter_in_range(chapter: int, range_spec: str) -> bool:
    s = range_spec.strip()
    if not s:
        return False
    m = re.match(r"^(\d+)\s*-\s*(\d+)$", s)
    if m:
        return int(m.group(1)) <= chapter <= int(m.group(2))
    m_single = re.match(r"^(\d+)$", s)
    if m_single:
        return int(m_single.group(1)) == chapter
    return False


class CharacterMemory:
    """Loads and manages permanent character and world registries."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()
        self._characters: dict[str, CharacterIdentity] = {}
        self._world: dict[str, Any] = {}
        self._universal_expressions: dict[str, dict[str, Any]] = {}
        self.reload()

    def reload(self) -> None:
        self._characters.clear()
        self._universal_expressions = load_universal_expressions(self.studio)
        reg_path = self.studio.character_registry_path
        if reg_path.exists():
            data = json.loads(reg_path.read_text(encoding="utf-8"))
            for cid, cdata in data.get("characters", {}).items():
                cdir = self.studio.root / cdata.get("directory", f"characters/{cid}")
                self._characters[cid] = CharacterIdentity(
                    character_id=cid,
                    slug=cdata.get("slug", cid),
                    canonical_name=cdata.get("canonical_name", cid),
                    aliases=list(cdata.get("aliases", [])),
                    novel=cdata.get("novel", data.get("active_novel", "")),
                    raw=cdata,
                    directory=cdir,
                )
        world_path = self.studio.world_registry_path
        if world_path.exists():
            self._world = json.loads(world_path.read_text(encoding="utf-8"))

    def get_expression_spec(self, expression_key: str) -> dict[str, Any] | None:
        return self._universal_expressions.get(expression_key)

    def save_registry(self, active_novel: str | None = None) -> None:
        reg_path = self.studio.character_registry_path
        reg_path.parent.mkdir(parents=True, exist_ok=True)
        existing = {}
        if reg_path.exists():
            existing = json.loads(reg_path.read_text(encoding="utf-8"))
        payload = {
            "schema_version": existing.get("schema_version", "2.0.0"),
            "active_novel": active_novel or existing.get("active_novel", "my_house_of_horrors"),
            "style_system": existing.get("style_system", "semi_realistic_anime_v2"),
            "style_direction": existing.get(
                "style_direction",
                "Luminous semi-realistic anime fantasy novel illustration blending clean anime aesthetics with realistic proportions and painterly rendering.",
            ),
            "characters": {cid: c.raw for cid, c in self._characters.items()},
        }
        reg_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        reg_yaml = reg_path.with_suffix(".yaml")
        reg_yaml.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")
        for cid, c in self._characters.items():
            c.directory.mkdir(parents=True, exist_ok=True)
            (c.directory / "character.json").write_text(
                json.dumps(c.raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            (c.directory / "character.yaml").write_text(
                yaml.safe_dump(c.raw, sort_keys=False, allow_unicode=True), encoding="utf-8"
            )

    def get_character(self, character_id: str) -> CharacterIdentity:
        if character_id not in self._characters:
            raise KeyError(f"Unknown character_id: {character_id}")
        return self._characters[character_id]

    def list_characters(self, novel: str | None = None) -> list[CharacterIdentity]:
        items = list(self._characters.values())
        if novel:
            items = [c for c in items if c.novel == novel]
        return items

    def find_characters_in_text(self, text: str, novel: str | None = None) -> list[CharacterIdentity]:
        """Match canonical names and context-safe aliases in narrative text."""
        found: list[CharacterIdentity] = []
        lowered = text.lower()
        for c in self.list_characters(novel=novel):
            names = [c.canonical_name] + [a for a in c.aliases if len(a) >= 4]
            matched = False
            for nm in names:
                # Avoid generic single-word collisions like 'Senior' unless capitalized in English
                if nm.lower() in {"boss", "senior"}:
                    if re.search(rf"\b{re.escape(nm)}\b", text):
                        matched = True
                        break
                elif re.search(rf"\b{re.escape(nm.lower())}\b", lowered):
                    matched = True
                    break
            if matched:
                found.append(c)
        return found

    def upsert_character(self, cdata: dict[str, Any]) -> CharacterIdentity:
        cid = cdata["character_id"]
        cdir = self.studio.root / cdata.get("directory", f"characters/{cid}")
        for sub in ("face", "expressions", "hands", "outfits", "prompts"):
            (cdir / sub).mkdir(parents=True, exist_ok=True)
        ident = CharacterIdentity(
            character_id=cid,
            slug=cdata.get("slug", cid),
            canonical_name=cdata.get("canonical_name", cid),
            aliases=list(cdata.get("aliases", [])),
            novel=cdata.get("novel", ""),
            raw=cdata,
            directory=cdir,
        )
        self._characters[cid] = ident
        self.save_registry()
        return ident

    def get_location(self, location_id: str, novel: str | None = None) -> dict[str, Any] | None:
        locs = self._world.get("locations", {})
        if location_id in locs:
            return locs[location_id]
        return None

    def get_object(self, object_id: str) -> dict[str, Any] | None:
        objs = self._world.get("important_objects", {})
        return objs.get(object_id)

    def resolve_scene_references(
        self,
        character_ids: list[str],
        *,
        chapter_num: int | None = None,
        outfit_overrides: dict[str, str] | None = None,
    ) -> list[str]:
        """Collect relative paths to canonical character references for all appearing characters."""
        refs: list[str] = []
        for cid in character_ids:
            if cid not in self._characters:
                continue
            char = self._characters[cid]
            oid = (outfit_overrides or {}).get(cid)
            if not oid and chapter_num is not None:
                oid, _ = char.resolve_outfit(chapter_num)
            for img in char.get_reference_images(outfit_id=oid)[:1]:
                try:
                    rel = str(img.relative_to(self.studio.root))
                except ValueError:
                    rel = str(img)
                if rel not in refs:
                    refs.append(rel)
        return refs
