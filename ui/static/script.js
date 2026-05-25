/**
 * Multimodal Document Analyzer - Frontend JavaScript
 * Handles all UI interactions and API communication
 */

// ========================================
// State Management
// ========================================
const state = {
    uploadedFiles: [],
    currentFile: null,
    analysisResults: null,
    theme: localStorage.getItem('theme') || 'light',
    keywordChart: null,
    entityChart: null
};

// ========================================
// DOM Elements
// ========================================
const elements = {
    // Upload
    uploadArea: document.getElementById('upload-area'),
    fileInput: document.getElementById('file-input'),
    fileList: document.getElementById('file-list'),
    
    // Options
    optOcr: document.getElementById('opt-ocr'),
    optSummary: document.getElementById('opt-summary'),
    optEntities: document.getElementById('opt-entities'),
    optSentiment: document.getElementById('opt-sentiment'),
    
    // Buttons
    analyzeBtn: document.getElementById('analyze-btn'),
    clearBtn: document.getElementById('clear-btn'),
    exportBtn: document.getElementById('export-btn'),
    helpBtn: document.getElementById('help-btn'),
    themeToggle: document.getElementById('theme-toggle'),
    
    // States
    welcomeState: document.getElementById('welcome-state'),
    resultsContainer: document.getElementById('results-container'),
    
    // Loading
    loadingOverlay: document.getElementById('loading-overlay'),
    
    // Results
    docName: document.getElementById('doc-name'),
    docType: document.getElementById('doc-type'),
    docLanguage: document.getElementById('doc-language'),
    docReadingTime: document.getElementById('doc-reading-time'),
    summaryText: document.getElementById('summary-text'),
    extractedText: document.getElementById('extracted-text'),
    keywordsList: document.getElementById('keywords-list'),
    entitiesList: document.getElementById('entities-list'),
    sentimentLabel: document.getElementById('sentiment-label'),
    sentimentFill: document.getElementById('sentiment-fill'),
    sentimentScore: document.getElementById('sentiment-score'),
    topicsList: document.getElementById('topics-list'),
    
    // Stats
    statWords: document.getElementById('stat-words'),
    statChars: document.getElementById('stat-chars'),
    statSentences: document.getElementById('stat-sentences'),
    statParagraphs: document.getElementById('stat-paragraphs'),
    
    // OCR
    ocrCard: document.getElementById('ocr-card'),
    ocrText: document.getElementById('ocr-text'),
    ocrConfidence: document.getElementById('ocr-confidence'),
    
    // Captions
    captionsCard: document.getElementById('captions-card'),
    captionsList: document.getElementById('captions-list'),
    
    // Q&A
    qaQuestion: document.getElementById('qa-question'),
    qaSubmit: document.getElementById('qa-submit'),
    qaAnswer: document.getElementById('qa-answer'),
    answerText: document.getElementById('answer-text'),
    answerConfidence: document.getElementById('answer-confidence'),
    
    // Search
    searchInput: document.getElementById('search-input'),
    
    // Toast
    toastContainer: document.getElementById('toast-container'),
    
    // Modal
    helpModal: document.getElementById('help-modal'),
    closeHelp: document.getElementById('close-help'),
    
    // Charts
    keywordChart: document.getElementById('keyword-chart'),
    entityChart: document.getElementById('entity-chart')
};

// ========================================
// Initialization
// ========================================
document.addEventListener('DOMContentLoaded', () => {
    initializeTheme();
    initializeEventListeners();
    loadExistingFiles();
});

function initializeTheme() {
    if (state.theme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
        elements.themeToggle.innerHTML = '<i class="fas fa-sun"></i>';
    }
}

function initializeEventListeners() {
    // File upload
    elements.fileInput.addEventListener('change', handleFileSelect);
    elements.uploadArea.addEventListener('dragover', handleDragOver);
    elements.uploadArea.addEventListener('dragleave', handleDragLeave);
    elements.uploadArea.addEventListener('drop', handleDrop);
    
    // Buttons
    elements.analyzeBtn.addEventListener('click', analyzeDocument);
    elements.clearBtn.addEventListener('click', clearAll);
    elements.exportBtn.addEventListener('click', exportResults);
    elements.helpBtn.addEventListener('click', () => toggleModal(true));
    elements.closeHelp.addEventListener('click', () => toggleModal(false));
    elements.themeToggle.addEventListener('click', toggleTheme);
    
    // Q&A
    elements.qaSubmit.addEventListener('click', askQuestion);
    elements.qaQuestion.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') askQuestion();
    });
    
    // Search
    elements.searchInput.addEventListener('input', handleSearch);
    
    // Close modal on outside click
    elements.helpModal.addEventListener('click', (e) => {
        if (e.target === elements.helpModal) toggleModal(false);
    });
}

