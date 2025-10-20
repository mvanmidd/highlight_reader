#!/usr/bin/env python3
"""
PDF Highlight Poller - Monitor directory for PDF files and extract highlights to Markdown

This script polls a directory for PDF files, extracts highlights, and maintains
a Markdown file with all highlights grouped by document in reverse chronological order.
"""

import os
import json
import time
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import argparse
import logging
import signal
import sys

from highlight_reader.api import HighlightExtractor


class PDFHighlightPoller:
    """Polls a directory for PDF files and extracts highlights to Markdown."""
    
    def __init__(self, source_dir: str, target_dir: str, markdown_file: str = "highlights.md", 
                 state_file: str = "poller_state.json", poll_interval: int = 30):
        """
        Initialize the PDF highlight poller.
        
        Args:
            source_dir: Directory to monitor for PDF files
            target_dir: Directory to copy processed PDFs and store markdown
            markdown_file: Name of the markdown file to maintain
            state_file: Name of the state file to track processed files
            poll_interval: Seconds between polling cycles
        """
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        self.markdown_file = Path(markdown_file)
        self.state_file = Path(state_file)
        self.poll_interval = poll_interval
        self.extractor = HighlightExtractor()
        self.running = True
        
        # Ensure directories exist
        self.source_dir.mkdir(parents=True, exist_ok=True)
        self.target_dir.mkdir(parents=True, exist_ok=True)
        
        # Load state
        self.state = self._load_state()
        
        # Setup logging
        self._setup_logging()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(self.target_dir / 'poller.log')
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def _load_state(self) -> Dict[str, Any]:
        """Load the state file containing processed file information."""
        state_path = self.target_dir / self.state_file
        if state_path.exists():
            try:
                with open(state_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                self.logger.warning(f"Could not load state file: {e}")
        
        return {
            "processed_files": {},
            "last_updated": None
        }
    
    def _save_state(self):
        """Save the current state to file."""
        state_path = self.target_dir / self.state_file
        try:
            with open(state_path, 'w') as f:
                json.dump(self.state, f, indent=2)
        except IOError as e:
            self.logger.error(f"Could not save state file: {e}")
    
    def _get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """Get file modification time and size."""
        try:
            stat = file_path.stat()
            return {
                "mtime": stat.st_mtime,
                "size": stat.st_size,
                "processed_at": datetime.now().isoformat()
            }
        except OSError as e:
            self.logger.error(f"Could not get file info for {file_path}: {e}")
            return None
    
    def _needs_processing(self, file_path: Path) -> bool:
        """Check if a file needs processing based on modification time and size."""
        try:
            # Get current file modification time (faster than full stat)
            current_mtime = file_path.stat().st_mtime
        except OSError:
            return False
        
        file_str = str(file_path)
        if file_str not in self.state["processed_files"]:
            return True
        
        stored_info = self.state["processed_files"][file_str]
        
        # Check modification time first (faster check)
        if current_mtime > stored_info["mtime"]:
            return True
        
        # If mtime is the same, check size to be thorough
        try:
            current_size = file_path.stat().st_size
            return current_size != stored_info["size"]
        except OSError:
            return False
    
    def _find_pdf_files(self) -> List[Path]:
        """Find all PDF files in the source directory."""
        pdf_files = []
        try:
            for file_path in self.source_dir.glob("*.pdf"):
                if file_path.is_file():
                    pdf_files.append(file_path)
        except OSError as e:
            self.logger.error(f"Error scanning directory {self.source_dir}: {e}")
        
        return pdf_files
    
    def _extract_highlights_from_pdf(self, pdf_path: Path) -> Optional[Dict[str, Any]]:
        """Extract highlights from a PDF file."""
        try:
            self.logger.info(f"Processing PDF: {pdf_path.name}")
            # Only extract highlights, not the full text
            highlights = self.extractor.extract_highlights(str(pdf_path), verbose=False)
            
            if highlights:
                self.logger.info(f"Found {len(highlights)} highlights in {pdf_path.name}")
                return {
                    "file_path": str(pdf_path),
                    "highlights": highlights,
                    "highlighted_snippets": [h["text"] for h in highlights if h["text"]]
                }
            else:
                self.logger.info(f"No highlights found in {pdf_path.name}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error processing {pdf_path}: {e}")
            return None
    
    def _copy_pdf_to_target(self, pdf_path: Path) -> Path:
        """Copy PDF file to target directory."""
        target_pdf_path = self.target_dir / pdf_path.name
        
        # Handle duplicate names by adding timestamp
        if target_pdf_path.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name_parts = pdf_path.stem, timestamp, pdf_path.suffix
            target_pdf_path = self.target_dir / f"{name_parts[0]}_{name_parts[1]}{name_parts[2]}"
        
        try:
            shutil.copy2(pdf_path, target_pdf_path)
            self.logger.info(f"Copied {pdf_path.name} to {target_pdf_path.name}")
            return target_pdf_path
        except Exception as e:
            self.logger.error(f"Error copying {pdf_path}: {e}")
            return None
    
    def _format_highlight_for_markdown(self, highlight: Dict[str, Any]) -> str:
        """Format a single highlight for Markdown output."""
        text = highlight["text"].strip()
        page = highlight["page"]
        author = highlight.get("author", "Unknown")
        
        # Escape markdown special characters
        text = text.replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_")
        
        return f"- **Page {page}** ({author}): {text}"
    
    def _update_markdown_file(self, pdf_results: List[Dict[str, Any]]):
        """Update the markdown file with all highlights."""
        if not pdf_results:
            return
        
        # Sort by processing time (most recent first)
        pdf_results.sort(key=lambda x: x["processed_at"], reverse=True)
        
        markdown_content = []
        markdown_content.append("# PDF Highlights")
        markdown_content.append("")
        markdown_content.append(f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
        markdown_content.append("")
        
        for pdf_result in pdf_results:
            pdf_name = Path(pdf_result["file_path"]).stem
            highlights = pdf_result["highlights"]
            
            if highlights:
                markdown_content.append(f"## {pdf_name}")
                markdown_content.append("")
                
                for highlight in highlights:
                    markdown_content.append(self._format_highlight_for_markdown(highlight))
                
                markdown_content.append("")
        
        # Write to markdown file
        markdown_path = self.target_dir / self.markdown_file
        try:
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(markdown_content))
            self.logger.info(f"Updated markdown file: {markdown_path}")
        except IOError as e:
            self.logger.error(f"Error writing markdown file: {e}")
    
    
    def _update_file_state(self, pdf_path: Path):
        """Update the state with file information."""
        try:
            stat = pdf_path.stat()
            file_info = {
                "mtime": stat.st_mtime,
                "size": stat.st_size,
                "processed_at": datetime.now().isoformat()
            }
            self.state["processed_files"][str(pdf_path)] = file_info
        except OSError as e:
            self.logger.error(f"Could not get file info for {pdf_path}: {e}")
    
    def run_once(self):
        """Run a single polling cycle."""
        self.logger.info("Starting polling cycle...")
        
        # Find all PDF files
        pdf_files = self._find_pdf_files()
        self.logger.info(f"Found {len(pdf_files)} PDF files")
        
        # Process files that need processing and update state for all files
        processed_count = 0
        for pdf_path in pdf_files:
            if not self.running:
                break
            
            self.logger.info(f"Does {pdf_path.name} need processing?")
            needs_processing = self._needs_processing(pdf_path)
            
            if needs_processing:
                self.logger.info(f"Yes, {pdf_path.name} needs processing")
                # Extract highlights and copy file
                result = self._extract_highlights_from_pdf(pdf_path)
                target_pdf_path = self._copy_pdf_to_target(pdf_path)
                
                if target_pdf_path:
                    # Update state with file info (regardless of whether highlights were found)
                    self._update_file_state(pdf_path)
                    
                    # Add to pdf_results only if highlights were found
                    if result:
                        result["processed_at"] = datetime.now().isoformat()
                        result["target_pdf_path"] = str(target_pdf_path)
                        
                        if "pdf_results" not in self.state:
                            self.state["pdf_results"] = []
                        
                        # Remove any existing entry for this file
                        self.state["pdf_results"] = [
                            r for r in self.state["pdf_results"] 
                            if Path(r["file_path"]).name != pdf_path.name
                        ]
                        
                        # Add new result
                        self.state["pdf_results"].append(result)
                    
                    processed_count += 1
                    self.logger.info(f"Successfully processed {pdf_path.name}")
                else:
                    self.logger.error(f"Failed to copy {pdf_path.name}")
            else:
                self.logger.info(f"No, {pdf_path.name} does not need processing")
                # Still update state to ensure it's tracked (in case it wasn't before)
                self._update_file_state(pdf_path)
        
        if processed_count > 0:
            # Update markdown file
            pdf_results = self.state.get("pdf_results", [])
            self._update_markdown_file(pdf_results)
            
            # Save state
            self.state["last_updated"] = datetime.now().isoformat()
            self._save_state()
            
            self.logger.info(f"Processed {processed_count} files")
        else:
            self.logger.info("No files needed processing")
    
    def run(self):
        """Run the polling loop."""
        self.logger.info(f"Starting PDF highlight poller")
        self.logger.info(f"Source directory: {self.source_dir}")
        self.logger.info(f"Target directory: {self.target_dir}")
        self.logger.info(f"Poll interval: {self.poll_interval} seconds")
        
        try:
            while self.running:
                self.run_once()
                
                if self.running:
                    self.logger.info(f"Sleeping for {self.poll_interval} seconds...")
                    time.sleep(self.poll_interval)
                    
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt, shutting down...")
        finally:
            self.logger.info("PDF highlight poller stopped")


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Poll directory for PDF files and extract highlights to Markdown"
    )
    parser.add_argument(
        "source_dir",
        help="Directory to monitor for PDF files"
    )
    parser.add_argument(
        "target_dir", 
        help="Directory to store processed PDFs and markdown file"
    )
    parser.add_argument(
        "--markdown-file",
        default="highlights.md",
        help="Name of the markdown file (default: highlights.md)"
    )
    parser.add_argument(
        "--state-file",
        default="poller_state.json",
        help="Name of the state file (default: .poller_state.json)"
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=30,
        help="Polling interval in seconds (default: 30)"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (don't poll continuously)"
    )
    
    args = parser.parse_args()
    
    # Create poller
    poller = PDFHighlightPoller(
        source_dir=args.source_dir,
        target_dir=args.target_dir,
        markdown_file=args.markdown_file,
        state_file=args.state_file,
        poll_interval=args.poll_interval
    )
    
    if args.once:
        poller.run_once()
    else:
        poller.run()


if __name__ == "__main__":
    main()
