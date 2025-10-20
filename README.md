# Highlight Reader

A Python utility for extracting highlighted text from PDF documents created with macOS Preview.

## Features

- Extract all text content from PDF files
- Extract highlight annotations and metadata
- Support for both individual PDF files and directories
- Multiple output formats (text, JSON, CSV)
- Command-line interface for easy usage

## Installation

### Development Installation

```bash
# Clone or download the project
cd highlight_reader

# Install in development mode
pip install -e .
```

### From Source

```bash
pip install -r requirements.in
```

## Usage

### Command Line Interface

```bash
# Extract highlights from a single PDF
highlight-reader document.pdf

# Extract highlights from all PDFs in a directory
highlight-reader /path/to/pdf/directory

# Save results to a file
highlight-reader document.pdf -o highlights.txt

# Output in JSON format
highlight-reader document.pdf --format json -o highlights.json

# Output in CSV format
highlight-reader document.pdf --format csv -o highlights.csv

# Verbose output
highlight-reader document.pdf --verbose
```

### Library Usage

```python
from highlight_reader.cli import HighlightExtractor

extractor = HighlightExtractor()

# Extract all text from a PDF
text = extractor.extract_text("document.pdf")

# Extract highlight metadata
highlights = extractor.extract_highlights("document.pdf")

# Get just the highlighted snippets
snippets = extractor.get_highlighted_snippets("document.pdf")

# Process entire PDF (text + highlights)
result = extractor.process_pdf("document.pdf")
```

## Requirements

- Python 3.8+
- PyMuPDF (fitz)
- pdfplumber
- PyPDF2
- pdfminer.six
- click

## Output Formats

### Text Format (default)
```
=== document.pdf ===
1. This is the first highlighted text snippet
2. This is the second highlighted text snippet
```

### JSON Format
```json
[
  {
    "file_path": "document.pdf",
    "full_text": "Complete document text...",
    "highlights": [
      {
        "page": 1,
        "text": "Highlighted text snippet",
        "rect": {"x0": 100, "y0": 200, "x1": 300, "y1": 220},
        "author": "User Name",
        "content": "",
        "type": "highlight"
      }
    ],
    "highlighted_snippets": ["Highlighted text snippet"]
  }
]
```

### CSV Format
```csv
File,Page,Text,Author
document.pdf,1,Highlighted text snippet,User Name
```

## Notes

- This tool is specifically designed to work with PDFs created or annotated using macOS Preview
- Highlight extraction relies on PDF annotation metadata
- Some PDFs may not have highlight information if they weren't created with compatible tools
- The tool attempts to clean up text by removing excessive whitespace

## License

MIT License
