"""Audio-to-Scene Alignment & English Lower-Third Subtitle Generation.

Aligns storyboard scenes precisely to existing completed narration MP3 files
without modifying the completed audio. Uses:
1. Chunk manifest + exact AudioProcessor silence cadence when available,
   proportionally calibrated to the actual ffprobe MP3 duration; AND/OR
2. faster-whisper-large-v3 speech recognition timestamps directly on the MP3.
Generates English-only ASS subtitles aligned to narrative speech boundaries.
"""

from __future__ import annotations

import json
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ai_visual_studio.config import NovelConfig, StudioConfig


def probe_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _is_dramatic(text: str) -> bool:
    t = text.strip()
    if not t:
        return False
    if re.search(r"(?:\.\.\.|…|\?!|!\?|!)[\"')\]”]*$", t):
        return True
    if len(t) <= 75 and (t.startswith(('"', "“", "'")) or t.endswith(("?", "।\"", "।'"))):
        return True
    return False


def _wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as w:
        return w.getnframes() / float(max(1, w.getframerate()))


def _infer_chunk_blocks_and_durations(
    entries: list[dict[str, Any]],
    work_ch_dir: Path,
    tts_script_path: Path | None,
    num_blocks: int,
) -> list[dict[str, Any]]:
    """Enrich legacy work_v2 chunk manifests lacking block_idx/duration_sec."""
    enriched: list[dict[str, Any]] = []
    tts_blocks: list[list[str]] = []
    if tts_script_path and tts_script_path.exists():
        raw_blocks = [b.strip() for b in tts_script_path.read_text(encoding="utf-8").split("\n\n") if b.strip()]
        tts_blocks = [re.findall(r"[\w\u0900-\u097F]+", b) for b in raw_blocks]

    b_cursor = 0
    for e in entries:
        idx = int(e["idx"])
        dur = e.get("duration_sec")
        if dur is None:
            wp = Path(e.get("wav_path") or (work_ch_dir / f"chunk_{idx:04d}.wav"))
            dur = _wav_duration(wp) if wp.exists() else 4.0

        b_idx = e.get("block_idx")
        if b_idx is None:
            if tts_blocks:
                c_tokens = set(re.findall(r"[\w\u0900-\u097F]+", str(e.get("text", ""))))
                best_b = min(b_cursor, len(tts_blocks) - 1)
                best_score = -1.0
                for cand in range(b_cursor, min(len(tts_blocks), b_cursor + 3)):
                    bt = set(tts_blocks[cand])
                    overlap = len(c_tokens & bt) / max(1, len(c_tokens))
                    if overlap > best_score:
                        best_score = overlap
                        best_b = cand
                b_idx = best_b
                b_cursor = best_b
            else:
                b_idx = min(num_blocks - 1, int(idx * num_blocks / max(1, len(entries))))

        enriched.append({**e, "block_idx": int(b_idx), "duration_sec": float(dur)})
    return enriched


def _compute_block_timeline_from_manifest(
    manifest_path: Path,
    total_audio_sec: float,
    *,
    num_blocks: int,
    tts_script_path: Path | None = None,
) -> dict[int, tuple[float, float]]:
    """Reconstruct exact block [start, end] timestamps from audiobook chunk manifest."""
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not entries:
        return {}
    if "block_idx" not in entries[0] or "duration_sec" not in entries[0]:
        entries = _infer_chunk_blocks_and_durations(entries, manifest_path.parent, tts_script_path, num_blocks)

    # Mirror AudioProcessor cadence parameters (audiobook_engine defaults)
    pause_title = 0.60
    pause_para = 0.38
    pause_dramatic = 0.56
    pause_sent = 0.18
    pause_sent_dramatic = min(0.56, round(0.18 * 1.65, 3))
    pause_end = 0.32

    by_block: dict[int, list[dict[str, Any]]] = {}
    for e in entries:
        by_block.setdefault(int(e["block_idx"]), []).append(e)

    cursor = 0.0
    raw_spans: dict[int, tuple[float, float]] = {}
    max_b = max(by_block.keys())
    for b_idx in range(max_b + 1):
        chunks = by_block.get(b_idx, [])
        if not chunks:
            raw_spans[b_idx] = (cursor, cursor)
            continue
        b_start = cursor
        combined_text = " ".join(str(c.get("text", "")) for c in chunks)
        for c_i, c in enumerate(chunks):
            cursor += float(c["duration_sec"])
            if c_i < len(chunks) - 1:
                cursor += pause_sent_dramatic if _is_dramatic(str(c.get("text", ""))) else pause_sent
        b_end = cursor
        raw_spans[b_idx] = (b_start, b_end)

        if b_idx == 0 and max_b > 0:
            cursor += pause_title
        elif b_idx < max_b:
            cursor += pause_dramatic if _is_dramatic(combined_text) else pause_para

    raw_total = max(cursor + pause_end, 1e-6)
    scale = total_audio_sec / raw_total
    return {
        b: (round(s * scale, 3), round(e * scale, 3))
        for b, (s, e) in raw_spans.items()
    }


