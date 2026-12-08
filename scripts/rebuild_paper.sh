#!/bin/zsh
# Rebuild bilingual PDFs and 150-DPI README previews.
set -euo pipefail
cd "$(dirname "$0")/.."

uv run --with reportlab python paper/build_pdf.py --lang zh
uv run --with reportlab python paper/build_pdf.py --lang en
mkdir -p paper/preview
rm -f paper/preview/paper_zh_p*.png paper/preview/paper_en_p*.png
pdftoppm -png -r 150 paper/paper_zh.pdf paper/preview/paper_zh
pdftoppm -png -r 150 paper/paper_en.pdf paper/preview/paper_en
for lang in zh en; do
  for img in paper/preview/paper_${lang}-*.png; do
    page="${img##*-}"
    page="${page%.png}"
    page=$((10#${page}))
    mv "$img" "paper/preview/paper_${lang}_p${page}.png"
  done
done

echo "Paper PDFs and previews rebuilt."
cp paper/paper_en.pdf docs/paper_en.pdf
cp paper/paper_zh.pdf docs/paper_zh.pdf
echo "Synced latest PDFs to docs/."
