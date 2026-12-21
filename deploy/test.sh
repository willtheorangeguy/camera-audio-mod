#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for script in deploy/*.sh; do bash -n "$script"; done
python -m json.tool deploy/grafana.json >/dev/null
python -m compileall -q camaudiomod tests
python -m pytest -q
if command -v node >/dev/null; then node --check camaudiomod/static/app.js; fi
