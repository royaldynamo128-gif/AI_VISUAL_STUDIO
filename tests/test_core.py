"""Core unit tests for AI Visual Studio subsystems."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from ai_visual_studio.audio_aligner import AudioAligner, write_english_ass
from ai_visual_studio.character_memory import CharacterMemory, load_universal_expressions
from ai_visual_studio.config import NovelConfig, StudioConfig
from ai_visual_studio.consistency_validator import ConsistencyValidator
from ai_visual_studio.prompt_engine import PromptEngine
from ai_visual_studio.reference_sheet_builder import build_master_reference_sheet
from ai_visual_studio.storyboard_engine import StoryboardEngine


def test_character_memory_and_outfit_continuity() -> None:
    mem = CharacterMemory(StudioConfig())
    chen = mem.get_character("main_character_001")
    assert chen.canonical_name == "Chen Ge"
    xu = mem.get_character("supporting_character_001")
    assert xu.resolve_outfit(1)[0] == "zombie_nurse"
    assert xu.resolve_outfit(8)[0] == "minghun_ghost_bride"

    desc = xu.build_visual_descriptor(chapter_num=8, expression="eerie_ghost_smile")
    assert "Xu Wan" in desc
    assert "minghun_ghost_bride" in desc
    assert "eerie_ghost_smile" in desc


def test_prompt_engine_never_uses_bare_name_only() -> None:
    engine = PromptEngine(CharacterMemory(StudioConfig()))
    scene = {
        "scene_id": "test_001",
        "characters": ["main_character_001"],
        "location": "first_floor_toilet",
        "objects": ["black_phone"],
        "action": "observing_mirror",
        "camera": "medium_closeup",
        "lighting": "candlelight_mirror_dark",
        "mood": "dark_fantasy_horror",
    }
    res = engine.compose_scene_prompt(scene, chapter_num=3)
    assert "Chen Ge" in res.positive
    assert "jet black" in res.positive
    assert "anime illustration with subtle painterly" in res.positive
    assert "cracked wall mirror" in res.positive
    assert "chibi" in res.negative and "photorealistic" in res.negative
    assert "selected_universal_expressions" in engine.memory.get_character("main_character_001").raw["personality_and_expressions"]


def test_storyboard_and_audio_alignment_chapter_1() -> None:
    studio = StudioConfig()
    sb = StoryboardEngine(studio).extract_chapter_storyboard("my_house_of_horrors", 1, save=False)
    assert sb["total_scenes"] >= 50
    first = sb["scenes"][0]
    assert "main_character_001" in first["characters"]
    assert "prompt" in first and len(first["prompt"]) > 100

    aligned = AudioAligner(studio).align_chapter("my_house_of_horrors", 1, sb, save=False)
    assert aligned["audio_duration_sec"] > 900.0
    assert aligned["scenes"][0]["start_sec"] == 0.0
    assert abs(aligned["scenes"][-1]["end_sec"] - aligned["audio_duration_sec"]) < 0.05
    assert max(s["duration_sec"] for s in aligned["scenes"]) <= 12.0
    ass = Path(aligned["subtitles_ass"])
    assert ass.exists()
    assert "Dialogue:" in ass.read_text(encoding="utf-8")


def test_chapter_2_work_v2_alignment_and_workflow_injection() -> None:
    from ai_visual_studio.scene_generator import inject_workflow_params

    studio = StudioConfig()
    sb2 = StoryboardEngine(studio).extract_chapter_storyboard("my_house_of_horrors", 2, save=False)
    al2 = AudioAligner(studio).align_chapter("my_house_of_horrors", 2, sb2, save=False)
    assert al2["alignment_method"] == "chunk_manifest+audio_cadence"
    assert max(s["duration_sec"] for s in al2["scenes"]) <= 12.0

    tmpl = json.loads((studio.workflows_dir / "flux2_klein_ref.json").read_text(encoding="utf-8"))
    wf = inject_workflow_params(
        tmpl,
        positive_prompt="test positive",
        negative_prompt="",
        seed=777,
        width=1024,
        height=576,
        ref_images=["studio_refs/test.png"],
        filename_prefix="unit_test",
    )
    assert "_studio_bindings" not in wf
    assert wf["4"]["inputs"]["text"] == "test positive"
    assert wf["5"]["inputs"]["image"] == "studio_refs/test.png"
    assert wf["11"]["inputs"]["noise_seed"] == 777


def test_consistency_validator_and_reference_sheet(tmp_path: Path) -> None:
    studio = StudioConfig(root=tmp_path)
    validator = ConsistencyValidator(studio, ledger_path=tmp_path / "ledger.json")

    good_img = tmp_path / "good.png"
    Image.new("RGB", (1920, 1080), (65, 70, 82)).save(good_img)
    # Add contrast variation so RMS contrast >= 18
    im = Image.open(good_img)
    for x in range(0, 960):
        for y in range(0, 540):
            im.putpixel((x, y), (180, 120, 70))
    im.save(good_img)

    rep = validator.validate_scene_image(good_img, scene_id="sc_1")
    assert rep.passed
    assert 14.0 <= rep.mean_luminance <= 85.0

    black_img = tmp_path / "black.png"
    Image.new("RGB", (1920, 1080), (2, 2, 2)).save(black_img)
    rep_black = validator.validate_scene_image(black_img, scene_id="sc_2")
    assert not rep_black.passed

    cdir = tmp_path / "char"
    for sub in ("face", "expressions", "hands", "outfits"):
        (cdir / sub).mkdir(parents=True, exist_ok=True)
    good_img.replace(cdir / "front.png")
    sheet = build_master_reference_sheet(cdir, "Test Hero", "main_character_001")
    assert sheet.exists()


def test_character_extractor_and_anti_duplication_prompt(tmp_path: Path) -> None:
    from ai_visual_studio.character_extractor import extract_character_candidates

    ch_dir = tmp_path / "chapters"
    ch_dir.mkdir(parents=True)
    (ch_dir / "ch01.txt").write_text(
        "Lin Mei adjusted her silver glasses and long crimson coat. "
        "Lin Mei stared down the corridor. Lin Mei drew an iron dagger. "
        "Lin Mei kept her jade hairpins secure in the mist.",
        encoding="utf-8",
    )
    cands = extract_character_candidates(ch_dir, "demo_novel")
    assert any(c["name"] == "Lin Mei" and c["mentions"] >= 4 for c in cands)
    lin = [c for c in cands if c["name"] == "Lin Mei"][0]
    assert lin["visual_evidence"]

    engine = PromptEngine(CharacterMemory(StudioConfig()))
    scene = {
        "scene_id": "test_single_mannequin",
        "characters": ["main_character_001"],
        "location": "maintenance_room",
        "objects": [],
        "action": "single protagonist kneeling beside a wooden mannequin prop holding a flashlight",
        "camera": "medium_shot",
        "lighting": "harsh_workbulb",
        "mood": "dark_fantasy_horror",
    }
    res = engine.compose_scene_prompt(scene, chapter_num=1)
    assert "without duplicate" in res.positive.lower() or "only 1" in res.positive.lower() or "single" in res.positive.lower()
    assert "no readable" in res.positive.lower() or "zero text" in res.positive.lower() or "signage" in res.positive.lower()

    dialogue_scene = {
        "scene_id": "test_unpaired_dialogue",
        "characters": ["supporting_character_001"],
        "location": "haunted_house_exterior",
        "objects": [],
        "action": "intense_dialogue_exchange",
        "visual_action": 'intense_dialogue_exchange — "I hate to say it, We should stay at the dorm.',
        "camera": "over_shoulder_shot",
        "lighting": "twilight_amusement_park",
        "mood": "dark_fantasy_suspense",
    }
    dres = engine.compose_scene_prompt(dialogue_scene, chapter_num=1)
    assert "over-the-shoulder" not in dres.positive.lower()
    assert "stay at the dorm" not in dres.positive.lower()
    assert "i hate to say it" not in dres.positive.lower()


def test_universal_expressions_and_ten_character_roster() -> None:
    studio = StudioConfig()
    mem = CharacterMemory(studio)
    expected_ids = ["main_character_001", *(f"supporting_character_00{i}" for i in range(1, 10))]
    actual_ids = [c.character_id for c in mem.list_characters()]
    assert sorted(actual_ids) == sorted(expected_ids)

    for cid in expected_ids:
        char = mem.get_character(cid)
        assert char.novel == "my_house_of_horrors"
        assert (char.directory / "master_origin.png").exists()
        assert (char.directory / "master_sheet.png").exists()
        assert (char.directory / "hands" / "hands_and_props.png").exists()
        assert char.selected_expressions()

    # Episode-specific Ch1 bloodstain/zombie marks must not bleed onto casual_daily turnarounds
    xu_casual = mem.get_character("supporting_character_001").build_visual_descriptor(outfit_id="casual_daily")
    assert "bloodstain" not in xu_casual.lower()

    exprs = load_universal_expressions(studio)
    assert len(exprs) >= 11
    for req_expr in ("neutral", "happy", "angry", "sad", "shocked", "embarrassed", "fearful", "confident", "sarcastic", "painful", "serious"):
        assert req_expr in exprs
    assert (studio.characters_dir / "universal_expressions" / "universal_expressions_male_board.png").exists()
    assert (studio.characters_dir / "universal_expressions" / "universal_expressions_female_board.png").exists()
