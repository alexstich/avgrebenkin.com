#!/usr/bin/env bash
# Сверка переводов всех исследований: research/*/src/check.py по очереди. Код 1, если хоть одна красная.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
rc=0
for f in research/*/src/check.py; do
  echo "== $f"
  python3 -I "$f" || rc=1
done
exit $rc
