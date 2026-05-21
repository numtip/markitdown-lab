#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
python_bin="$project_root/.venv/bin/python"

if [[ ! -x "$python_bin" ]]; then
  printf 'Missing virtual environment: %s\n' "$python_bin" >&2
  exit 1
fi

printf 'Project root: %s\n' "$project_root"
printf 'Python: '
"$python_bin" --version
printf 'pip: '
"$python_bin" -m pip --version
"$python_bin" - <<'PY'
from importlib.metadata import version

packages = [
    "markitdown",
    "magika",
    "pdfplumber",
    "pandas",
]

for package_name in packages:
    try:
        print(f"{package_name}: {version(package_name)}")
    except Exception as exc:  # noqa: BLE001
        print(f"{package_name}: missing ({exc})")
PY

"$python_bin" - <<'PY'
import sqlite3

print(f"sqlite3 module: {sqlite3.sqlite_version}")
PY

if command -v ffmpeg >/dev/null 2>&1; then
  printf 'ffmpeg: available\n'
else
  printf 'ffmpeg: not found (audio support may be limited)\n'
fi
