"""
Data Cleaner Module
Handles data cleaning operations including missing values, duplicates, and type conversions.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, List, Dict, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DataCleaner:
    """
    Reusable data cleaner class for handling data cleaning operations.
    """
    
    def __init__(self):
        """Initialize DataCleaner."""
        logger.info("DataCleaner initialized")
    
    def remove_duplicates(
        self,
        df: pd.DataFrame,
        subset: Optional[List[str]] = None,
        keep: str = 'first'
    ) -> pd.DataFrame:
        """
        Remove duplicate rows from DataFrame.
        
        Args:
            df: DataFrame to clean
            subset: Columns to consider for duplicates (None = all columns)
            keep: Which duplicate to keep ('first', 'last', False)
            
        Returns:
            DataFrame with duplicates removed
        """
        initial_rows = len(df)
        df_cleaned = df.drop_duplicates(subset=subset, keep=keep)
        removed_rows = initial_rows - len(df_cleaned)
        
        logger.info(f"Removed {removed_rows:,} duplicate rows ({removed_rows/initial_rows*100:.2f}%)")
        
        return df_cleaned
    
    def handle_missing_values(
        self,
        df: pd.DataFrame,
        strategy: str = 'drop',
        columns: Optional[List[str]] = None,
        fill_value: Any = None
    ) -> pd.DataFrame:
        """
        Handle missing values in DataFrame.
        
        Args:
            df: DataFrame to clean
            strategy: Strategy to use ('drop', 'fill', 'forward_fill', 'backward_fill')
            columns: Specific columns to process (None = all columns)
            fill_value: Value to use for 'fill' strategy
            
        Returns:
            DataFrame with missing values handled
        """
        df_cleaned = df.copy()
        target_columns = columns if columns else df_cleaned.columns
        
        initial_missing = df_cleaned[target_columns].isnull().sum().sum()
        
        if strategy == 'drop':
            df_cleaned = df_cleaned.dropna(subset=target_columns)
            logger.info(f"Dropped rows with missing values in specified columns")
        
        elif strategy == 'fill':
            if fill_value is not None:
                df_cleaned[target_columns] = df_cleaned[target_columns].fillna(fill_value)
                logger.info(f"Filled missing values with {fill_value}")
            else:
                # Fill numeric with median, categorical with mode
                for col in target_columns:
                    if df_cleaned[col].dtype in ['int64', 'float64']:
                        df_cleaned[col] = df_cleaned[col].fillna(df_cleaned[col].median())
                    else:
                        df_cleaned[col] = df_cleaned[col].fillna(df_cleaned[col].mode()[0] if not df_cleaned[col].mode().empty else 'Unknown')
                logger.info(f"Filled missing values with median/mode")
        
        elif strategy == 'forward_fill':
            df_cleaned[target_columns] = df_cleaned[target_columns].fillna(method='ffill')
            logger.info(f"Forward filled missing values")
        
        elif strategy == 'backward_fill':
            df_cleaned[target_columns] = df_cleaned[target_columns].fillna(method='bfill')
            logger.info(f"Backward filled missing values")
        
        final_missing = df_cleaned[target_columns].isnull().sum().sum()
        logger.info(f"Handled {initial_missing - final_missing:,} missing values")
        
        return df_cleaned
    
    def convert_dtypes(
        self,
        df: pd.DataFrame,
        dtype_mapping: Optional[Dict[str, str]] = None,
        auto_convert: bool = True
    ) -> pd.DataFrame:
        """
        Convert data types in DataFrame.
        
        Args:
            df: DataFrame to convert
            dtype_mapping: Dictionary mapping column names to target dtypes
            auto_convert: Whether to automatically infer optimal dtypes
            
        Returns:
            DataFrame with converted dtypes
        """
        df_cleaned = df.copy()
        
        if dtype_mapping:
            for col, dtype in dtype_mapping.items():
                if col in df_cleaned.columns:
                    try:
                        if dtype == 'datetime':
                            df_cleaned[col] = pd.to_datetime(df_cleaned[col], errors='coerce')
                        elif dtype == 'category':
                            df_cleaned[col] = df_cleaned[col].astype('category')
                        else:
                            df_cleaned[col] = df_cleaned[col].astype(dtype)
                        logger.info(f"Converted {col} to {dtype}")
                    except Exception as e:
                        logger.warning(f"Failed to convert {col} to {dtype}: {e}")
        
        if auto_convert:
            # Convert object to category for low cardinality
            for col in df_cleaned.select_dtypes(include=['object']).columns:
                unique_count = df_cleaned[col].nunique()
                if unique_count / len(df_cleaned) < 0.5:  # Less than 50% unique
                    df_cleaned[col] = df_cleaned[col].astype('category')
                    logger.info(f"Auto-converted {col} to category")
            
            # Convert to best numeric types
            for col in df_cleaned.select_dtypes(include=['int64']).columns:
                df_cleaned[col] = pd.to_numeric(df_cleaned[col], downcast='integer')
            
            for col in df_cleaned.select_dtypes(include=['float64']).columns:
                df_cleaned[col] = pd.to_numeric(df_cleaned[col], downcast='float')
        
        return df_cleaned
    
    def normalize_dates(
        self,
        df: pd.DataFrame,
        date_columns: List[str],
        date_format: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Normalize date columns to datetime format.
        
        Args:
            df: DataFrame to normalize
            date_columns: List of date column names
            date_format: Expected date format (None = auto-detect)
            
        Returns:
            DataFrame with normalized dates
        """
        df_cleaned = df.copy()
        
        for col in date_columns:
            if col in df_cleaned.columns:
                try:
                    if date_format:
                        df_cleaned[col] = pd.to_datetime(df_cleaned[col], format=date_format, errors='coerce')
                    else:
                        df_cleaned[col] = pd.to_datetime(df_cleaned[col], errors='coerce')
                    logger.info(f"Normalized date column: {col}")
                except Exception as e:
                    logger.warning(f"Failed to normalize {col}: {e}")
        
        return df_cleaned
    
    def remove_outliers(
        self,
        df: pd.DataFrame,
        columns: List[str],
        method: str = 'iqr',
        threshold: float = 1.5
    ) -> pd.DataFrame:
        """
        Remove outliers from specified columns.
        
        Args:
            df: DataFrame to clean
            columns: Columns to check for outliers
            method: Method to use ('iqr', 'zscore')
            threshold: Threshold for outlier detection
            
        Returns:
            DataFrame with outliers removed
        """
        df_cleaned = df.copy()
        initial_rows = len(df_cleaned)
        
        for col in columns:
            if col not in df_cleaned.columns:
                continue
            
            if df_cleaned[col].dtype not in ['int64', 'float64', 'int32', 'float32']:
                continue
            
            if method == 'iqr':
                Q1 = df_cleaned[col].quantile(0.25)
                Q3 = df_cleaned[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                df_cleaned = df_cleaned[
                    (df_cleaned[col] >= lower_bound) & 
                    (df_cleaned[col] <= upper_bound)
                ]
            
            elif method == 'zscore':
                z_scores = np.abs((df_cleaned[col] - df_cleaned[col].mean()) / df_cleaned[col].std())
                df_cleaned = df_cleaned[z_scores < threshold]
        
        removed_rows = initial_rows - len(df_cleaned)
        logger.info(f"Removed {removed_rows:,} outlier rows using {method} method")
        
        return df_cleaned
    
    def standardize_text(
        self,
        df: pd.DataFrame,
        text_columns: List[str],
        operations: List[str] = ['strip', 'lower']
    ) -> pd.DataFrame:
        """
        Standardize text columns.
        
        Args:
            df: DataFrame to standardize
            text_columns: Columns to standardize
            operations: Operations to apply ('strip', 'lower', 'upper', 'title')
            
        Returns:
            DataFrame with standardized text
        """
        df_cleaned = df.copy()
        
        for col in text_columns:
            if col in df_cleaned.columns and df_cleaned[col].dtype == 'object':
                for op in operations:
                    if op == 'strip':
                        df_cleaned[col] = df_cleaned[col].str.strip()
                    elif op == 'lower':
                        df_cleaned[col] = df_cleaned[col].str.lower()
                    elif op == 'upper':
                        df_cleaned[col] = df_cleaned[col].str.upper()
                    elif op == 'title':
                        df_cleaned[col] = df_cleaned[col].str.title()
                
                logger.info(f"Standardized text column: {col} with operations: {operations}")
        
        return df_cleaned
    
    def clean_column_names(
        self,
        df: pd.DataFrame,
        operations: List[str] = ['strip', 'lower', 'replace_spaces']
    ) -> pd.DataFrame:
        """
        Clean column names.
        
        Args:
            df: DataFrame to clean
            operations: Operations to apply ('strip', 'lower', 'upper', 'replace_spaces')
            
        Returns:
            DataFrame with cleaned column names
        """
        df_cleaned = df.copy()
        
        new_columns = []
        for col in df_cleaned.columns:
            new_col = str(col)
            
            for op in operations:
                if op == 'strip':
                    new_col = new_col.strip()
                elif op == 'lower':
                    new_col = new_col.lower()
                elif op == 'upper':
                    new_col = new_col.upper()
                elif op == 'replace_spaces':
                    new_col = new_col.replace(' ', '_')
                elif op == 'remove_special':
                    new_col = ''.join(c for c in new_col if c.isalnum() or c in ['_', '-'])
            
            new_columns.append(new_col)
        
        df_cleaned.columns = new_columns
        logger.info(f"Cleaned column names")
        
        return df_cleaned
    
    def remove_invalid_rows(
        self,
        df: pd.DataFrame,
        conditions: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Remove rows based on custom conditions.
        
        Args:
            df: DataFrame to filter
            conditions: Dictionary of column: value conditions to filter out
            
        Returns:
            Filtered DataFrame
        """
        df_cleaned = df.copy()
        initial_rows = len(df_cleaned)
        
        if conditions:
            for col, value in conditions.items():
                if col in df_cleaned.columns:
                    if isinstance(value, list):
                        df_cleaned = df_cleaned[~df_cleaned[col].isin(value)]
                    else:
                        df_cleaned = df_cleaned[df_cleaned[col] != value]
        
        removed_rows = initial_rows - len(df_cleaned)
        logger.info(f"Removed {removed_rows:,} rows based on conditions")
        
        return df_cleaned
