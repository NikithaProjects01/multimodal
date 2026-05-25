"""
Configuration settings for the Multimodal Document Analyzer
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Upload settings
UPLOAD_FOLDER = BASE_DIR / "uploads"
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max file size

# Supported file types
SUPPORTED_EXTENSIONS = {
    'pdf': 'application/pdf',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'txt': 'text/plain',
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg'
}

# Output settings
OUTPUT_FOLDER = BASE_DIR / "output"
SUMMARY_FILE = OUTPUT_FOLDER / "summary.txt"
EXTRACTED_TEXT_FILE = OUTPUT_FOLDER / "extracted_text.txt"
ANALYSIS_REPORT_FILE = OUTPUT_FOLDER / "analysis_report.json"

# OCR settings
OCR_LANGUAGES = ['eng']
OCR_PSM_MODE = 3  # Automatic page segmentation
OCR_OEM_MODE = 3  # Default, based on what's available

# NLP Model settings
SUMMARIZATION_MODEL = "facebook/bart-large-cnn"
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment"
NER_MODEL = "en_core_web_sm"
QUESTION_ANSWER_MODEL = "deepset/roberta-base-squad2"
IMAGE_CAPTION_MODEL = "nlpconnect/vit-gpt2-image-captioning"

# Processing settings
MAX_SUMMARY_LENGTH = 150
MIN_SUMMARY_LENGTH = 50
KEYWORD_COUNT = 10
SENTENCE_WINDOW = 3  # For context in QA

# UI Settings
DEFAULT_THEME = "light"
ITEMS_PER_PAGE = 10

# Create necessary directories
def initialize_directories():
    """Create necessary directories if they don't exist"""
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    
    # Create data directory for sample files
    data_folder = BASE_DIR / "data"
    data_folder.mkdir(exist_ok=True)

# Initialize on import
initialize_directories()