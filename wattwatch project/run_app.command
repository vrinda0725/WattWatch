#!/bin/bash
source "$(dirname "$0")/scripts/mac_common.sh"
echo "=== WATTWATCH | START DASHBOARD ==="
ensure_environment
if [ ! -s "$ROOT/app/dashboard.html" ]; then run_pipeline; else echo "Using saved pipeline results."; fi
launch_app
