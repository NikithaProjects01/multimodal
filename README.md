# Multimodal Document Analyzer

An AI-powered document understanding system capable of analyzing multiple document formats and extracting meaningful information from text, images, and document layouts.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🌟 Features

### Document Processing
- **Multi-format Support**: PDF, DOCX, TXT, PNG, JPG, JPEG
- **Drag & Drop Upload**: Easy file upload with drag and drop support
- **Multiple File Upload**: Upload and analyze multiple documents
- **OCR Support**: Extract text from scanned documents and images
- **Document Preview**: Preview uploaded documents before analysis

### AI-Powered Analysis
1. **Text Extraction** - Extract text from various document formats
2. **OCR Detection** - Optical Character Recognition for images and scanned docs
3. **Automatic Summarization** - AI-generated document summaries
4. **Keyword Extraction** - Identify important keywords and phrases
5. **Named Entity Recognition** - Detect people, places, organizations, dates
6. **Sentiment Analysis** - Analyze document sentiment (Positive/Negative/Neutral)
7. **Language Detection** - Automatically detect document language
8. **Question Answering** - Ask questions about document content
9. **Table Extraction** - Extract tables from PDFs and DOCX files
10. **Image Caption Generation** - Generate descriptions for images
11. **Topic Identification** - Identify main topics in documents
12. **Reading Time Estimation** - Estimate time needed to read document

## 📋 Requirements

- Python 3.8 or higher
- Tesseract OCR (for image text extraction)
- Modern web browser (Chrome, Firefox, Safari, Edge)

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/multimodal_document_analyzer.git
cd multimodal_document_analyzer
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Tesseract OCR

**Windows:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Install and add to system PATH

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install tesseract-ocr
```

### 4. Download spaCy Model
```bash
python -m spacy download en_core_web_sm
```

## 🖥️ Usage

### Web Interface (Recommended)

1. **Start the Flask Server:**
```bash
python ui/app.py
```

2. **Open Browser:**
Navigate to `http://localhost:5000`

3. **Upload & Analyze:**
- Drag and drop a document or click to browse
- Select analysis options in the sidebar
- Click "Analyze Document"
- View comprehensive results in the dashboard

## Deployment

### Render

This project includes `render.yaml`, `Procfile`, and `wsgi.py` for production deployment.

1. Push this folder to a Git repository.
2. In Render, create a new Blueprint from the repository.
3. Render will install dependencies with `pip install -r requirements.txt` and start the app with `gunicorn --timeout 120 wsgi:app`.

### Docker

Build and run the container:

```bash
docker build -t multimodal-document-analyzer .
docker run -p 5000:5000 -e SECRET_KEY=change-me multimodal-document-analyzer
```

### Command Line Interface

**Single Document Analysis:**
```bash
python main.py document.pdf -v
```

**Batch Analysis:**
```bash
python main.py doc1.pdf doc2.docx doc3.txt -o results/
```

**Interactive Mode:**
```bash
python main.py --interactive
```

**Demo Mode (with sample files):**
```bash
python main.py --demo
```

**CLI Options:**
```
usage: main.py [-h] [-o OUTPUT] [-v] [--no-ocr] [--no-summary] 
               [--no-entities] [--no-sentiment] [-i] [-d] [files ...]

Multimodal Document Analyzer - AI-powered document analysis tool

positional arguments:
  files                 Document file(s) to analyze

optional arguments:
  -h, --help            show this help message and exit
  -o OUTPUT, --output OUTPUT
                        Output directory or file path for results
  -v, --verbose         Print detailed output
  --no-ocr              Disable OCR for images and scanned documents
  --no-summary          Disable text summarization
  --no-entities         Disable named entity recognition
  --no-sentiment        Disable sentiment analysis
  -i, --interactive     Run in interactive mode
  -d, --demo            Run demo with sample files
```

## 📁 Project Structure

