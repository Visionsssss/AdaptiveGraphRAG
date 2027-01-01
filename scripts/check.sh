#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
bash -n deploy/select-device
for file in start stop start-legacy deploy/desktop-click deploy/stack; do
  test -x "$file"
  bash -n "$file"
done
for suite in first_run desktop accelerator web; do
  python3 -B "tests/test_${suite}.py"
done
for report in check museum ocr; do
  python3 -B "benchmarks/$report.py"
done
python3 -B scripts/check_docs.py
