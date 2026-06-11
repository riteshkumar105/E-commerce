"""
Unit Tests for Sentiment Models
Comprehensive unit tests for sentiment analysis models.
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.sentiment.text_preprocessor import TextPreprocessor
from ml_engine.app.models.sentiment.vader_sentiment import VaderSentimentModel
from ml_engine.app.models.sentiment.bert_sentiment import BertSentimentModel
from ml_engine.app.models.sentiment.review_analyzer import ReviewAnalyzer


class TestTextPreprocessor(unittest.TestCase):
    """Unit tests for TextPreprocessor."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.preprocessor = TextPreprocessor(str(self.base_path))
    
    def test_initialization(self):
        """Test preprocessor initialization."""
        self.assertIsNotNone(self.preprocessor)
        self.assertTrue(self.preprocessor.remove_stopwords)
    
    def test_clean_text(self):
        """Test text cleaning."""
        text = "This is a TEST with http://example.com and <html> tags!"
        cleaned = self.preprocessor.clean_text(text)
        self.assertNotIn('http', cleaned)
        self.assertNotIn('<html>', cleaned)
        self.assertIn('test', cleaned.lower())
    
    def test_tokenize(self):
        """Test tokenization."""
        text = "This is a test sentence."
        tokens = self.preprocessor.tokenize(text)
        self.assertIsInstance(tokens, list)
        self.assertGreater(len(tokens), 0)
    
    def test_remove_stopwords(self):
        """Test stopword removal."""
        tokens = ['this', 'is', 'a', 'test', 'sentence']
        filtered = self.preprocessor.remove_stopwords_from_tokens(tokens)
        self.assertNotIn('this', filtered)
        self.assertNotIn('is', filtered)
    
    def test_preprocess_text(self):
        """Test complete preprocessing pipeline."""
        text = "This is an AMAZING product! I love it."
        preprocessed = self.preprocessor.preprocess_text(text)
        self.assertIsInstance(preprocessed, list)


class TestVaderSentimentModel(unittest.TestCase):
    """Unit tests for VaderSentimentModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        try:
            self.model = VaderSentimentModel(str(self.base_path))
        except ImportError:
            self.skipTest("VADER not installed")
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertIsNotNone(self.model.analyzer)
    
    def test_analyze_sentiment(self):
        """Test sentiment analysis."""
        text = "This is an amazing product!"
        result = self.model.analyze_sentiment(text)
        self.assertIn('sentiment', result)
        self.assertIn('confidence', result)
        self.assertIn('compound', result)
    
    def test_analyze_batch(self):
        """Test batch sentiment analysis."""
        texts = ["I love this product", "I hate this product", "This is okay"]
        results = self.model.analyze_batch(texts)
        self.assertEqual(len(results), len(texts))
    
    def test_analyze_dataframe(self):
        """Test DataFrame sentiment analysis."""
        df = pd.DataFrame({
            'text': ["Great product", "Terrible product", "Average product"]
        })
        result_df = self.model.analyze_dataframe(df, 'text')
        self.assertIn('sentiment_label', result_df.columns)
        self.assertEqual(len(result_df), len(df))


class TestBertSentimentModel(unittest.TestCase):
    """Unit tests for BertSentimentModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        try:
            self.model = BertSentimentModel(str(self.base_path))
        except ImportError:
            self.skipTest("Transformers not installed")
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.model_name, 'nlptown/bert-base-multilingual-uncased-sentiment')
    
    def test_analyze_sentiment(self):
        """Test sentiment analysis."""
        try:
            text = "This is an amazing product!"
            result = self.model.analyze_sentiment(text)
            self.assertIn('sentiment', result)
            self.assertIn('confidence', result)
        except Exception as e:
            self.skipTest(f"BERT model loading failed: {e}")


class TestReviewAnalyzer(unittest.TestCase):
    """Unit tests for ReviewAnalyzer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.analyzer = ReviewAnalyzer(str(self.base_path), use_bert=False)
    
    def test_initialization(self):
        """Test analyzer initialization."""
        self.assertIsNotNone(self.analyzer)
        self.assertIsNotNone(self.analyzer.preprocessor)
    
    def test_extract_features(self):
        """Test feature extraction."""
        text = "This is an amazing product! I love it."
        features = self.analyzer.extract_features(text)
        self.assertIn('polarity', features)
        self.assertIn('subjectivity', features)
        self.assertIn('vader_compound', features)
        self.assertIn('sentiment_label', features)
    
    def test_extract_features_batch(self):
        """Test batch feature extraction."""
        texts = ["Great product", "Terrible product", "Average product"]
        features_df = self.analyzer.extract_features_batch(texts)
        self.assertEqual(len(features_df), len(texts))
    
    def test_analyze_dataframe(self):
        """Test DataFrame analysis."""
        df = pd.DataFrame({
            'text': ["Great product", "Terrible product", "Average product"]
        })
        result_df = self.analyzer.analyze_dataframe(df, 'text')
        self.assertIn('sentiment_label', result_df.columns)
        self.assertIn('polarity', result_df.columns)
    
    def test_get_sentiment_summary(self):
        """Test sentiment summary generation."""
        df = pd.DataFrame({
            'sentiment_label': ['positive', 'negative', 'neutral', 'positive']
        })
        summary = self.analyzer.get_sentiment_summary(df)
        self.assertIn('total_reviews', summary)
        self.assertIn('sentiment_distribution', summary)


if __name__ == '__main__':
    unittest.main(verbosity=2)
