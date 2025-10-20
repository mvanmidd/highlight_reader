# Test Suite for highlight-reader

This directory contains comprehensive unit and integration tests for the highlight-reader project.

## Test Structure

- **`test_highlight_reader.py`**: Unit tests for the core functionality
  - `TestHighlightExtractor`: Tests for PDF text extraction and highlight extraction
  - `TestSetupLogger`: Tests for logging configuration
  - `TestFindPdfFiles`: Tests for PDF file discovery
  - `TestIntegration`: Integration tests using real PDF files

- **`test_cli_integration.py`**: CLI integration tests
  - Tests for CLI command-line interface
  - Tests for various output formats (text, JSON, CSV)
  - Tests for file and directory input
  - Tests for error handling

- **`conftest.py`**: Pytest configuration and shared fixtures
  - `test_pdf_path`: Path to test PDF file
  - `temp_pdf_path`: Temporary PDF file path for testing
  - `extractor`: HighlightExtractor instance

- **`resources/`**: Test fixtures
  - `AJPH.2016.303545.pdf`: Real PDF file with highlights for integration testing

## Running Tests

### Run all tests:
```bash
pytest tests/
```

### Run with verbose output:
```bash
pytest tests/ -v
```

### Run specific test file:
```bash
pytest tests/test_highlight_reader.py
```

### Run specific test class:
```bash
pytest tests/test_highlight_reader.py::TestHighlightExtractor
```

### Run specific test:
```bash
pytest tests/test_highlight_reader.py::TestHighlightExtractor::test_extract_text_success
```

### Run with coverage:
```bash
pytest tests/ --cov=highlight_reader --cov-report=term-missing
```

### Run with coverage HTML report:
```bash
pytest tests/ --cov=highlight_reader --cov-report=html
```

## Test Coverage

Current test coverage: **67%**

Coverage details:
- `highlight_reader/__init__.py`: 100%
- `highlight_reader/cli.py`: 67% (CLI main function not fully covered by unit tests, but tested via CLI integration tests)

## Adding New Tests

When adding new tests:

1. **Unit tests**: Add to `test_highlight_reader.py` for testing individual functions and methods
2. **CLI integration tests**: Add to `test_cli_integration.py` for testing the CLI interface
3. **Test fixtures**: Add new PDF files to `resources/` directory if needed

## Test Fixtures

The test suite uses a real PDF file (`AJPH.2016.303545.pdf`) that contains:
- 1 highlight annotation
- Multi-line highlighted text
- Highlight metadata (author, color, vertices)

This ensures that the tests verify real-world functionality with actual macOS Preview PDF annotations.

