#!/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")" && pwd -P)"
echo "Opening saved offline dashboard (no Python installation needed)."
/usr/bin/open "$ROOT/app/dashboard.html"
