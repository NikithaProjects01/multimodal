"""
Utility functions for the Multimodal Document Analyzer
"""

import os
import json
import re
import math
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

import chardet
import numpy as np
from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException

# Set seed for consistent language detection
DetectorFactory.seed = 0

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def detect_file_type(file_path: str) -> str:
    """
    Detect the type of document based on extension and content
    
    Args:
        file_path: Path to the file
        
    Returns:
        String indicating document type (PDF, DOCX, TXT, IMAGE, UNKNOWN)
    """
    ext = Path(file_path).suffix.lower()
    
    type_mapping = {
        '.pdf': 'PDF',
        '.docx': 'DOCX',
        '.txt': 'TEXT',
        '.png': 'IMAGE',
        '.jpg': 'IMAGE',
        '.jpeg': 'IMAGE'
    }
    
    return type_mapping.get(ext, 'UNKNOWN')


def validate_file(file_path: str, max_size: int = 50 * 1024 * 1024) -> tuple:
    """
    Validate file for processing
    
    Args:
        file_path: Path to the file
        max_size: Maximum allowed file size in bytes
        
    Returns:
        Tuple of (is_valid: bool, message: str)
    """
    path = Path(file_path)
    
    # Check if file exists
    if not path.exists():
        return False, f"File not found: {file_path}"
    
    # Check file size
    file_size = path.stat().st_size
    if file_size > max_size:
        return False, f"File size ({file_size / (1024*1024):.2f}MB) exceeds maximum allowed size ({max_size / (1024*1024):.2f}MB)"
    
    # Check if file is empty
    if file_size == 0:
        return False, "File is empty"
    
    # Check extension
    ext = path.suffix.lower().lstrip('.')
    supported_extensions = {'pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg'}
    if ext not in supported_extensions:
        return False, f"Unsupported file type: .{ext}"
    
    return True, "File is valid"


def detect_language(text: str) -> str:
    """
    Detect the language of the text
    
    Args:
        text: Input text
        
    Returns:
        Language name as string
    """
    if not text or len(text.strip()) < 10:
        return "Unknown"
    
    try:
        lang_code = detect(text)
        language_names = {
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'it': 'Italian',
            'pt': 'Portuguese',
            'nl': 'Dutch',
            'ru': 'Russian',
            'zh': 'Chinese',
            'ja': 'Japanese',
            'ko': 'Korean',
            'ar': 'Arabic',
            'hi': 'Hindi',
            'tr': 'Turkish',
            'pl': 'Polish',
            'vi': 'Vietnamese',
            'th': 'Thai'
        }
        return language_names.get(lang_code, lang_code.upper())
    except LangDetectException:
        return "Unknown"


