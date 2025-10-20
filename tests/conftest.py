"""
Pytest configuration for highlight_reader tests
"""

import pytest
import tempfile
import os
from pathlib import Path


@pytest.fixture
def test_pdf_path():
    """Fixture providing path to test PDF file."""
    pdf_path = Path(__file__).parent / "resources" / "AJPH.2016.303545.pdf"
    if not pdf_path.exists():
        pytest.skip("Test PDF file not found")
    return pdf_path


@pytest.fixture
def temp_pdf_path():
    """Fixture providing a temporary PDF file path."""
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


@pytest.fixture
def extractor():
    """Fixture providing a HighlightExtractor instance."""
    from highlight_reader.api import HighlightExtractor
    return HighlightExtractor()
