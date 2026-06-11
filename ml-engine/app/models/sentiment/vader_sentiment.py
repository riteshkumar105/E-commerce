"""
VADER Sentiment Model
VADER (Valence Aware Dictionary and sEntiment Reasoner) implementation for sentiment analysis.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, List, Optional, Union, Tuple
import sys

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False
    logging.warning("VADER library not installed. Install with: pip install vaderSentiment")

from .text_preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class VaderSentimentModel:
    """
    VADER sentiment analysis model for review sentiment classification.
    
    Features:
    - Polarity scoring (positive, negative, neutral, compound)
    - Sentiment confidence calculation
    - Text preprocessing integration
    - Batch processing
    - Model persistence
    """
    
    def __init__(self, base_path: str = None, use_preprocessing: bool = True):
        """
        Initialize VaderSentimentModel.
        
        Args:
            base_path: Base directory path for the project
            use_preprocessing: Whether to use text preprocessing
        """
        if not VADER_AVAILABLE:
            raise ImportError("VADER library is required. Install with: pip install vaderSentiment")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.use_preprocessing = use_preprocessing
        self.analyzer = SentimentIntensityAnalyzer()
        
        if use_preprocessing:
            self.preprocessor = TextPreprocessor(str(base_path))
        
        logger.info("VaderSentimentModel initialized")
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of a single text.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with sentiment scores
        """
        if not isinstance(text, str):
            return {
                'neg': 0.0,
                'neu': 0.0,
                'pos': 0.0,
                'compound': 0.0,
                'sentiment': 'neutral',
                'confidence': 0.0
            }
        
        # Preprocess if enabled
        if self.use_preprocessing:
            text = self.preprocessor.clean_text(text)
        
        # Get VADER scores
        scores = self.analyzer.polarity_scores(text)
        
        # Determine sentiment label
        sentiment, confidence = self._get_sentiment_label(scores)
        
        return {
            'neg': scores['neg'],
            'neu': scores['neu'],
            'pos': scores['pos'],
            'compound': scores['compound'],
            'sentiment': sentiment,
            'confidence': confidence
        }
    
    def _get_sentiment_label(self, scores: Dict[str, float]) -> Tuple[str, float]:
        """
        Get sentiment label and confidence from VADER scores.
        
        Args:
            scores: VADER sentiment scores
            
        Returns:
            Tuple of (sentiment_label, confidence)
        """
        compound = scores['compound']
        
        if compound >= 0.05:
            sentiment = 'positive'
            confidence = compound
        elif compound <= -0.05:
            sentiment = 'negative'
            confidence = abs(compound)
        else:
            sentiment = 'neutral'
            # For neutral, confidence based on distance from thresholds
            confidence = 1.0 - abs(compound) / 0.05
        
        return sentiment, min(confidence, 1.0)
    
    def analyze_batch(self, texts: List[str]) -> pd.DataFrame:
        """
        Analyze sentiment for a batch of texts.
        
        Args:
            texts: List of texts
            
        Returns:
            DataFrame with sentiment analysis results
        """
        logger.info(f"Analyzing sentiment for {len(texts)} texts...")
        
        results = []
        for text in texts:
            sentiment_scores = self.analyze_sentiment(text)
            results.append(sentiment_scores)
        
        df = pd.DataFrame(results)
        logger.info("Batch analysis completed")
        return df
    
    def analyze_dataframe(
        self,
        df: pd.DataFrame,
        text_col: str,
        output_prefix: str = 'sentiment'
    ) -> pd.DataFrame:
        """
        Analyze sentiment for text column in DataFrame.
        
        Args:
            df: Input DataFrame
            text_col: Text column name
            output_prefix: Prefix for output columns
            
        Returns:
            DataFrame with sentiment analysis results
        """
        logger.info(f"Analyzing sentiment in DataFrame column {text_col}...")
        
        df = df.copy()
        
        # Analyze each text
        sentiment_results = df[text_col].apply(lambda x: self.analyze_sentiment(x))
        
        # Extract results into columns
        df[f'{output_prefix}_neg'] = sentiment_results.apply(lambda x: x['neg'])
        df[f'{output_prefix}_neu'] = sentiment_results.apply(lambda x: x['neu'])
        df[f'{output_prefix}_pos'] = sentiment_results.apply(lambda x: x['pos'])
        df[f'{output_prefix}_compound'] = sentiment_results.apply(lambda x: x['compound'])
        df[f'{output_prefix}_label'] = sentiment_results.apply(lambda x: x['sentiment'])
        df[f'{output_prefix}_confidence'] = sentiment_results.apply(lambda x: x['confidence'])
        
        logger.info("DataFrame analysis completed")
        return df
    
    def evaluate(
        self,
        df: pd.DataFrame,
        text_col: str,
        label_col: str,
        output_prefix: str = 'sentiment'
    ) -> Dict[str, float]:
        """
        Evaluate model performance against ground truth labels.
        
        Args:
            df: Input DataFrame
            text_col: Text column name
            label_col: Ground truth label column
            output_prefix: Prefix for output columns
            
        Returns:
            Dictionary with evaluation metrics
        """
        logger.info("Evaluating VADER sentiment model...")
        
        # Analyze sentiment
        df_analyzed = self.analyze_dataframe(df, text_col, output_prefix)
        
        # Get predictions and ground truth
        y_true = df_analyzed[label_col].values
        y_pred = df_analyzed[f'{output_prefix}_label'].values
        
        # Calculate metrics
        metrics = self._calculate_metrics(y_true, y_pred)
        
        logger.info(f"Evaluation metrics: {metrics}")
        return metrics
    
    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """
        Calculate evaluation metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            
        Returns:
            Dictionary with metrics
        """
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
        
        # Convert to lowercase for comparison
        y_true = np.array([str(label).lower() for label in y_true])
        y_pred = np.array([str(label).lower() for label in y_pred])
        
        # Calculate metrics
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, average='weighted', zero_division=0)
        recall = recall_score(y_true, y_pred, average='weighted', zero_division=0)
        f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)
        
        return {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1
        }
    
    def save_model(self, filename: str = 'vader_sentiment_model.pkl'):
        """
        Save the model configuration to disk.
        
        Args:
            filename: Name of the file to save
        """
        logger.info(f"Saving model configuration to {filename}...")
        
        model_data = {
            'use_preprocessing': self.use_preprocessing,
            'lexicon': self.analyzer.lexicon if hasattr(self.analyzer, 'lexicon') else None
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model configuration saved successfully")
    
    def load_model(self, filename: str = 'vader_sentiment_model.pkl'):
        """
        Load model configuration from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model configuration from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.use_preprocessing = model_data['use_preprocessing']
        
        if model_data.get('lexicon'):
            self.analyzer.lexicon = model_data['lexicon']
        
        logger.info("Model configuration loaded successfully")
    
    def get_sentiment_distribution(self, df: pd.DataFrame, label_col: str = 'sentiment_label') -> Dict[str, int]:
        """
        Get distribution of sentiment labels.
        
        Args:
            df: DataFrame with sentiment labels
            label_col: Label column name
            
        Returns:
            Dictionary with sentiment counts
        """
        if label_col not in df.columns:
            return {}
        
        distribution = df[label_col].value_counts().to_dict()
        return distribution


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    model = VaderSentimentModel(str(base_path))
    
    # Analyze single text
    text = "This product is amazing! I love it so much."
    result = model.analyze_sentiment(text)
    print(f"\nSentiment Analysis:")
    print(f"Text: {text}")
    print(f"Sentiment: {result['sentiment']}")
    print(f"Confidence: {result['confidence']:.2f}")
    print(f"Compound Score: {result['compound']:.2f}")
    
    # Analyze batch
    texts = [
        "I hate this product, it's terrible.",
        "This is okay, nothing special.",
        "Absolutely fantastic product!"
    ]
    
    batch_results = model.analyze_batch(texts)
    print(f"\nBatch Analysis:")
    print(batch_results)
    
    # Save model
    model.save_model()
