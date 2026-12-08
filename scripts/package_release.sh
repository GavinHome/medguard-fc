#!/bin/zsh
# Build a local release package without secrets, datasets, model weights, or caches.
# Usage: ./scripts/package_release.sh [version] [output-root]
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="${1:-v0.1.0}"
OUT_ROOT="${2:-release}"
PKG="${OUT_ROOT}/medguard-fc-${VERSION}"

if [ -e "$PKG" ]; then
  echo "package directory already exists: $PKG" >&2
  exit 1
fi
mkdir -p "$PKG"

rsync -a \
  --exclude='.env' \
  --exclude='data/' \
  --exclude='models' \
  --exclude='.venv/' \
  --exclude='.git/' \
  --exclude='evals/results/' \
  --exclude='*.pyc' \
  --exclude='__pycache__/' \
  README.md PLAN.md NAMING.md RELEASE_CHECKLIST.md RELEASE_NOTES.md LICENSE \
  MODEL_CARD.md DATASET_CARD.md CITATION.cff \
  pyproject.toml uv.lock .env.example .gitignore \
  configs scripts tests autodl evals paper docs notes \
  "$PKG/"

(
  cd "$PKG"
  find . -type f ! -name 'MANIFEST.sha256' -print0 \
    | sort -z \
    | xargs -0 shasum -a 256 > MANIFEST.sha256
)

tar -czf "${OUT_ROOT}/medguard-fc-${VERSION}.tar.gz" \
  -C "$OUT_ROOT" "medguard-fc-${VERSION}"
(
  cd "$OUT_ROOT"
  zip -qr "medguard-fc-${VERSION}.zip" "medguard-fc-${VERSION}"
)

echo "Release package built:"
echo "  $PKG"
echo "  ${OUT_ROOT}/medguard-fc-${VERSION}.tar.gz"
echo "  ${OUT_ROOT}/medguard-fc-${VERSION}.zip"