// ========================================
// File Handling
// ========================================
function handleDragOver(e) {
    e.preventDefault();
    elements.uploadArea.classList.add('drag-over');
}

function handleDragLeave(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('drag-over');
}

function handleDrop(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('drag-over');
    
    const files = e.dataTransfer.files;
    processFiles(files);
}

function handleFileSelect(e) {
    const files = e.target.files;
    processFiles(files);
}

async function processFiles(files) {
    for (const file of files) {
        await uploadFile(file);
    }
}

async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        showLoading(true);
        
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            state.uploadedFiles.push(result);
            state.currentFile = result;
            updateFileList();
            updateAnalyzeButton();
            showToast('File uploaded successfully', 'success');
        } else {
            showToast(result.error || 'Upload failed', 'error');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showToast('Upload failed. Please try again.', 'error');
    } finally {
        showLoading(false);
    }
}

function updateFileList() {
    elements.fileList.innerHTML = '';
    
    state.uploadedFiles.forEach((file, index) => {
        const fileItem = document.createElement('div');
        fileItem.className = 'file-item';
        fileItem.innerHTML = `
            <div class="file-item-info">
                <i class="fas fa-file"></i>
                <span class="file-item-name">${file.filename}</span>
                <span class="file-item-size">${formatFileSize(file.size)}</span>
            </div>
            <button class="file-item-remove" data-index="${index}">
                <i class="fas fa-times"></i>
            </button>
        `;
        
        // Click to select
        fileItem.addEventListener('click', (e) => {
            if (!e.target.closest('.file-item-remove')) {
                state.currentFile = file;
                updateFileList();
                updateAnalyzeButton();
            }
        });
        
        // Remove button
        fileItem.querySelector('.file-item-remove').addEventListener('click', () => {
            removeFile(index);
        });
        
        // Highlight selected
        if (state.currentFile && state.currentFile.path === file.path) {
            fileItem.style.border = '2px solid var(--accent-primary)';
        }
        
        elements.fileList.appendChild(fileItem);
    });
}

function removeFile(index) {
    const file = state.uploadedFiles[index];
    
    // Delete from server
    fetch(`/delete/${file.filename}`, { method: 'DELETE' })
        .then(() => {
            state.uploadedFiles.splice(index, 1);
            
            if (state.currentFile && state.currentFile.path === file.path) {
                state.currentFile = state.uploadedFiles[0] || null;
            }
            
            updateFileList();
            updateAnalyzeButton();
            showToast('File removed', 'success');
        })
        .catch(error => {
            console.error('Delete error:', error);
            showToast('Failed to remove file', 'error');
        });
}

function updateAnalyzeButton() {
    elements.analyzeBtn.disabled = !state.currentFile;
}

async function loadExistingFiles() {
    try {
        const response = await fetch('/files');
        const result = await response.json();
        
        if (result.success && result.files.length > 0) {
            state.uploadedFiles = result.files.map(f => ({
                filename: f.name,
                path: f.path,
                size: f.size,
                type: f.name.split('.').pop().toLowerCase()
            }));
            
            if (state.uploadedFiles.length > 0) {
                state.currentFile = state.uploadedFiles[0];
            }
            
            updateFileList();
            updateAnalyzeButton();
        }
    } catch (error) {
        console.error('Error loading files:', error);
    }
}

// ========================================
// Analysis
// ========================================
async function analyzeDocument() {
    if (!state.currentFile) {
        showToast('Please select a file to analyze', 'warning');
        return;
    }

    showLoading(true);
    elements.analyzeBtn.disabled = true;

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000);

    const options = {
        file_path: state.currentFile.path,
        include_ocr: elements.optOcr.checked,
        include_summarization: elements.optSummary.checked,
        include_entities: elements.optEntities.checked,
        include_sentiment: elements.optSentiment.checked
    };

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(options),
            signal: controller.signal
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
            const errorBody = await response.json().catch(() => ({}));
            throw new Error(errorBody.error || `Server returned ${response.status}`);
        }

        const result = await response.json();

        if (result.success) {
            state.analysisResults = result.data;
            displayResults(result.data);
            showToast('Analysis completed successfully', 'success');
        } else {
            showToast(result.error || 'Analysis failed', 'error');
        }
    } catch (error) {
        if (error.name === 'AbortError') {
            showToast('Analysis timed out after 60 seconds. Try a smaller file or disable some options.', 'error');
        } else {
            console.error('Analysis error:', error);
            showToast(error.message || 'Analysis failed. Please try again.', 'error');
        }
    } finally {
        clearTimeout(timeoutId);
        showLoading(false);
        updateAnalyzeButton();
    }
}

