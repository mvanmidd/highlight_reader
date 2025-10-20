"""
Unit tests for highlight_reader
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import logging

from highlight_reader.api import HighlightExtractor
from highlight_reader.cli import setup_logger, find_pdf_files


class TestHighlightExtractor:
    """Test cases for the HighlightExtractor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.extractor = HighlightExtractor()
        self.test_pdf_path = Path(__file__).parent / "resources" / "AJPH.2016.303545.pdf"
    
    def test_init(self):
        """Test HighlightExtractor initialization."""
        assert self.extractor.supported_formats == ['.pdf']
    
    def test_extract_text_success(self):
        """Test successful text extraction."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        text = self.extractor.extract_text(str(self.test_pdf_path))
        
        assert isinstance(text, str)
        assert len(text) > 0
        # Check for some expected content from the PDF
        assert "child maltreatment" in text.lower()
        assert "38.1%" in text
    
    def test_extract_text_file_not_found(self):
        """Test text extraction with non-existent file."""
        with pytest.raises(Exception, match="Error extracting text"):
            self.extractor.extract_text("nonexistent.pdf")
    
    def test_extract_highlights_success(self):
        """Test successful highlight extraction."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        highlights = self.extractor.extract_highlights(str(self.test_pdf_path), verbose=False)
        
        assert isinstance(highlights, list)
        assert len(highlights) == 1  # We know this PDF has one highlight
        
        highlight = highlights[0]
        assert highlight['page'] == 1
        assert highlight['author'] == 'Mark Van'
        assert highlight['type'] == 'highlight'
        assert 'The most recent wave' in highlight['text']
        assert '38.1%' in highlight['text']
        assert 'through age 17 years' in highlight['text']
        
        # Check rectangle coordinates
        rect = highlight['rect']
        assert 'x0' in rect
        assert 'y0' in rect
        assert 'x1' in rect
        assert 'y1' in rect
    
    def test_extract_highlights_file_not_found(self):
        """Test highlight extraction with non-existent file."""
        with pytest.raises(Exception, match="Error extracting highlights"):
            self.extractor.extract_highlights("nonexistent.pdf", verbose=False)
    
    def test_get_highlighted_snippets(self):
        """Test getting highlighted snippets."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        snippets = self.extractor.get_highlighted_snippets(str(self.test_pdf_path))
        
        assert isinstance(snippets, list)
        assert len(snippets) == 1
        assert 'The most recent wave' in snippets[0]
    
    def test_process_pdf(self):
        """Test complete PDF processing."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = self.extractor.process_pdf(str(self.test_pdf_path), verbose=False)
        
        assert isinstance(result, dict)
        assert 'file_path' in result
        assert 'full_text' in result
        assert 'highlights' in result
        assert 'highlighted_snippets' in result
        
        assert len(result['highlights']) == 1
        assert len(result['highlighted_snippets']) == 1
        assert result['file_path'] == str(self.test_pdf_path)
    
    def test_extract_highlight_info_with_vertices(self):
        """Test highlight info extraction with vertices."""
        # Mock annotation with vertices
        mock_annot = Mock()
        mock_annot.type = (8, 'Highlight')
        mock_annot.rect = Mock()
        mock_annot.rect.x0 = 100
        mock_annot.rect.y0 = 200
        mock_annot.rect.x1 = 300
        mock_annot.rect.y1 = 220
        mock_annot.vertices = [
            (100, 200), (300, 200), (100, 220), (300, 220)
        ]
        mock_annot.info = {'title': 'Test User', 'content': 'Test content'}
        
        # Mock page
        mock_page = Mock()
        mock_page.get_textbox.return_value = "Test highlighted text"
        
        result = self.extractor._extract_highlight_info(mock_annot, 0, mock_page, verbose=False)
        
        assert result is not None
        assert result['text'] == "Test highlighted text"
        assert result['author'] == 'Test User'
        assert result['page'] == 1
        assert result['type'] == 'highlight'
    
    def test_extract_highlight_info_no_vertices(self):
        """Test highlight info extraction without vertices."""
        # Mock annotation without vertices
        mock_annot = Mock()
        mock_annot.type = (8, 'Highlight')
        mock_annot.rect = Mock()
        mock_annot.rect.x0 = 100
        mock_annot.rect.y0 = 200
        mock_annot.rect.x1 = 300
        mock_annot.rect.y1 = 220
        mock_annot.vertices = None
        mock_annot.info = {'title': 'Test User', 'content': 'Test content'}
        
        # Mock page
        mock_page = Mock()
        mock_page.get_textbox.return_value = "Test highlighted text"
        
        result = self.extractor._extract_highlight_info(mock_annot, 0, mock_page, verbose=False)
        
        assert result is not None
        assert result['text'] == "Test highlighted text"
        assert result['author'] == 'Test User'
    
    def test_extract_highlight_info_empty_text(self):
        """Test highlight info extraction with empty text."""
        # Mock annotation
        mock_annot = Mock()
        mock_annot.type = (8, 'Highlight')
        mock_annot.rect = Mock()
        mock_annot.rect.x0 = 100
        mock_annot.rect.y0 = 200
        mock_annot.rect.x1 = 300
        mock_annot.rect.y1 = 220
        mock_annot.vertices = None
        mock_annot.info = {'title': 'Test User', 'content': 'Test content'}
        
        # Mock page returning empty text
        mock_page = Mock()
        mock_page.get_textbox.return_value = ""
        
        result = self.extractor._extract_highlight_info(mock_annot, 0, mock_page, verbose=False)
        
        assert result is None
    
    def test_extract_highlight_info_exception(self):
        """Test highlight info extraction with exception."""
        # Mock annotation that raises exception
        mock_annot = Mock()
        mock_annot.type = (8, 'Highlight')
        mock_annot.rect = Mock()
        mock_annot.rect.x0 = 100
        mock_annot.rect.y0 = 200
        mock_annot.rect.x1 = 300
        mock_annot.rect.y1 = 220
        mock_annot.vertices = None
        mock_annot.info = {'title': 'Test User', 'content': 'Test content'}
        
        # Mock page that raises exception
        mock_page = Mock()
        mock_page.get_textbox.side_effect = Exception("Test exception")
        
        result = self.extractor._extract_highlight_info(mock_annot, 0, mock_page, verbose=False)
        
        assert result is None


