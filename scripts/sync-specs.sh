#!/usr/bin/env bash
# Pull vendored specs, then reapply local corrections to them.
set -euo pipefail

cd "$(dirname "$0")/.."

vendir sync
python3 scripts/patch_cx_swagger.py
