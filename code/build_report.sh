#!/bin/sh
# Builds the report: Markdown -> HTML (pandoc) -> PDF (Chrome headless).
set -e
cd "$(dirname "$0")/../report"
pandoc 00_title.md 03_related_work.md 04_experimental_model.md 05_case_study.md 99_references.md \
  --standalone --embed-resources --mathml --css style.css --resource-path=.:.. -o report.html
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/report.pdf" \
  "file://$PWD/report.html" 2>/dev/null
echo "built report/report.pdf"
