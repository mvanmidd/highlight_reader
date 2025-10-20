"""
Highlight Reader API - Core functionality for extracting highlighted text from PDF documents
"""

import warnings
# Suppress SWIG-related deprecation warnings from PyMuPDF
# These warnings are harmless and come from the underlying SWIG bindings
warnings.filterwarnings("ignore", message="builtin type .* has no __module__ attribute", category=DeprecationWarning)

import fitz  # PyMuPDF
import pdfplumber
from pathlib import Path
from typing import List, Dict, Any, Optional
import re
import logging


class HighlightExtractor:
    """Extract highlighted text from PDF documents, particularly those created with macOS Preview."""
    
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def extract_text(self, pdf_path: str) -> str:
        """
        Extract all readable text from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Extracted text content
        """
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text_content = []
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        # Clean up the text - remove excessive whitespace
                        cleaned_text = re.sub(r'\s+', ' ', page_text.strip())
                        text_content.append(cleaned_text)
                
                return '\n'.join(text_content)
        except Exception as e:
            raise Exception(f"Error extracting text from {pdf_path}: {str(e)}")
    
    def extract_highlights(self, pdf_path: str, verbose: bool = False) -> List[Dict[str, Any]]:
        """
        Extract highlight annotations from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file
            verbose: Whether to include detailed metadata
            
        Returns:
            List of highlight dictionaries with metadata
        """
        logger = logging.getLogger('highlight_reader')
        highlights = []
        
        try:
            logger.info(f"Opening PDF: {pdf_path}")
            doc = fitz.open(pdf_path)
            logger.debug(f"PDF opened successfully, {len(doc)} pages")
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                annotations = list(page.annots())
                logger.debug(f"Page {page_num + 1}: Found {len(annotations)} annotations")
                
                for i, annot in enumerate(annotations):
                    logger.debug(f"Processing annotation {i+1}: type={annot.type}")
                    if annot.type[0] == 8:  # Highlight annotation type
                        logger.debug(f"Found highlight annotation on page {page_num + 1}")
                        highlight_info = self._extract_highlight_info(annot, page_num, page, verbose)
                        if highlight_info:
                            highlights.append(highlight_info)
                            logger.info(f"Extracted highlight: '{highlight_info['text'][:50]}...'")
            
            doc.close()
            logger.info(f"Successfully extracted {len(highlights)} highlights")
            return highlights
            
        except Exception as e:
            logger.error(f"Error extracting highlights from {pdf_path}: {str(e)}")
            raise Exception(f"Error extracting highlights from {pdf_path}: {str(e)}")
    
    def _extract_highlight_info(self, annot, page_num: int, page, verbose: bool = False) -> Optional[Dict[str, Any]]:
        """Extract detailed information from a highlight annotation."""
        logger = logging.getLogger('highlight_reader')
        
        try:
            logger.debug(f"Extracting highlight info for annotation on page {page_num + 1}")
            
            # Get the highlight rectangle
            rect = annot.rect
            logger.debug(f"Main rectangle: {rect}")
            
            # Try to extract text using vertices (more precise) if available
            highlighted_text = ""
            quad_texts = []
            
            if hasattr(annot, 'vertices') and annot.vertices:
                logger.debug(f"Found {len(annot.vertices)} vertices")
                # Group vertices into quadrilaterals (every 4 points)
                vertices = annot.vertices
                for i in range(0, len(vertices), 4):
                    if i + 3 < len(vertices):
                        quad = vertices[i:i+4]
                        logger.debug(f"Quad {i//4 + 1}: {quad}")
                        # Convert quad to rectangle (min/max bounds)
                        x_coords = [p[0] for p in quad]
                        y_coords = [p[1] for p in quad]
                        quad_rect = fitz.Rect(min(x_coords), min(y_coords), max(x_coords), max(y_coords))
                        logger.debug(f"Quad {i//4 + 1} rect: {quad_rect}")
                        
                        quad_text = page.get_textbox(quad_rect).strip()
                        logger.debug(f"Quad {i//4 + 1} text: '{quad_text}'")
                        if quad_text:
                            quad_texts.append(quad_text)
                
                # Combine quad texts
                highlighted_text = " ".join(quad_texts)
                logger.debug(f"Combined text from quads: '{highlighted_text}'")
            else:
                logger.debug("No vertices found, using single rectangle method")
            
            # Fallback to single rectangle if no vertices or vertices method failed
            if not highlighted_text:
                logger.debug("Falling back to single rectangle extraction")
                highlighted_text = page.get_textbox(rect)
                logger.debug(f"Single rect text: '{highlighted_text}'")
                
                # If get_textbox doesn't work well, try get_text with clip parameter
                if not highlighted_text or len(highlighted_text.strip()) < 10:
                    logger.debug("Trying get_text with clip parameter")
                    highlighted_text = page.get_text("text", clip=rect)
                    logger.debug(f"Clip text: '{highlighted_text}'")
                
                # If still not good, try expanding the rectangle slightly
                if not highlighted_text or len(highlighted_text.strip()) < 10:
                    logger.debug("Trying expanded rectangle")
                    expanded_rect = fitz.Rect(rect.x0, rect.y0 - 5, rect.x1, rect.y1 + 5)
                    highlighted_text = page.get_textbox(expanded_rect)
                    logger.debug(f"Expanded rect text: '{highlighted_text}'")
            
            if not highlighted_text.strip():
                logger.warning("No text extracted from highlight annotation")
                return None
            
            # Get annotation properties - content is in info dict, not direct attribute
            info = annot.info or {}
            content = info.get("content", "") or ""
            author = info.get("title", "Unknown")
            
            logger.debug(f"Annotation info: {info}")
            logger.debug(f"Author: {author}, Content: '{content}'")
            
            highlight_info = {
                "page": page_num + 1,  # 1-indexed for user display
                "text": highlighted_text.strip(),
                "rect": {
                    "x0": rect.x0,
                    "y0": rect.y0,
                    "x1": rect.x1,
                    "y1": rect.y1
                },
                "author": author,
                "content": content,
                "type": "highlight"
            }
            
            # Add detailed metadata for DEBUG level or when verbose is True
            logger = logging.getLogger('highlight_reader')
            if logger.isEnabledFor(logging.DEBUG) or verbose:
                # Convert non-serializable objects to serializable format
                vertices_serializable = None
                if hasattr(annot, 'vertices') and annot.vertices:
                    vertices_serializable = [(float(x), float(y)) for x, y in annot.vertices]
                
                apn_bbox_serializable = None
                if hasattr(annot, 'apn_bbox') and annot.apn_bbox:
                    apn_bbox_serializable = {
                        "x0": float(annot.apn_bbox.x0),
                        "y0": float(annot.apn_bbox.y0),
                        "x1": float(annot.apn_bbox.x1),
                        "y1": float(annot.apn_bbox.y1)
                    }
                
                highlight_info["metadata"] = {
                    "vertices": vertices_serializable,
                    "quad_texts": quad_texts,
                    "flags": getattr(annot, 'flags', None),
                    "colors": getattr(annot, 'colors', None),
                    "opacity": getattr(annot, 'opacity', None),
                    "apn_bbox": apn_bbox_serializable,
                    "xref": getattr(annot, 'xref', None),
                    "creation_date": info.get("creationDate", ""),
                    "modification_date": info.get("modDate", ""),
                }
                
                logger.debug(f"Full metadata: {highlight_info['metadata']}")
            
            return highlight_info
            
        except Exception as e:
            logger.error(f"Could not extract highlight info: {str(e)}")
            return None
    
    def get_highlighted_snippets(self, pdf_path: str) -> List[str]:
        """
        Get just the highlighted text snippets from a PDF.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of highlighted text snippets
        """
        highlights = self.extract_highlights(pdf_path)
        return [highlight["text"] for highlight in highlights if highlight["text"]]
    
    def process_pdf(self, pdf_path: str, verbose: bool = False) -> Dict[str, Any]:
        """
        Process a PDF file and return both text and highlights.
        
        Args:
            pdf_path: Path to the PDF file
            verbose: Whether to include detailed metadata
            
        Returns:
            Dictionary containing full text and highlights
        """
        logger = logging.getLogger('highlight_reader')
        logger.info(f"Processing PDF: {pdf_path}")
        
        return {
            "file_path": pdf_path,
            "full_text": self.extract_text(pdf_path),
            "highlights": self.extract_highlights(pdf_path, verbose),
            "highlighted_snippets": self.get_highlighted_snippets(pdf_path)
        }
