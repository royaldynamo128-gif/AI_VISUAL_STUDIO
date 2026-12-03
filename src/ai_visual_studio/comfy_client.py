"""ComfyUI server lifecycle management, workflow parameter injection, and REST/WS execution."""

from __future__ import annotations

import copy
import json
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import websocket

from ai_visual_studio.config import StudioConfig


@dataclass
class GenerationResult:
    prompt_id: str
    output_paths: list[Path]
    elapsed_sec: float
    seed: int
    workflow_name: str


class ComfyClient:
    """Manages local ComfyUI server (--lowvram) and executes API-format workflows."""

    def __init__(self, studio: StudioConfig | None = None) -> None:
        self.studio = studio or StudioConfig()
        self._proc: subprocess.Popen[bytes] | None = None
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _open_url(self, req_or_url: Any, timeout: float = 30) -> Any:
        return self._opener.open(req_or_url, timeout=timeout)

    def is_alive(self) -> bool:
        try:
            with self._open_url(f"{self.studio.comfy_url}/system_stats", timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def get_system_stats(self) -> dict[str, Any]:
        with self._open_url(f"{self.studio.comfy_url}/system_stats", timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def ensure_server(self, *, wait_sec: int = 180) -> None:
        """Start ComfyUI with 6 GB VRAM optimizations if not already listening."""
        if self.is_alive():
            return

        py = self.studio.root / ".venv" / "bin" / "python"
        main_py = self.studio.comfy_dir / "main.py"
        if not py.exists() or not main_py.exists():
            raise RuntimeError(f"ComfyUI or .venv not found at {self.studio.comfy_dir}")

        log_dir = self.studio.root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = open(log_dir / "comfyui_server.log", "ab")

        cmd = [
            str(py),
            str(main_py),
            "--listen",
            self.studio.comfy_host,
            "--port",
            str(self.studio.comfy_port),
            "--lowvram",
            "--disable-smart-memory",
            "--preview-method",
            "none",
        ]
        self._proc = subprocess.Popen(
            cmd,
            cwd=str(self.studio.comfy_dir),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

        deadline = time.time() + wait_sec
        while time.time() < deadline:
            if self.is_alive():
                return
            if self._proc.poll() is not None:
                raise RuntimeError(f"ComfyUI exited early with code {self._proc.returncode}. Check {log_dir / 'comfyui_server.log'}")
            time.sleep(1.0)
        raise TimeoutError(f"ComfyUI did not become ready within {wait_sec}s")

    def free_memory(self) -> None:
        """Unload cached models from VRAM."""
        if not self.is_alive():
            return
        req = urllib.request.Request(
            f"{self.studio.comfy_url}/free",
            data=json.dumps({"unload_models": True, "free_memory": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self._open_url(req, timeout=10):
                pass
        except Exception:
            pass

    def stop_server(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None

    def upload_image(self, image_path: Path, subfolder: str = "refs", overwrite: bool = True) -> str:
        """Upload a local reference image into ComfyUI's input directory and return Comfy filename."""
        import requests

        sess = requests.Session()
        sess.trust_env = False
        with open(image_path, "rb") as f:
            resp = sess.post(
                f"{self.studio.comfy_url}/upload/image",
                files={"image": (image_path.name, f, "image/png")},
                data={"subfolder": subfolder, "overwrite": "true" if overwrite else "false"},
                timeout=30,
            )
        resp.raise_for_status()
        info = resp.json()
        name = info["name"]
        sub = info.get("subfolder", "")
        return f"{sub}/{name}" if sub else name

    def get_object_info(self, node_class: str | None = None) -> dict[str, Any]:
        suffix = f"/object_info/{urllib.parse.quote(node_class)}" if node_class else "/object_info"
        with self._open_url(f"{self.studio.comfy_url}{suffix}", timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def run_workflow(
        self,
        workflow: dict[str, Any],
        output_dir: Path,
        *,
        filename_prefix: str = "gen",
        workflow_name: str = "workflow",
        seed: int = 42,
        timeout_sec: int = 300,
    ) -> GenerationResult:
        """Submit an API-format workflow JSON, wait via WebSocket, and save outputs locally."""
        self.ensure_server()
        output_dir.mkdir(parents=True, exist_ok=True)
        client_id = str(uuid.uuid4())
        ws_url = f"ws://{self.studio.comfy_host}:{self.studio.comfy_port}/ws?clientId={client_id}"
        import os

        saved_proxies = {k: os.environ.pop(k) for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY") if k in os.environ}
        try:
            ws = websocket.create_connection(ws_url, timeout=timeout_sec)
        finally:
            os.environ.update(saved_proxies)

        t0 = time.time()
        try:
            payload = {"prompt": copy.deepcopy(workflow), "client_id": client_id}
            req = urllib.request.Request(
                f"{self.studio.comfy_url}/prompt",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            try:
                with self._open_url(req, timeout=30) as resp:
                    queued = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                body = err.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"ComfyUI rejected prompt ({err.code}): {body}") from err

            prompt_id = queued["prompt_id"]
            while True:
                if time.time() - t0 > timeout_sec:
                    raise TimeoutError(f"ComfyUI prompt {prompt_id} timed out after {timeout_sec}s")
                raw = ws.recv()
                if not isinstance(raw, str):
                    continue
                msg = json.loads(raw)
                mtype = msg.get("type")
                mdata = msg.get("data", {})
                if mtype == "execution_error" and mdata.get("prompt_id") == prompt_id:
                    raise RuntimeError(
                        f"ComfyUI execution error in node {mdata.get('node_type')}: "
                        f"{mdata.get('exception_message')}"
                    )
                if mtype == "executing" and mdata.get("node") is None and mdata.get("prompt_id") == prompt_id:
                    break
        finally:
            ws.close()

        with self._open_url(f"{self.studio.comfy_url}/history/{prompt_id}", timeout=30) as resp:
            history = json.loads(resp.read().decode("utf-8")).get(prompt_id, {})

        saved: list[Path] = []
        outputs = history.get("outputs", {})
        img_idx = 0
        for _node_id, node_out in outputs.items():
            for img_meta in node_out.get("images", []):
                params = urllib.parse.urlencode({
                    "filename": img_meta["filename"],
                    "subfolder": img_meta.get("subfolder", ""),
                    "type": img_meta.get("type", "output"),
                })
                with self._open_url(f"{self.studio.comfy_url}/view?{params}", timeout=30) as img_resp:
                    raw_bytes = img_resp.read()
                ext = Path(img_meta["filename"]).suffix or ".png"
                suffix = f"_{img_idx}" if img_idx > 0 else ""
                dest = output_dir / f"{filename_prefix}{suffix}{ext}"
                dest.write_bytes(raw_bytes)
                saved.append(dest)
                img_idx += 1

        if not saved:
            raise RuntimeError(f"ComfyUI prompt {prompt_id} produced zero image outputs")

        return GenerationResult(
            prompt_id=prompt_id,
            output_paths=saved,
            elapsed_sec=round(time.time() - t0, 2),
            seed=seed,
            workflow_name=workflow_name,
        )
