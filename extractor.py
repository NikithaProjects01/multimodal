"""
Text extraction module for various document formats
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

from image_processor import ImageProcessor
from utils import get_file_encoding, clean_text

# Configure logging
logger = logging.getLogger(__name__)


class DocumentExtractor:
    """Class for extracting text from various document formats"""
    
    def __init__(self):
        """Initialize the document extractor"""
        self.image_processor = ImageProcessor()
    
    def extract_from_pdf(self, file_path: str, use_ocr: bool = False) -> Dict[str, Any]:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to the PDF file
            use_ocr: Whether to use OCR for scanned PDFs
            
        Returns:
            Dictionary containing extraction results
        """
        extracted_text = ""
        pages = []
        tables = []
        is_scanned = False
        
        try:
            # Try pdfplumber first (better for tables and layout)
            try:
                import pdfplumber
                
                with pdfplumber.open(file_path) as pdf:
                    for page_num, page in enumerate(pdf.pages, 1):
                        # Extract text
                        page_text = page.extract_text() or ""
                        
                        # Extract tables
                        page_tables = page.extract_tables()
                        if page_tables:
                            for table in page_tables:
                                tables.append({
                                    'page': page_num,
                                    'data': table
                                })
                        
                        # Check if page appears to be scanned (no text extracted)
                        if not page_text.strip() and use_ocr:
                            # Convert page to image and OCR
                            try:
                                from pdf2image import convert_from_path
                                images = convert_from_path(file_path, first_page=page_num, last_page=page_num)
                                if images:
                                    ocr_result = self.image_processor.perform_ocr(images[0])
                                    page_text = ocr_result.get('text', '')
                                    if ocr_result.get('success', False):
                                        is_scanned = True
                            except Exception as e:
                                logger.warning(f"OCR failed for page {page_num}: {e}")
                        
                        pages.append({
                            'page_number': page_num,
                            'text': page_text
                        })
                        extracted_text += page_text + "\n\n"
                        
            except ImportError:
                # Fallback to PyPDF2
                logger.info("pdfplumber not available, using PyPDF2")
                try:
                    import PyPDF2
                    
                    with open(file_path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        
                        for page_num, page in enumerate(reader.pages, 1):
                            page_text = page.extract_text() or ""
                            pages.append({
                                'page_number': page_num,
                                'text': page_text
                            })
                            extracted_text += page_text + "\n\n"
                            
                except ImportError:
                    return {
                        'success': False,
                        'error': 'No PDF library available (pdfplumber or PyPDF2)',
                        'text': '',
                        'pages': [],
                        'tables': []
                    }
            
            return {
                'success': True,
                'text': extracted_text.strip(),
                'pages': pages,
                'tables': tables,
                'page_count': len(pages),
                'is_scanned': is_scanned,
                'document_type': 'PDF'
            }
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            return {
                'success': False,
                'error': str(e),
                'text': '',
                'pages': [],
                'tables': []
            }
    
    def extract_from_docx(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from DOCX file
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Dictionary containing extraction results
        """
        try:
            from docx import Document
            
            doc = Document(file_path)
            
            paragraphs = []
            tables = []
            extracted_text = ""
            
            # Extract paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)
                    extracted_text += para.text + "\n"
            
            # Extract tables
            for table_num, table in enumerate(doc.tables, 1):
                table_data = []
                for row in table.rows:
                    row_data = [cell.text for cell in row.cells]
                    table_data.append(row_data)
                tables.append({
                    'table_number': table_num,
                    'data': table_data
                })
            
            return {
                'success': True,
                'text': extracted_text.strip(),
                'paragraphs': paragraphs,
                'tables': tables,
                'table_count': len(tables),
                'paragraph_count': len(paragraphs),
                'document_type': 'DOCX'
            }
            
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            return {
                'success': False,
                'error': str(e),
                'text': '',
                'paragraphs': [],
                'tables': []
            }
    
    def extract_from_txt(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from TXT file
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Dictionary containing extraction results
        """
        try:
            # Detect encoding
            encoding = get_file_encoding(file_path)
            
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            lines = content.split('\n')
            paragraphs = [line.strip() for line in lines if line.strip()]
            
            return {
                'success': True,
                'text': content.strip(),
                'lines': lines,
                'paragraphs': paragraphs,
                'line_count': len(lines),
                'paragraph_count': len(paragraphs),
                'encoding': encoding,
                'document_type': 'TEXT'
            }
            
        except Exception as e:
            logger.error(f"Error extracting text from TXT: {e}")
            return {
                'success': False,
                'error': str(e),
                'text': ''
            }
    
    def extract_from_image(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from image file using OCR
        
        Args:
            file_path: Path to the image file
            
        Returns:
            Dictionary containing extraction results
        """
        # Use image processor for OCR
        ocr_result = self.image_processor.perform_ocr(file_path)
        
        # Get image metadata
        image_meta = self.image_processor.get_image_metadata(file_path)
        
        if ocr_result.get('success', False):
            return {
                'success': True,
                'text': ocr_result['text'],
                'confidence': ocr_result['confidence'],
                'is_scanned_document': ocr_result.get('is_text_heavy', False),
                'image_info': image_meta,
                'document_type': 'IMAGE'
            }
        else:
            return {
                'success': False,
                'error': ocr_result.get('error', 'OCR failed'),
                'text': '',
                'image_info': image_meta,
                'document_type': 'IMAGE'
            }
    
    def extract_text(self, file_path: str, use_ocr: bool = True) -> Dict[str, Any]:
        """
        Universal text extraction method that auto-detects file type
        
        Args:
            file_path: Path to the file
            use_ocr: Whether to use OCR for images and scanned documents
            
        Returns:
            Dictionary containing extraction results
        """
        if not os.path.exists(file_path):
            return {
                'success': False,
                'error': f"File not found: {file_path}",
                'text': ''
            }
        
        # Get file extension
        ext = Path(file_path).suffix.lower()
        
        # Route to appropriate extractor
        if ext == '.pdf':
            return self.extract_from_pdf(file_path, use_ocr=use_ocr)
        elif ext == '.docx':
            return self.extract_from_docx(file_path)
        elif ext == '.txt':
            return self.extract_from_txt(file_path)
        elif ext in {'.png', '.jpg', '.jpeg'}:
            return self.extract_from_image(file_path)
        else:
            return {
                'success': False,
                'error': f"Unsupported file type: {ext}",
                'text': ''
            }
    
    def extract_tables(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Extract tables from a document
        
        Args:
            file_path: Path to the file
            
        Returns:
            List of tables found in the document
        """
        ext = Path(file_path).suffix.lower()
        
        if ext == '.pdf':
            result = self.extract_from_pdf(file_path)
            return result.get('tables', [])
        elif ext == '.docx':
            result = self.extract_from_docx(file_path)
            return result.get('tables', [])
        else:
            logger.warning(f"Table extraction not supported for {ext}")
            return []
    
    def get_document_info(self, file_path: str) -> Dict[str, Any]:
        """
        Get basic information about a document
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary containing document information
        """
        ext = Path(file_path).suffix.lower()
        
        info = {
            'file_path': file_path,
            'file_name': os.path.basename(file_path),
            'file_size': os.path.getsize(file_path),
            'file_extension': ext.lstrip('.'),
            'document_type': self._get_document_type(ext)
        }
        
        # Add type-specific info
        if ext == '.pdf':
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    info['page_count'] = len(reader.pages)
                    info['is_encrypted'] = reader.is_encrypted
            except Exception:
                pass
        elif ext == '.docx':
            try:
                from docx import Document
                doc = Document(file_path)
                info['paragraph_count'] = len(doc.paragraphs)
                info['table_count'] = len(doc.tables)
            except Exception:
                pass
        elif ext in {'.png', '.jpg', '.jpeg'}:
            image_meta = self.image_processor.get_image_metadata(file_path)
            info.update(image_meta)
        
        return info
    
    def _get_document_type(self, extension: str) -> str:
        """
        Map file extension to document type
        
        Args:
            extension: File extension
            
        Returns:
            Document type string
        """
        type_mapping = {
            '.pdf': 'PDF',
            '.docx': 'DOCX',
            '.txt': 'TEXT',
            '.png': 'IMAGE',
            '.jpg': 'IMAGE',
            '.jpeg': 'IMAGE'
        }
        return type_mapping.get(extension, 'UNKNOWN')


# Convenience function for quick extraction
def quick_extract(file_path: str) -> str:
    """
    Quick text extraction function for simple use cases
    
    Args:
        file_path: Path to the file
        
    Returns:
        Extracted text string
    """
    extractor = DocumentExtractor()
    result = extractor.extract_text(file_path)
    return result.get('text', '') if result.get('success', False) else ''