"""
Generate Product Features
Script to generate product intelligence features from processed data.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.product_intelligence.product_feature_engine import ProductFeatureEngine
from data_pipeline.transformers import DataLoader

logger = logging.getLogger(__name__)


def generate_product_features():
    """Generate product intelligence features from processed data."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    base_path = Path(__file__).parent.parent.parent.parent
    loader = DataLoader(str(base_path))
    
    # Initialize feature engine
    engine = ProductFeatureEngine(str(base_path))
    
    # Process OLIST data
    logger.info("Processing OLIST data...")
    try:
        olist_df = loader.load_csv(base_path / 'data/processed/olist/merged_dataset.csv')
        
        # Generate features
        olist_features = engine.generate_product_features(
            olist_df,
            product_id_col='product_id',
            date_col='order_purchase_timestamp',
            quantity_col='order_item_qty',
            price_col='price',
            customer_id_col='customer_id',
            rating_col='review_score'
        )
        
        # Save features
        olist_output = base_path / 'data/features/product_features_olist.csv'
        engine.save_features(olist_features, olist_output)
        logger.info(f"OLIST product features saved: {len(olist_features)} products")
        
        # Print summary
        print(f"\nOLIST Product Features Summary:")
        print(f"Total products: {len(olist_features)}")
        print(f"Average sales velocity: {olist_features['sales_velocity'].mean():.2f}")
        print(f"Average return rate: {olist_features['return_rate'].mean():.2%}")
        print(f"Average popularity score: {olist_features['popularity_score'].mean():.2f}")
        print(f"Average growth rate: {olist_features['growth_rate'].mean():.2f}%")
        print(f"Average rating: {olist_features['average_rating'].mean():.2f}")
        
    except Exception as e:
        logger.error(f"Error processing OLIST data: {e}")
    
    # Process UK Retail data
    logger.info("Processing UK Retail data...")
    try:
        uk_df = loader.load_csv(base_path / 'data/processed/uk_retail/retail_filtered.csv')
        
        # Generate features
        uk_features = engine.generate_product_features(
            uk_df,
            product_id_col='StockCode',
            date_col='InvoiceDate',
            quantity_col='Quantity',
            price_col='UnitPrice',
            customer_id_col='CustomerID',
            rating_col=None
        )
        
        # Save features
        uk_output = base_path / 'data/features/product_features_uk_retail.csv'
        engine.save_features(uk_features, uk_output)
        logger.info(f"UK Retail product features saved: {len(uk_features)} products")
        
    except Exception as e:
        logger.error(f"Error processing UK Retail data: {e}")
    
    # Combine features if both exist
    logger.info("Combining product features...")
    try:
        olist_path = base_path / 'data/features/product_features_olist.csv'
        uk_path = base_path / 'data/features/product_features_uk_retail.csv'
        
        if olist_path.exists() and uk_path.exists():
            olist_features = pd.read_csv(olist_path)
            uk_features = pd.read_csv(uk_path)
            
            # Add source column
            olist_features['source'] = 'olist'
            uk_features['source'] = 'uk_retail'
            
            # Combine
            combined_features = pd.concat([olist_features, uk_features], ignore_index=True)
            
            # Save combined
            combined_output = base_path / 'data/features/product_features.csv'
            combined_features.to_csv(combined_output, index=False)
            logger.info(f"Combined product features saved: {len(combined_features)} products")
        elif olist_path.exists():
            # Only OLIST exists
            olist_features = pd.read_csv(olist_path)
            combined_output = base_path / 'data/features/product_features.csv'
            olist_features.to_csv(combined_output, index=False)
            logger.info(f"OLIST product features saved as combined: {len(olist_features)} products")
        elif uk_path.exists():
            # Only UK exists
            uk_features = pd.read_csv(uk_path)
            combined_output = base_path / 'data/features/product_features.csv'
            uk_features.to_csv(combined_output, index=False)
            logger.info(f"UK Retail product features saved as combined: {len(uk_features)} products")
        else:
            logger.warning("No product features generated")
    except Exception as e:
        logger.error(f"Error combining features: {e}")
    
    logger.info("Product feature generation completed")


if __name__ == '__main__':
    generate_product_features()
