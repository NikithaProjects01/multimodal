"""
Main document analyzer module that orchestrates all analysis components
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from config import (
    OUTPUT_FOLDER,
    SUMMARY_FILE,
    EXTRACTED_TEXT_FILE,
    ANALYSIS_REPORT_FILE
)
from extractor import DocumentExtractor
from summarizer import DocumentSummarizer
from image_processor import ImageProcessor
from utils import (
    detect_language,
    estimate_reading_time,
    calculate_text_statistics,
    save_analysis_results,
    generate_success_response,
    generate_error_response
)

# Configure logging
logger = logging.getLogger(__name__)


class MultimodalDocumentAnalyzer:
    """Main analyzer class that orchestrates all document analysis"""
    
    def __init__(self):
        """Initialize the analyzer with all components"""
        self.extractor = DocumentExtractor()
        self.summarizer = DocumentSummarizer()
        self.image_processor = ImageProcessor()
    
    def analyze(self, file_path: str, include_ocr: bool = True, 
                include_summarization: bool = True, include_entities: bool = True,
                include_sentiment: bool = True, include_qa: bool = False) -> Dict[str, Any]:
        """
        Comprehensive document analysis
        
        Args:
            file_path: Path to the document
            include_ocr: Whether to perform OCR on images/scanned docs
            include_summarization: Whether to generate summary
            include_entities: Whether to extract named entities
            include_sentiment: Whether to analyze sentiment
            include_qa: Whether to enable question answering (requires context)
            
        Returns:
            Dictionary containing comprehensive analysis results
        """
        try:
            # Validate file
            if not os.path.exists(file_path):
                return generate_error_response(
                    f"File not found: {file_path}",
                    "Please provide a valid file path"
                )
            
            # Get document info
            doc_info = self.extractor.get_document_info(file_path)
            document_type = doc_info.get('document_type', 'UNKNOWN')
            
            # Extract text
            logger.info(f"Extracting text from {file_path}")
            extraction_result = self.extractor.extract_text(file_path, use_ocr=include_ocr)
            
            if not extraction_result.get('success', False):
                return generate_error_response(
                    "Failed to extract text from document",
                    extraction_result.get('error', 'Unknown error')
                )
            
            extracted_text = extraction_result.get('text', '')
            
            # Initialize results
            results = {
                'document_type': document_type,
                'document_info': doc_info,
                'extracted_text': extracted_text,
                'extraction_metadata': {
                    'page_count': extraction_result.get('page_count', 0),
                    'is_scanned': extraction_result.get('is_scanned', False),
                    'confidence': extraction_result.get('confidence', 1.0)
                }
            }
            
            # Perform OCR analysis for images
            if document_type == 'IMAGE' and include_ocr:
                ocr_analysis = self.image_processor.analyze_image(file_path)
                results['ocr_analysis'] = ocr_analysis
                
                # Generate image caption if not text-heavy
                if not ocr_analysis.get('contains_text', False) and ocr_analysis.get('caption'):
                    results['image_captions'] = [ocr_analysis['caption'].get('caption', '')]
            
            # Language detection
            language = detect_language(extracted_text)
            results['language'] = language
            
            # Reading time estimation
            reading_time = estimate_reading_time(extracted_text)
            results['reading_time'] = reading_time
            
            # Text statistics
            text_stats = calculate_text_statistics(extracted_text)
            results['text_statistics'] = text_stats
            
            # Summarization
            if include_summarization and len(extracted_text) > 100:
                logger.info("Generating summary")
                summary = self.summarizer.summarize(extracted_text)
                results['summary'] = summary
            else:
                results['summary'] = extracted_text[:500] + '...' if len(extracted_text) > 500 else extracted_text
            
            # Keyword extraction
            logger.info("Extracting keywords")
            keywords = self.summarizer.extract_keywords(extracted_text)
            results['keywords'] = keywords
            
            # Topic identification
            topics = self.summarizer.identify_topics(extracted_text)
            results['topics'] = topics
            
            # Named Entity Recognition
            if include_entities:
                logger.info("Extracting entities")
                entities = self.summarizer.extract_entities(extracted_text)
                results['entities'] = entities
            
            # Sentiment Analysis
            if include_sentiment:
                logger.info("Analyzing sentiment")
                sentiment = self.summarizer.analyze_sentiment(extracted_text)
                results['sentiment'] = sentiment
            
            # Question Answering setup
            if include_qa:
                results['qa_enabled'] = True
                results['context'] = extracted_text[:10000]  # Store limited context for QA
            
            # Save results
            self._save_results(results, extracted_text)
            
            return generate_success_response(
                results,
                f"Successfully analyzed {document_type} document"
            )
            
        except Exception as e:
            logger.error(f"Error analyzing document: {e}")
            return generate_error_response(
                "Failed to analyze document",
                str(e)
            )
    
    def analyze_batch(self, file_paths: List[str], **kwargs) -> List[Dict[str, Any]]:
        """
        Analyze multiple documents
        
        Args:
            file_paths: List of file paths to analyze
            **kwargs: Arguments to pass to analyze()
            
        Returns:
            List of analysis results
        """
        results = []
        
        for file_path in file_paths:
            logger.info(f"Analyzing: {file_path}")
            result = self.analyze(file_path, **kwargs)
            results.append(result)
        
        return results
    
    def answer_question(self, context: str, question: str) -> Dict[str, Any]:
        """
        Answer a question based on document context
        
        Args:
            context: Document text as context
            question: Question to answer
            
        Returns:
            Dictionary containing answer
        """
        if not context or not question:
            return generate_error_response(
                "Context and question are required",
                "Please provide both context text and a question"
            )
        
        try:
            result = self.summarizer.answer_question(context, question)
            
            if result.get('success', False):
                return generate_success_response(
                    result,
                    "Question answered successfully"
                )
            else:
                return generate_error_response(
                    "Failed to answer question",
                    result.get('answer', 'Unknown error')
                )
        except Exception as e:
            logger.error(f"Error answering question: {e}")
            return generate_error_response(
                "Failed to answer question",
                str(e)
            )
    
    def extract_tables(self, file_path: str) -> Dict[str, Any]:
        """
        Extract tables from a document
        
        Args:
            file_path: Path to the document
            
        Returns:
            Dictionary containing extracted tables
        """
        try:
            tables = self.extractor.extract_tables(file_path)
            
            if tables:
                return generate_success_response(
                    {'tables': tables},
                    f"Extracted {len(tables)} tables"
                )
            else:
                return generate_success_response(
                    {'tables': []},
                    "No tables found in document"
                )
        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
            return generate_error_response(
                "Failed to extract tables",
                str(e)
            )
    
    def get_document_preview(self, file_path: str, max_chars: int = 1000) -> Dict[str, Any]:
        """
        Get a preview of the document
        
        Args:
            file_path: Path to the document
            max_chars: Maximum characters in preview
            
        Returns:
            Dictionary containing document preview
        """
        try:
            result = self.extractor.extract_text(file_path)
            
            if result.get('success', False):
                text = result.get('text', '')
                preview = text[:max_chars] + ('...' if len(text) > max_chars else '')
                
                doc_info = self.extractor.get_document_info(file_path)
                
                return generate_success_response(
                    {
                        'preview': preview,
                        'document_info': doc_info,
                        'full_length': len(text)
                    },
                    "Document preview generated"
                )
            else:
                return generate_error_response(
                    "Failed to extract text for preview",
                    result.get('error', 'Unknown error')
                )
        except Exception as e:
            logger.error(f"Error generating preview: {e}")
            return generate_error_response(
                "Failed to generate document preview",
                str(e)
            )
    
    def _save_results(self, results: Dict[str, Any], extracted_text: str):
        """
        Save analysis results to files
        
        Args:
            results: Analysis results
            extracted_text: Full extracted text
        """
        try:
            # Save summary
            if results.get('summary'):
                with open(SUMMARY_FILE, 'w', encoding='utf-8') as f:
                    f.write(results['summary'])
            
            # Save extracted text
            with open(EXTRACTED_TEXT_FILE, 'w', encoding='utf-8') as f:
                f.write(extracted_text)
            
            # Save full analysis report (without full text to keep size manageable)
            report_results = results.copy()
            if len(extracted_text) > 5000:
                report_results['extracted_text'] = extracted_text[:5000] + '...'
            
            save_analysis_results(report_results, ANALYSIS_REPORT_FILE)
            
            logger.info("Results saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving results: {e}")
    
    def get_keyword_frequency(self, text: str, top_n: int = 20) -> Dict[str, int]:
        """
        Get keyword frequency distribution
        
        Args:
            text: Input text
            top_n: Number of top keywords
            
        Returns:
            Dictionary of keyword frequencies
        """
        keywords = self.summarizer.extract_keywords(text, top_n)
        
        # Count occurrences
        frequency = {}
        words = text.lower().split()
        
        for keyword in keywords:
            count = sum(1 for word in words if keyword in word)
            frequency[keyword] = count
        
        return frequency
    
    def generate_visualization_data(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate data suitable for visualization
        
        Args:
            results: Analysis results
            
        Returns:
            Dictionary containing visualization-ready data
        """
        viz_data = {}
        
        # Keyword frequency chart data
        if results.get('keywords'):
            keywords = results['keywords']
            text = results.get('extracted_text', '')
            frequency = self.get_keyword_frequency(text, len(keywords))
            viz_data['keyword_frequency'] = {
                'labels': keywords,
                'values': [frequency.get(kw, 0) for kw in keywords]
            }
        
        # Entity distribution
        if results.get('entities'):
            entities = results['entities']
            entity_types = {}
            for ent in entities:
                ent_type = ent.get('type', 'UNKNOWN')
                entity_types[ent_type] = entity_types.get(ent_type, 0) + 1
            
            viz_data['entity_distribution'] = {
                'labels': list(entity_types.keys()),
                'values': list(entity_types.values())
            }
        
        # Sentiment data
        if results.get('sentiment'):
            sentiment = results['sentiment']
            viz_data['sentiment'] = {
                'classification': sentiment.get('classification', 'Neutral'),
                'score': sentiment.get('score', 0)
            }
        
        return viz_data


# Convenience function for quick analysis
def quick_analyze(file_path: str) -> Dict[str, Any]:
    """
    Quick document analysis
    
    Args:
        file_path: Path to the document
        
    Returns:
        Analysis results
    """
    analyzer = MultimodalDocumentAnalyzer()
    return analyzer.analyze(file_path)