#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
PY="${ROOT_DIR}/.venv/bin/python"

NOVEL="my_house_of_horrors"
CHAPTER=""
EXTRA_ARGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --novel)
      NOVEL="$2"
      shift 2
      ;;
    --chapter)
      CHAPTER="$2"
      shift 2
      ;;
    *)
      EXTRA_ARGS+=("$1")
      shift
      ;;
  esac
done

if [[ -z "$CHAPTER" ]]; then
  echo "Usage: $0 --chapter chapter_001 [--novel my_house_of_horrors] [--preview] [--skip-generate] [--skip-render]"
  exit 1
fi

exec "$PY" -m ai_visual_studio.cli run-chapter --novel "$NOVEL" --chapter "$CHAPTER" "${EXTRA_ARGS[@]}"
