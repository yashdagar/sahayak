#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
part="${1:-all}"

backend() {
  echo "== backend"
  cd "$root/backend"
  uv sync --frozen
  uv run ruff check .
  uv run ruff format --check .
  uv run mypy src tests
  uv run pytest -q
}

app() {
  echo "== app"
  cd "$root/app"
  flutter pub get
  dart format --output=none --set-exit-if-changed lib test
  flutter analyze
  flutter test
}

case "$part" in
  backend) backend ;;
  app) app ;;
  all) backend; app ;;
  *) echo "usage: scripts/check.sh [backend|app|all]" >&2; exit 2 ;;
esac
echo "== all checks passed"
