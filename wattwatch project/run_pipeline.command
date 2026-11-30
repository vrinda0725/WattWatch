#!/bin/bash
source "$(dirname "$0")/scripts/mac_common.sh"
echo "=== WATTWATCH | RUN AI PIPELINE ==="
ensure_environment
run_pipeline "$@"
echo "Next: double-click run_app.command to view the dashboard."
