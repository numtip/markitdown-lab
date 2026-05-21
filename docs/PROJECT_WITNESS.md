# Project Witness

## Created Paths

- `input/`
- `output/`
- `scripts/`
- `docs/`
- `samples/`
- `logs/`
- `.venv/`

## Installed Versions

- Python 3.12.3
- pip 26.1.1
- setuptools 82.0.1
- wheel 0.47.0
- markitdown 0.1.5

## Commands Run

- `rtk bash -lc 'set -euo pipefail; project=/mnt/f/ProjectAI/markitdown-lab; mkdir -p "$project"; cd "$project"; printf "PWD=%s\n" "$PWD"; python3.12 --version || python3 --version; command -v uv || true; command -v pip || true; ls -la'`
- `rtk bash -lc 'set -euo pipefail; project=/mnt/f/ProjectAI/markitdown-lab; cd "$project"; mkdir -p input output scripts docs samples logs; python3.12 -m venv .venv; .venv/bin/python -m pip install --upgrade pip setuptools wheel; .venv/bin/python -m pip install "markitdown[all]"'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; .venv/bin/python - <<"PY"\nfrom markitdown import MarkItDown\nmd = MarkItDown()\nprint(type(md).__name__)\nresult = md.convert("/tmp/markitdown_probe.txt")\nprint(type(result).__name__)\nprint(hasattr(result, "text_content"), hasattr(result, "title"))\nPY'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; rm -rf output/* logs/*; touch output/.gitkeep logs/.gitkeep; ./scripts/convert_batch.sh samples/smoke output && find output -maxdepth 2 -type f | sort'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; rm -rf output/* logs/*; touch output/.gitkeep logs/.gitkeep; .venv/bin/python scripts/convert.py samples/smoke output --profile ai-ready --embed --db-path output/index.db'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; .venv/bin/python scripts/convert.py --watch --profile archive --watch-interval 1 input/dropbox output --db-path output/index.db'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; rm -rf output/* logs/* exports/*; touch output/.gitkeep logs/.gitkeep; .venv/bin/python scripts/convert.py samples/smoke output --profile ai-ready --embed --db-path output/index.db; .venv/bin/python scripts/query.py --db-path output/index.db --summary; .venv/bin/python scripts/query.py --db-path output/index.db --query "watch note" --limit 3 --json; .venv/bin/python scripts/export.py --db-path output/index.db --format bundle --output-dir exports --limit 20; .venv/bin/python -m py_compile scripts/ui.py'`
- `rtk bash -lc 'set -euo pipefail; cd /mnt/f/ProjectAI/markitdown-lab; .venv/bin/streamlit run scripts/ui.py --server.headless true --server.port 8503 --browser.gatherUsageStats false'`

## Smoke Test Result

Successful. The batch ingest produced `output/index.db`, `output/MANIFEST.csv`, `output/MANIFEST.json`, `output/chunks.jsonl`, `logs/conversion_report.md`, and `output/ocr_queue/scanned.png.md`.

The smoke set exercised duplicate detection, unsupported-file failure tracking, OCR queueing, chunking, local embeddings, query summaries, semantic search, bundle export, and the new `runs` history row.

The Streamlit UI also booted successfully in headless mode on port 8503 after the code compile check.

## Next Recommended Step

Add a committed sample set under `samples/` and wire a small Git hook or CI job that runs `scripts/check_env.sh`, the ingest/query/export smoke, and a UI startup check on every change.