function displayResults(data) {
    // Hide welcome, show results
    elements.welcomeState.classList.add('hidden');
    elements.resultsContainer.classList.remove('hidden');
    
    // Document info
    elements.docName.textContent = state.currentFile.filename;
    elements.docType.textContent = data.document_type || 'Unknown';
    elements.docLanguage.textContent = data.language || 'Unknown';
    elements.docReadingTime.textContent = data.reading_time || 'N/A';
    
    // Summary
    elements.summaryText.textContent = data.summary || 'No summary available';
    
    // Extracted text
    elements.extractedText.textContent = data.extracted_text?.substring(0, 2000) + '...' || 'No text extracted';
    
    // Keywords
    if (data.keywords && data.keywords.length > 0) {
        elements.keywordsList.innerHTML = data.keywords.map(kw => 
            `<span class="keyword-tag">${kw}</span>`
        ).join('');
    }
    
    // Entities
    if (data.entities && data.entities.length > 0) {
        elements.entitiesList.innerHTML = data.entities.map(ent => 
            `<div class="entity-item">
                <span class="entity-text">${ent.entity}</span>
                <span class="entity-type ${ent.type}">${ent.type}</span>
            </div>`
        ).join('');
    }
    
    // Sentiment
    if (data.sentiment) {
        elements.sentimentLabel.textContent = data.sentiment.classification || 'Neutral';
        elements.sentimentScore.textContent = `${(data.sentiment.score * 100).toFixed(1)}%`;
        
        setTimeout(() => {
            elements.sentimentFill.style.width = `${data.sentiment.score * 100}%`;
        }, 100);
        
        // Color based on sentiment
        const sentimentColors = {
            'Positive': 'var(--success)',
            'Negative': 'var(--error)',
            'Neutral': 'var(--accent-primary)'
        };
        elements.sentimentFill.style.background = sentimentColors[data.sentiment.classification] || 'var(--accent-primary)';
    }
    
    // Topics
    if (data.topics && data.topics.length > 0) {
        elements.topicsList.innerHTML = data.topics.map(topic => 
            `<span class="topic-tag">${topic}</span>`
        ).join('');
    }
    
    // Text statistics
    if (data.text_statistics) {
        const stats = data.text_statistics;
        elements.statWords.textContent = stats.word_count?.toLocaleString() || '0';
        elements.statChars.textContent = stats.char_count?.toLocaleString() || '0';
        elements.statSentences.textContent = stats.sentence_count?.toLocaleString() || '0';
        elements.statParagraphs.textContent = stats.paragraph_count?.toLocaleString() || '0';
    }
    
    // OCR
    if (data.ocr_analysis) {
        elements.ocrCard.style.display = 'block';
        elements.ocrText.textContent = data.ocr_analysis.ocr?.text?.substring(0, 500) || 'No OCR text';
        elements.ocrConfidence.textContent = data.ocr_analysis.ocr?.confidence?.toFixed(1) || '0';
    }
    
    // Image captions
    if (data.image_captions && data.image_captions.length > 0) {
        elements.captionsCard.style.display = 'block';
        elements.captionsList.innerHTML = data.image_captions.map(cap => 
            `<div class="caption-item">${cap}</div>`
        ).join('');
    }
    
    // Charts
    if (data.visualization) {
        renderCharts(data.visualization);
    }
    
    // Scroll to results
    elements.resultsContainer.scrollIntoView({ behavior: 'smooth' });
}

function renderCharts(vizData) {
    // Destroy existing charts
    if (state.keywordChart) state.keywordChart.destroy();
    if (state.entityChart) state.entityChart.destroy();
    
    // Keyword frequency chart
    if (vizData.keyword_frequency) {
        const ctx = elements.keywordChart.getContext('2d');
        state.keywordChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: vizData.keyword_frequency.labels,
                datasets: [{
                    label: 'Frequency',
                    data: vizData.keyword_frequency.values,
                    backgroundColor: 'rgba(99, 102, 241, 0.7)',
                    borderColor: 'rgba(99, 102, 241, 1)',
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { stepSize: 1 }
                    }
                }
            }
        });
    }
    
    // Entity distribution chart
    if (vizData.entity_distribution) {
        const ctx = elements.entityChart.getContext('2d');
        state.entityChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: vizData.entity_distribution.labels,
                datasets: [{
                    data: vizData.entity_distribution.values,
                    backgroundColor: [
                        'rgba(99, 102, 241, 0.8)',
                        'rgba(139, 92, 246, 0.8)',
                        'rgba(16, 185, 129, 0.8)',
                        'rgba(245, 158, 11, 0.8)',
                        'rgba(239, 68, 68, 0.8)'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right'
                    }
                }
            }
        });
    }
}