def run_whisper_timestamps(
    audio_path: Path,
    *,
    asr_python: Path,
    model_id: str = "Systran/faster-whisper-large-v3",
    cache_json: Path | None = None,
) -> list[dict[str, Any]]:
    """Run faster-whisper on finished MP3 to obtain speech segment & word timestamps."""
    if cache_json and cache_json.exists():
        return json.loads(cache_json.read_text(encoding="utf-8")).get("segments", [])

    script = """
import json, sys
from faster_whisper import WhisperModel
audio_path, out_path, model_id = sys.argv[1], sys.argv[2], sys.argv[3]
model = WhisperModel(model_id, device="cpu", compute_type="int8", cpu_threads=8, local_files_only=True)
segs, info = model.transcribe(audio_path, language="hi", beam_size=1, vad_filter=False, word_timestamps=True)
out = []
for s in segs:
    out.append({
        "start": round(float(s.start), 3),
        "end": round(float(s.end), 3),
        "text": s.text.strip(),
    })
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"duration": float(info.duration), "segments": out}, f, indent=2, ensure_ascii=False)
"""
    tmp_out = cache_json or audio_path.with_suffix(".asr_segments.json")
    tmp_out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(asr_python), "-c", script, str(audio_path), str(tmp_out), model_id], check=True)
    return json.loads(tmp_out.read_text(encoding="utf-8")).get("segments", [])


def _format_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    h = cs_total // 360000
    rem = cs_total % 360000
    m = rem // 6000
    rem %= 6000
    s = rem // 100
    cs = rem % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _wrap_subtitle_lines(text: str, max_chars_per_line: int = 56) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    words = clean.split()
    if len(clean) <= max_chars_per_line:
        return clean
    mid = len(words) // 2
    # Adjust split near middle to balance line lengths
    best_idx = mid
    best_diff = 10**9
    for idx in range(max(1, mid - 3), min(len(words), mid + 4)):
        l1 = " ".join(words[:idx])
        l2 = " ".join(words[idx:])
        diff = abs(len(l1) - len(l2))
        if diff < best_diff:
            best_diff = diff
            best_idx = idx
    return " ".join(words[:best_idx]) + "\\N" + " ".join(words[best_idx:])


