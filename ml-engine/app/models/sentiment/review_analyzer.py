"""
Review Analyzer
Comprehensive review analysis with sentiment feature extraction using VADER and BERT models.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Union
import sys

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False
    logging.warning("TextBlob library not installed. Install with: pip install textblob")

from .text_preprocessor import TextPreprocessor
from .vader_sentiment import VaderSentimentModel
from .bert_sentiment import BertSentimentModel

logger = logging.getLogger(__name__)


class ReviewAnalyzer:
    """
    Comprehensive review analyzer with sentiment feature extraction.
    
    Features:
    - Polarity and subjectivity extraction
    - VADER sentiment scores
    - BERT sentiment scores
    - Sentiment label assignment
    - Sentiment confidence calculation
    - Batch processing
    - Feature generation for ML
    """
    
    def __init__(
        self,
        base_path: str = None,
        use_vader: bool = True,
        use_bert: bool = False,
        use_textblob: bool = True
    ):
        """
        Initialize ReviewAnalyzer.
        
        Args:
            base_path: Base directory path for the project
            use_vader: Whether to use VADER model
            use_bert: Whether to use BERT model
            use_textblob: Whether to use TextBlob
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.preprocessor = TextPreprocessor(str(base_path))
        
        self.use_vader = use_vader
        self.use_bert = use_bert
        self.use_textblob = use_textblob
        
        # Initialize models
        if use_vader:
            try:
                self.vader_model = VaderSentimentModel(str(base_path))
            except ImportError:
                logger.warning("VADER model not available")
                self.use_vader = False
        
        if use_bert:
            try:
                self.bert_model = BertSentimentModel(str(base_path))
            except ImportError:
                logger.warning("BERT model not available")
                self.use_bert = False
        
        logger.info("ReviewAnalyzer initialized")
    
    def extract_features(
        self,
        text: str,
        include_vader: bool = None,
        include_bert: bool = None,
        include_textblob: bool = None
    ) -> Dict[str, float]:
        """
        Extract sentiment features from a single review.
        
        Args:
            text: Review text
            include_vader: Whether to include VADER features
            include_bert: Whether to include BERT features
            include_textblob: Whether to include TextBlob features
            
        Returns:
            Dictionary with sentiment features
        """
        if not isinstance(text, str):
            return self._get_empty_features()
        
        # Use instance defaults if not specified
        include_vader = include_vader if include_vader is not None else self.use_vader
        include_bert = include_bert if include_bert is not None else self.use_bert
        include_textblob = include_textblob if include_textblob is not None else self.use_textblob
        
        features = {}
        
        # TextBlob features
        if include_textblob and TEXTBLOB_AVAILABLE:
            blob = TextBlob(text)
            features['polarity'] = blob.sentiment.polarity
            features['subjectivity'] = blob.sentiment.subjectivity
        else:
            features['polarity'] = 0.0
            features['subjectivity'] = 0.0
        
        # VADER features
        if include_vader and self.use_vader:
            vader_result = self.vader_model.analyze_sentiment(text)
            features['vader_neg'] = vader_result['neg']
            features['vader_neu'] = vader_result['neu']
            features['vader_pos'] = vader_result['pos']
            features['vader_compound'] = vader_result['compound']
            features['vader_sentiment'] = vader_result['sentiment']
            features['vader_confidence'] = vader_result['confidence']
        else:
            features.update({
                'vader_neg': 0.0,
                'vader_neu': 0.0,
                'vader_pos': 0.0,
                'vader_compound': 0.0,
                'vader_sentiment': 'neutral',
                'vader_confidence': 0.0
            })
        
        # BERT features
        if include_bert and self.use_bert:
            bert_result = self.bert_model.analyze_sentiment(text)
            features['bert_negative'] = bert_result['negative']
            features['bert_neutral'] = bert_result['neutral']
            features['bert_positive'] = bert_result['positive']
            features['bert_sentiment'] = bert_result['sentiment']
            features['bert_confidence'] = bert_result['confidence']
        else:
            features.update({
                'bert_negative': 0.0,
                'bert_neutral': 0.0,
                'bert_positive': 0.0,
                'bert_sentiment': 'neutral',
                'bert_confidence': 0.0
            })
        
        # Combined sentiment label
        features['sentiment_label'] = self._get_combined_sentiment(features)
        
        # Text length features
        features['text_length'] = len(text)
        features['word_count'] = len(text.split())
        
        return features
    
    def _get_empty_features(self) -> Dict[str, float]:
        """Get empty feature dictionary."""
        return {
            'polarity': 0.0,
            'subjectivity': 0.0,
            'vader_neg': 0.0,
            'vader_neu': 0.0,
            'vader_pos': 0.0,
            'vader_compound': 0.0,
            'vader_sentiment': 'neutral',
            'vader_confidence': 0.0,
            'bert_negative': 0.0,
            'bert_neutral': 0.0,
            'bert_positive': 0.0,
            'bert_sentiment': 'neutral',
            'bert_confidence': 0.0,
            'sentiment_label': 'neutral',
            'text_length': 0,
            'word_count': 0
        }
    
    def _get_combined_sentiment(self, features: Dict[str, float]) -> str:
        """
        Get combined sentiment label from multiple models.
        
        Args:
            features: Feature dictionary
            
        Returns:
            Combined sentiment label
        """
        # Prefer VADER if available
        if 'vader_sentiment' in features and features['vader_compound'] != 0:
            return features['vader_sentiment']
        
        # Fall back to BERT
        if 'bert_sentiment' in features and features['bert_confidence'] > 0:
            return features['bert_sentiment']
        
        # Fall back to polarity
        if 'polarity' in features:
            if features['polarity'] > 0.1:
                return 'positive'
            elif features['polarity'] < -0.1:
                return 'negative'
        
        return 'neutral'
    
    def extract_features_batch(
        self,
        texts: List[str],
        include_vader: bool = None,
        include_bert: bool = None,
        include_textblob: bool = None
    ) -> pd.DataFrame:
        """
        Extract features for a batch of reviews.
        
        Args:
            texts: List of review texts
            include_vader: Whether to include VADER features
            include_bert: Whether to include BERT features
            include_textblob: Whether to include TextBlob features
            
        Returns:
            DataFrame with sentiment features
        """
        logger.info(f"Extracting features for {len(texts)} reviews...")
        
        features_list = []
        for text in texts:
            features = self.extract_features(text, include_vader, include_bert, include_textblob)
            features_list.append(features)
        
        df = pd.DataFrame(features_list)
        logger.info("Feature extraction completed")
        return df
    
    def analyze_dataframe(
        self,
        df: pd.DataFrame,
        text_col: str,
        output_prefix: str = 'sentiment',
        include_vader: bool = None,
        include_bert: bool = None,
        include_textblob: bool = None
    ) -> pd.DataFrame:
        """
        Analyze sentiment for review column in DataFrame.
        
        Args:
            df: Input DataFrame
            text_col: Review text column name
            output_prefix: Prefix for output columns
            include_vader: Whether to include VADER features
            include_bert: Whether to include BERT features
            include_textblob: Whether to include TextBlob features
            
        Returns:
            DataFrame with sentiment features
        """
        logger.info(f"Analyzing sentiment in DataFrame column {text_col}...")
        
        df = df.copy()
        
        # Extract features for each review
        texts = df[text_col].fillna('').tolist()
        features_df = self.extract_features_batch(texts, include_vader, include_bert, include_textblob)
        
        # Concatenate with original DataFrame
        df = pd.concat([df.reset_index(drop=True), features_df.reset_index(drop=True)], axis=1)
        
        logger.info("DataFrame analysis completed")
        return df
    
    def generate_sentiment_features(
        self,
        df: pd.DataFrame,
        text_col: str,
        output_path: str = None
    ) -> pd.DataFrame:
        """
        Generate sentiment features CSV from reviews.
        
        Args:
            df: Input DataFrame with reviews
            text_col: Review text column name
            output_path: Path to save output CSV
            
        Returns:
            DataFrame with sentiment features
        """
        logger.info("Generating sentiment features...")
        
        # Analyze sentiment
        df_analyzed = self.analyze_dataframe(df, text_col)
        
        # Select sentiment feature columns
        sentiment_cols = [
            'polarity', 'subjectivity',
            'vader_neg', 'vader_neu', 'vader_pos', 'vader_compound', 'vader_sentiment', 'vader_confidence',
            'bert_negative', 'bert_neutral', 'bert_positive', 'bert_sentiment', 'bert_confidence',
            'sentiment_label', 'text_length', 'word_count'
        ]
        
        # Filter to existing columns
        sentiment_cols = [col for col in sentiment_cols if col in df_analyzed.columns]
        
        # Add original identifier columns
        id_cols = [col for col in df.columns if col in ['review_id', 'product_id', 'customer_id', 'order_id']]
        output_cols = id_cols + sentiment_cols
        
        output_df = df_analyzed[output_cols].copy()
        
        # Save to CSV if path provided
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_df.to_csv(output_path, index=False)
            logger.info(f"Sentiment features saved to {output_path}")
        
        return output_df
    
    def get_sentiment_summary(self, df: pd.DataFrame, label_col: str = 'sentiment_label') -> Dict[str, any]:
        """
        Get summary statistics of sentiment analysis.
        
        Args:
            df: DataFrame with sentiment labels
            label_col: Label column name
            
        Returns:
            Dictionary with summary statistics
        """
        if label_col not in df.columns:
            return {}
        
        summary = {
            'total_reviews': len(df),
            'sentiment_distribution': df[label_col].value_counts().to_dict(),
            'sentiment_percentages': (df[label_col].value_counts(normalize=True) * 100).to_dict(),
            'avg_polarity': df['polarity'].mean() if 'polarity' in df.columns else 0.0,
            'avg_subjectivity': df['subjectivity'].mean() if 'subjectivity' in df.columns else 0.0,
            'avg_confidence': df['vader_confidence'].mean() if 'vader_confidence' in df.columns else 0.0
        }
        
        return summary
    
    def compare_models(
        self,
        df: pd.DataFrame,
        text_col: str,
        label_col: str
    ) -> Dict[str, Dict[str, float]]:
        """
        Compare performance of different sentiment models.
        
        Args:
            df: Input DataFrame
            text_col: Review text column name
            label_col: Ground truth label column
            
        Returns:
            Dictionary with model comparison results
        """
        logger.info("Comparing sentiment models...")
        
        comparison = {}
        
        # VADER evaluation
        if self.use_vader:
            try:
                vader_metrics = self.vader_model.evaluate(df, text_col, label_col)
                comparison['vader'] = vader_metrics
            except Exception as e:
                logger.warning(f"VADER evaluation failed: {e}")
        
        # BERT evaluation
        if self.use_bert:
            try:
                bert_metrics = self.bert_model.evaluate(df, text_col, label_col)
                comparison['bert'] = bert_metrics
            except Exception as e:
                logger.warning(f"BERT evaluation failed: {e}")
        
        # TextBlob evaluation (if labels are numeric)
        if self.use_textblob and TEXTBLOB_AVAILABLE:
            try:
                # Convert polarity to sentiment label
                df_copy = df.copy()
                df_copy['textblob_polarity'] = df_copy[text_col].apply(
                    lambda x: TextBlob(str(x)).sentiment.polarity
                )
                df_copy['textblob_sentiment'] = df_copy['textblob_polarity'].apply(
                    lambda x: 'positive' if x > 0.1 else ('negative' if x < -0.1 else 'neutral')
                )
                
                from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
                
                y_true = df_copy[label_col].values
                y_pred = df_copy['textblob_sentiment'].values
                
                comparison['textblob'] = {
                    'accuracy': accuracy_score(y_true, y_pred),
                    'precision': precision_score(y_true, y_pred, average='weighted', zero_division=0),
                    'recall': recall_score(y_true, y_pred, average='weighted', zero_division=0),
                    'f1_score': f1_score(y_true, y_pred, average='weighted', zero_division=0)
                }
            except Exception as e:
                logger.warning(f"TextBlob evaluation failed: {e}")
        
        logger.info("Model comparison completed")
        return comparison


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    analyzer = ReviewAnalyzer(str(base_path), use_bert=False)
    
    # Analyze single review
    review = "This product is amazing! I love it so much. Great quality and fast shipping."
    features = analyzer.extract_features(review)
    print(f"\nReview Analysis:")
    print(f"Review: {review}")
    print(f"Sentiment: {features['sentiment_label']}")
    print(f"Confidence: {features['vader_confidence']:.2f}")
    print(f"Polarity: {features['polarity']:.2f}")
    
    # Analyze batch
    reviews = [
        "I hate this product, it's terrible.",
        "This product is okay, nothing special.",
        "Absolutely fantastic product!"
    ]
    
    batch_features = analyzer.extract_features_batch(reviews)
    print(f"\nBatch Analysis:")
    print(batch_features[['sentiment_label', 'vader_confidence', 'polarity']])
