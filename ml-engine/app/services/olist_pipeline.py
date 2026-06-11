"""
OLIST Dataset ETL Pipeline
Processes OLIST Brazilian e-commerce dataset with cleaning, validation, and merging.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, Optional
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from data_pipeline.transformers import (
    DataLoader, DataValidator, DataCleaner, DataTransformer,
    PipelineManager, SchemaDefinition
)

logger = logging.getLogger(__name__)


class OlistPipeline:
    """
    ETL pipeline for OLIST Brazilian e-commerce dataset.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize OlistPipeline.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.raw_path = self.base_path / 'data/raw/olist'
        self.processed_path = self.base_path / 'data/processed/olist'
        
        # Initialize ETL components
        self.loader = DataLoader(self.base_path)
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
        
        # Create processed directory
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"OlistPipeline initialized with base path: {self.base_path}")
    
    def run_full_pipeline(self):
        """
        Run the complete OLIST ETL pipeline.
        """
        logger.info("=" * 60)
        logger.info("Starting OLIST ETL Pipeline")
        logger.info("=" * 60)
        
        # Load all datasets
        orders = self.load_and_clean_orders()
        customers = self.load_and_clean_customers()
        products = self.load_and_clean_products()
        sellers = self.load_and_clean_sellers()
        order_items = self.load_and_clean_order_items()
        order_payments = self.load_and_clean_order_payments()
        order_reviews = self.load_and_clean_order_reviews()
        
        # Merge datasets
        merged_dataset = self.merge_datasets(
            orders, customers, products, sellers,
            order_items, order_payments, order_reviews
        )
        
        # Calculate derived metrics
        merged_dataset = self.calculate_metrics(merged_dataset)
        
        # Save all cleaned datasets
        self.save_cleaned_datasets(
            orders, customers, products, sellers,
            order_items, order_payments, order_reviews, merged_dataset
        )
        
        # Generate validation reports
        self.generate_validation_reports(
            orders, customers, products, sellers,
            order_items, order_payments, order_reviews, merged_dataset
        )
        
        logger.info("=" * 60)
        logger.info("OLIST ETL Pipeline Completed Successfully")
        logger.info("=" * 60)
    
    def load_and_clean_orders(self) -> pd.DataFrame:
        """Load and clean orders dataset."""
        logger.info("Processing orders dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_orders_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Normalize date columns
        date_columns = [
            'order_purchase_timestamp',
            'order_approved_at',
            'order_delivered_carrier_date',
            'order_delivered_customer_date',
            'order_estimated_delivery_date'
        ]
        df = self.cleaner.normalize_dates(df, date_columns)
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(
            df,
            strategy='fill',
            columns=['order_approved_at', 'order_delivered_carrier_date']
        )
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Convert order status to category
        df['order_status'] = df['order_status'].astype('category')
        
        logger.info(f"Orders dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_customers(self) -> pd.DataFrame:
        """Load and clean customers dataset."""
        logger.info("Processing customers dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_customers_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Standardize text
        df = self.cleaner.standardize_text(
            df,
            text_columns=['customer_city', 'customer_state'],
            operations=['strip', 'title']
        )
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        logger.info(f"Customers dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_products(self) -> pd.DataFrame:
        """Load and clean products dataset."""
        logger.info("Processing products dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_products_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(
            df,
            strategy='fill',
            fill_value=0,
            columns=['product_category_name', 'product_name_lenght', 
                    'product_description_lenght', 'product_photos_qty']
        )
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        logger.info(f"Products dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_sellers(self) -> pd.DataFrame:
        """Load and clean sellers dataset."""
        logger.info("Processing sellers dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_sellers_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Standardize text
        df = self.cleaner.standardize_text(
            df,
            text_columns=['seller_city', 'seller_state'],
            operations=['strip', 'title']
        )
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        logger.info(f"Sellers dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_order_items(self) -> pd.DataFrame:
        """Load and clean order items dataset."""
        logger.info("Processing order items dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_order_items_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Convert shipping limit date
        df = self.cleaner.normalize_dates(df, ['shipping_limit_date'])
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(df, strategy='fill', fill_value=0)
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Convert data types
        dtype_mapping = {
            'order_item_id': 'int32',
            'price': 'float32',
            'freight_value': 'float32'
        }
        df = self.cleaner.convert_dtypes(df, dtype_mapping=dtype_mapping)
        
        logger.info(f"Order items dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_order_payments(self) -> pd.DataFrame:
        """Load and clean order payments dataset."""
        logger.info("Processing order payments dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_order_payments_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(df, strategy='fill', fill_value=0)
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Convert payment type to category
        df['payment_type'] = df['payment_type'].astype('category')
        
        # Convert data types
        dtype_mapping = {
            'payment_sequential': 'int32',
            'payment_installments': 'int32',
            'payment_value': 'float32'
        }
        df = self.cleaner.convert_dtypes(df, dtype_mapping=dtype_mapping)
        
        logger.info(f"Order payments dataset cleaned: {len(df)} rows")
        return df
    
    def load_and_clean_order_reviews(self) -> pd.DataFrame:
        """Load and clean order reviews dataset."""
        logger.info("Processing order reviews dataset...")
        
        df = self.loader.load_csv(self.raw_path / 'olist_order_reviews_dataset.csv')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        # Normalize date columns
        date_columns = ['review_creation_date', 'review_answer_timestamp']
        df = self.cleaner.normalize_dates(df, date_columns)
        
        # Handle missing values in review comments
        df['review_comment_title'] = df['review_comment_title'].fillna('No Title')
        df['review_comment_message'] = df['review_comment_message'].fillna('No Message')
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Convert review score to category
        df['review_score'] = df['review_score'].astype('category')
        
        logger.info(f"Order reviews dataset cleaned: {len(df)} rows")
        return df
    
    def merge_datasets(
        self,
        orders: pd.DataFrame,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        sellers: pd.DataFrame,
        order_items: pd.DataFrame,
        order_payments: pd.DataFrame,
        order_reviews: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Merge all OLIST datasets.
        
        Args:
            orders: Orders DataFrame
            customers: Customers DataFrame
            products: Products DataFrame
            sellers: Sellers DataFrame
            order_items: Order items DataFrame
            order_payments: Order payments DataFrame
            order_reviews: Order reviews DataFrame
            
        Returns:
            Merged DataFrame
        """
        logger.info("Merging datasets...")
        
        # Start with orders
        merged = orders.copy()
        
        # Merge with customers
        merged = self.transformer.merge_dataframes(
            merged, customers, on='customer_id', how='left'
        )
        
        # Merge with order items
        merged = self.transformer.merge_dataframes(
            merged, order_items, on='order_id', how='left'
        )
        
        # Merge with products
        merged = self.transformer.merge_dataframes(
            merged, products, on='product_id', how='left'
        )
        
        # Merge with sellers
        merged = self.transformer.merge_dataframes(
            merged, sellers, on='seller_id', how='left'
        )
        
        # Merge with order payments
        merged = self.transformer.merge_dataframes(
            merged, order_payments, on='order_id', how='left'
        )
        
        # Merge with order reviews
        merged = self.transformer.merge_dataframes(
            merged, order_reviews, on='order_id', how='left'
        )
        
        logger.info(f"Datasets merged: {len(merged)} rows, {len(merged.columns)} columns")
        return merged
    
    def calculate_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate derived metrics for the merged dataset.
        
        Args:
            df: Merged DataFrame
            
        Returns:
            DataFrame with calculated metrics
        """
        logger.info("Calculating derived metrics...")
        
        # Calculate order value (price + freight)
        df['order_value'] = df['price'] + df['freight_value']
        
        # Calculate delivery time in days
        df = self.transformer.calculate_time_delta(
            df,
            start_col='order_purchase_timestamp',
            end_col='order_delivered_customer_date',
            output_col='delivery_time_days',
            unit='days'
        )
        
        # Calculate estimated delivery accuracy
        df = self.transformer.calculate_time_delta(
            df,
            start_col='order_estimated_delivery_date',
            end_col='order_delivered_customer_date',
            output_col='delivery_delay_days',
            unit='days'
        )
        
        # Calculate approval time
        df = self.transformer.calculate_time_delta(
            df,
            start_col='order_purchase_timestamp',
            end_col='order_approved_at',
            output_col='approval_time_hours',
            unit='hours'
        )
        
        # Extract date features from purchase timestamp
        df = self.transformer.create_datetime_features(
            df,
            date_column='order_purchase_timestamp',
            features=['year', 'month', 'day', 'weekday', 'hour']
        )
        
        logger.info("Derived metrics calculated")
        return df
    
    def save_cleaned_datasets(
        self,
        orders: pd.DataFrame,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        sellers: pd.DataFrame,
        order_items: pd.DataFrame,
        order_payments: pd.DataFrame,
        order_reviews: pd.DataFrame,
        merged_dataset: pd.DataFrame
    ):
        """Save all cleaned datasets to processed directory."""
        logger.info("Saving cleaned datasets...")
        
        self.loader.save_csv(orders, self.processed_path / 'orders_cleaned.csv')
        self.loader.save_csv(customers, self.processed_path / 'customers_cleaned.csv')
        self.loader.save_csv(products, self.processed_path / 'products_cleaned.csv')
        self.loader.save_csv(sellers, self.processed_path / 'sellers_cleaned.csv')
        self.loader.save_csv(order_items, self.processed_path / 'order_items_cleaned.csv')
        self.loader.save_csv(order_payments, self.processed_path / 'order_payments_cleaned.csv')
        self.loader.save_csv(order_reviews, self.processed_path / 'reviews_cleaned.csv')
        self.loader.save_csv(merged_dataset, self.processed_path / 'merged_dataset.csv')
        
        logger.info("All cleaned datasets saved")
    
    def generate_validation_reports(
        self,
        orders: pd.DataFrame,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        sellers: pd.DataFrame,
        order_items: pd.DataFrame,
        order_payments: pd.DataFrame,
        order_reviews: pd.DataFrame,
        merged_dataset: pd.DataFrame
    ):
        """Generate validation reports for all datasets."""
        logger.info("Generating validation reports...")
        
        datasets = {
            'orders': orders,
            'customers': customers,
            'products': products,
            'sellers': sellers,
            'order_items': order_items,
            'order_payments': order_payments,
            'order_reviews': order_reviews,
            'merged_dataset': merged_dataset
        }
        
        for name, df in datasets.items():
            report_path = self.processed_path / f'{name}_validation_report.txt'
            self.validator.generate_validation_report(df, report_path, name)
        
        logger.info("All validation reports generated")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run pipeline
    pipeline = OlistPipeline()
    pipeline.run_full_pipeline()
