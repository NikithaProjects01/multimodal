#!/usr/bin/env python3
"""
Main entry point for the Multimodal Document Analyzer
Provides both CLI and programmatic interfaces
"""

import argparse
import sys
import os
import json
import logging
from pathlib import Path
from typing import Dict, Any

from analyzer import MultimodalDocumentAnalyzer
from config import (
    UPLOAD_FOLDER,
    OUTPUT_FOLDER,
    SUPPORTED_EXTENSIONS
)
from utils import (
    validate_file,
    format_file_size,
    save_analysis_results
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def analyze_document(file_path: str, output_path: str = None, 
                    verbose: bool = False, **kwargs) -> Dict[str, Any]:
    """
    Analyze a single document
    
    Args:
        file_path: Path to the document
        output_path: Path to save results (optional)
        verbose: Whether to print detailed output
        **kwargs: Additional analysis parameters
        
    Returns:
        Analysis results dictionary
    """
    # Validate file
    is_valid, message = validate_file(file_path)
    if not is_valid:
        logger.error(f"Invalid file: {message}")
        return {'success': False, 'error': message}
    
    # Create analyzer
    analyzer = MultimodalDocumentAnalyzer()
    
    # Perform analysis
    logger.info(f"Analyzing document: {file_path}")
    results = analyzer.analyze(file_path, **kwargs)
    
    # Save results if output path specified
    if output_path and results.get('success', False):
        save_analysis_results(results.get('data', {}), output_path)
        logger.info(f"Results saved to: {output_path}")
    
    # Print results if verbose
    if verbose:
        print_analysis_results(results)
    
    return results


def analyze_batch(file_paths: list, output_dir: str = None, 
                 verbose: bool = False, **kwargs) -> list:
    """
    Analyze multiple documents
    
    Args:
        file_paths: List of file paths
        output_dir: Directory to save results (optional)
        verbose: Whether to print detailed output
        **kwargs: Additional analysis parameters
        
    Returns:
        List of analysis results
    """
    analyzer = MultimodalDocumentAnalyzer()
    all_results = []
    
    for file_path in file_paths:
        logger.info(f"Analyzing: {file_path}")
        
        # Analyze
        result = analyzer.analyze(file_path, **kwargs)
        all_results.append(result)
        
        # Save individual results
        if output_dir and result.get('success', False):
            file_name = Path(file_path).stem
            output_path = os.path.join(output_dir, f"{file_name}_analysis.json")
            save_analysis_results(result.get('data', {}), output_path)
        
        # Print results
        if verbose:
            print_analysis_results(result)
    
    return all_results


def print_analysis_results(results: Dict[str, Any]):
    """
    Print analysis results in a readable format
    
    Args:
        results: Analysis results dictionary
    """
    if not results.get('success', False):
        print(f"Error: {results.get('error', 'Unknown error')}")
        return
    
    data = results.get('data', {})
    
    print("\n" + "="*60)
    print("DOCUMENT ANALYSIS RESULTS")
    print("="*60)
    
    # Document Info
    doc_info = data.get('document_info', {})
    print(f"\n📄 Document Type: {data.get('document_type', 'Unknown')}")
    print(f"📁 File Name: {doc_info.get('file_name', 'N/A')}")
    print(f"📏 File Size: {format_file_size(doc_info.get('file_size', 0))}")
    
    # Language and Reading Time
    print(f"\n🌐 Language: {data.get('language', 'Unknown')}")
    print(f"⏱️  Reading Time: {data.get('reading_time', 'N/A')}")
    
    # Text Statistics
    text_stats = data.get('text_statistics', {})
    if text_stats:
        print(f"\n📊 Text Statistics:")
        print(f"   • Characters: {text_stats.get('char_count', 0):,}")
        print(f"   • Words: {text_stats.get('word_count', 0):,}")
        print(f"   • Sentences: {text_stats.get('sentence_count', 0):,}")
        print(f"   • Paragraphs: {text_stats.get('paragraph_count', 0):,}")
    
    # Summary
    summary = data.get('summary', '')
    if summary:
        print(f"\n📝 Summary:")
        print(f"   {summary[:300]}{'...' if len(summary) > 300 else ''}")
    
    # Keywords
    keywords = data.get('keywords', [])
    if keywords:
        print(f"\n🔑 Top Keywords: {', '.join(keywords[:10])}")
    
    # Topics
    topics = data.get('topics', [])
    if topics:
        print(f"\n🎯 Topics: {', '.join(topics)}")
    
    # Entities
    entities = data.get('entities', [])
    if entities:
        print(f"\n🏷️  Named Entities ({len(entities)} found):")
        for ent in entities[:10]:
            print(f"   • {ent['entity']} ({ent['type']})")
    
    # Sentiment
    sentiment = data.get('sentiment', {})
    if sentiment:
        print(f"\n💭 Sentiment: {sentiment.get('classification', 'Unknown')} "
              f"({sentiment.get('score', 0):.2%})")
    
    # OCR Info
    extraction_meta = data.get('extraction_metadata', {})
    if extraction_meta.get('is_scanned'):
        print(f"\n📸 OCR Confidence: {extraction_meta.get('confidence', 0):.1f}%")
    
    # Image Captions
    captions = data.get('image_captions', [])
    if captions:
        print(f"\n🖼️  Image Captions:")
        for caption in captions:
            print(f"   • {caption}")
    
    print("\n" + "="*60)


def interactive_mode():
    """Run the analyzer in interactive mode"""
    print("\n" + "="*60)
    print("MULTIMODAL DOCUMENT ANALYZER - Interactive Mode")
    print("="*60)
    print("\nSupported file types:", ', '.join(SUPPORTED_EXTENSIONS.keys()))
    print("Type 'quit' to exit\n")
    
    analyzer = MultimodalDocumentAnalyzer()
    
    while True:
        try:
            # Get file path
            file_path = input("Enter file path (or 'quit' to exit): ").strip()
            
            if file_path.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not file_path:
                print("Please enter a file path.")
                continue
            
            # Check if file exists
            if not os.path.exists(file_path):
                print(f"File not found: {file_path}")
                continue
            
            # Ask for analysis options
            print("\nAnalysis Options:")
            print("  1. Full Analysis (default)")
            print("  2. Quick Analysis (no OCR, no NLP)")
            print("  3. Text Extraction Only")
            
            option = input("Select option (1-3, default: 1): ").strip() or '1'
            
            # Perform analysis based on option
            if option == '2':
                results = analyzer.analyze(
                    file_path,
                    include_ocr=False,
                    include_summarization=False,
                    include_entities=False,
                    include_sentiment=False
                )
            elif option == '3':
                from extractor import DocumentExtractor
                extractor = DocumentExtractor()
                result = extractor.extract_text(file_path)
                results = {
                    'success': result.get('success', False),
                    'data': result if result.get('success') else {'error': result.get('error')}
                }
            else:
                results = analyzer.analyze(file_path)
            
            # Print results
            print_analysis_results(results)
            
            # Ask to save results
            save = input("\nSave results to file? (y/n): ").strip().lower()
            if save == 'y':
                output_path = input("Enter output file path: ").strip()
                if output_path:
                    if not output_path.endswith('.json'):
                        output_path += '.json'
                    save_analysis_results(results.get('data', {}), output_path)
                    print(f"Results saved to: {output_path}")
            
            print()
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Goodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


def demo_mode():
    """Run a demo analysis using sample files"""
    print("\n" + "="*60)
    print("MULTIMODAL DOCUMENT ANALYZER - Demo Mode")
    print("="*60)
    
    # Check for sample files
    data_dir = Path(__file__).parent / "data"
    sample_files = list(data_dir.glob("*"))
    
    if not sample_files:
        print("\nNo sample files found in data/ directory.")
        print("Please add sample documents to run the demo.")
        return
    
    print(f"\nFound {len(sample_files)} sample file(s):")
    for f in sample_files:
        print(f"  • {f.name} ({format_file_size(f.stat().st_size)})")
    
    # Analyze each sample file
    analyzer = MultimodalDocumentAnalyzer()
    
    for sample_file in sample_files:
        print(f"\n{'='*60}")
        print(f"Analyzing: {sample_file.name}")
        print('='*60)
        
        results = analyzer.analyze(str(sample_file))
        print_analysis_results(results)
    
    print(f"\n{'='*60}")
    print("Demo completed! Check the output/ directory for results.")
    print('='*60)


def main():
    """Main entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description="Multimodal Document Analyzer - AI-powered document analysis tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.pdf                    # Analyze a single document
  %(prog)s doc1.pdf doc2.docx -o results/  # Analyze multiple documents
  %(prog)s --interactive                   # Run in interactive mode
  %(prog)s --demo                          # Run demo with sample files
        """
    )
    
    parser.add_argument(
        'files',
        nargs='*',
        help='Document file(s) to analyze'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output directory or file path for results'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Print detailed output'
    )
    
    parser.add_argument(
        '--no-ocr',
        action='store_true',
        help='Disable OCR for images and scanned documents'
    )
    
    parser.add_argument(
        '--no-summary',
        action='store_true',
        help='Disable text summarization'
    )
    
    parser.add_argument(
        '--no-entities',
        action='store_true',
        help='Disable named entity recognition'
    )
    
    parser.add_argument(
        '--no-sentiment',
        action='store_true',
        help='Disable sentiment analysis'
    )
    
    parser.add_argument(
        '-i', '--interactive',
        action='store_true',
        help='Run in interactive mode'
    )
    
    parser.add_argument(
        '-d', '--demo',
        action='store_true',
        help='Run demo with sample files'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )
    
    args = parser.parse_args()
    
    # Interactive mode
    if args.interactive:
        interactive_mode()
        return
    
    # Demo mode
    if args.demo:
        demo_mode()
        return
    
    # No files specified
    if not args.files:
        parser.print_help()
        print("\nError: No input files specified.")
        print("Use -i for interactive mode or -d for demo mode.")
        sys.exit(1)
    
    # Analyze files
    if len(args.files) == 1:
        # Single file analysis
        results = analyze_document(
            args.files[0],
            output_path=args.output,
            verbose=args.verbose,
            include_ocr=not args.no_ocr,
            include_summarization=not args.no_summary,
            include_entities=not args.no_entities,
            include_sentiment=not args.no_sentiment
        )
    else:
        # Batch analysis
        output_dir = args.output if args.output else 'output'
        os.makedirs(output_dir, exist_ok=True)
        
        results = analyze_batch(
            args.files,
            output_dir=output_dir,
            verbose=args.verbose,
            include_ocr=not args.no_ocr,
            include_summarization=not args.no_summary,
            include_entities=not args.no_entities,
            include_sentiment=not args.no_sentiment
        )
    
    # Exit with appropriate code
    if all(r.get('success', False) for r in results):
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()