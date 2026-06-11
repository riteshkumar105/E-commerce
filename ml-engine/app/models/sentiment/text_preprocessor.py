"""
Text Preprocessor
Text preprocessing utilities for sentiment analysis including tokenization, stopword removal, and lemmatization.
"""

import pandas as pd
import numpy as np
import re
import logging
from typing import List, Optional, Union
from pathlib import Path
import sys

try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    from nltk.tag import pos_tag
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK library not installed. Install with: pip install nltk")

logger = logging.getLogger(__name__)


class TextPreprocessor:
    """
    Text preprocessing utilities for sentiment analysis.
    
    Features:
    - Tokenization
    - Stopword removal
    - Lemmatization
    - Text cleaning
    - Lowercasing
    - Punctuation removal
    - Number normalization
    """
    
    def __init__(self, base_path: str = None, remove_stopwords: bool = True, lemmatize: bool = True):
        """
        Initialize TextPreprocessor.
        
        Args:
            base_path: Base directory path for the project
            remove_stopwords: Whether to remove stopwords
            lemmatize: Whether to lemmatize tokens
        """
        if not NLTK_AVAILABLE:
            raise ImportError("NLTK library is required. Install with: pip install nltk")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.remove_stopwords = remove_stopwords
        self.lemmatize = lemmatize
        
        # Download required NLTK data
        self._download_nltk_data()
        
        # Initialize components
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english')) if remove_stopwords else set()
        
        logger.info("TextPreprocessor initialized")
    
    def _download_nltk_data(self):
        """Download required NLTK data."""
        try:
            nltk_data = ['punkt', 'stopwords', 'wordnet', 'averaged_perceptron_tagger']
            for data in nltk_data:
                try:
                    nltk.data.find(data)
                except LookupError:
                    nltk.download(data, quiet=True)
            logger.info("NLTK data downloaded successfully")
        except Exception as e:
            logger.error(f"Error downloading NLTK data: {e}")
    
    def clean_text(self, text: str) -> str:
        """
        Clean text by removing special characters, extra spaces, etc.
        
        Args:
            text: Input text
            
        Returns:
            Cleaned text
        """
        if not isinstance(text, str):
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove URLs
        text = re.sub(r'http\S+|www\.\S+', '', text)
        
        # Remove email addresses
        text = re.sub(r'\S*@\S*\s?', '', text)
        
        # Remove HTML tags
        text = re.sub(r'<.*?>', '', text)
        
        # Remove numbers (optional - keep for some analyses)
        # text = re.sub(r'\d+', '', text)
        
        # Remove special characters and punctuation (keep apostrophes for contractions)
        text = re.sub(r'[^a-zA-Z\s\']', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words.
        
        Args:
            text: Input text
            
        Returns:
            List of tokens
        """
        if not text:
            return []
        
        try:
            tokens = word_tokenize(text)
            return tokens
        except Exception as e:
            logger.warning(f"Error tokenizing text: {e}")
            return text.split()
    
    def remove_stopwords_from_tokens(self, tokens: List[str]) -> List[str]:
        """
        Remove stopwords from tokens.
        
        Args:
            tokens: List of tokens
            
        Returns:
            List of tokens without stopwords
        """
        if not self.remove_stopwords:
            return tokens
        
        return [token for token in tokens if token.lower() not in self.stop_words]
    
    def lemmatize_tokens(self, tokens: List[str]) -> List[str]:
        """
        Lemmatize tokens.
        
        Args:
            tokens: List of tokens
            
        Returns:
            List of lemmatized tokens
        """
        if not self.lemmatize:
            return tokens
        
        try:
            # Get POS tags for better lemmatization
            pos_tags = pos_tag(tokens)
            
            lemmatized = []
            for token, pos in pos_tags:
                # Map POS tag to WordNet POS
                wn_pos = self._get_wordnet_pos(pos)
                if wn_pos:
                    lemmatized.append(self.lemmatizer.lemmatize(token, pos=wn_pos))
                else:
                    lemmatized.append(self.lemmatizer.lemmatize(token))
            
            return lemmatized
        except Exception as e:
            logger.warning(f"Error lemmatizing tokens: {e}")
            # Fallback to simple lemmatization
            return [self.lemmatizer.lemmatize(token) for token in tokens]
    
    def _get_wordnet_pos(self, treebank_tag: str) -> Optional[str]:
        """
        Map Treebank POS tags to WordNet POS tags.
        
        Args:
            treebank_tag: Treebank POS tag
            
        Returns:
            WordNet POS tag or None
        """
        tag_map = {
            'J': 'a',  # Adjective
            'N': 'n',  # Noun
            'V': 'v',  # Verb
            'R': 'r'   # Adverb
        }
        return tag_map.get(treebank_tag[0], None)
    
    def preprocess_text(
        self,
        text: str,
        clean: bool = True,
        tokenize: bool = True,
        remove_stopwords: bool = None,
        lemmatize: bool = None
    ) -> Union[str, List[str]]:
        """
        Complete preprocessing pipeline.
        
        Args:
            text: Input text
            clean: Whether to clean text
            tokenize: Whether to tokenize
            remove_stopwords: Whether to remove stopwords
            lemmatize: Whether to lemmatize
            
        Returns:
            Preprocessed text or tokens
        """
        if not isinstance(text, str):
            if tokenize:
                return []
            return ""
        
        # Use instance defaults if not specified
        remove_stopwords = remove_stopwords if remove_stopwords is not None else self.remove_stopwords
        lemmatize = lemmatize if lemmatize is not None else self.lemmatize
        
        # Clean text
        if clean:
            text = self.clean_text(text)
        
        if not text:
            return [] if tokenize else ""
        
        # Tokenize
        if tokenize:
            tokens = self.tokenize(text)
            
            # Remove stopwords
            if remove_stopwords:
                tokens = self.remove_stopwords_from_tokens(tokens)
            
            # Lemmatize
            if lemmatize:
                tokens = self.lemmatize_tokens(tokens)
            
            # Remove empty tokens
            tokens = [token for token in tokens if token]
            
            return tokens
        else:
            return text
    
    def preprocess_dataframe(
        self,
        df: pd.DataFrame,
        text_col: str,
        output_col: str = 'preprocessed_text',
        tokenize_output: bool = False
    ) -> pd.DataFrame:
        """
        Preprocess text column in DataFrame.
        
        Args:
            df: Input DataFrame
            text_col: Text column name
            output_col: Output column name
            tokenize_output: Whether to output tokens instead of text
            
        Returns:
            DataFrame with preprocessed text
        """
        logger.info(f"Preprocessing column {text_col} in DataFrame...")
        
        df = df.copy()
        
        # Apply preprocessing
        if tokenize_output:
            df[output_col] = df[text_col].apply(
                lambda x: self.preprocess_text(x, tokenize=True)
            )
        else:
            df[output_col] = df[text_col].apply(
                lambda x: ' '.join(self.preprocess_text(x, tokenize=True)) if isinstance(x, str) else ''
            )
        
        logger.info("Preprocessing completed")
        return df
    
    def get_text_statistics(self, texts: List[str]) -> dict:
        """
        Get statistics about text data.
        
        Args:
            texts: List of texts
            
        Returns:
            Dictionary with text statistics
        """
        stats = {
            'total_texts': len(texts),
            'avg_length': 0,
            'min_length': 0,
            'max_length': 0,
            'total_tokens': 0,
            'avg_tokens_per_text': 0,
            'vocabulary_size': 0
        }
        
        if not texts:
            return stats
        
        lengths = [len(text.split()) for text in texts if text]
        tokens_list = [self.tokenize(text) for text in texts if text]
        all_tokens = [token for tokens in tokens_list for token in tokens]
        
        stats['avg_length'] = np.mean(lengths) if lengths else 0
        stats['min_length'] = np.min(lengths) if lengths else 0
        stats['max_length'] = np.max(lengths) if lengths else 0
        stats['total_tokens'] = len(all_tokens)
        stats['avg_tokens_per_text'] = np.mean([len(tokens) for tokens in tokens_list]) if tokens_list else 0
        stats['vocabulary_size'] = len(set(all_tokens))
        
        return stats


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    preprocessor = TextPreprocessor()
    
    sample_text = "This is an AMAZING product! I love it so much. The quality is great and the price is reasonable."
    
    # Clean text
    cleaned = preprocessor.clean_text(sample_text)
    print(f"Cleaned: {cleaned}")
    
    # Tokenize
    tokens = preprocessor.tokenize(cleaned)
    print(f"Tokens: {tokens}")
    
    # Remove stopwords
    tokens_no_stop = preprocessor.remove_stopwords_from_tokens(tokens)
    print(f"Without stopwords: {tokens_no_stop}")
    
    # Lemmatize
    lemmatized = preprocessor.lemmatize_tokens(tokens_no_stop)
    print(f"Lemmatized: {lemmatized}")
    
    # Full preprocessing
    preprocessed = preprocessor.preprocess_text(sample_text)
    print(f"Preprocessed: {preprocessed}")