def write_english_ass(cues: list[dict[str, Any]], output_ass: Path, title: str = "AI Visual Studio Subtitles") -> Path:
    """Write lower-third English-only ASS subtitle file matching studio standards."""
    header = f"""[Script Info]
Title: {title}
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,34,&H00FFFFFF,&H000000FF,&H00141414,&H80000000,-1,0,0,0,100,100,0,0,1,2.5,1.2,2,120,120,52,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines: list[str] = []
    for c in cues:
        s = _format_ass_time(float(c["start"]))
        e = _format_ass_time(float(c["end"]))
        txt = _wrap_subtitle_lines(str(c["text"]))
        lines.append(f"Dialogue: 0,{s},{e},Default,,0,0,0,,{txt}")
    output_ass.parent.mkdir(parents=True, exist_ok=True)
    output_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return output_ass


class AudioAligner:
    """Aligns storyboard scenes and English subtitles to completed chapter narration MP3."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()

    def align_chapter(
        self,
        novel_slug: str,
        chapter_num: int,
        storyboard: dict[str, Any],
        *,
        use_whisper: bool = False,
        save: bool = True,
    ) -> dict[str, Any]:
        novel = NovelConfig.load(novel_slug, self.studio)
        audio_path = novel.resolve_audio_file(chapter_num)
        if not audio_path or not audio_path.exists():
            raise FileNotFoundError(f"Completed narration MP3 not found for chapter {chapter_num}")

        total_dur = probe_audio_duration(audio_path)
        scenes = storyboard.get("scenes", [])
        if not scenes:
            raise ValueError("Storyboard has zero scenes")

        manifest_path = novel.resolve_work_manifest(chapter_num)
        block_spans: dict[int, tuple[float, float]] = {}
        if manifest_path and not use_whisper:
            src_path = novel.resolve_source_chapter(chapter_num)
            n_blocks = len([b for b in src_path.read_text(encoding="utf-8").split("\n\n") if b.strip()])
            tts_p = (novel.tts_scripts_dir / f"chapter_{chapter_num:02d}.txt") if novel.tts_scripts_dir else None
            block_spans = _compute_block_timeline_from_manifest(
                manifest_path, total_dur, num_blocks=n_blocks, tts_script_path=tts_p
            )

        asr_segments: list[dict[str, Any]] = []
        if not block_spans or use_whisper:
            cache_asr = self.studio.storyboards_dir / novel_slug / f"chapter_{chapter_num:03d}_asr.json"
            if novel.asr_python.exists():
                asr_segments = run_whisper_timestamps(
                    audio_path,
                    asr_python=novel.asr_python,
                    model_id=novel.asr_model,
                    cache_json=cache_asr,
                )

        # Group scenes by block_indices when block_spans are exact, else distribute across ASR speech / word weight
        aligned_scenes: list[tuple[dict[str, Any], float, float]] = []
        if block_spans:
            # Group scenes sharing a block_idx and apportion sub-beats by word count inside the block
            by_first_block: dict[int, list[dict[str, Any]]] = {}
            for sc in scenes:
                b0 = sc["block_indices"][0] if sc.get("block_indices") else 0
                by_first_block.setdefault(b0, []).append(sc)

            prev_end = 0.0
            for idx, sc in enumerate(scenes):
                b_indices = sc.get("block_indices") or [0]
                b0, b1 = min(b_indices), max(b_indices)
                span_start = block_spans.get(b0, (prev_end, prev_end))[0]
                span_end = block_spans.get(b1, (total_dur, total_dur))[1]

                group = by_first_block.get(b0, [sc])
                if len(group) > 1 and b0 == b1:
                    total_words = sum(max(1, len(g["source_text"].split())) for g in group)
                    pos = group.index(sc)
                    before_w = sum(max(1, len(g["source_text"].split())) for g in group[:pos])
                    this_w = max(1, len(sc["source_text"].split()))
                    dur = max(0.5, span_end - span_start)
                    s_t = span_start + dur * (before_w / total_words)
                    e_t = span_start + dur * ((before_w + this_w) / total_words)
                else:
                    s_t, e_t = span_start, span_end

                aligned_scenes.append((sc, max(prev_end, s_t), max(prev_end + 0.5, e_t)))
                prev_end = aligned_scenes[-1][2]
        else:
            # Word-weighted alignment anchored to ASR speech start/end when manifest lacks per-chunk durations
            speech_start = asr_segments[0]["start"] if asr_segments else 0.0
            speech_end = asr_segments[-1]["end"] if asr_segments else total_dur
            span = max(1.0, speech_end - speech_start)
            weights = [max(4, len(sc["source_text"].split())) for sc in scenes]
            tot_w = float(sum(weights))
            cur = speech_start
            for sc, w in zip(scenes, weights):
                dur = span * (w / tot_w)
                aligned_scenes.append((sc, cur, cur + dur))
                cur += dur

        # Make scene timeline contiguous from 0.0 to exact total_dur (absorbing inter-block pauses seamlessly)
        final_scenes: list[dict[str, Any]] = []
        sub_cues: list[dict[str, Any]] = []
        n = len(aligned_scenes)
        for i, (sc, s_t, e_t) in enumerate(aligned_scenes):
            visual_start = 0.0 if i == 0 else final_scenes[-1]["end_sec"]
            if i == n - 1:
                visual_end = round(total_dur, 3)
            else:
                next_s = aligned_scenes[i + 1][1]
                visual_end = round((e_t + next_s) / 2.0, 3)
                visual_end = max(visual_start + 1.5, visual_end)

            transition = "crossfade" if i > 0 and sc["location"] != aligned_scenes[i - 1][0]["location"] else "cut"
            motion = ["zoom_in", "pan_right", "zoom_out", "pan_left"][i % 4]

            entry = dict(sc)
            entry["start_sec"] = round(visual_start, 3)
            entry["end_sec"] = round(visual_end, 3)
            entry["duration_sec"] = round(visual_end - visual_start, 3)
            entry["speech_start_sec"] = round(s_t, 3)
            entry["speech_end_sec"] = round(e_t, 3)
            entry["transition"] = transition
            entry["camera_motion"] = motion
            entry["illustration_path"] = entry.get("illustration_path") or f"generated_images/{novel_slug}/chapter_{chapter_num:03d}/{entry['scene_id']}.png"
            final_scenes.append(entry)

            # Split scene English text into crisp 1-2 line subtitle cues aligned to speech window
            sents = [x.strip() for x in re.split(r"(?<=[.!?\"])\s+", sc["source_text"].strip()) if x.strip()]
            if not sents:
                continue
            speech_dur = max(0.8, e_t - s_t)
            sent_w = [max(1, len(x.split())) for x in sents]
            tot_sw = float(sum(sent_w))
            c_cur = s_t
            for sx, sw in zip(sents, sent_w):
                sd = speech_dur * (sw / tot_sw)
                sub_cues.append({"start": round(c_cur, 3), "end": round(c_cur + sd, 3), "text": sx})
                c_cur += sd

        # Enforce hard shot duration ceiling (<= max_shot_sec) by splitting overly long beats with varied camera framing
        capped_scenes: list[dict[str, Any]] = []
        cam_cycle = ["medium_shot", "medium_closeup", "over_shoulder_shot", "wide_cinematic_shot"]
        motion_cycle = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        max_shot = float(self.studio.max_shot_sec) - 0.3
        for sc in final_scenes:
            dur = float(sc["duration_sec"])
            if dur <= max_shot:
                capped_scenes.append(sc)
                continue
            parts = max(2, int(dur // max_shot) + 1)
            sub_dur = dur / parts
            base_s = float(sc["start_sec"])
            for p_i in range(parts):
                sub = dict(sc)
                sub_s = round(base_s + p_i * sub_dur, 3)
                sub_e = round(base_s + (p_i + 1) * sub_dur, 3) if p_i < parts - 1 else float(sc["end_sec"])
                sub["scene_id"] = f"{sc['scene_id']}_p{p_i + 1}" if p_i > 0 else sc["scene_id"]
                sub["start_sec"] = sub_s
                sub["end_sec"] = sub_e
                sub["duration_sec"] = round(sub_e - sub_s, 3)
                if p_i > 0:
                    sub["camera"] = cam_cycle[(sc["scene_index"] + p_i) % len(cam_cycle)]
                    sub["camera_motion"] = motion_cycle[(sc["scene_index"] + p_i) % len(motion_cycle)]
                    sub["transition"] = "cut"
                    sub["prompt"] = f"{sc['prompt']} Alternate framing angle ({sub['camera'].replace('_', ' ')})."
                sub["illustration_path"] = f"generated_images/{novel_slug}/chapter_{chapter_num:03d}/{sub['scene_id']}.png"
                capped_scenes.append(sub)
        for idx, sc in enumerate(capped_scenes, start=1):
            sc["scene_index"] = idx
        final_scenes = capped_scenes

        ass_path = self.studio.videos_dir / novel_slug / f"chapter_{chapter_num:03d}_subtitles.ass"
        write_english_ass(sub_cues, ass_path, title=f"{novel.title} - Chapter {chapter_num}")

        aligned_payload = {
            "schema_version": "1.0.0",
            "novel": novel_slug,
            "chapter": chapter_num,
            "audio_path": str(audio_path),
            "audio_duration_sec": round(total_dur, 3),
            "alignment_method": "chunk_manifest+audio_cadence" if block_spans else "asr_speech_bounds+word_weighted",
            "subtitles_ass": str(ass_path),
            "total_scenes": len(final_scenes),
            "scenes": final_scenes,
        }

        if save:
            out_json = self.studio.storyboards_dir / novel_slug / f"chapter_{chapter_num:03d}_aligned.json"
            out_json.parent.mkdir(parents=True, exist_ok=True)
            out_json.write_text(json.dumps(aligned_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        return aligned_payload
