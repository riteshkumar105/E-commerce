"""
Model Retrainer
Automated retraining of forecasting models based on drift detection and performance thresholds.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
import sys

from .model_trainer import ModelTrainer
from .drift_detector import DriftDetector
from .model_registry import ModelRegistry

logger = logging.getLogger(__name__)


class ModelRetrainer:
    """
    Automated retraining of forecasting models.
    
    Features:
    - Drift-based retraining triggers
    - Scheduled retraining
    - Performance threshold monitoring
    - Automatic model promotion
    - Retraining history
    - Rollback capability
    """
    
    def __init__(
        self,
        base_path: str = None,
        retrain_threshold: float = 0.15,
        min_data_points: int = 1000,
        max_retrain_attempts: int = 3
    ):
        """
        Initialize ModelRetrainer.
        
        Args:
            base_path: Base directory path for the project
            retrain_threshold: Performance degradation threshold for retraining
            min_data_points: Minimum data points required for retraining
            max_retrain_attempts: Maximum retraining attempts
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.retrain_path = self.base_path / 'ml-engine/saved_models/retraining'
        self.retrain_path.mkdir(parents=True, exist_ok=True)
        
        self.retrain_threshold = retrain_threshold
        self.min_data_points = min_data_points
        self.max_retrain_attempts = max_retrain_attempts
        
        self.trainer = ModelTrainer(str(base_path))
        self.detector = DriftDetector(str(base_path))
        self.registry = ModelRegistry(str(base_path))
        
        self.retrain_history = []
        self.retrain_schedule = {}
        
        logger.info("ModelRetrainer initialized")
    
    def check_retrain_needed(
        self,
        model_name: str,
        current_data: pd.DataFrame,
        current_predictions: np.ndarray,
        current_actuals: np.ndarray,
        feature_cols: List[str] = None
    ) -> Dict[str, any]:
        """
        Check if retraining is needed based on drift detection.
        
        Args:
            model_name: Name of the model to check
            current_data: Current feature data
            current_predictions: Current model predictions
            current_actuals: Current actual values
            feature_cols: Feature columns to monitor
            
        Returns:
            Dictionary with retrain decision
        """
        logger.info(f"Checking if retraining needed for {model_name}...")
        
        # Get production model
        prod_model = self.registry.get_production_model(model_name)
        
        if not prod_model:
            logger.warning(f"No production model found for {model_name}")
            return {
                'retrain_needed': True,
                'reason': 'no_production_model',
                'model_name': model_name
            }
        
        # Set baseline from production model
        try:
            # Load baseline metrics from registry
            baseline_metrics = prod_model.metrics
            
            # Initialize detector with baseline
            self.detector.baseline_metrics = baseline_metrics
            
            # Detect drift
            drift_results = self.detector.detect_all_drift(
                current_data,
                current_predictions,
                current_actuals,
                feature_cols
            )
            
            # Determine if retraining is needed
            retrain_needed = (
                drift_results['overall_drift_detected'] or
                drift_results['performance_drift']['drift_detected']
            )
            
            reason = []
            if drift_results['data_drift']['drift_detected']:
                reason.append('data_drift')
            if drift_results['performance_drift']['drift_detected']:
                reason.append('performance_drift')
            if drift_results['concept_drift']['drift_detected']:
                reason.append('concept_drift')
            
            result = {
                'retrain_needed': retrain_needed,
                'reason': ','.join(reason) if reason else 'none',
                'model_name': model_name,
                'drift_results': drift_results,
                'checked_at': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Retrain needed: {retrain_needed}, reason: {result['reason']}")
            return result
            
        except Exception as e:
            logger.error(f"Error checking retrain need: {e}")
            return {
                'retrain_needed': False,
                'reason': 'error',
                'error': str(e),
                'model_name': model_name
            }
    
    def retrain_model(
        self,
        model_name: str,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        model_type: str = 'xgboost',
        hyperparameters: Optional[Dict[str, Any]] = None,
        attempt: int = 1
    ) -> Dict[str, any]:
        """
        Retrain a specific model.
        
        Args:
            model_name: Name of the model to retrain
            df: Training data
            target_col: Target column name
            date_col: Date column name
            model_type: Type of model to train
            hyperparameters: Hyperparameters for training
            attempt: Retrain attempt number
            
        Returns:
            Dictionary with retrain results
        """
        logger.info(f"Retraining model {model_name} (attempt {attempt})...")
        
        # Check minimum data points
        if len(df) < self.min_data_points:
            logger.warning(f"Insufficient data points: {len(df)} < {self.min_data_points}")
            return {
                'status': 'failed',
                'reason': 'insufficient_data',
                'model_name': model_name,
                'attempt': attempt
            }
        
        try:
            # Train model based on type
            if model_type == 'prophet':
                result = self.trainer.train_prophet(
                    df,
                    date_col=date_col,
                    target_col=target_col,
                    model_name=model_name,
                    hyperparameters=hyperparameters,
                    register_model=True,
                    set_as_production=True
                )
            elif model_type == 'xgboost':
                result = self.trainer.train_xgboost(
                    df,
                    target_col=target_col,
                    model_name=model_name,
                    hyperparameters=hyperparameters,
                    register_model=True,
                    set_as_production=True
                )
            elif model_type == 'lstm':
                result = self.trainer.train_lstm(
                    df,
                    target_col=target_col,
                    model_name=model_name,
                    hyperparameters=hyperparameters,
                    register_model=True,
                    set_as_production=True
                )
            elif model_type == 'ensemble':
                result = self.trainer.train_ensemble(
                    df,
                    target_col=target_col,
                    date_col=date_col,
                    model_name=model_name,
                    register_model=True,
                    set_as_production=True
                )
            elif model_type == 'cold_start':
                result = self.trainer.train_cold_start(
                    df,
                    model_name=model_name,
                    register_model=True,
                    set_as_production=True
                )
            else:
                return {
                    'status': 'failed',
                    'reason': 'unknown_model_type',
                    'model_name': model_name,
                    'attempt': attempt
                }
            
            # Record retrain history
            retrain_record = {
                'model_name': model_name,
                'model_type': model_type,
                'attempt': attempt,
                'status': result.get('status'),
                'model_id': result.get('model_id'),
                'metrics': result.get('metrics'),
                'retrained_at': datetime.utcnow().isoformat()
            }
            
            self.retrain_history.append(retrain_record)
            
            # Save retrain history
            self._save_retrain_history()
            
            logger.info(f"Retrain completed: {result.get('status')}")
            return retrain_record
            
        except Exception as e:
            logger.error(f"Error retraining model: {e}")
            
            retrain_record = {
                'model_name': model_name,
                'model_type': model_type,
                'attempt': attempt,
                'status': 'failed',
                'error': str(e),
                'retrained_at': datetime.utcnow().isoformat()
            }
            
            self.retrain_history.append(retrain_record)
            
            # Retry if under max attempts
            if attempt < self.max_retrain_attempts:
                logger.info(f"Retrying retraining (attempt {attempt + 1})")
                return self.retrain_model(
                    model_name, df, target_col, date_col,
                    model_type, hyperparameters, attempt + 1
                )
            
            return retrain_record
    
    def schedule_retrain(
        self,
        model_name: str,
        schedule: str = 'daily',
        next_retrain: Optional[str] = None
    ):
        """
        Schedule periodic retraining for a model.
        
        Args:
            model_name: Name of the model
            schedule: Schedule type ('daily', 'weekly', 'monthly')
            next_retrain: Next retrain datetime (ISO format)
        """
        if next_retrain is None:
            if schedule == 'daily':
                next_retrain = (datetime.utcnow() + timedelta(days=1)).isoformat()
            elif schedule == 'weekly':
                next_retrain = (datetime.utcnow() + timedelta(weeks=1)).isoformat()
            elif schedule == 'monthly':
                next_retrain = (datetime.utcnow() + timedelta(days=30)).isoformat()
        
        self.retrain_schedule[model_name] = {
            'schedule': schedule,
            'next_retrain': next_retrain,
            'last_retrain': None
        }
        
        logger.info(f"Scheduled retraining for {model_name}: {schedule}, next: {next_retrain}")
    
    def check_scheduled_retrains(self) -> List[str]:
        """
        Check which models need scheduled retraining.
        
        Returns:
            List of model names that need retraining
        """
        now = datetime.utcnow()
        models_to_retrain = []
        
        for model_name, schedule_info in self.retrain_schedule.items():
            next_retrain = datetime.fromisoformat(schedule_info['next_retrain'])
            
            if now >= next_retrain:
                models_to_retrain.append(model_name)
                logger.info(f"Model {model_name} scheduled for retraining")
        
        return models_to_retrain
    
    def rollback_model(
        self,
        model_name: str,
        target_version: Optional[str] = None
    ) -> bool:
        """
        Rollback to a previous model version.
        
        Args:
            model_name: Name of the model
            target_version: Target version to rollback to (None for previous version)
            
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Rolling back model {model_name}...")
        
        try:
            # Get all versions of the model
            models = self.registry.list_models(model_name=model_name)
            
            if len(models) < 2:
                logger.warning("No previous version available for rollback")
                return False
            
            # Get current production model
            current_prod = self.registry.get_production_model(model_name)
            
            if not current_prod:
                logger.warning("No production model found")
                return False
            
            # Find target version
            if target_version:
                target_model = next((m for m in models if m.version == target_version), None)
            else:
                # Get previous version
                current_idx = models.index(current_prod)
                if current_idx > 0:
                    target_model = models[current_idx - 1]
                else:
                    logger.warning("No previous version available")
                    return False
            
            if not target_model:
                logger.warning(f"Target version not found: {target_version}")
                return False
            
            # Set as production
            success = self.registry.set_production_model(target_model.model_id)
            
            if success:
                logger.info(f"Rolled back to version {target_model.version}")
                return True
            else:
                return False
                
        except Exception as e:
            logger.error(f"Error during rollback: {e}")
            return False
    
    def get_retrain_history(
        self,
        model_name: Optional[str] = None,
        last_n: Optional[int] = None
    ) -> List[Dict[str, any]]:
        """
        Get retraining history.
        
        Args:
            model_name: Filter by model name
            last_n: Get last n records
            
        Returns:
            List of retrain records
        """
        history = self.retrain_history
        
        if model_name:
            history = [record for record in history if record['model_name'] == model_name]
        
        if last_n:
            history = history[-last_n:]
        
        return history
    
    def _save_retrain_history(self):
        """Save retraining history to disk."""
        history_file = self.retrain_path / 'retrain_history.json'
        
        with open(history_file, 'w') as f:
            json.dump(self.retrain_history, f, indent=2, default=str)
    
    def _load_retrain_history(self):
        """Load retraining history from disk."""
        history_file = self.retrain_path / 'retrain_history.json'
        
        if history_file.exists():
            with open(history_file, 'r') as f:
                self.retrain_history = json.load(f)
    
    def get_retrain_schedule(self) -> Dict[str, Dict[str, str]]:
        """
        Get retraining schedule.
        
        Returns:
            Dictionary of model schedules
        """
        return self.retrain_schedule
    
    def generate_retrain_report(self) -> Dict[str, any]:
        """
        Generate comprehensive retraining report.
        
        Returns:
            Dictionary with retraining statistics
        """
        successful_retrains = [r for r in self.retrain_history if r['status'] == 'success']
        failed_retrains = [r for r in self.retrain_history if r['status'] == 'failed']
        
        report = {
            'total_retrains': len(self.retrain_history),
            'successful_retrains': len(successful_retrains),
            'failed_retrains': len(failed_retrains),
            'success_rate': len(successful_retrains) / len(self.retrain_history) if self.retrain_history else 0,
            'by_model': {},
            'by_type': {},
            'generated_at': datetime.utcnow().isoformat()
        }
        
        # Stats by model
        for record in self.retrain_history:
            model_name = record['model_name']
            if model_name not in report['by_model']:
                report['by_model'][model_name] = {'total': 0, 'success': 0, 'failed': 0}
            
            report['by_model'][model_name]['total'] += 1
            if record['status'] == 'success':
                report['by_model'][model_name]['success'] += 1
            else:
                report['by_model'][model_name]['failed'] += 1
        
        # Stats by type
        for record in self.retrain_history:
            model_type = record.get('model_type', 'unknown')
            if model_type not in report['by_type']:
                report['by_type'][model_type] = {'total': 0, 'success': 0, 'failed': 0}
            
            report['by_type'][model_type]['total'] += 1
            if record['status'] == 'success':
                report['by_type'][model_type]['success'] += 1
            else:
                report['by_type'][model_type]['failed'] += 1
        
        return report


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    retrainer = ModelRetrainer(str(base_path))
    
    # Generate sample data
    np.random.seed(42)
    df = pd.DataFrame({
        'date': pd.date_range(start='2023-01-01', periods=1000, freq='D'),
        'demand': np.random.normal(100, 20, 1000),
        'feature1': np.random.normal(10, 2, 1000),
        'feature2': np.random.normal(5, 1, 1000)
    })
    
    # Retrain a model
    result = retrainer.retrain_model(
        model_name='demand_forecast',
        df=df,
        target_col='demand',
        date_col='date',
        model_type='xgboost'
    )
    
    print(f"\nRetrain Result:")
    print(f"Status: {result['status']}")
    print(f"Model ID: {result.get('model_id')}")
    
    # Generate report
    report = retrainer.generate_retrain_report()
    print(f"\nRetrain Report:")
    print(f"Total retrains: {report['total_retrains']}")
    print(f"Success rate: {report['success_rate']:.2%}")
