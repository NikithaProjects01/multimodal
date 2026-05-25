"""
Image processing module for OCR and image analysis
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

from PIL import Image

# Configure logging
logger = logging.getLogger(__name__)


def lightweight_mode_enabled() -> bool:
    """Return True when hosted deployment should avoid heavy ML model loading."""
    value = os.environ.get("LIGHTWEIGHT_ANALYSIS")
    if value is not None:
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(os.environ.get("RENDER"))


class ImageProcessor:
    """Class for processing images including OCR and analysis"""
    
    def __init__(self):
        """Initialize the image processor"""
        self.supported_formats = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif'}
        
    def load_image(self, image_path: str) -> Optional[Image.Image]:
        """
        Load an image from file
        
        Args:
            image_path: Path to the image file
            
        Returns:
            PIL Image object or None if failed
        """
        try:
            image = Image.open(image_path)
            image.load()  # Force load to catch errors early
            return image
        except Exception as e:
            logger.error(f"Error loading image {image_path}: {e}")
            return None
    
    def preprocess_for_ocr(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR results
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed PIL Image
        """
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')

        import cv2
        import numpy as np
        
        # Convert to OpenCV format
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        
        # Apply adaptive thresholding for better contrast
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Convert back to PIL Image
        processed_image = Image.fromarray(thresh)
        
        return processed_image
    
    def perform_ocr(self, image_path: str, language: str = 'eng') -> Dict[str, Any]:
        """
        Perform OCR on an image
        
        Args:
            image_path: Path to the image file
            language: OCR language code
            
        Returns:
            Dictionary containing OCR results
        """
        try:
            import pytesseract
        except ImportError:
            logger.error("pytesseract is not installed")
            return {
                'success': False,
                'error': 'OCR library not available',
                'text': '',
                'confidence': 0
            }
        
        # Load image
        image = self.load_image(image_path)
        if not image:
            return {
                'success': False,
                'error': 'Failed to load image',
                'text': '',
                'confidence': 0
            }
        
        # Preprocess for better OCR
        processed_image = self.preprocess_for_ocr(image)
        
        # Perform OCR
        try:
            # Get OCR data with confidence levels
            data = pytesseract.image_to_data(
                processed_image,
                lang=language,
                output_type=pytesseract.Output.DICT
            )
            
            # Extract text
            text = pytesseract.image_to_string(
                processed_image,
                lang=language
            )
            
            # Calculate average confidence
            confidences = [int(c) for c in data['conf'] if int(c) != -1]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            # Detect if image is mostly text
            word_count = len([w for w in data['text'] if w.strip()])
            is_text_heavy = word_count > 20 and avg_confidence > 50
            
            return {
                'success': True,
                'text': text.strip(),
                'confidence': round(avg_confidence, 2),
                'is_text_heavy': is_text_heavy,
                'word_count': word_count,
                'language': language
            }
            
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'text': '',
                'confidence': 0
            }
    
    def generate_image_caption(self, image_path: str) -> Dict[str, Any]:
        """
        Generate a caption for an image using AI
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing caption results
        """
        if lightweight_mode_enabled():
            return {
                'success': False,
                'error': 'Image captioning disabled in lightweight deployment mode',
                'caption': ''
            }

        try:
            from transformers import pipeline
            
            # Load image captioning pipeline
            captioner = pipeline(
                "image-to-text",
                model="nlpconnect/vit-gpt2-image-captioning"
            )
            
            # Generate caption
            result = captioner(image_path)
            
            if result and len(result) > 0:
                caption = result[0]['generated_text']
                return {
                    'success': True,
                    'caption': caption,
                    'confidence': 0.85  # Default confidence
                }
            else:
                return {
                    'success': False,
                    'error': 'No caption generated',
                    'caption': ''
                }
                
        except ImportError:
            logger.warning("Transformers library not available for image captioning")
            return {
                'success': False,
                'error': 'Image captioning not available',
                'caption': ''
            }
        except Exception as e:
            logger.error(f"Image captioning failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'caption': ''
            }
    
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        Comprehensive image analysis
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing comprehensive analysis results
        """
        # Load image to get basic info
        image = self.load_image(image_path)
        if not image:
            return {
                'success': False,
                'error': 'Failed to load image'
            }
        
        # Get image properties
        width, height = image.size
        mode = image.mode
        format_info = image.format
        
        # Perform OCR
        ocr_result = self.perform_ocr(image_path)
        
        # Determine if image contains significant text
        contains_text = ocr_result.get('success', False) and ocr_result.get('is_text_heavy', False)
        
        # Generate caption if not text-heavy
        caption_result = None
        if not contains_text:
            caption_result = self.generate_image_caption(image_path)
        
        return {
            'success': True,
            'image_info': {
                'width': width,
                'height': height,
                'mode': mode,
                'format': format_info,
                'size_bytes': os.path.getsize(image_path)
            },
            'ocr': ocr_result,
            'contains_text': contains_text,
            'caption': caption_result,
            'is_scanned_document': contains_text and ocr_result.get('confidence', 0) > 60
        }
    
    def extract_text_from_image(self, image_path: str) -> str:
        """
        Extract text from an image (convenience method)
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Extracted text string
        """
        result = self.perform_ocr(image_path)
        return result.get('text', '') if result.get('success', False) else ''
    
    def is_scanned_document(self, image_path: str) -> bool:
        """
        Determine if an image is likely a scanned document
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Boolean indicating if it's likely a scanned document
        """
        analysis = self.analyze_image(image_path)
        return analysis.get('is_scanned_document', False)
    
    def get_image_metadata(self, image_path: str) -> Dict[str, Any]:
        """
        Get metadata from an image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing image metadata
        """
        image = self.load_image(image_path)
        if not image:
            return {}
        
        # Get EXIF data if available
        exif_data = {}
        try:
            exif = image._getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = Image.ExifTags.TAGS.get(tag_id, tag_id)
                    if isinstance(value, bytes):
                        value = value.decode('utf-8', errors='ignore')
                    exif_data[tag] = value
        except Exception:
            pass
        
        return {
            'width': image.size[0],
            'height': image.size[1],
            'mode': image.mode,
            'format': image.format,
            'size_bytes': os.path.getsize(image_path),
            'exif': exif_data
        }


# Convenience function for quick OCR
def quick_ocr(image_path: str) -> str:
    """
    Quick OCR function for simple use cases
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Extracted text string
    """
    processor = ImageProcessor()
    return processor.extract_text_from_image(image_path)