// ========================================
// Question Answering
// ========================================
async function askQuestion() {
    const question = elements.qaQuestion.value.trim();
    
    if (!question) {
        showToast('Please enter a question', 'warning');
        return;
    }
    
    if (!state.analysisResults || !state.analysisResults.extracted_text) {
        showToast('Please analyze a document first', 'warning');
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch('/question', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                context: state.analysisResults.extracted_text,
                question: question
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            elements.qaAnswer.classList.remove('hidden');
            elements.answerText.textContent = result.data.answer || 'No answer found';
            elements.answerConfidence.textContent = (result.data.score * 100).toFixed(1);
        } else {
            showToast(result.error || 'Failed to get answer', 'error');
        }
    } catch (error) {
        console.error('QA error:', error);
        showToast('Failed to get answer', 'error');
    } finally {
        showLoading(false);
    }
}

// ========================================
// Search
// ========================================
function handleSearch(e) {
    const query = e.target.value.toLowerCase();
    
    if (!query || !state.analysisResults) return;
    
    const text = state.analysisResults.extracted_text?.toLowerCase() || '';
    
    if (text.includes(query)) {
        // Highlight in extracted text
        const index = text.indexOf(query);
        const context = state.analysisResults.extracted_text.substring(
            Math.max(0, index - 100),
            index + query.length + 100
        );
        elements.extractedText.innerHTML = `...${context}...`;
    }
}

// ========================================
// Export
// ========================================
function exportResults() {
    if (!state.analysisResults) {
        showToast('No results to export', 'warning');
        return;
    }
    
    const dataStr = JSON.stringify(state.analysisResults, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = `analysis_${state.currentFile?.filename?.split('.')[0] || 'document'}_${Date.now()}.json`;
    link.click();
    
    URL.revokeObjectURL(url);
    showToast('Results exported successfully', 'success');
}

// ========================================
// Theme Toggle
// ========================================
function toggleTheme() {
    state.theme = state.theme === 'light' ? 'dark' : 'light';
    
    if (state.theme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
        elements.themeToggle.innerHTML = '<i class="fas fa-sun"></i>';
    } else {
        document.documentElement.removeAttribute('data-theme');
        elements.themeToggle.innerHTML = '<i class="fas fa-moon"></i>';
    }
    
    localStorage.setItem('theme', state.theme);
}

// ========================================
// Modal
// ========================================
function toggleModal(show) {
    if (show) {
        elements.helpModal.classList.remove('hidden');
    } else {
        elements.helpModal.classList.add('hidden');
    }
}

// ========================================
// Clear All
// ========================================
function clearAll() {
    // Remove all uploaded files
    state.uploadedFiles.forEach(file => {
        fetch(`/delete/${file.filename}`, { method: 'DELETE' }).catch(() => {});
    });
    
    state.uploadedFiles = [];
    state.currentFile = null;
    state.analysisResults = null;
    
    updateFileList();
    updateAnalyzeButton();
    
    // Reset UI
    elements.welcomeState.classList.remove('hidden');
    elements.resultsContainer.classList.add('hidden');
    elements.qaAnswer.classList.add('hidden');
    elements.ocrCard.style.display = 'none';
    elements.captionsCard.style.display = 'none';
    
    // Destroy charts
    if (state.keywordChart) state.keywordChart.destroy();
    if (state.entityChart) state.entityChart.destroy();
    
    showToast('All cleared', 'success');
}

// ========================================
// Utility Functions
// ========================================
function showLoading(show) {
    if (show) {
        elements.loadingOverlay.classList.remove('hidden');
    } else {
        elements.loadingOverlay.classList.add('hidden');
    }
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = {
        success: 'fas fa-check-circle',
        error: 'fas fa-exclamation-circle',
        warning: 'fas fa-exclamation-triangle'
    };
    
    toast.innerHTML = `
        <i class="${icons[type] || icons.success}"></i>
        <span class="toast-message">${message}</span>
    `;
    
    elements.toastContainer.appendChild(toast);
    
    // Auto remove
    setTimeout(() => {
        toast.style.animation = 'slideInRight 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}