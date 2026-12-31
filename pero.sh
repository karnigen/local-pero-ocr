#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR="$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")"
PYTHON="$PROJECT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  printf 'Error: PERO environment not found. Run: uv sync --project "%s"\n' "$PROJECT_DIR" >&2
  exit 1
fi

exec "$PYTHON" "$PROJECT_DIR/main.py" "$@"
