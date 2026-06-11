"""
Generate Sentiment Features
Script to generate sentiment features from Amazon and Olist review data.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.sentiment.review_analyzer import ReviewAnalyzer
from data_pipeline.transformers import DataLoader

logger = logging.getLogger(__name__)


def generate_sentiment_features():
    """Generate sentiment features from review data."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    base_path = Path(__file__).parent.parent.parent.parent
    loader = DataLoader(str(base_path))
    
    # Initialize analyzer
    analyzer = ReviewAnalyzer(str(base_path), use_bert=False)  # BERT is optional
    
    # Process Amazon reviews
    logger.info("Processing Amazon reviews...")
    try:
        amazon_df = loader.load_csv(base_path / 'data/processed/amazon/amazon_cleaned.csv')
        
        if 'review_text' in amazon_df.columns:
            amazon_features = analyzer.generate_sentiment_features(
                amazon_df,
                'review_text',
                base_path / 'data/features/sentiment_features_amazon.csv'
            )
            logger.info(f"Amazon sentiment features generated: {len(amazon_features)} rows")
            
            # Print summary
            summary = analyzer.get_sentiment_summary(amazon_features)
            logger.info(f"Amazon sentiment summary: {summary}")
        else:
            logger.warning("Review text column not found in Amazon data")
    except Exception as e:
        logger.error(f"Error processing Amazon reviews: {e}")
    
    # Process OLIST reviews
    logger.info("Processing OLIST reviews...")
    try:
        olist_df = loader.load_csv(base_path / 'data/processed/olist/merged_dataset.csv')
        
        # Find review text column
        review_col = None
        for col in olist_df.columns:
            if 'review' in col.lower() and 'comment' in col.lower():
                review_col = col
                break
        
        if review_col:
            olist_features = analyzer.generate_sentiment_features(
                olist_df,
                review_col,
                base_path / 'data/features/sentiment_features_olist.csv'
            )
            logger.info(f"OLIST sentiment features generated: {len(olist_features)} rows")
            
            # Print summary
            summary = analyzer.get_sentiment_summary(olist_features)
            logger.info(f"OLIST sentiment summary: {summary}")
        else:
            logger.warning("Review text column not found in OLIST data")
    except Exception as e:
        logger.error(f"Error processing OLIST reviews: {e}")
    
    # Combine features if both exist
    logger.info("Combining sentiment features...")
    try:
        amazon_path = base_path / 'data/features/sentiment_features_amazon.csv'
        olist_path = base_path / 'data/features/sentiment_features_olist.csv'
        
        if amazon_path.exists() and olist_path.exists():
            amazon_features = pd.read_csv(amazon_path)
            olist_features = pd.read_csv(olist_path)
            
            # Add source column
            amazon_features['source'] = 'amazon'
            olist_features['source'] = 'olist'
            
            # Combine
            combined_features = pd.concat([amazon_features, olist_features], ignore_index=True)
            
            # Save combined
            combined_output = base_path / 'data/features/sentiment_features.csv'
            combined_features.to_csv(combined_output, index=False)
            logger.info(f"Combined sentiment features saved: {len(combined_features)} rows")
        elif amazon_path.exists():
            # Only Amazon exists
            amazon_features = pd.read_csv(amazon_path)
            combined_output = base_path / 'data/features/sentiment_features.csv'
            amazon_features.to_csv(combined_output, index=False)
            logger.info(f"Amazon sentiment features saved as combined: {len(amazon_features)} rows")
        elif olist_path.exists():
            # Only OLIST exists
            olist_features = pd.read_csv(olist_path)
            combined_output = base_path / 'data/features/sentiment_features.csv'
            olist_features.to_csv(combined_output, index=False)
            logger.info(f"OLIST sentiment features saved as combined: {len(olist_features)} rows")
        else:
            logger.warning("No sentiment features generated")
    except Exception as e:
        logger.error(f"Error combining features: {e}")
    
    logger.info("Sentiment feature generation completed")


if __name__ == '__main__':
    generate_sentiment_features()
