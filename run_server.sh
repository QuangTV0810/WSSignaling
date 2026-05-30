#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

CONFIG_FILE=".conf"
if [ ! -f .conf ]; then
  CONFIG_FILE=".default.conf"
  echo "Using default configuration: .default.conf"
fi

if [ ! -d .venv ]; then
  python3 -m venv .venv
  echo "Created Python virtual environment .venv"
fi

# shellcheck source=/dev/null
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

exec python3 main.py --config "$CONFIG_FILE" "$@"
