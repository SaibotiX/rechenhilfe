#!/usr/bin/env bash
# Rebuilds the user guide:  docs/anleitung/anleitung.html  ->  ANLEITUNG.pdf (repository root, build output)
#                                                         ->  docs/anleitung/ANLEITUNG.md
# Needs: Google Chrome (or Chromium, variable CHROME), pdftotext (poppler-utils), Python 3.
# Python: $PYTHON if set, else the project's .venv if present, else python3 from PATH.
#
#   docs/anleitung/build_pdf.sh              PDF + Markdown
#   docs/anleitung/build_pdf.sh --nur-md     Markdown only (no Chrome needed)
#   docs/anleitung/build_pdf.sh --bilder     regenerate the screenshots first
#   docs/anleitung/build_pdf.sh --vorschau   additionally every page as PNG (build/anleitung/seiten/)
#   docs/anleitung/build_pdf.sh --help       all options
#
# The screenshots are regenerated automatically when build/mathe.lua (the finished script with
# the whole library) is newer than img/shots.json; --ohne-bilder prevents that.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
if [ ! -x "$PY" ] && ! command -v "$PY" >/dev/null 2>&1; then
  PY="$(command -v python3)"
fi
cd "$ROOT"
echo "Building the user guide ($PY)"
exec "$PY" "$HERE/build_guide.py" "$@"