def estimate_reading_time(text: str, words_per_minute: int = 200) -> str:
    """
    Estimate reading time for the text
    
    Args:
        text: Input text
        words_per_minute: Average reading speed
        
    Returns:
        Formatted reading time string
    """
    if not text:
        return "0 mins"
    
    # Count words
    word_count = len(text.split())
    
    # Calculate minutes
    minutes = word_count / words_per_minute
    
    if minutes < 1:
        return "Less than 1 min"
    elif minutes < 60:
        return f"{math.ceil(minutes)} mins"
    else:
        hours = int(minutes // 60)
        remaining_mins = math.ceil(minutes % 60)
        return f"{hours}h {remaining_mins}m"


def clean_text(text: str) -> str:
    """
    Clean and normalize text
    
    Args:
        text: Input text
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,!?;:()\-\'\"$%]', '', text)
    
    # Remove extra spaces around punctuation
    text = re.sub(r'\s+([.,!?;:])', r'\1', text)
    
    return text.strip()


def extract_emails(text: str) -> List[str]:
    """
    Extract email addresses from text
    
    Args:
        text: Input text
        
    Returns:
        List of email addresses
    """
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.findall(email_pattern, text)


def extract_urls(text: str) -> List[str]:
    """
    Extract URLs from text
    
    Args:
        text: Input text
        
    Returns:
        List of URLs
    """
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+|www\.[^\s<>"{}|\\^`\[\]]+'
    return re.findall(url_pattern, text)


def extract_phone_numbers(text: str) -> List[str]:
    """
    Extract phone numbers from text
    
    Args:
        text: Input text
        
    Returns:
        List of phone numbers
    """
    # Various phone number patterns
    patterns = [
        r'\+?1?\s*\(?[0-9]{3}\)?[\s.-]?[0-9]{3}[\s.-]?[0-9]{4}',
        r'\([0-9]{3}\)\s*[0-9]{3}-[0-9]{4}'
    ]
    
    phones = []
    for pattern in patterns:
        phones.extend(re.findall(pattern, text))
    
    return list(set(phones))


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def save_analysis_results(results: Dict[str, Any], output_path: str) -> bool:
    """
    Save analysis results to JSON file
    
    Args:
        results: Analysis results dictionary
        output_path: Path to save the results
        
    Returns:
        Boolean indicating success
    """
    try:
        # Add timestamp
        results['analysis_timestamp'] = datetime.now().isoformat()
        
        # Ensure directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Save to JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Analysis results saved to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error saving analysis results: {e}")
        return False


def load_analysis_results(input_path: str) -> Optional[Dict[str, Any]]:
    """
    Load analysis results from JSON file
    
    Args:
        input_path: Path to the results file
        
    Returns:
        Analysis results dictionary or None if failed
    """
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading analysis results: {e}")
        return None


def get_file_encoding(file_path: str) -> str:
    """
    Detect file encoding
    
    Args:
        file_path: Path to the file
        
    Returns:
        Encoding name as string
    """
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read(10000)  # Read first 10KB
            result = chardet.detect(raw_data)
            return result.get('encoding', 'utf-8')
    except Exception:
        return 'utf-8'


def split_text_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences
    
    Args:
        text: Input text
        
    Returns:
        List of sentences
    """
    if not text:
        return []
    
    # Simple sentence splitting
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def count_words(text: str) -> int:
    """
    Count words in text
    
    Args:
        text: Input text
        
    Returns:
        Word count
    """
    if not text:
        return 0
    return len(text.split())


def calculate_text_statistics(text: str) -> Dict[str, Any]:
    """
    Calculate various text statistics
    
    Args:
        text: Input text
        
    Returns:
        Dictionary of text statistics
    """
    if not text:
        return {
            'char_count': 0,
            'word_count': 0,
            'sentence_count': 0,
            'paragraph_count': 0,
            'avg_word_length': 0,
            'avg_sentence_length': 0
        }
    
    words = text.split()
    sentences = split_text_into_sentences(text)
    paragraphs = [p for p in text.split('\n') if p.strip()]
    
    return {
        'char_count': len(text),
        'word_count': len(words),
        'sentence_count': len(sentences),
        'paragraph_count': len(paragraphs),
        'avg_word_length': sum(len(word) for word in words) / len(words) if words else 0,
        'avg_sentence_length': len(words) / len(sentences) if sentences else 0
    }


def generate_error_response(error_message: str, details: str = "") -> Dict[str, Any]:
    """
    Generate a standardized error response
    
    Args:
        error_message: Main error message
        details: Additional error details
        
    Returns:
        Error response dictionary
    """
    return {
        'success': False,
        'error': error_message,
        'details': details,
        'timestamp': datetime.now().isoformat()
    }


def generate_success_response(data: Dict[str, Any], message: str = "Success") -> Dict[str, Any]:
    """
    Generate a standardized success response
    
    Args:
        data: Response data
        message: Success message
        
    Returns:
        Success response dictionary
    """
    return {
        'success': True,
        'message': message,
        'data': data,
        'timestamp': datetime.now().isoformat()
    }