#!/bin/bash
# Example script to run the PDF poller continuously on Downloads directory

# Configuration
SOURCE_DIR="$HOME/Downloads"
TARGET_DIR="$HOME/Documents/pdf_highlights"
POLL_INTERVAL=60  # Check every 60 seconds

# Create target directory if it doesn't exist
mkdir -p "$TARGET_DIR"

echo "Starting PDF Highlight Poller..."
echo "Source: $SOURCE_DIR"
echo "Target: $TARGET_DIR"
echo "Poll interval: $POLL_INTERVAL seconds"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Run the poller
cd "$(dirname "$0")"
./run_poller.sh "$SOURCE_DIR" "$TARGET_DIR" --poll-interval "$POLL_INTERVAL"
