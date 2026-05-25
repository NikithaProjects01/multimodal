"""
Flask web application for the Multimodal Document Analyzer
"""

import os
import json
import logging
from pathlib import Path
from datetime import datetime

from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for
from werkzeug.utils import secure_filename
from concurrent.futures import ThreadPoolExecutor, TimeoutError

# Import our modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    UPLOAD_FOLDER,
    OUTPUT_FOLDER,
    MAX_CONTENT_LENGTH,
    SUPPORTED_EXTENSIONS
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['OUTPUT_FOLDER'] = str(OUTPUT_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'multimodal-analyzer-dev-secret')

# Analyzer will be initialized lazily so upload works even if heavy dependencies are missing
analyzer = None

def get_analyzer():
    global analyzer
    if analyzer is None:
        from analyzer import MultimodalDocumentAnalyzer
        analyzer = MultimodalDocumentAnalyzer()
    return analyzer


def run_with_timeout(func, timeout: int, *args, **kwargs):
    """Run a function with a timeout using a thread pool."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(func, *args, **kwargs)
        try:
            return future.result(timeout=timeout)
        except TimeoutError:
            return None

# Ensure directories exist
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)


@app.route('/')
def index():
    """Render the main dashboard"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file provided'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected'
            }), 400
        
        # Secure the filename
        filename = secure_filename(file.filename)
        
        # Save file
        file_path = UPLOAD_FOLDER / filename
        
        # Handle duplicate filenames
        counter = 1
        while file_path.exists():
            stem = Path(filename).stem
            file_path = UPLOAD_FOLDER / f"{stem}_{counter}{Path(filename).suffix}"
            counter += 1
        
        file.save(str(file_path))
        
        # Get file info
        file_size = file_path.stat().st_size
        file_type = file.mimetype or 'application/octet-stream'
        ext = Path(filename).suffix.lower().lstrip('.')
        
        return jsonify({
            'success': True,
            'message': 'File uploaded successfully',
            'filename': file_path.name,
            'path': str(file_path),
            'size': file_size,
            'type': file_type,
            'extension': ext
        })
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/analyze', methods=['POST'])
def analyze_document():
    """Analyze an uploaded document"""
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({
                'success': False,
                'error': 'No file path provided'
            }), 400
        
        file_path = data['file_path']
        
        # Validate file exists
        if not os.path.exists(file_path):
            return jsonify({
                'success': False,
                'error': 'File not found'
            }), 404
        
        # Get analysis options
        include_ocr = data.get('include_ocr', True)
        include_summarization = data.get('include_summarization', True)
        include_entities = data.get('include_entities', True)
        include_sentiment = data.get('include_sentiment', True)
        
        # Perform analysis
        analyzer_instance = get_analyzer()
        results = run_with_timeout(
            analyzer_instance.analyze,
            45,
            file_path,
            include_ocr=include_ocr,
            include_summarization=include_summarization,
            include_entities=include_entities,
            include_sentiment=include_sentiment
        )

        if results is None:
            logger.error(f"Analysis timed out for file: {file_path}")
            return jsonify({
                'success': False,
                'error': 'Analysis timed out after 45 seconds. Please try a smaller file or disable some options.'
            }), 504
        
        # Generate visualization data
        if results.get('success', False):
            viz_data = analyzer_instance.generate_visualization_data(results.get('data', {}))
            results['data']['visualization'] = viz_data
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/preview', methods=['POST'])
def preview_document():
    """Get a preview of a document"""
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({
                'success': False,
                'error': 'No file path provided'
            }), 400
        
        file_path = data['file_path']
        max_chars = data.get('max_chars', 1000)
        
        analyzer_instance = get_analyzer()
        results = analyzer_instance.get_document_preview(file_path, max_chars)
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Preview error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/question', methods=['POST'])
def answer_question():
    """Answer a question based on document context"""
    try:
        data = request.get_json()
        
        context = data.get('context', '')
        question = data.get('question', '')
        
        if not context or not question:
            return jsonify({
                'success': False,
                'error': 'Context and question are required'
            }), 400
        
        analyzer_instance = get_analyzer()
        results = analyzer_instance.answer_question(context, question)
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"QA error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/extract-tables', methods=['POST'])
def extract_tables():
    """Extract tables from a document"""
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({
                'success': False,
                'error': 'No file path provided'
            }), 400
        
        file_path = data['file_path']
        
        analyzer_instance = get_analyzer()
        results = analyzer_instance.extract_tables(file_path)
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Table extraction error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route('/output/<filename>')
def output_file(filename):
    """Serve output files"""
    return send_from_directory(OUTPUT_FOLDER, filename)


@app.route('/files', methods=['GET'])
def list_files():
    """List uploaded files"""
    try:
        files = []
        for f in UPLOAD_FOLDER.iterdir():
            if f.is_file():
                files.append({
                    'name': f.name,
                    'size': f.stat().st_size,
                    'modified': datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                    'path': str(f)
                })
        
        return jsonify({
            'success': True,
            'files': files
        })
        
    except Exception as e:
        logger.error(f"List files error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """Delete an uploaded file"""
    try:
        file_path = UPLOAD_FOLDER / filename
        
        if not file_path.exists():
            return jsonify({
                'success': False,
                'error': 'File not found'
            }), 404
        
        file_path.unlink()
        
        return jsonify({
            'success': True,
            'message': f'Deleted {filename}'
        })
        
    except Exception as e:
        logger.error(f"Delete error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Resource not found'
    }), 404


@app.errorhandler(413)
def file_too_large(error):
    """Handle file too large error"""
    return jsonify({
        'success': False,
        'error': 'File too large. Maximum size is 50MB.'
    }), 413


@app.errorhandler(500)
def internal_error(error):
    """Handle internal errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


if __name__ == '__main__':
    # Run the Flask app
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_DEBUG', 'true').lower() == 'true',
        threaded=True
    )
