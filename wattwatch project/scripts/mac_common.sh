#!/bin/bash
# Shared Mac launcher functions. Installs only in this project's own directory.
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"
RUNTIME="$ROOT/.runtime"
ENV_DIR="$ROOT/.venv"
PY="$ENV_DIR/bin/python"
UV="$RUNTIME/bin/uv"
export UV_PYTHON_INSTALL_DIR="$RUNTIME/python"
export UV_CACHE_DIR="$RUNTIME/cache"
unset UV_PYTHON_PREFERENCE # Avoid conflict with --managed-python on uv 0.13.x.
export UV_NO_MODIFY_PATH=1
export PYTHONUNBUFFERED=1
export MPLBACKEND=Agg
export MPLCONFIGDIR="$RUNTIME/matplotlib"
export UV_INDEX_URL=https://pypi.org/simple

finish() {
    status=$?
    if [ "$status" -ne 0 ]; then
        echo
        echo "WattWatch could not finish (exit $status)."
        echo "Read the error above. Check that internet access and disk space are available."
        echo "The saved dashboard can still be opened with open_dashboard.command."
    fi
    if [ -t 0 ]; then
        echo
        read -r -p "Press Return to close this Terminal window..." _ || true
    fi
}
trap finish EXIT

environment_ready() {
    [ -x "$PY" ] && "$PY" -c 'import sys, numpy, pandas, sklearn, matplotlib; assert sys.version_info[:2] == (3,12); assert (numpy.__version__,pandas.__version__,sklearn.__version__,matplotlib.__version__) == ("2.3.5","2.2.3","1.8.0","3.10.8")' >/dev/null 2>&1
}

ensure_environment() {
    echo "[1/3] Checking Python and AI dependencies..."
    mkdir -p "$RUNTIME/bin" "$MPLCONFIGDIR"
    if environment_ready; then
        echo "Python 3.12 and pinned libraries already ready; no downloads needed."
        return
    fi
    if [ ! -x "$UV" ]; then
        echo "Downloading the official Astral uv installer (no administrator access required)."
        /usr/bin/curl --fail --location --silent --show-error --retry 2 --connect-timeout 20             https://astral.sh/uv/install.sh -o "$RUNTIME/install-uv.sh"
        UV_UNMANAGED_INSTALL="$RUNTIME/bin" /bin/sh "$RUNTIME/install-uv.sh"
    fi
    if [ ! -x "$UV" ]; then echo "uv installation did not create the expected executable."; return 1; fi
    echo "Preparing managed Python 3.12 in the project (native Apple Silicon on M-series Macs)."
    # Downloads a matching Python build automatically, with no global Python required.
    "$UV" venv --clear --python 3.12 --managed-python "$ENV_DIR"
    echo "Installing NumPy, pandas, scikit-learn and Matplotlib from PyPI..."
    "$UV" pip install --python "$PY" --only-binary :all: -r "$ROOT/requirements.txt"
    if ! environment_ready; then echo "Python or dependency version check failed."; return 1; fi
    "$PY" -c 'import platform,sys; print("Ready:",sys.version.split()[0],platform.machine())'
}

run_pipeline() {
    echo "[2/3] Running data generation, preprocessing, baseline, AI model and evaluation..."
    "$PY" "$ROOT/src/pipeline.py" "$@"
    echo "Pipeline finished successfully. Results are in results/."
}

launch_app() {
    echo "[3/3] Starting WattWatch on localhost..."
    "$PY" "$ROOT/app/server.py"
}
