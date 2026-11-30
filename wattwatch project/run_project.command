#!/bin/bash
source "$(dirname "$0")/scripts/mac_common.sh"
echo "=== WATTWATCH | AUTOMATIC SETUP AND DEMO ==="
ensure_environment
run_pipeline "$@"
launch_app
