"""Automatic character extraction and novel onboarding from raw novel chapters."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from ai_visual_studio.character_memory import CharacterMemory
from ai_visual_studio.config import NovelConfig, StudioConfig


_APPEARANCE_KEYWORDS = (
    "hair", "eyes", "tall", "slender", "thin", "pale", "skin", "jacket", "dress",
    "uniform", "coat", "robe", "hat", "scar", "tattoo", "eyebrows", "crew cut",
    "heels", "bag", "mask", "cloak", "blade", "sword", "phone", "doll", "zombie",
    "nurse", "make-up", "makeup", "beard", "glasses", "young", "middle-aged",
)


def extract_character_candidates(
    chapters_dir: Path,
    novel_slug: str,
    *,
    existing_memory: CharacterMemory | None = None,
    max_chapters: int | None = None,
) -> list[dict[str, Any]]:
    """Scan novel chapters for recurring proper-noun character names and visual clues."""
    files = sorted(chapters_dir.glob("*.txt"))
    if max_chapters:
        files = files[:max_chapters]

    name_counts: Counter[str] = Counter()
    evidence_sentences: dict[str, list[str]] = {}

    # Detect multi-word capitalized names (e.g., Chen Ge, Xu Wan, Gao Ru Xue, Uncle Xu)
    cap_re = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b")
    stop_prefixes = {
        "Chapter", "Haunted", "House", "Black", "Daily", "Normal", "Nightmare",
        "Easy", "Trial", "Western", "New", "Century", "Park", "Jiujiang", "City",
        "Medical", "University", "Main", "West", "East", "Left", "Back", "Ear",
        "Minghun", "Murder", "Third", "Sick", "Hall", "Mirror", "Scream", "Factor",
        "Good", "Reputation", "Daily", "Monthly", "Current", "Available", "Unlockable",
        "After", "Before", "When", "Since", "Even", "However", "Instead", "Although",
    }

    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        sentences = re.split(r"(?<=[.!?\"])\s+", text)
        for sent in sentences:
            for m in cap_re.finditer(sent):
                cand = m.group(1).strip()
                parts = cand.split()
                if parts[0] in stop_prefixes or any(p in stop_prefixes for p in parts):
                    continue
                if len(cand) < 4:
                    continue
                name_counts[cand] += 1
                if any(k in sent.lower() for k in _APPEARANCE_KEYWORDS):
                    evidence_sentences.setdefault(cand, [])
                    if len(evidence_sentences[cand]) < 6 and sent.strip() not in evidence_sentences[cand]:
                        evidence_sentences[cand].append(sent.strip())

    known_names: set[str] = set()
    if existing_memory:
        for c in existing_memory.list_characters(novel=novel_slug):
            known_names.add(c.canonical_name.lower())
            known_names.update(a.lower() for a in c.aliases)

    results: list[dict[str, Any]] = []
    for name, count in name_counts.most_common(25):
        if count < 3:
            continue
        results.append(
            {
                "name": name,
                "mentions": count,
                "already_registered": name.lower() in known_names,
                "visual_evidence": evidence_sentences.get(name, []),
            }
        )
    return results


def onboard_novel_characters(
    novel_slug: str,
    studio: StudioConfig | None = None,
    *,
    min_mentions: int = 5,
) -> list[str]:
    """Create stub character entries for any unregistered recurring characters in a novel."""
    cfg = studio or StudioConfig()
    novel = NovelConfig.load(novel_slug, cfg)
    memory = CharacterMemory(cfg)
    candidates = extract_character_candidates(
        novel.source_chapters_dir,
        novel_slug,
        existing_memory=memory,
    )

    created_ids: list[str] = []
    existing_sup = [
        cid for cid in memory._characters if cid.startswith("supporting_character_")
    ]
    next_idx = len(existing_sup) + 1

    for cand in candidates:
        if cand["already_registered"] or cand["mentions"] < min_mentions:
            continue
        name = cand["name"]
        cid = f"main_character_{next_idx:03d}" if not memory.list_characters(novel_slug) else f"supporting_character_{next_idx:03d}"
        next_idx += 1
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        evidence = " | ".join(cand["visual_evidence"][:3]) or f"Recurring character in {novel.title} ({cand['mentions']} mentions)"
        cdata: dict[str, Any] = {
            "character_id": cid,
            "slug": slug,
            "canonical_name": name,
            "aliases": [],
            "novel": novel_slug,
            "role": "supporting_recurring",
            "gender": "inferred_unspecified",
            "age": {"approximate_age": "young_adult", "apparent_age": "early 20s", "evidence": evidence},
            "height_and_build": {"build": "average realistic anime proportions (inferred)"},
            "face_and_eyes": {
                "face_shape": "sharp expressive dark-fantasy anime face (inferred)",
                "eye_color": "dark brown eyes (inferred)",
                "distinctive_features": evidence[:180],
            },
            "hair": {"style": "neat layered anime hair (inferred)", "color": "dark black (inferred)"},
            "skin": {"tone": "natural realistic anime skin tone (inferred)"},
            "clothing_and_armor": {
                "default_outfit_id": "default",
                "outfits": {
                    "default": {
                        "description": f"story-consistent dark-fantasy/contemporary attire matching cues: {evidence[:140]}",
                        "source_basis": "auto-extracted from source chapters",
                    }
                },
            },
            "weapons_and_accessories": [],
            "distinguishing_marks": [],
            "personality_and_expressions": {
                "traits": ["story-driven"],
                "typical_expressions": ["neutral", "serious", "shocked", "determined"],
            },
            "special_abilities": [],
            "appearance_changes": [],
            "directory": f"characters/{cid}",
            "master_origin": f"characters/{cid}/master_origin.png",
            "master_sheet": f"characters/{cid}/master_sheet.png",
            "status": "auto_extracted_pending_visuals",
        }
        memory.upsert_character(cdata)
        created_ids.append(cid)
    return created_ids
