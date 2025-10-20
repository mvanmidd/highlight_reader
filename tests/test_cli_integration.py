"""
CLI integration tests for highlight_reader
"""

import pytest
import subprocess
import tempfile
import os
from pathlib import Path


class TestCLIIntegration:
    """Integration tests for the CLI interface."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.test_pdf_path = Path(__file__).parent / "resources" / "AJPH.2016.303545.pdf"
        self.cli_command = ["/Users/mvanmidd/.virtualenvs/highlight_reader/bin/highlight-reader"]
    
    def test_cli_basic_usage(self):
        """Test basic CLI usage."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + [str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "AJPH.2016.303545.pdf" in result.stdout
        assert "The most recent wave" in result.stdout
        assert "38.1%" in result.stdout
        assert "Summary: Found 1 highlights" in result.stdout
    
    def test_cli_verbose_mode(self):
        """Test CLI with verbose mode."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + ["-v", str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "INFO: Found 1 PDF file(s)" in result.stderr
        assert "INFO: Processing:" in result.stderr
        assert "The most recent wave" in result.stdout
    
    def test_cli_debug_mode(self):
        """Test CLI with debug mode."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + ["-vv", str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "DEBUG: PDF opened successfully" in result.stderr
        assert "DEBUG: Found 20 vertices" in result.stderr
        assert "DEBUG: Quad 1 text:" in result.stderr
        assert "The most recent wave" in result.stdout
    
    def test_cli_json_output(self):
        """Test CLI with JSON output."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + ["--format", "json", str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        # Check for JSON structure
        assert '"file_path"' in result.stdout
        assert '"highlights"' in result.stdout
        assert '"highlighted_snippets"' in result.stdout
        assert 'The most recent wave' in result.stdout
    
    def test_cli_json_debug_output(self):
        """Test CLI with JSON output and debug mode."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + ["--format", "json", "-vv", str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        # Check for JSON structure with metadata
        assert '"metadata"' in result.stdout
        assert '"vertices"' in result.stdout
        assert '"quad_texts"' in result.stdout
        assert '"colors"' in result.stdout
    
    def test_cli_csv_output(self):
        """Test CLI with CSV output."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        result = subprocess.run(
            self.cli_command + ["--format", "csv", str(self.test_pdf_path)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "File,Page,Text,Author" in result.stdout
        assert "AJPH.2016.303545.pdf,1," in result.stdout
        assert "Mark Van" in result.stdout
    
    def test_cli_output_to_file(self):
        """Test CLI with output to file."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            output_path = f.name
        
        try:
            result = subprocess.run(
                self.cli_command + ["-o", output_path, str(self.test_pdf_path)],
                capture_output=True,
                text=True
            )
            
            assert result.returncode == 0
            assert "Results saved to" in result.stdout
            
            # Check the output file
            with open(output_path, 'r') as f:
                content = f.read()
                assert "AJPH.2016.303545.pdf" in content
                assert "The most recent wave" in content
        
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)
    
    def test_cli_json_output_to_file(self):
        """Test CLI with JSON output to file."""
        if not self.test_pdf_path.exists():
            pytest.skip("Test PDF file not found")
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            output_path = f.name
        
        try:
            result = subprocess.run(
                self.cli_command + ["--format", "json", "-o", output_path, str(self.test_pdf_path)],
                capture_output=True,
                text=True
            )
            
            assert result.returncode == 0
            
            # Check the output file
            with open(output_path, 'r') as f:
                content = f.read()
                assert '"file_path"' in content
                assert '"highlights"' in content
                assert 'The most recent wave' in content
        
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)
    
    def test_cli_directory_input(self):
        """Test CLI with directory input."""
        test_dir = Path(__file__).parent / "resources"
        
        result = subprocess.run(
            self.cli_command + [str(test_dir)],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "AJPH.2016.303545.pdf" in result.stdout
        # The directory test might find the PDF multiple times, so check for any highlights
        assert "Summary: Found" in result.stdout and "highlights" in result.stdout
    
    def test_cli_help(self):
        """Test CLI help output."""
        result = subprocess.run(
            self.cli_command + ["--help"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0
        assert "Extract highlighted text from PDF documents" in result.stdout
        assert "--verbose" in result.stdout
        assert "--format" in result.stdout
        assert "--output" in result.stdout
    
    def test_cli_nonexistent_file(self):
        """Test CLI with non-existent file."""
        result = subprocess.run(
            self.cli_command + ["nonexistent.pdf"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode != 0
        assert "No PDF files found" in result.stdout or "Error" in result.stderr
    
    def test_cli_nonexistent_directory(self):
        """Test CLI with non-existent directory."""
        result = subprocess.run(
            self.cli_command + ["nonexistent_directory"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode != 0
        assert "No PDF files found" in result.stdout or "Error" in result.stderr


if __name__ == '__main__':
    pytest.main([__file__])
