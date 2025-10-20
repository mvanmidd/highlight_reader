#!/bin/bash
# PDF Highlight Poller Wrapper
# This script runs the PDF poller using the highlight_reader virtualenv

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Path to the virtualenv
VENV_PYTHON="/Users/mvanmidd/.virtualenvs/highlight_reader/bin/python"

# Path to the poller script
POLLER_SCRIPT="$SCRIPT_DIR/pdf_poller.py"

# Check if virtualenv exists
if [ ! -f "$VENV_PYTHON" ]; then
    echo "Error: Virtualenv not found at $VENV_PYTHON"
    echo "Please make sure the highlight_reader virtualenv is set up correctly."
    exit 1
fi

# Check if poller script exists
if [ ! -f "$POLLER_SCRIPT" ]; then
    echo "Error: Poller script not found at $POLLER_SCRIPT"
    exit 1
fi

# Run the poller with all arguments passed to this script
exec "$VENV_PYTHON" "$POLLER_SCRIPT" "$@"
