#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"

if [[ $# -gt 2 ]]; then
  printf 'Usage: %s [input-dir] [output-dir]\n' "$0" >&2
  exit 2
fi

input_dir="${1:-$project_root/input}"
output_dir="${2:-$project_root/output}"
extra_args=("${@:3}")

exec "$project_root/.venv/bin/python" "$project_root/scripts/convert.py" "$input_dir" "$output_dir" "${extra_args[@]}"
