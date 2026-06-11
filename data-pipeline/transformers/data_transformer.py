"""
Data Transformer Module
Handles data transformation operations including feature engineering and aggregations.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, List, Dict, Any, Callable
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class DataTransformer:
    """
    Reusable data transformer class for feature engineering and data transformations.
    """
    
    def __init__(self):
        """Initialize DataTransformer."""
        logger.info("DataTransformer initialized")
    
    def merge_dataframes(
        self,
        left: pd.DataFrame,
        right: pd.DataFrame,
        on: Union[str, List[str]],
        how: str = 'inner',
        suffixes: tuple = ('_x', '_y')
    ) -> pd.DataFrame:
        """
        Merge two DataFrames.
        
        Args:
            left: Left DataFrame
            right: Right DataFrame
            on: Column(s) to merge on
            how: Type of merge ('inner', 'left', 'right', 'outer')
            suffixes: Suffixes for overlapping columns
            
        Returns:
            Merged DataFrame
        """
        try:
            merged = pd.merge(left, right, on=on, how=how, suffixes=suffixes)
            logger.info(f"Merged DataFrames on {on}. Result: {len(merged)} rows")
            return merged
        except Exception as e:
            logger.error(f"Error merging DataFrames: {e}")
            raise
    
    def aggregate_data(
        self,
        df: pd.DataFrame,
        group_by: Union[str, List[str]],
        aggregations: Dict[str, Union[str, List[str]]],
        reset_index: bool = True
    ) -> pd.DataFrame:
        """
        Aggregate data by grouping columns.
        
        Args:
            df: DataFrame to aggregate
            group_by: Column(s) to group by
            aggregations: Dictionary of column: aggregation(s)
            reset_index: Whether to reset index after aggregation
            
        Returns:
            Aggregated DataFrame
        """
        try:
            aggregated = df.groupby(group_by).agg(aggregations)
            
            # Flatten multi-level columns if needed
            if isinstance(aggregated.columns, pd.MultiIndex):
                aggregated.columns = ['_'.join(col).strip() for col in aggregated.columns.values]
            
            if reset_index:
                aggregated = aggregated.reset_index()
            
            logger.info(f"Aggregated data by {group_by}. Result: {len(aggregated)} groups")
            return aggregated
        except Exception as e:
            logger.error(f"Error aggregating data: {e}")
            raise
    
    def create_datetime_features(
        self,
        df: pd.DataFrame,
        date_column: str,
        features: List[str] = ['year', 'month', 'day', 'weekday', 'hour']
    ) -> pd.DataFrame:
        """
        Extract datetime features from a date column.
        
        Args:
            df: DataFrame to transform
            date_column: Name of date column
            features: Features to extract
            
        Returns:
            DataFrame with new datetime features
        """
        df_transformed = df.copy()
        
        if date_column not in df_transformed.columns:
            logger.warning(f"Date column {date_column} not found")
            return df_transformed
        
        # Ensure column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df_transformed[date_column]):
            df_transformed[date_column] = pd.to_datetime(df_transformed[date_column], errors='coerce')
        
        for feature in features:
            if feature == 'year':
                df_transformed[f'{date_column}_year'] = df_transformed[date_column].dt.year
            elif feature == 'month':
                df_transformed[f'{date_column}_month'] = df_transformed[date_column].dt.month
            elif feature == 'day':
                df_transformed[f'{date_column}_day'] = df_transformed[date_column].dt.day
            elif feature == 'weekday':
                df_transformed[f'{date_column}_weekday'] = df_transformed[date_column].dt.weekday
            elif feature == 'hour':
                df_transformed[f'{date_column}_hour'] = df_transformed[date_column].dt.hour
            elif feature == 'quarter':
                df_transformed[f'{date_column}_quarter'] = df_transformed[date_column].dt.quarter
            elif feature == 'week':
                df_transformed[f'{date_column}_week'] = df_transformed[date_column].dt.isocalendar().week
            elif feature == 'day_of_year':
                df_transformed[f'{date_column}_day_of_year'] = df_transformed[date_column].dt.dayofyear
        
        logger.info(f"Created datetime features: {features}")
        return df_transformed
    
    def calculate_time_delta(
        self,
        df: pd.DataFrame,
        start_col: str,
        end_col: str,
        output_col: str,
        unit: str = 'days'
    ) -> pd.DataFrame:
        """
        Calculate time difference between two date columns.
        
        Args:
            df: DataFrame to transform
            start_col: Start date column
            end_col: End date column
            output_col: Name of output column
            unit: Unit for time difference ('days', 'hours', 'minutes', 'seconds')
            
        Returns:
            DataFrame with time delta column
        """
        df_transformed = df.copy()
        
        # Ensure columns are datetime
        for col in [start_col, end_col]:
            if col in df_transformed.columns:
                if not pd.api.types.is_datetime64_any_dtype(df_transformed[col]):
                    df_transformed[col] = pd.to_datetime(df_transformed[col], errors='coerce')
        
        if start_col in df_transformed.columns and end_col in df_transformed.columns:
            delta = df_transformed[end_col] - df_transformed[start_col]
            
            if unit == 'days':
                df_transformed[output_col] = delta.dt.days
            elif unit == 'hours':
                df_transformed[output_col] = delta.dt.total_seconds() / 3600
            elif unit == 'minutes':
                df_transformed[output_col] = delta.dt.total_seconds() / 60
            elif unit == 'seconds':
                df_transformed[output_col] = delta.dt.total_seconds()
            
            logger.info(f"Calculated time delta: {output_col} in {unit}")
        else:
            logger.warning(f"Columns {start_col} or {end_col} not found")
        
        return df_transformed
    
    def create_ratios(
        self,
        df: pd.DataFrame,
        numerator: str,
        denominator: str,
        output_col: str,
        handle_division: str = 'fill_zero'
    ) -> pd.DataFrame:
        """
        Create ratio feature from two columns.
        
        Args:
            df: DataFrame to transform
            numerator: Numerator column
            denominator: Denominator column
            output_col: Name of output column
            handle_division: How to handle division by zero ('fill_zero', 'fill_nan', 'fill_inf')
            
        Returns:
            DataFrame with ratio column
        """
        df_transformed = df.copy()
        
        if numerator in df_transformed.columns and denominator in df_transformed.columns:
            ratio = df_transformed[numerator] / df_transformed[denominator]
            
            if handle_division == 'fill_zero':
                ratio = ratio.fillna(0).replace([np.inf, -np.inf], 0)
            elif handle_division == 'fill_nan':
                ratio = ratio.replace([np.inf, -np.inf], np.nan)
            elif handle_division == 'fill_inf':
                ratio = ratio.fillna(np.inf)
            
            df_transformed[output_col] = ratio
            logger.info(f"Created ratio: {output_col}")
        else:
            logger.warning(f"Columns {numerator} or {denominator} not found")
        
        return df_transformed
    
    def bin_numeric_column(
        self,
        df: pd.DataFrame,
        column: str,
        bins: Union[int, List[float]],
        labels: Optional[List[str]] = None,
        output_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Bin numeric column into categories.
        
        Args:
            df: DataFrame to transform
            column: Column to bin
            bins: Number of bins or bin edges
            labels: Labels for bins
            output_col: Name of output column (None = overwrite)
            
        Returns:
            DataFrame with binned column
        """
        df_transformed = df.copy()
        
        if column in df_transformed.columns:
            binned = pd.cut(df_transformed[column], bins=bins, labels=labels)
            
            if output_col:
                df_transformed[output_col] = binned
            else:
                df_transformed[column] = binned
            
            logger.info(f"Binned column: {column}")
        else:
            logger.warning(f"Column {column} not found")
        
        return df_transformed
    
    def one_hot_encode(
        self,
        df: pd.DataFrame,
        columns: List[str],
        prefix: Optional[str] = None,
        drop_first: bool = False
    ) -> pd.DataFrame:
        """
        One-hot encode categorical columns.
        
        Args:
            df: DataFrame to transform
            columns: Columns to encode
            prefix: Prefix for new columns
            drop_first: Whether to drop first column to avoid multicollinearity
            
        Returns:
            DataFrame with one-hot encoded columns
        """
        df_transformed = df.copy()
        
        for col in columns:
            if col in df_transformed.columns:
                dummies = pd.get_dummies(
                    df_transformed[col],
                    prefix=prefix if prefix else col,
                    drop_first=drop_first
                )
                df_transformed = pd.concat([df_transformed, dummies], axis=1)
                logger.info(f"One-hot encoded column: {col}")
        
        return df_transformed
    
    def normalize_columns(
        self,
        df: pd.DataFrame,
        columns: List[str],
        method: str = 'minmax'
    ) -> pd.DataFrame:
        """
        Normalize numeric columns.
        
        Args:
            df: DataFrame to transform
            columns: Columns to normalize
            method: Normalization method ('minmax', 'zscore', 'robust')
            
        Returns:
            DataFrame with normalized columns
        """
        df_transformed = df.copy()
        
        for col in columns:
            if col in df_transformed.columns and df_transformed[col].dtype in ['int64', 'float64', 'int32', 'float32']:
                if method == 'minmax':
                    min_val = df_transformed[col].min()
                    max_val = df_transformed[col].max()
                    if max_val != min_val:
                        df_transformed[col] = (df_transformed[col] - min_val) / (max_val - min_val)
                
                elif method == 'zscore':
                    mean_val = df_transformed[col].mean()
                    std_val = df_transformed[col].std()
                    if std_val != 0:
                        df_transformed[col] = (df_transformed[col] - mean_val) / std_val
                
                elif method == 'robust':
                    median_val = df_transformed[col].median()
                    iqr = df_transformed[col].quantile(0.75) - df_transformed[col].quantile(0.25)
                    if iqr != 0:
                        df_transformed[col] = (df_transformed[col] - median_val) / iqr
                
                logger.info(f"Normalized column: {col} using {method}")
        
        return df_transformed
    
    def apply_custom_function(
        self,
        df: pd.DataFrame,
        column: str,
        func: Callable,
        output_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Apply custom function to column.
        
        Args:
            df: DataFrame to transform
            column: Column to apply function to
            func: Function to apply
            output_col: Name of output column (None = overwrite)
            
        Returns:
            DataFrame with transformed column
        """
        df_transformed = df.copy()
        
        if column in df_transformed.columns:
            result = df_transformed[column].apply(func)
            
            if output_col:
                df_transformed[output_col] = result
            else:
                df_transformed[column] = result
            
            logger.info(f"Applied custom function to column: {column}")
        else:
            logger.warning(f"Column {column} not found")
        
        return df_transformed
    
    def pivot_data(
        self,
        df: pd.DataFrame,
        index: Union[str, List[str]],
        columns: str,
        values: str,
        aggfunc: str = 'mean',
        fill_value: Any = None
    ) -> pd.DataFrame:
        """
        Pivot data from long to wide format.
        
        Args:
            df: DataFrame to pivot
            index: Column(s) to use as index
            columns: Column to pivot
            values: Column to use as values
            aggfunc: Aggregation function for duplicate values
            fill_value: Value to fill NaN
            
        Returns:
            Pivoted DataFrame
        """
        try:
            pivoted = df.pivot_table(
                index=index,
                columns=columns,
                values=values,
                aggfunc=aggfunc,
                fill_value=fill_value
            ).reset_index()
            
            logger.info(f"Pivoted data. Result: {len(pivoted)} rows")
            return pivoted
        except Exception as e:
            logger.error(f"Error pivoting data: {e}")
            raise
