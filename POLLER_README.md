# PDF Highlight Poller

A Python script that monitors a directory for PDF files, extracts highlights, and maintains a Markdown file with all highlights organized by document.

## Features

- **Idempotent processing**: Tracks processed files and their modification times to avoid reprocessing unchanged files
- **Efficient file checking**: Uses modification time and file size to determine if files need reprocessing
- **Optimized PDF processing**: Only extracts highlights, not full text, for faster processing
- **Continuous monitoring**: Polls the source directory at regular intervals
- **Markdown output**: Generates a clean Markdown file with highlights grouped by document
- **File copying**: Copies processed PDFs to the target directory
- **State persistence**: Maintains state across restarts to ensure idempotent operation
- **Graceful shutdown**: Handles SIGINT/SIGTERM signals for clean shutdown

## Usage

### Using the wrapper script (recommended):

```bash
# Run once and exit
./run_poller.sh ~/Downloads ~/Documents/pdf_highlights --once

# Run continuously (polls every 30 seconds)
./run_poller.sh ~/Downloads ~/Documents/pdf_highlights

# Custom polling interval (60 seconds)
./run_poller.sh ~/Downloads ~/Documents/pdf_highlights --poll-interval 60

# Custom markdown filename
./run_poller.sh ~/Downloads ~/Documents/pdf_highlights --markdown-file "my_highlights.md"
```

### Using Python directly:

```bash
# Run once and exit
/Users/mvanmidd/.virtualenvs/highlight_reader/bin/python pdf_poller.py ~/Downloads ~/Documents/pdf_highlights --once

# Run continuously
/Users/mvanmidd/.virtualenvs/highlight_reader/bin/python pdf_poller.py ~/Downloads ~/Documents/pdf_highlights
```

## Arguments

- `source_dir`: Directory to monitor for PDF files
- `target_dir`: Directory to store processed PDFs and markdown file
- `--markdown-file`: Name of the markdown file (default: highlights.md)
- `--state-file`: Name of the state file (default: .poller_state.json)
- `--poll-interval`: Polling interval in seconds (default: 30)
- `--once`: Run once and exit (don't poll continuously)

## Output

The script creates several files in the target directory:

- `highlights.md`: Markdown file containing all highlights organized by document
- `*.pdf`: Copies of processed PDF files
- `.poller_state.json`: State file tracking processed files and their metadata
- `poller.log`: Log file with processing information

### Markdown Format

The generated markdown file has the following structure:

```markdown
# PDF Highlights

*Last updated: 2025-10-19 21:59:42*

## Document Name 1

- **Page 1** (Author): Highlighted text here
- **Page 2** (Author): Another highlighted text

## Document Name 2

- **Page 3** (Author): More highlighted text
```

Documents are sorted in reverse chronological order (most recently processed first).

## State Management

The poller maintains a state file (`.poller_state.json`) that tracks:

- Processed files and their modification times
- File sizes (to detect changes)
- Processing timestamps
- All extracted highlights for markdown generation

This ensures that:
- Files are only reprocessed if they've been modified
- The markdown file contains all highlights from all processed files
- The system can be restarted without losing state

## Efficiency Features

The poller is designed for efficiency and minimal resource usage:

- **Smart file checking**: Only checks modification time first (fast), then file size if needed
- **Highlight-only extraction**: Extracts only highlights from PDFs, not full text content
- **Minimal state storage**: State file only stores file metadata and highlights, not full PDF content
- **Non-recursive scanning**: Only looks for PDFs directly in the source directory
- **Idempotent operation**: Skips files that haven't changed since last processing

This makes the poller suitable for continuous monitoring without significant system impact.

## Idempotent Operation

The poller is designed to be idempotent:

1. **File tracking**: Only processes files that haven't been processed or have been modified since last processing
2. **State persistence**: Maintains state across restarts
3. **Duplicate handling**: Handles duplicate filenames by adding timestamps
4. **Graceful shutdown**: Can be stopped and restarted without issues

## Logging

The script logs to both:
- Console output (stdout)
- Log file (`poller.log` in the target directory)

Log levels include INFO for normal operation and ERROR for issues.

## Example Workflow

1. **Setup**: Create target directory and run the poller
   ```bash
   mkdir -p ~/Documents/pdf_highlights
   ./run_poller.sh ~/Downloads ~/Documents/pdf_highlights --once
   ```

2. **Continuous monitoring**: Run the poller in the background
   ```bash
   nohup ./run_poller.sh ~/Downloads ~/Documents/pdf_highlights > /dev/null 2>&1 &
   ```

3. **Check results**: View the generated markdown file
   ```bash
   cat ~/Documents/pdf_highlights/highlights.md
   ```

## Requirements

- Python 3.9+
- highlight_reader package (installed in virtualenv)
- PyMuPDF, pdfplumber, and other dependencies from highlight_reader

The script uses the existing `highlight_reader.api.HighlightExtractor` class for PDF processing.
