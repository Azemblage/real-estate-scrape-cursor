#!/usr/bin/env bash
# Create venv, install deps, run Kimi CLI (serve or prompt).
set -e
cd "$(dirname "$0")"

if [[ ! -d .venv ]]; then
  echo "Creating .venv..."
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt

exec python cli.py "$@"
