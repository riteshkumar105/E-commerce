"""
Pipeline Manager Module
Orchestrates ETL pipelines with logging, error handling, and progress tracking.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, List, Dict, Any, Callable
import logging
from datetime import datetime
import json

from .data_loader import DataLoader
from .data_validator import DataValidator, SchemaDefinition
from .data_cleaner import DataCleaner
from .data_transformer import DataTransformer

logger = logging.getLogger(__name__)


class PipelineManager:
    """
    Orchestrates ETL pipelines with reusable components.
    """
    
    def __init__(self, base_path: Union[str, Path] = None, log_level: str = 'INFO'):
        """
        Initialize PipelineManager.
        
        Args:
            base_path: Base directory path for data files
            log_level: Logging level
        """
        self.base_path = Path(base_path) if base_path else Path.cwd()
        self.loader = DataLoader(self.base_path)
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
        
        # Setup logging
        self._setup_logging(log_level)
        
        logger.info(f"PipelineManager initialized with base path: {self.base_path}")
    
    def _setup_logging(self, log_level: str):
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.base_path / 'etl_pipeline.log'),
                logging.StreamHandler()
            ]
        )
    
    def run_pipeline(
        self,
        pipeline_name: str,
        steps: List[Callable],
        description: str = ""
    ) -> Dict[str, Any]:
        """
        Run a pipeline with multiple steps.
        
        Args:
            pipeline_name: Name of the pipeline
            steps: List of callable steps to execute
            description: Description of the pipeline
            
        Returns:
            Dictionary with pipeline results
        """
        logger.info(f"Starting pipeline: {pipeline_name}")
        if description:
            logger.info(f"Description: {description}")
        
        results = {
            'pipeline_name': pipeline_name,
            'start_time': datetime.now(),
            'steps_completed': [],
            'steps_failed': [],
            'status': 'running'
        }
        
        try:
            for i, step in enumerate(steps, 1):
                step_name = getattr(step, '__name__', f'step_{i}')
                logger.info(f"Executing step {i}/{len(steps)}: {step_name}")
                
                try:
                    result = step()
                    results['steps_completed'].append({
                        'step': step_name,
                        'status': 'success',
                        'result': str(result) if result is not None else None
                    })
                    logger.info(f"Step {i} completed successfully")
                except Exception as e:
                    logger.error(f"Step {i} failed: {e}")
                    results['steps_failed'].append({
                        'step': step_name,
                        'status': 'failed',
                        'error': str(e)
                    })
                    raise
            
            results['status'] = 'completed'
            results['end_time'] = datetime.now()
            results['duration'] = (results['end_time'] - results['start_time']).total_seconds()
            
            logger.info(f"Pipeline {pipeline_name} completed in {results['duration']:.2f} seconds")
            
        except Exception as e:
            results['status'] = 'failed'
            results['end_time'] = datetime.now()
            results['duration'] = (results['end_time'] - results['start_time']).total_seconds()
            results['error'] = str(e)
            logger.error(f"Pipeline {pipeline_name} failed: {e}")
            raise
        
        return results
    
    def create_pipeline_report(
        self,
        results: Dict[str, Any],
        output_path: Union[str, Path]
    ) -> None:
        """
        Create a pipeline execution report.
        
        Args:
            results: Pipeline results dictionary
            output_path: Path to save report
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        report_lines = [
            f"Pipeline Execution Report",
            f"=" * 50,
            f"Pipeline: {results['pipeline_name']}",
            f"Status: {results['status'].upper()}",
            f"Start Time: {results['start_time'].strftime('%Y-%m-%d %H:%M:%S')}",
            f"End Time: {results['end_time'].strftime('%Y-%m-%d %H:%M:%S')}",
            f"Duration: {results['duration']:.2f} seconds",
            f"",
            f"Steps Completed: {len(results['steps_completed'])}",
        ]
        
        for step in results['steps_completed']:
            report_lines.append(f"  ✓ {step['step']}")
        
        if results['steps_failed']:
            report_lines.append(f"")
            report_lines.append(f"Steps Failed: {len(results['steps_failed'])}")
            for step in results['steps_failed']:
                report_lines.append(f"  ✗ {step['step']}: {step['error']}")
        
        if 'error' in results:
            report_lines.append(f"")
            report_lines.append(f"Error: {results['error']}")
        
        report_text = "\n".join(report_lines)
        
        with open(output_path, 'w') as f:
            f.write(report_text)
        
        logger.info(f"Pipeline report saved to {output_path}")
        
        # Also save as JSON
        json_path = output_path.with_suffix('.json')
        with open(json_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
    
    def load_validate_clean_save(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        schema: Optional[SchemaDefinition] = None,
        cleaning_steps: Optional[List[Callable]] = None,
        validation_report_path: Optional[Union[str, Path]] = None
    ) -> pd.DataFrame:
        """
        Complete pipeline: load, validate, clean, and save data.
        
        Args:
            input_path: Path to input file
            output_path: Path to save cleaned data
            schema: Optional schema definition
            cleaning_steps: Optional list of cleaning functions
            validation_report_path: Path to save validation report
            
        Returns:
            Cleaned DataFrame
        """
        # Load
        df = self.loader.load_csv(input_path)
        
        # Validate
        if schema:
            validation_report = self.validator.validate_schema(df, schema)
            logger.info(f"Schema validation: {validation_report.schema_valid}")
            
            if validation_report_path:
                self.validator.generate_validation_report(
                    df,
                    validation_report_path,
                    Path(input_path).stem
                )
        
        # Clean
        if cleaning_steps:
            for step in cleaning_steps:
                df = step(df)
        
        # Save
        self.loader.save_csv(df, output_path)
        
        return df
    
    def batch_process(
        self,
        file_paths: List[Union[str, Path]],
        output_dir: Union[str, Path],
        processing_func: Callable,
        file_pattern: str = "*_cleaned.csv"
    ) -> Dict[str, Any]:
        """
        Process multiple files with the same function.
        
        Args:
            file_paths: List of input file paths
            output_dir: Directory to save processed files
            processing_func: Function to process each file
            file_pattern: Pattern for output filenames
            
        Returns:
            Dictionary with batch processing results
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {
            'total_files': len(file_paths),
            'successful': 0,
            'failed': 0,
            'errors': []
        }
        
        for file_path in file_paths:
            try:
                file_name = Path(file_path).stem
                output_path = output_dir / f"{file_name}_cleaned.csv"
                
                df = self.loader.load_csv(file_path)
                df_processed = processing_func(df)
                self.loader.save_csv(df_processed, output_path)
                
                results['successful'] += 1
                logger.info(f"Successfully processed {file_name}")
                
            except Exception as e:
                results['failed'] += 1
                results['errors'].append(f"{file_path}: {str(e)}")
                logger.error(f"Failed to process {file_path}: {e}")
        
        logger.info(f"Batch processing complete: {results['successful']}/{results['total_files']} successful")
        
        return results
