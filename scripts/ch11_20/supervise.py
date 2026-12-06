#!/usr/bin/env python3
"""Supervisor: watches scene image completion, assembles each chapter video,
then builds the chapters 11-20 combined video. Deletes clip caches after use.

Usage: python3 scripts/ch11_20/supervise.py [--interval 60]
Status: /tmp/supervisor_status.json
Exit: 0 once the combined video exists (QC report written by build_combined.py).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NOVEL = "my_house_of_horrors"
CHAPTERS = list(range(11, 21))
STATUS = Path("/tmp/supervisor_status.json")


def _status(payload: dict) -> None:
    try:
        STATUS.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    except Exception:
        pass


def _chapter_images(ch: int) -> tuple[int, int]:
    aligned_path = REPO / "storyboards" / NOVEL / f"chapter_{ch:03d}_aligned.json"
    if not aligned_path.exists():
        return 0, 0
    scenes = json.loads(aligned_path.read_text(encoding="utf-8"))["scenes"]
    have = sum(1 for s in scenes if (REPO / s["illustration_path"]).exists())
    return have, len(scenes)


def main() -> int:
    interval = 60
    if "--interval" in sys.argv:
        interval = max(10, int(sys.argv[sys.argv.index("--interval") + 1]))
    combined = REPO / "videos" / NOVEL / "chapters_11_20_combined.mp4"
    print(f"supervisor: watching chapters 11-20 every {interval}s")
    while True:
        state = {ch: _chapter_images(ch) for ch in CHAPTERS}
        _status({"at": time.time(), "images": state})
        for ch in CHAPTERS:
            have, total = state[ch]
            mp4 = REPO / "videos" / NOVEL / f"chapter_{ch:03d}.mp4"
            if total and have == total and not mp4.exists():
                print(f"[ch{ch}] images complete ({have}/{total}) -> assembling")
                r = subprocess.run([sys.executable, "scripts/ch11_20/assemble_video.py", str(ch)],
                                    cwd=REPO, capture_output=True, text=True)
                print(r.stdout.strip()[-400:] if r.stdout else "", r.stderr.strip()[-400:] if r.stderr else "")
                if r.returncode == 0:
                    shutil.rmtree(REPO / "videos" / NOVEL / f"clips_ch_{ch:03d}", ignore_errors=True)
                    print(f"[ch{ch}] assembled OK, clip cache deleted")
                else:
                    print(f"[ch{ch}] assemble FAILED rc={r.returncode}")
        if all((REPO / "videos" / NOVEL / f"chapter_{ch:03d}.mp4").exists() for ch in CHAPTERS):
            if not combined.exists():
                print("[combined] all chapters ready -> building combined video")
                r = subprocess.run([sys.executable, "scripts/ch11_20/build_combined.py"], cwd=REPO, capture_output=True, text=True)
                print(r.stdout.strip()[-600:] if r.stdout else "", r.stderr.strip()[-600:] if r.stderr else "")
            if combined.exists():
                print("supervisor: combined video present -> done")
                _status({"at": time.time(), "done": True})
                return 0
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
