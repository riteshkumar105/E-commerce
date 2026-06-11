"""
Amazon Dataset ETL Pipeline
Processes Amazon product reviews dataset with cleaning, text processing, and sentiment analysis.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys
import re

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from data_pipeline.transformers import (
    DataLoader, DataValidator, DataCleaner, DataTransformer
)

logger = logging.getLogger(__name__)


class AmazonPipeline:
    """
    ETL pipeline for Amazon product reviews dataset.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize AmazonPipeline.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.raw_path = self.base_path / 'data/raw/amazon'
        self.processed_path = self.base_path / 'data/processed/amazon'
        
        # Initialize ETL components
        self.loader = DataLoader(self.base_path)
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
        
        # Create processed directory
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"AmazonPipeline initialized with base path: {self.base_path}")
    
    def run_full_pipeline(self):
        """
        Run the complete Amazon ETL pipeline.
        """
        logger.info("=" * 60)
        logger.info("Starting Amazon ETL Pipeline")
        logger.info("=" * 60)
        
        # Load and clean dataset
        df = self.load_and_clean_data()
        
        # Clean review text
        df = self.clean_review_text(df)
        
        # Normalize ratings
        df = self.normalize_ratings(df)
        
        # Remove duplicate products
        df = self.remove_duplicate_products(df)
        
        # Perform sentiment analysis
        df_sentiment = self.perform_sentiment_analysis(df)
        
        # Save datasets
        self.save_datasets(df, df_sentiment)
        
        # Generate validation reports
        self.generate_validation_reports(df, df_sentiment)
        
        logger.info("=" * 60)
        logger.info("Amazon ETL Pipeline Completed Successfully")
        logger.info("=" * 60)
    
    def load_and_clean_data(self) -> pd.DataFrame:
        """
        Load and clean the Amazon dataset.
        
        Returns:
            Cleaned DataFrame
        """
        logger.info("Loading Amazon dataset...")
        
        # Load the dataset
        df = self.loader.load_csv(self.raw_path / 'amazon.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        logger.info(f"Dataset loaded: {len(df)} rows, {len(df.columns)} columns")
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(
            df,
            strategy='fill',
            fill_value='Unknown',
            columns=['product_id', 'product_name', 'category', 'reviewed_at']
        )
        
        # Handle missing values in numeric columns
        df = self.cleaner.handle_missing_values(
            df,
            strategy='fill',
            fill_value=0,
            columns=['rating', 'positive_votes', 'total_votes']
        )
        
        # Normalize date column
        if 'reviewed_at' in df.columns:
            df = self.cleaner.normalize_dates(df, ['reviewed_at'])
        
        # Standardize text columns
        text_columns = ['product_name', 'category', 'review_title', 'review_content']
        text_columns = [col for col in text_columns if col in df.columns]
        
        df = self.cleaner.standardize_text(
            df,
            text_columns=text_columns,
            operations=['strip']
        )
        
        # Convert data types
        dtype_mapping = {
            'rating': 'float32',
            'positive_votes': 'int32',
            'total_votes': 'int32'
        }
        df = self.cleaner.convert_dtypes(df, dtype_mapping=dtype_mapping)
        
        logger.info(f"Dataset cleaned: {len(df)} rows")
        return df
    
    def clean_review_text(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean review text by removing HTML, noise, and standardizing format.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with cleaned review text
        """
        logger.info("Cleaning review text...")
        
        # Define text cleaning function
        def clean_text(text):
            if pd.isna(text) or text == '':
                return ''
            
            text = str(text)
            
            # Remove HTML tags
            text = re.sub(r'<[^>]+>', '', text)
            
            # Remove URLs
            text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
            
            # Remove email addresses
            text = re.sub(r'\S+@\S+', '', text)
            
            # Remove extra whitespace
            text = re.sub(r'\s+', ' ', text).strip()
            
            # Remove special characters (keep letters, numbers, basic punctuation)
            text = re.sub(r'[^\w\s\.,!?-]', '', text)
            
            return text
        
        # Apply to review columns if they exist
        review_columns = ['review_title', 'review_content']
        for col in review_columns:
            if col in df.columns:
                df[col] = df[col].apply(clean_text)
                logger.info(f"Cleaned {col}")
        
        return df
    
    def normalize_ratings(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize ratings to ensure they are within valid range.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with normalized ratings
        """
        logger.info("Normalizing ratings...")
        
        if 'rating' in df.columns:
            # Ensure ratings are within 1-5 range
            df['rating'] = df['rating'].clip(lower=1, upper=5)
            
            # Round to 1 decimal place
            df['rating'] = df['rating'].round(1)
            
            logger.info(f"Ratings normalized. Range: {df['rating'].min()} - {df['rating'].max()}")
        
        return df
    
    def remove_duplicate_products(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove duplicate products based on product_id.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with duplicate products removed
        """
        logger.info("Removing duplicate products...")
        
        if 'product_id' in df.columns:
            initial_rows = len(df)
            
            # Keep the first occurrence of each product
            df = df.drop_duplicates(subset=['product_id'], keep='first')
            
            removed_rows = initial_rows - len(df)
            logger.info(f"Removed {removed_rows} duplicate product rows")
        
        return df
    
    def perform_sentiment_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Perform sentiment analysis on reviews.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with sentiment columns
        """
        logger.info("Performing sentiment analysis...")
        
        df_sentiment = df.copy()
        
        # Rule-based sentiment based on rating
        if 'rating' in df_sentiment.columns:
            def get_sentiment_from_rating(rating):
                if rating >= 4.0:
                    return 'Positive'
                elif rating >= 3.0:
                    return 'Neutral'
                else:
                    return 'Negative'
            
            df_sentiment['sentiment'] = df_sentiment['rating'].apply(get_sentiment_from_rating)
            
            # Create sentiment score (1-5 mapped to -1 to 1)
            df_sentiment['sentiment_score'] = (df_sentiment['rating'] - 3) / 2
            
            # Create sentiment categories
            df_sentiment['sentiment_category'] = pd.cut(
                df_sentiment['sentiment_score'],
                bins=[-1.1, -0.33, 0.33, 1.1],
                labels=['Negative', 'Neutral', 'Positive']
            )
        
        # Calculate helpfulness ratio
        if 'positive_votes' in df_sentiment.columns and 'total_votes' in df_sentiment.columns:
            df_sentiment['helpfulness_ratio'] = np.where(
                df_sentiment['total_votes'] > 0,
                df_sentiment['positive_votes'] / df_sentiment['total_votes'],
                0
            )
        
        # Extract review length features
        if 'review_content' in df_sentiment.columns:
            df_sentiment['review_length'] = df_sentiment['review_content'].str.len()
            df_sentiment['review_word_count'] = df_sentiment['review_content'].str.split().str.len()
        
        if 'review_title' in df_sentiment.columns:
            df_sentiment['title_length'] = df_sentiment['review_title'].str.len()
        
        logger.info("Sentiment analysis completed")
        return df_sentiment
    
    def save_datasets(self, df_cleaned: pd.DataFrame, df_sentiment: pd.DataFrame):
        """
        Save cleaned and sentiment datasets.
        
        Args:
            df_cleaned: Cleaned DataFrame
            df_sentiment: DataFrame with sentiment analysis
        """
        logger.info("Saving datasets...")
        
        self.loader.save_csv(df_cleaned, self.processed_path / 'amazon_cleaned.csv')
        self.loader.save_csv(df_sentiment, self.processed_path / 'amazon_sentiment.csv')
        
        logger.info("Datasets saved")
    
    def generate_validation_reports(self, df_cleaned: pd.DataFrame, df_sentiment: pd.DataFrame):
        """
        Generate validation reports for datasets.
        
        Args:
            df_cleaned: Cleaned DataFrame
            df_sentiment: DataFrame with sentiment analysis
        """
        logger.info("Generating validation reports...")
        
        # Report for cleaned dataset
        self.validator.generate_validation_report(
            df_cleaned,
            self.processed_path / 'amazon_cleaned_validation_report.txt',
            'amazon_cleaned'
        )
        
        # Report for sentiment dataset
        self.validator.generate_validation_report(
            df_sentiment,
            self.processed_path / 'amazon_sentiment_validation_report.txt',
            'amazon_sentiment'
        )
        
        logger.info("Validation reports generated")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run pipeline
    pipeline = AmazonPipeline()
    pipeline.run_full_pipeline()
