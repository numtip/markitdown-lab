#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"

if [[ $# -lt 1 || $# -gt 2 ]]; then
  printf 'Usage: %s <input-file> [output-dir]\n' "$0" >&2
  exit 2
fi

input_path="$1"
output_dir="${2:-$project_root/output}"
extra_args=("${@:3}")

exec "$project_root/.venv/bin/python" "$project_root/scripts/convert.py" "$input_path" "$output_dir" "${extra_args[@]}"
