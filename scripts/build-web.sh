#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/app/build/site"

cd "$root/app"
flutter build web --release --no-web-resources-cdn --base-href /app/
mkdir -p "$out/app"
cp -R build/web/. "$out/app/"
cp -R landing/. "$out/"
echo "$out"
