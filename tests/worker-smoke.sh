#!/usr/bin/env bash
set -euo pipefail
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/mq-hal-worker-pycache"
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -p worker_test.py