class TestSetupLogger:
    """Test cases for the setup_logger function."""
    
    def test_logger_warning_level(self):
        """Test logger setup with WARNING level (default)."""
        logger = setup_logger(0)
        assert logger.level == logging.WARNING
    
    def test_logger_info_level(self):
        """Test logger setup with INFO level."""
        logger = setup_logger(1)
        assert logger.level == logging.INFO
    
    def test_logger_debug_level(self):
        """Test logger setup with DEBUG level."""
        logger = setup_logger(2)
        assert logger.level == logging.DEBUG
    
    def test_logger_debug_level_multiple_v(self):
        """Test logger setup with multiple verbose flags."""
        logger = setup_logger(3)
        assert logger.level == logging.DEBUG


class TestFindPdfFiles:
    """Test cases for the find_pdf_files function."""
    
    def test_find_pdf_files_single_file(self):
        """Test finding a single PDF file."""
        test_pdf_path = Path(__file__).parent / "resources" / "AJPH.2016.303545.pdf"
        if not test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = find_pdf_files(str(test_pdf_path))
        
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0] == str(test_pdf_path)
    
    def test_find_pdf_files_directory(self):
        """Test finding PDF files in a directory."""
        test_dir = Path(__file__).parent / "resources"
        result = find_pdf_files(str(test_dir))
        
        assert isinstance(result, list)
        assert len(result) >= 1
        assert any("AJPH.2016.303545.pdf" in path for path in result)
    
    def test_find_pdf_files_nonexistent(self):
        """Test finding PDF files with non-existent path."""
        with pytest.raises(Exception, match="Path must be a PDF file or directory"):
            find_pdf_files("nonexistent_path")
    
    def test_find_pdf_files_non_pdf_file(self):
        """Test finding PDF files with non-PDF file."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            f.write(b"test content")
            temp_path = f.name
        
        try:
            with pytest.raises(Exception, match="Path must be a PDF file or directory"):
                find_pdf_files(temp_path)
        finally:
            os.unlink(temp_path)


class TestIntegration:
    """Integration tests using real PDF files."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.test_pdf_path = Path(__file__).parent / "resources" / "AJPH.2016.303545.pdf"
        self.extractor = HighlightExtractor()
    
    def test_full_extraction_workflow(self):
        """Test the complete extraction workflow."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        # Test text extraction
        text = self.extractor.extract_text(str(self.test_pdf_path))
        assert len(text) > 1000  # Should be substantial text
        
        # Test highlight extraction
        highlights = self.extractor.extract_highlights(str(self.test_pdf_path), verbose=False)
        assert len(highlights) == 1
        
        # Test snippets extraction
        snippets = self.extractor.get_highlighted_snippets(str(self.test_pdf_path))
        assert len(snippets) == 1
        
        # Test complete processing
        result = self.extractor.process_pdf(str(self.test_pdf_path), verbose=False)
        assert len(result['highlights']) == 1
        assert len(result['highlighted_snippets']) == 1
        
        # Verify the highlight contains expected text
        highlight_text = highlights[0]['text']
        assert 'The most recent wave' in highlight_text
        assert 'National Surveys' in highlight_text
        assert '38.1%' in highlight_text
        assert 'children had experienced maltreatment' in highlight_text
        assert 'through age 17 years' in highlight_text
    
    def test_highlight_metadata_completeness(self):
        """Test that highlight metadata is complete and accurate."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        highlights = self.extractor.extract_highlights(str(self.test_pdf_path), verbose=False)
        highlight = highlights[0]
        
        # Check required fields
        required_fields = ['page', 'text', 'rect', 'author', 'content', 'type']
        for field in required_fields:
            assert field in highlight
        
        # Check specific values
        assert highlight['page'] == 1
        assert highlight['author'] == 'Mark Van'
        assert highlight['type'] == 'highlight'
        
        # Check rectangle coordinates are reasonable
        rect = highlight['rect']
        assert rect['x0'] < rect['x1']
        assert rect['y0'] < rect['y1']
        assert rect['x0'] > 0
        assert rect['y0'] > 0
    
    def test_vertices_based_extraction(self):
        """Test that vertices-based extraction works correctly."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        # Set up debug logging to capture vertices info
        logger = setup_logger(2)
        
        highlights = self.extractor.extract_highlights(str(self.test_pdf_path), verbose=False)
        highlight = highlights[0]
        
        # The text should be properly extracted using vertices
        text = highlight['text']
        assert 'The most recent wave' in text
        assert 'through age 17 years' in text
        
        # Should not have extra text from surrounding lines
        assert not text.startswith('serious neurologic')
        assert not text.endswith('National Lon-')
    
    def test_no_highlights_pdf(self):
        """Test behavior with a PDF that has no highlights."""
        # Create a temporary PDF without highlights
        import fitz
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            temp_path = f.name
        
        try:
            # Create a simple PDF
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((100, 100), "This is test text without highlights.")
            doc.save(temp_path)
            doc.close()
            
            # Test extraction
            highlights = self.extractor.extract_highlights(temp_path, verbose=False)
            assert len(highlights) == 0
            
            snippets = self.extractor.get_highlighted_snippets(temp_path)
            assert len(snippets) == 0
            
            result = self.extractor.process_pdf(temp_path, verbose=False)
            assert len(result['highlights']) == 0
            assert len(result['highlighted_snippets']) == 0
            
        finally:
            os.unlink(temp_path)


if __name__ == '__main__':
    pytest.main([__file__])
