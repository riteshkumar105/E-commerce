"""
Data Validator Module
Validates data schema, checks for data quality issues, and generates validation reports.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SchemaDefinition(BaseModel):
    """
    Pydantic model for defining expected schema.
    """
    columns: Dict[str, str] = Field(description="Column name to dtype mapping")
    required_columns: List[str] = Field(default_factory=list, description="List of required columns")
    nullable_columns: List[str] = Field(default_factory=list, description="Columns that can be null")
    
    @validator('columns')
    def validate_columns(cls, v):
        if not v:
            raise ValueError("Columns dictionary cannot be empty")
        return v


class ValidationReport(BaseModel):
    """
    Pydantic model for validation report.
    """
    dataset_name: str
    validation_timestamp: datetime = Field(default_factory=datetime.now)
    total_rows: int
    total_columns: int
    missing_values: Dict[str, int]
    duplicate_rows: int
    data_types: Dict[str, str]
    schema_valid: bool
    schema_errors: List[str]
    quality_score: float
    issues: List[str]
    
    class Config:
        arbitrary_types_allowed = True


class DataValidator:
    """
    Reusable data validator class for schema validation and data quality checks.
    """
    
    def __init__(self):
        """Initialize DataValidator."""
        logger.info("DataValidator initialized")
    
    def validate_schema(
        self,
        df: pd.DataFrame,
        schema: SchemaDefinition,
        dataset_name: str = "dataset"
    ) -> ValidationReport:
        """
        Validate DataFrame against expected schema.
        
        Args:
            df: DataFrame to validate
            schema: SchemaDefinition with expected schema
            dataset_name: Name of the dataset for reporting
            
        Returns:
            ValidationReport with validation results
        """
        logger.info(f"Validating schema for {dataset_name}")
        
        issues = []
        schema_errors = []
        schema_valid = True
        
        # Check required columns
        missing_required = set(schema.required_columns) - set(df.columns)
        if missing_required:
            schema_valid = False
            schema_errors.append(f"Missing required columns: {missing_required}")
            issues.append(f"Missing required columns: {missing_required}")
        
        # Check data types
        type_mismatches = []
        for col, expected_type in schema.columns.items():
            if col in df.columns:
                actual_type = str(df[col].dtype)
                if not self._dtype_matches(actual_type, expected_type):
                    type_mismatches.append(f"{col}: expected {expected_type}, got {actual_type}")
        
        if type_mismatches:
            schema_valid = False
            schema_errors.extend(type_mismatches)
            issues.append(f"Data type mismatches: {len(type_mismatches)} columns")
        
        # Check nullability
        nullability_issues = []
        for col in df.columns:
            if col not in schema.nullable_columns and df[col].isnull().any():
                nullability_issues.append(f"{col} has null values but is not nullable")
        
        if nullability_issues:
            issues.extend(nullability_issues)
        
        logger.info(f"Schema validation complete. Valid: {schema_valid}")
        
        return ValidationReport(
            dataset_name=dataset_name,
            total_rows=len(df),
            total_columns=len(df.columns),
            missing_values=df.isnull().sum().to_dict(),
            duplicate_rows=df.duplicated().sum(),
            data_types={col: str(dtype) for col, dtype in df.dtypes.items()},
            schema_valid=schema_valid,
            schema_errors=schema_errors,
            quality_score=self._calculate_quality_score(df, issues),
            issues=issues
        )
    
    def _dtype_matches(self, actual: str, expected: str) -> bool:
        """
        Check if actual dtype matches expected dtype.
        
        Args:
            actual: Actual dtype string
            expected: Expected dtype string
            
        Returns:
            True if types match or are compatible
        """
        type_mapping = {
            'int': ['int64', 'int32', 'int16', 'int8'],
            'float': ['float64', 'float32'],
            'str': ['object', 'string'],
            'datetime': ['datetime64[ns]', 'datetime64'],
            'bool': ['bool']
        }
        
        for key, values in type_mapping.items():
            if expected.lower().startswith(key):
                return any(v in actual.lower() for v in values)
        
        return expected.lower() in actual.lower()
    
    def _calculate_quality_score(self, df: pd.DataFrame, issues: List[str]) -> float:
        """
        Calculate data quality score (0-100).
        
        Args:
            df: DataFrame to evaluate
            issues: List of identified issues
            
        Returns:
            Quality score between 0 and 100
        """
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = df.isnull().sum().sum()
        duplicate_rows = df.duplicated().sum()
        
        # Base score starts at 100
        score = 100.0
        
        # Deduct for missing values (max 20 points)
        if total_cells > 0:
            missing_ratio = missing_cells / total_cells
            score -= missing_ratio * 20
        
        # Deduct for duplicates (max 15 points)
        if len(df) > 0:
            duplicate_ratio = duplicate_rows / len(df)
            score -= duplicate_ratio * 15
        
        # Deduct for issues (max 25 points)
        score -= min(len(issues) * 2, 25)
        
        # Deduct for empty columns (max 10 points)
        empty_cols = (df.isnull().sum() == len(df)).sum()
        score -= (empty_cols / len(df.columns)) * 10 if len(df.columns) > 0 else 0
        
        return max(0.0, min(100.0, score))
    
    def check_data_quality(
        self,
        df: pd.DataFrame,
        dataset_name: str = "dataset"
    ) -> Dict[str, Any]:
        """
        Perform comprehensive data quality checks.
        
        Args:
            df: DataFrame to check
            dataset_name: Name of the dataset
            
        Returns:
            Dictionary with quality metrics
        """
        logger.info(f"Checking data quality for {dataset_name}")
        
        quality_metrics = {
            'dataset_name': dataset_name,
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_values': df.isnull().sum().to_dict(),
            'missing_percentage': (df.isnull().sum() / len(df) * 100).to_dict(),
            'duplicate_rows': df.duplicated().sum(),
            'duplicate_percentage': (df.duplicated().sum() / len(df) * 100) if len(df) > 0 else 0,
            'zero_values': (df == 0).sum().to_dict(),
            'negative_values': (df.select_dtypes(include=[np.number]) < 0).sum().to_dict(),
            'data_types': {col: str(dtype) for col, dtype in df.dtypes.items()},
            'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024 / 1024,
            'empty_columns': list(df.columns[df.isnull().all()]),
            'constant_columns': list(df.columns[df.nunique() == 1])
        }
        
        logger.info(f"Data quality check complete. Score: {quality_metrics.get('quality_score', 'N/A')}")
        
        return quality_metrics
    
    def generate_validation_report(
        self,
        df: pd.DataFrame,
        output_path: Union[str, Path],
        dataset_name: str = "dataset"
    ) -> None:
        """
        Generate and save validation report to file.
        
        Args:
            df: DataFrame to validate
            output_path: Path to save report
            dataset_name: Name of the dataset
        """
        quality_metrics = self.check_data_quality(df, dataset_name)
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Generate text report
        report_lines = [
            f"Data Validation Report",
            f"=" * 50,
            f"Dataset: {dataset_name}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"",
            f"Basic Statistics:",
            f"  Total Rows: {quality_metrics['total_rows']:,}",
            f"  Total Columns: {quality_metrics['total_columns']}",
            f"  Memory Usage: {quality_metrics['memory_usage_mb']:.2f} MB",
            f"",
            f"Data Quality Issues:",
            f"  Duplicate Rows: {quality_metrics['duplicate_rows']:,} ({quality_metrics['duplicate_percentage']:.2f}%)",
            f"  Empty Columns: {len(quality_metrics['empty_columns'])}",
            f"  Constant Columns: {len(quality_metrics['constant_columns'])}",
            f"",
            f"Missing Values (Top 10):",
        ]
        
        missing_sorted = sorted(
            quality_metrics['missing_values'].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        for col, count in missing_sorted:
            if count > 0:
                pct = quality_metrics['missing_percentage'][col]
                report_lines.append(f"  {col}: {count:,} ({pct:.2f}%)")
        
        report_lines.extend([
            f"",
            f"Data Types:",
        ])
        
        for col, dtype in quality_metrics['data_types'].items():
            report_lines.append(f"  {col}: {dtype}")
        
        report_text = "\n".join(report_lines)
        
        # Save report
        with open(output_path, 'w') as f:
            f.write(report_text)
        
        logger.info(f"Validation report saved to {output_path}")
        
        # Also save as JSON for programmatic access
        json_path = output_path.with_suffix('.json')
        import json
        with open(json_path, 'w') as f:
            json.dump(quality_metrics, f, indent=2, default=str)
        
        logger.info(f"Validation metrics saved to {json_path}")
