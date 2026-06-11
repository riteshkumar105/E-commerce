"""
UK Retail Dataset ETL Pipeline
Processes UK online retail dataset with filtering, cleaning, and metrics calculation.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from data_pipeline.transformers import (
    DataLoader, DataValidator, DataCleaner, DataTransformer
)

logger = logging.getLogger(__name__)


class UkRetailPipeline:
    """
    ETL pipeline for UK Online Retail dataset.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize UkRetailPipeline.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.raw_path = self.base_path / 'data/raw/uk_retail'
        self.processed_path = self.base_path / 'data/processed/uk_retail'
        
        # Initialize ETL components
        self.loader = DataLoader(self.base_path)
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
        
        # Create processed directory
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"UkRetailPipeline initialized with base path: {self.base_path}")
    
    def run_full_pipeline(self):
        """
        Run the complete UK Retail ETL pipeline.
        """
        logger.info("=" * 60)
        logger.info("Starting UK Retail ETL Pipeline")
        logger.info("=" * 60)
        
        # Load and clean dataset
        df = self.load_and_clean_data()
        
        # Filter invalid transactions
        df_filtered = self.filter_invalid_transactions(df)
        
        # Calculate transaction metrics
        df_filtered = self.calculate_transaction_metrics(df_filtered)
        
        # Save datasets
        self.save_datasets(df, df_filtered)
        
        # Generate validation reports
        self.generate_validation_reports(df, df_filtered)
        
        logger.info("=" * 60)
        logger.info("UK Retail ETL Pipeline Completed Successfully")
        logger.info("=" * 60)
    
    def load_and_clean_data(self) -> pd.DataFrame:
        """
        Load and clean the UK retail dataset.
        
        Returns:
            Cleaned DataFrame
        """
        logger.info("Loading UK retail dataset...")
        
        # Load the dataset (note: file is named online_retail_II.csv)
        df = self.loader.load_csv(self.raw_path / 'online_retail_II.csv', encoding='latin1')
        
        # Clean column names
        df = self.cleaner.clean_column_names(df)
        
        logger.info(f"Dataset loaded: {len(df)} rows, {len(df.columns)} columns")
        
        # Remove duplicates
        df = self.cleaner.remove_duplicates(df)
        
        # Handle missing values
        df = self.cleaner.handle_missing_values(
            df,
            strategy='drop',
            columns=['invoice', 'stockcode', 'description', 'quantity', 'invoice_date', 'price', 'customer_id']
        )
        
        # Normalize date column
        df = self.cleaner.normalize_dates(df, ['invoice_date'])
        
        # Standardize text columns
        df = self.cleaner.standardize_text(
            df,
            text_columns=['description', 'country'],
            operations=['strip', 'title']
        )
        
        # Convert data types
        dtype_mapping = {
            'quantity': 'int32',
            'price': 'float32',
            'customer_id': 'float32'
        }
        df = self.cleaner.convert_dtypes(df, dtype_mapping=dtype_mapping)
        
        logger.info(f"Dataset cleaned: {len(df)} rows")
        return df
    
    def filter_invalid_transactions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Filter out invalid transactions (cancellations, negative quantities, invalid invoices).
        
        Args:
            df: Input DataFrame
            
        Returns:
            Filtered DataFrame
        """
        logger.info("Filtering invalid transactions...")
        initial_rows = len(df)
        
        # Remove cancellations (invoices starting with 'C')
        df_filtered = df[~df['invoice'].astype(str).str.startswith('C', na=False)]
        logger.info(f"Removed cancellations: {initial_rows - len(df_filtered)} rows")
        
        # Remove negative quantities
        before_count = len(df_filtered)
        df_filtered = df_filtered[df_filtered['quantity'] > 0]
        logger.info(f"Removed negative quantities: {before_count - len(df_filtered)} rows")
        
        # Remove zero or negative prices
        before_count = len(df_filtered)
        df_filtered = df_filtered[df_filtered['price'] > 0]
        logger.info(f"Removed invalid prices: {before_count - len(df_filtered)} rows")
        
        # Normalize countries
        df_filtered = self.normalize_countries(df_filtered)
        
        final_rows = len(df_filtered)
        logger.info(f"Total rows removed: {initial_rows - final_rows} ({(initial_rows - final_rows) / initial_rows * 100:.2f}%)")
        logger.info(f"Remaining rows: {final_rows}")
        
        return df_filtered
    
    def normalize_countries(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize country names.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with normalized countries
        """
        logger.info("Normalizing country names...")
        
        # Common country name mappings
        country_mapping = {
            'UK': 'United Kingdom',
            'U.K.': 'United Kingdom',
            'USA': 'United States',
            'U.S.A.': 'United States',
            'EIRE': 'Ireland',
            'RSA': 'South Africa',
            'Czech Republic': 'Czechia',
            'Channel Islands': 'United Kingdom'
        }
        
        df['country'] = df['country'].replace(country_mapping)
        
        # Standardize to title case
        df['country'] = df['country'].str.title()
        
        logger.info(f"Country names normalized. Unique countries: {df['country'].nunique()}")
        return df
    
    def calculate_transaction_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate transaction metrics.
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with calculated metrics
        """
        logger.info("Calculating transaction metrics...")
        
        # Calculate total amount per transaction
        df['total_amount'] = df['quantity'] * df['price']
        
        # Extract date features
        df = self.transformer.create_datetime_features(
            df,
            date_column='invoice_date',
            features=['year', 'month', 'day', 'weekday', 'hour']
        )
        
        # Calculate invoice-level metrics (group by invoice)
        invoice_metrics = self.transformer.aggregate_data(
            df,
            group_by='invoice',
            aggregations={
                'total_amount': ['sum', 'mean', 'count'],
                'quantity': ['sum', 'mean'],
                'customer_id': 'first'
            }
        )
        
        # Flatten column names
        invoice_metrics.columns = [
            'invoice', 'invoice_total', 'invoice_avg_amount', 'invoice_items_count',
            'invoice_total_qty', 'invoice_avg_qty', 'customer_id'
        ]
        
        # Merge back to main dataframe
        df = self.transformer.merge_dataframes(
            df, invoice_metrics, on='invoice', how='left'
        )
        
        # Calculate customer-level metrics
        customer_metrics = self.transformer.aggregate_data(
            df,
            group_by='customer_id',
            aggregations={
                'invoice': 'nunique',
                'total_amount': ['sum', 'mean'],
                'quantity': 'sum'
            }
        )
        
        # Flatten column names
        customer_metrics.columns = [
            'customer_id', 'customer_purchase_count', 'customer_total_spent',
            'customer_avg_spent', 'customer_total_qty'
        ]
        
        # Merge back to main dataframe
        df = self.transformer.merge_dataframes(
            df, customer_metrics, on='customer_id', how='left'
        )
        
        logger.info("Transaction metrics calculated")
        return df
    
    def save_datasets(self, df_cleaned: pd.DataFrame, df_filtered: pd.DataFrame):
        """
        Save cleaned and filtered datasets.
        
        Args:
            df_cleaned: Cleaned DataFrame
            df_filtered: Filtered DataFrame
        """
        logger.info("Saving datasets...")
        
        self.loader.save_csv(df_cleaned, self.processed_path / 'retail_cleaned.csv')
        self.loader.save_csv(df_filtered, self.processed_path / 'retail_filtered.csv')
        
        logger.info("Datasets saved")
    
    def generate_validation_reports(self, df_cleaned: pd.DataFrame, df_filtered: pd.DataFrame):
        """
        Generate validation reports for datasets.
        
        Args:
            df_cleaned: Cleaned DataFrame
            df_filtered: Filtered DataFrame
        """
        logger.info("Generating validation reports...")
        
        # Report for cleaned dataset
        self.validator.generate_validation_report(
            df_cleaned,
            self.processed_path / 'retail_cleaned_validation_report.txt',
            'uk_retail_cleaned'
        )
        
        # Report for filtered dataset
        self.validator.generate_validation_report(
            df_filtered,
            self.processed_path / 'retail_filtered_validation_report.txt',
            'uk_retail_filtered'
        )
        
        logger.info("Validation reports generated")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run pipeline
    pipeline = UkRetailPipeline()
    pipeline.run_full_pipeline()