```
multimodal_document_analyzer/
│
├── main.py              # CLI entry point
├── analyzer.py          # Main analysis orchestrator
├── extractor.py         # Text extraction module
├── summarizer.py        # NLP analysis & summarization
├── image_processor.py   # OCR and image analysis
├── utils.py             # Utility functions
├── config.py            # Configuration settings
│
├── ui/
│   ├── app.py           # Flask web application
│   ├── templates/
│   │   └── index.html   # Main dashboard HTML
│   ├── static/
│   │   ├── style.css    # Modern glassmorphism styles
│   │   └── script.js    # Frontend JavaScript
│
├── uploads/             # Uploaded files directory
├── output/              # Analysis results output
│   ├── summary.txt
│   ├── extracted_text.txt
│   └── analysis_report.json
├── data/                # Sample documents
│   └── sample_document.pdf
│
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## 🎨 UI Features

### Modern Dashboard
- **Glassmorphism Design** - Beautiful frosted glass effect
- **Light/Dark Mode** - Toggle between themes
- **Responsive Layout** - Works on all screen sizes
- **Real-time Updates** - Live analysis progress

### Dashboard Components
- **Document Preview** - View extracted content
- **Summary Card** - AI-generated document summary
- **Keywords** - Important terms highlighted
- **Named Entities** - People, places, organizations
- **Sentiment Indicator** - Visual sentiment analysis
- **Text Statistics** - Word count, reading time, etc.
- **Interactive Charts** - Keyword frequency & entity distribution
- **Q&A Section** - Ask questions about the document

## 📤 Supported Input Formats

| Format | Extension | Features |
|--------|-----------|----------|
| PDF | .pdf | Text extraction, Table extraction, OCR |
| Word | .docx | Text extraction, Table extraction |
| Text | .txt | Plain text analysis |
| PNG | .png | OCR, Image captioning |
| JPEG | .jpg, .jpeg | OCR, Image captioning |

## 📊 Output Format

Analysis results are saved as JSON with the following structure:

```json
{
  "document_type": "PDF",
  "summary": "Generated summary text...",
  "keywords": ["AI", "NLP", "Document"],
  "entities": [
    {"entity": "OpenAI", "type": "ORGANIZATION"}
  ],
  "sentiment": {
    "classification": "Positive",
    "score": 0.85
  },
  "language": "English",
  "reading_time": "3 mins",
  "text_statistics": {
    "word_count": 1500,
    "char_count": 8500,
    "sentence_count": 75,
    "paragraph_count": 12
  },
  "image_captions": ["Chart showing sales trend"]
}
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
# File upload settings
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max

# OCR settings
OCR_LANGUAGES = ['eng']
OCR_PSM_MODE = 3  # Automatic page segmentation

# NLP Model settings
SUMMARIZATION_MODEL = "facebook/bart-large-cnn"
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment"

# Processing settings
MAX_SUMMARY_LENGTH = 150
KEYWORD_COUNT = 10
```

## 🧪 Sample Documents

Place sample documents in the `data/` directory and run:

```bash
python main.py --demo
```

## 🛠️ Troubleshooting

### OCR Not Working
1. Ensure Tesseract is installed and in PATH
2. Verify installation: `tesseract --version`
3. On Windows, may need to set TESSDATA_PREFIX environment variable

### spaCy Model Not Found
```bash
python -m spacy download en_core_web_sm
```

### Memory Issues with Large Documents
- Reduce MAX_CONTENT_LENGTH in config.py
- Use `--no-ocr` flag for large PDFs
- Process documents in batches

### Model Download Issues
Models are downloaded automatically on first use. If you encounter issues:
```bash
# Pre-download models
python -c "from transformers import pipeline; pipeline('summarization')"
```

## 📚 Dependencies

Key libraries used:
- **Flask** - Web framework
- **Transformers** - AI models (summarization, sentiment, QA)
- **spaCy** - NLP (NER, POS tagging)
- **pytesseract** - OCR
- **PyPDF2/pdfplumber** - PDF processing
- **python-docx** - Word document processing
- **Pillow/OpenCV** - Image processing
- **Chart.js** - Interactive charts

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Hugging Face for transformer models
- spaCy for NLP capabilities
- Tesseract OCR project
- Flask community

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Built with ❤️ using Python and AI**
