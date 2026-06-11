"""
Data Loader Module
Handles loading datasets from various sources with error handling and logging.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, Dict, List
import logging

logger = logging.getLogger(__name__)


class DataLoader:
    """
    Reusable data loader class for loading datasets from various sources.
    Supports CSV, Excel, JSON, and Parquet formats.
    """
    
    def __init__(self, base_path: Union[str, Path] = None):
        """
        Initialize DataLoader with optional base path.
        
        Args:
            base_path: Base directory path for data files
        """
        self.base_path = Path(base_path) if base_path else Path.cwd()
        logger.info(f"DataLoader initialized with base path: {self.base_path}")
    
    def load_csv(
        self,
        file_path: Union[str, Path],
        **kwargs
    ) -> pd.DataFrame:
        """
        Load CSV file into DataFrame.
        
        Args:
            file_path: Path to CSV file
            **kwargs: Additional arguments for pd.read_csv
            
        Returns:
            Loaded DataFrame
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            logger.info(f"Loading CSV file: {full_path}")
            
            df = pd.read_csv(full_path, **kwargs)
            logger.info(f"Successfully loaded {len(df)} rows, {len(df.columns)} columns")
            
            return df
            
        except FileNotFoundError:
            logger.error(f"File not found: {full_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading CSV file: {e}")
            raise
    
    def load_excel(
        self,
        file_path: Union[str, Path],
        sheet_name: Union[str, int, List[str], None] = 0,
        **kwargs
    ) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """
        Load Excel file into DataFrame.
        
        Args:
            file_path: Path to Excel file
            sheet_name: Sheet name(s) to load
            **kwargs: Additional arguments for pd.read_excel
            
        Returns:
            Loaded DataFrame or dict of DataFrames
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            logger.info(f"Loading Excel file: {full_path}")
            
            df = pd.read_excel(full_path, sheet_name=sheet_name, **kwargs)
            
            if isinstance(df, dict):
                logger.info(f"Successfully loaded {len(df)} sheets")
            else:
                logger.info(f"Successfully loaded {len(df)} rows, {len(df.columns)} columns")
            
            return df
            
        except FileNotFoundError:
            logger.error(f"File not found: {full_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading Excel file: {e}")
            raise
    
    def load_json(
        self,
        file_path: Union[str, Path],
        **kwargs
    ) -> pd.DataFrame:
        """
        Load JSON file into DataFrame.
        
        Args:
            file_path: Path to JSON file
            **kwargs: Additional arguments for pd.read_json
            
        Returns:
            Loaded DataFrame
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            logger.info(f"Loading JSON file: {full_path}")
            
            df = pd.read_json(full_path, **kwargs)
            logger.info(f"Successfully loaded {len(df)} rows, {len(df.columns)} columns")
            
            return df
            
        except FileNotFoundError:
            logger.error(f"File not found: {full_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading JSON file: {e}")
            raise
    
    def load_parquet(
        self,
        file_path: Union[str, Path],
        **kwargs
    ) -> pd.DataFrame:
        """
        Load Parquet file into DataFrame.
        
        Args:
            file_path: Path to Parquet file
            **kwargs: Additional arguments for pd.read_parquet
            
        Returns:
            Loaded DataFrame
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            logger.info(f"Loading Parquet file: {full_path}")
            
            df = pd.read_parquet(full_path, **kwargs)
            logger.info(f"Successfully loaded {len(df)} rows, {len(df.columns)} columns")
            
            return df
            
        except FileNotFoundError:
            logger.error(f"File not found: {full_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading Parquet file: {e}")
            raise
    
    def load_multiple_csv(
        self,
        file_paths: List[Union[str, Path]],
        **kwargs
    ) -> Dict[str, pd.DataFrame]:
        """
        Load multiple CSV files into a dictionary of DataFrames.
        
        Args:
            file_paths: List of paths to CSV files
            **kwargs: Additional arguments for pd.read_csv
            
        Returns:
            Dictionary mapping file names to DataFrames
        """
        dataframes = {}
        
        for file_path in file_paths:
            try:
                file_name = Path(file_path).stem
                df = self.load_csv(file_path, **kwargs)
                dataframes[file_name] = df
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")
                continue
        
        logger.info(f"Loaded {len(dataframes)} out of {len(file_paths)} files")
        return dataframes
    
    def save_csv(
        self,
        df: pd.DataFrame,
        file_path: Union[str, Path],
        index: bool = False,
        **kwargs
    ) -> None:
        """
        Save DataFrame to CSV file.
        
        Args:
            df: DataFrame to save
            file_path: Path to save CSV file
            index: Whether to save index
            **kwargs: Additional arguments for df.to_csv
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            
            # Create parent directories if they don't exist
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_csv(full_path, index=index, **kwargs)
            logger.info(f"Successfully saved {len(df)} rows to {full_path}")
            
        except Exception as e:
            logger.error(f"Error saving CSV file: {e}")
            raise
    
    def save_parquet(
        self,
        df: pd.DataFrame,
        file_path: Union[str, Path],
        index: bool = False,
        **kwargs
    ) -> None:
        """
        Save DataFrame to Parquet file.
        
        Args:
            df: DataFrame to save
            file_path: Path to save Parquet file
            index: Whether to save index
            **kwargs: Additional arguments for df.to_parquet
        """
        try:
            full_path = self.base_path / file_path if self.base_path else Path(file_path)
            
            # Create parent directories if they don't exist
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_parquet(full_path, index=index, **kwargs)
            logger.info(f"Successfully saved {len(df)} rows to {full_path}")
            
        except Exception as e:
            logger.error(f"Error saving Parquet file: {e}")
            raise
