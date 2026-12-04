#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
"$py" -c 'import sys; assert sys.version_info[:2] == (3,12), "Python 3.12 requis"'
"$py" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
echo "Installation terminée. Lancez ./scripts/demarrer.sh"
