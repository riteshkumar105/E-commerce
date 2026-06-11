"""
BERT Sentiment Model
BERT-based sentiment analysis using Hugging Face transformers for accurate sentiment classification.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, List, Optional, Union, Tuple
import sys

try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers library not installed. Install with: pip install transformers torch")

from .text_preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class BertSentimentModel:
    """
    BERT-based sentiment analysis model for accurate sentiment classification.
    
    Features:
    - Pre-trained BERT model for sentiment analysis
    - Polarity and confidence scoring
    - Batch processing
    - GPU support
    - Text preprocessing integration
    - Model persistence
    """
    
    def __init__(
        self,
        base_path: str = None,
        model_name: str = 'nlptown/bert-base-multilingual-uncased-sentiment',
        use_preprocessing: bool = False,
        use_gpu: bool = True
    ):
        """
        Initialize BertSentimentModel.
        
        Args:
            base_path: Base directory path for the project
            model_name: Hugging Face model name
            use_preprocessing: Whether to use text preprocessing
            use_gpu: Whether to use GPU if available
        """
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("Transformers library is required. Install with: pip install transformers torch")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.model_name = model_name
        self.use_preprocessing = use_preprocessing
        self.use_gpu = use_gpu
        
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        
        if use_preprocessing:
            self.preprocessor = TextPreprocessor(str(base_path))
        
        # Configure device
        self.device = self._configure_device()
        
        logger.info("BertSentimentModel initialized")
    
    def _configure_device(self) -> str:
        """Configure device for model inference."""
        if self.use_gpu and torch.cuda.is_available():
            device = 'cuda'
            logger.info(f"Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            device = 'cpu'
            logger.info("Using CPU")
        return device
    
    def load_model(self):
        """Load the BERT model and tokenizer."""
        logger.info(f"Loading BERT model: {self.model_name}")
        
        try:
            # Load tokenizer and model
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(
                self.model_name,
                num_labels=3  # negative, neutral, positive
            )
            
            # Move model to device
            self.model.to(self.device)
            self.model.eval()
            
            # Create sentiment pipeline
            self.pipeline = pipeline(
                'sentiment-analysis',
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == 'cuda' else -1
            )
            
            logger.info("BERT model loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading BERT model: {e}")
            raise
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of a single text using BERT.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with sentiment scores
        """
        if not isinstance(text, str):
            return {
                'negative': 0.0,
                'neutral': 0.0,
                'positive': 0.0,
                'sentiment': 'neutral',
                'confidence': 0.0
            }
        
        # Preprocess if enabled
        if self.use_preprocessing:
            text = self.preprocessor.clean_text(text)
        
        # Load model if not loaded
        if self.model is None:
            self.load_model()
        
        try:
            # Use pipeline for prediction
            result = self.pipeline(text[:512])  # Truncate to max length
            
            # Extract scores
            scores = {label: score for label, score in result}
            
            # Get sentiment label and confidence
            sentiment = result[0]['label'].lower()
            confidence = result[0]['score']
            
            # Map to standard labels
            label_mapping = {
                'positive': 'positive',
                'negative': 'negative',
                'neutral': 'neutral',
                '1 star': 'negative',
                '2 stars': 'negative',
                '3 stars': 'neutral',
                '4 stars': 'positive',
                '5 stars': 'positive'
            }
            
            sentiment = label_mapping.get(sentiment, sentiment)
            
            return {
                'negative': scores.get('negative', 0.0),
                'neutral': scores.get('neutral', 0.0),
                'positive': scores.get('positive', 0.0),
                'sentiment': sentiment,
                'confidence': confidence
            }
            
        except Exception as e:
            logger.warning(f"Error analyzing sentiment: {e}")
            return {
                'negative': 0.0,
                'neutral': 1.0,
                'positive': 0.0,
                'sentiment': 'neutral',
                'confidence': 0.0
            }
    
    def analyze_batch(self, texts: List[str], batch_size: int = 32) -> pd.DataFrame:
        """
        Analyze sentiment for a batch of texts.
        
        Args:
            texts: List of texts
            batch_size: Batch size for processing
            
        Returns:
            DataFrame with sentiment analysis results
        """
        logger.info(f"Analyzing sentiment for {len(texts)} texts with BERT...")
        
        # Load model if not loaded
        if self.model is None:
            self.load_model()
        
        results = []
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            
            for text in batch_texts:
                sentiment_scores = self.analyze_sentiment(text)
                results.append(sentiment_scores)
        
        df = pd.DataFrame(results)
        logger.info("Batch analysis completed")
        return df
    
    def analyze_dataframe(
        self,
        df: pd.DataFrame,
        text_col: str,
        output_prefix: str = 'bert_sentiment',
        batch_size: int = 32
    ) -> pd.DataFrame:
        """
        Analyze sentiment for text column in DataFrame.
        
        Args:
            df: Input DataFrame
            text_col: Text column name
            output_prefix: Prefix for output columns
            batch_size: Batch size for processing
            
        Returns:
            DataFrame with sentiment analysis results
        """
        logger.info(f"Analyzing sentiment in DataFrame column {text_col} with BERT...")
        
        df = df.copy()
        
        # Analyze each text
        texts = df[text_col].fillna('').tolist()
        sentiment_results = self.analyze_batch(texts, batch_size)
        
        # Extract results into columns
        df[f'{output_prefix}_negative'] = sentiment_results['negative'].values
        df[f'{output_prefix}_neutral'] = sentiment_results['neutral'].values
        df[f'{output_prefix}_positive'] = sentiment_results['positive'].values
        df[f'{output_prefix}_label'] = sentiment_results['sentiment'].values
        df[f'{output_prefix}_confidence'] = sentiment_results['confidence'].values
        
        logger.info("DataFrame analysis completed")
        return df
    
    def evaluate(
        self,
        df: pd.DataFrame,
        text_col: str,
        label_col: str,
        output_prefix: str = 'bert_sentiment'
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
        logger.info("Evaluating BERT sentiment model...")
        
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
    
    def save_model(self, filename: str = 'bert_sentiment_model.pkl'):
        """
        Save the model configuration to disk.
        
        Args:
            filename: Name of the file to save
        """
        logger.info(f"Saving model configuration to {filename}...")
        
        model_data = {
            'model_name': self.model_name,
            'use_preprocessing': self.use_preprocessing,
            'use_gpu': self.use_gpu
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model configuration saved successfully")
    
    def load_model_config(self, filename: str = 'bert_sentiment_model.pkl'):
        """
        Load model configuration from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model configuration from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.model_name = model_data['model_name']
        self.use_preprocessing = model_data['use_preprocessing']
        self.use_gpu = model_data['use_gpu']
        
        # Reload model with new configuration
        self.load_model()
        
        logger.info("Model configuration loaded successfully")
    
    def get_sentiment_distribution(self, df: pd.DataFrame, label_col: str = 'bert_sentiment_label') -> Dict[str, int]:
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
    model = BertSentimentModel(str(base_path))
    
    # Analyze single text
    text = "This product is absolutely amazing! I love it so much and highly recommend it."
    result = model.analyze_sentiment(text)
    print(f"\nSentiment Analysis:")
    print(f"Text: {text}")
    print(f"Sentiment: {result['sentiment']}")
    print(f"Confidence: {result['confidence']:.2f}")
    print(f"Scores: {result}")
    
    # Analyze batch
    texts = [
        "I hate this product, it's terrible and a complete waste of money.",
        "This product is okay, nothing special but it works.",
        "Absolutely fantastic product! Best purchase I've ever made."
    ]
    
    batch_results = model.analyze_batch(texts)
    print(f"\nBatch Analysis:")
    print(batch_results)
    
    # Save model configuration
    model.save_model()
