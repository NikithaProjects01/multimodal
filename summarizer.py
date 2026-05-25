"""
Text summarization and NLP analysis module
"""

import os
import logging
from typing import Dict, List, Any, Optional, Tuple
from collections import Counter

# Configure logging
logger = logging.getLogger(__name__)


def lightweight_mode_enabled() -> bool:
    """Return True when hosted deployment should avoid heavy ML model loading."""
    value = os.environ.get("LIGHTWEIGHT_ANALYSIS")
    if value is not None:
        return value.lower() in {"1", "true", "yes", "on"}
    return bool(os.environ.get("RENDER"))


class DocumentSummarizer:
    """Class for text summarization and NLP analysis"""
    
    def __init__(self):
        """Initialize the summarizer with NLP models"""
        self.summarizer = None
        self.nlp = None
        self.question_answerer = None
        self._models_loaded = False
    
    def load_models(self):
        """Load NLP models (lazy loading)"""
        if self._models_loaded:
            return

        if lightweight_mode_enabled():
            logger.info("Lightweight analysis mode enabled; skipping spaCy/transformer model loading.")
            self._models_loaded = True
            return
        
        try:
            # Load spaCy for NER and basic NLP
            import spacy
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.warning("spaCy model not found. Run: python -m spacy download en_core_web_sm")
                self.nlp = None
        except ImportError:
            logger.warning("spaCy not installed. NER features will be limited.")
            self.nlp = None
        
        try:
            # Load transformers for summarization from local cache only
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, pipeline
            tokenizer = AutoTokenizer.from_pretrained(
                "facebook/bart-large-cnn",
                local_files_only=True
            )
            model = AutoModelForSeq2SeqLM.from_pretrained(
                "facebook/bart-large-cnn",
                local_files_only=True
            )
            self.summarizer = pipeline(
                "summarization",
                model=model,
                tokenizer=tokenizer,
                device=-1
            )
        except ImportError:
            logger.warning("Transformers not installed. Summarization will use fallback method.")
            self.summarizer = None
        except OSError as e:
            logger.warning(f"Summarization model not available locally: {e}")
            self.summarizer = None
        except Exception as e:
            logger.warning(f"Failed to load summarization model: {e}")
            self.summarizer = None
        
        try:
            # Load question answering model from local cache only
            from transformers import AutoModelForQuestionAnswering, AutoTokenizer, pipeline
            tokenizer = AutoTokenizer.from_pretrained(
                "deepset/roberta-base-squad2",
                local_files_only=True
            )
            model = AutoModelForQuestionAnswering.from_pretrained(
                "deepset/roberta-base-squad2",
                local_files_only=True
            )
            self.question_answerer = pipeline(
                "question-answering",
                model=model,
                tokenizer=tokenizer,
                device=-1
            )
        except ImportError:
            logger.warning("Transformers not installed. Question answering will be unavailable.")
            self.question_answerer = None
        except OSError as e:
            logger.warning(f"QA model not available locally: {e}")
            self.question_answerer = None
        except Exception as e:
            logger.warning(f"Failed to load QA model: {e}")
            self.question_answerer = None
        
        self._models_loaded = True
    
    def summarize(self, text: str, max_length: int = 150, min_length: int = 50) -> str:
        """
        Generate a summary of the text
        
        Args:
            text: Input text to summarize
            max_length: Maximum summary length
            min_length: Minimum summary length
            
        Returns:
            Summary text
        """
        if not text or len(text.strip()) < 100:
            return text
        
        self.load_models()
        
        # Use transformer-based summarization if available
        if self.summarizer:
            try:
                # Truncate text if too long for model
                max_input_length = 1024
                if len(text) > max_input_length * 4:  # Rough estimate
                    text = text[:max_input_length * 4]
                
                summary = self.summarizer(
                    text,
                    max_length=max_length,
                    min_length=min_length,
                    do_sample=False
                )
                
                if summary and len(summary) > 0:
                    return summary[0]['summary_text']
            except Exception as e:
                logger.error(f"Transformer summarization failed: {e}")
        
        # Fallback to extractive summarization
        return self._extractive_summarize(text, max_length)
    
    def _extractive_summarize(self, text: str, max_length: int = 150) -> str:
        """
        Extractive summarization fallback method
        
        Args:
            text: Input text
            max_length: Maximum summary length
            
        Returns:
            Summary text
        """
        # Split into sentences
        sentences = self._split_sentences(text)
        
        if len(sentences) <= 2:
            return text
        
        # Calculate word frequency
        word_freq = Counter()
        for sentence in sentences:
            words = self._tokenize(sentence.lower())
            for word in words:
                if len(word) > 2:  # Skip very short words
                    word_freq[word] += 1
        
        # Score sentences based on word frequency
        sentence_scores = {}
        for i, sentence in enumerate(sentences):
            words = self._tokenize(sentence.lower())
            score = sum(word_freq.get(word, 0) for word in words)
            # Normalize by sentence length to avoid bias
            if len(words) > 0:
                score /= len(words)
            sentence_scores[i] = score
        
        # Select top sentences (first and highest scored)
        num_sentences = min(3, len(sentences))
        top_indices = sorted(
            sentence_scores.keys(),
            key=lambda x: sentence_scores[x],
            reverse=True
        )[:num_sentences]
        
        # Always include first sentence
        if 0 not in top_indices:
            top_indices.append(0)
        
        # Sort by position in original text
        top_indices.sort()
        
        # Build summary
        summary_sentences = [sentences[i] for i in top_indices]
        summary = ' '.join(summary_sentences)
        
        # Truncate if too long
        if len(summary.split()) > max_length:
            words = summary.split()[:max_length]
            summary = ' '.join(words) + '...'
        
        return summary
    
    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Extract keywords from text
        
        Args:
            text: Input text
            top_n: Number of keywords to extract
            
        Returns:
            List of keywords
        """
        if not text:
            return []
        
        self.load_models()
        
        # Use spaCy for keyword extraction if available
        if self.nlp:
            try:
                doc = self.nlp(text)
                
                # Extract nouns and proper nouns
                keywords = []
                for token in doc:
                    if token.pos_ in ['NOUN', 'PROPN'] and not token.is_stop:
                        keywords.append(token.lemma_.lower())
                
                # Count and return top keywords
                keyword_counts = Counter(keywords)
                return [word for word, count in keyword_counts.most_common(top_n)]
            except Exception as e:
                logger.error(f"spaCy keyword extraction failed: {e}")
        
        # Fallback to simple frequency-based extraction
        return self._simple_keyword_extraction(text, top_n)
    
    def _simple_keyword_extraction(self, text: str, top_n: int = 10) -> List[str]:
        """
        Simple keyword extraction based on word frequency
        
        Args:
            text: Input text
            top_n: Number of keywords to extract
            
        Returns:
            List of keywords
        """
        # Common stop words to exclude
        stop_words = {
            'the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i',
            'it', 'for', 'not', 'on', 'with', 'he', 'as', 'you', 'do', 'at',
            'this', 'but', 'his', 'by', 'from', 'they', 'we', 'say', 'her',
            'she', 'or', 'an', 'will', 'my', 'one', 'all', 'would', 'there',
            'their', 'what', 'so', 'up', 'out', 'if', 'about', 'who', 'get',
            'which', 'go', 'me', 'when', 'make', 'can', 'like', 'time', 'no',
            'just', 'him', 'know', 'take', 'people', 'into', 'year', 'your',
            'good', 'some', 'could', 'them', 'see', 'other', 'than', 'then',
            'now', 'look', 'only', 'come', 'its', 'over', 'think', 'also',
            'back', 'after', 'use', 'two', 'how', 'our', 'work', 'first',
            'well', 'way', 'even', 'new', 'want', 'because', 'any', 'these',
            'give', 'day', 'most', 'us', 'is', 'are', 'was', 'were', 'been',
            'has', 'had', 'did', 'does', 'being', 'have', 'has'
        }
        
        words = text.lower().split()
        word_freq = Counter()
        
        for word in words:
            # Clean word
            cleaned = ''.join(c for c in word if c.isalnum())
            if cleaned and cleaned not in stop_words and len(cleaned) > 2:
                word_freq[cleaned] += 1
        
        return [word for word, count in word_freq.most_common(top_n)]
    
    def extract_entities(self, text: str) -> List[Dict[str, str]]:
        """
        Extract named entities from text
        
        Args:
            text: Input text
            
        Returns:
            List of entities with their types
        """
        if not text:
            return []
        
        self.load_models()
        
        entities = []
        
        # Use spaCy for NER if available
        if self.nlp:
            try:
                doc = self.nlp(text)
                for ent in doc.ents:
                    entities.append({
                        'entity': ent.text,
                        'type': ent.label_,
                        'start': ent.start_char,
                        'end': ent.end_char
                    })
            except Exception as e:
                logger.error(f"spaCy NER failed: {e}")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_entities = []
        for ent in entities:
            key = (ent['entity'], ent['type'])
            if key not in seen:
                seen.add(key)
                unique_entities.append(ent)
        
        return unique_entities
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of the text
        
        Args:
            text: Input text
            
        Returns:
            Dictionary containing sentiment analysis results
        """
        if not text:
            return {
                'label': 'NEUTRAL',
                'score': 0.0,
                'classification': 'Neutral'
            }

        if lightweight_mode_enabled():
            return self._fallback_sentiment(text)
        
        try:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
            
            tokenizer = AutoTokenizer.from_pretrained(
                "cardiffnlp/twitter-roberta-base-sentiment",
                local_files_only=True
            )
            model = AutoModelForSequenceClassification.from_pretrained(
                "cardiffnlp/twitter-roberta-base-sentiment",
                local_files_only=True
            )
            
            sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model=model,
                tokenizer=tokenizer,
                device=-1
            )
            
            # Analyze sentiment
            result = sentiment_analyzer(text[:512])  # Truncate for model
            
            if result and len(result) > 0:
                label = result[0]['label']
                score = result[0]['score']
                
                # Map label to readable format
                label_mapping = {
                    'LABEL_0': 'Negative',
                    'LABEL_1': 'Neutral',
                    'LABEL_2': 'Positive'
                }
                
                classification = label_mapping.get(label, label)
                
                return {
                    'label': label,
                    'score': round(score, 4),
                    'classification': classification
                }
        except ImportError:
            logger.warning("Transformers not available for sentiment analysis")
        except OSError as e:
            logger.warning(f"Sentiment model not available locally: {e}")
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
        
        return self._fallback_sentiment(text)

    def _fallback_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment without loading transformer models."""
        try:
            from textblob import TextBlob
            
            blob = TextBlob(text[:1000])  # Limit length
            polarity = blob.sentiment.polarity
            
            if polarity > 0.1:
                classification = 'Positive'
            elif polarity < -0.1:
                classification = 'Negative'
            else:
                classification = 'Neutral'
            
            return {
                'label': classification.upper(),
                'score': round(abs(polarity), 4),
                'classification': classification
            }
        except ImportError:
            logger.warning("TextBlob not available for sentiment analysis")
        
        # Default fallback
        return {
            'label': 'NEUTRAL',
            'score': 0.0,
            'classification': 'Neutral'
        }
    
    def answer_question(self, context: str, question: str) -> Dict[str, Any]:
        """
        Answer a question based on the document context
        
        Args:
            context: Document text as context
            question: Question to answer
            
        Returns:
            Dictionary containing answer and confidence
        """
        if not context or not question:
            return {
                'answer': '',
                'score': 0.0,
                'success': False
            }
        
        self.load_models()
        
        if self.question_answerer:
            try:
                # Truncate context if too long
                max_context_length = 10000
                if len(context) > max_context_length:
                    context = context[:max_context_length]
                
                result = self.question_answerer(
                    question=question,
                    context=context
                )
                
                return {
                    'answer': result['answer'],
                    'score': round(result['score'], 4),
                    'success': True
                }
            except Exception as e:
                logger.error(f"Question answering failed: {e}")
        
        return {
            'answer': 'Question answering is not available. Please ensure transformers library is installed.',
            'score': 0.0,
            'success': False
        }
    
    def identify_topics(self, text: str, top_n: int = 5) -> List[str]:
        """
        Identify main topics in the text
        
        Args:
            text: Input text
            top_n: Number of topics to identify
            
        Returns:
            List of topic keywords
        """
        # Topics are essentially the most important keywords
        keywords = self.extract_keywords(text, top_n * 2)
        
        # Group similar keywords (simple approach)
        topics = []
        for keyword in keywords:
            # Check if this keyword is similar to any existing topic
            is_new_topic = True
            for topic in topics:
                if self._similar_words(keyword, topic):
                    is_new_topic = False
                    break
            
            if is_new_topic:
                topics.append(keyword)
            
            if len(topics) >= top_n:
                break
        
        return topics
    
    def _similar_words(self, word1: str, word2: str) -> bool:
        """
        Check if two words are similar (share common root)
        
        Args:
            word1: First word
            word2: Second word
            
        Returns:
            Boolean indicating similarity
        """
        # Simple similarity check based on common prefix
        if len(word1) < 3 or len(word2) < 3:
            return False
        
        # Check if one contains the other
        if word1 in word2 or word2 in word1:
            return True
        
        # Check common prefix (first 3 characters)
        return word1[:3] == word2[:3]
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        import re
        
        # Simple sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Simple tokenization
        
        Args:
            text: Input text
            
        Returns:
            List of tokens
        """
        import re
        
        # Simple word tokenization
        return re.findall(r'\b\w+\b', text.lower())
    
    def get_text_statistics(self, text: str) -> Dict[str, Any]:
        """
        Get comprehensive text statistics
        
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
                'avg_sentence_length': 0,
                'unique_words': 0,
                'vocabulary_richness': 0
            }
        
        words = text.split()
        sentences = self._split_sentences(text)
        paragraphs = [p for p in text.split('\n') if p.strip()]
        
        unique_words = set(w.lower() for w in words)
        
        return {
            'char_count': len(text),
            'word_count': len(words),
            'sentence_count': len(sentences),
            'paragraph_count': len(paragraphs),
            'avg_word_length': sum(len(w) for w in words) / len(words) if words else 0,
            'avg_sentence_length': len(words) / len(sentences) if sentences else 0,
            'unique_words': len(unique_words),
            'vocabulary_richness': len(unique_words) / len(words) if words else 0
        }


# Convenience function
def quick_summarize(text: str) -> str:
    """
    Quick summarization function
    
    Args:
        text: Input text
        
    Returns:
        Summary text
    """
    summarizer = DocumentSummarizer()
    return summarizer.summarize(text)
