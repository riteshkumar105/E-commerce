"""
Model Trainer
Orchestrates training of forecasting models with hyperparameter tuning and evaluation.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import sys

from .prophet_model import ProphetModel
from .xgboost_model import XGBoostModel
from .lstm_model import LSTMModel
from .ensemble_model import EnsembleModel
from .cold_start_model import ColdStartModel
from .model_registry import ModelRegistry

logger = logging.getLogger(__name__)


class ModelTrainer:
    """
    Orchestrates training of forecasting models.
    
    Features:
    - Multi-model training
    - Hyperparameter tuning
    - Model evaluation
    - Model registration
    - Training history tracking
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ModelTrainer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.registry = ModelRegistry(str(base_path))
        
        self.training_history = []
        
        logger.info("ModelTrainer initialized")
    
    def train_prophet(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        target_col: str = 'demand',
        model_name: str = 'prophet_demand_forecast',
        hyperparameters: Optional[Dict[str, Any]] = None,
        register_model: bool = True,
        set_as_production: bool = False
    ) -> Dict[str, Any]:
        """
        Train Prophet model.
        
        Args:
            df: Input DataFrame
            date_col: Date column name
            target_col: Target column name
            model_name: Name for the model
            hyperparameters: Hyperparameters for the model
            register_model: Whether to register the model
            set_as_production: Whether to set as production model
            
        Returns:
            Dictionary with training results
        """
        logger.info(f"Training Prophet model: {model_name}")
        
        try:
            # Initialize model
            model = ProphetModel(str(self.base_path))
            
            # Set hyperparameters
            if hyperparameters:
                for key, value in hyperparameters.items():
                    if hasattr(model, key):
                        setattr(model, key, value)
            
            # Fit model
            model.fit(df, date_col=date_col, target_col=target_col)
            
            # Evaluate
            metrics = model.evaluate(df, date_col=date_col, target_col=target_col)
            
            # Save model
            model_filename = f'{model_name}.pkl'
            model.save_model(model_filename)
            model_path = str(self.base_path / 'ml-engine/saved_models' / model_filename)
            
            # Register model
            model_id = None
            if register_model:
                model_id = self.registry.register_model(
                    model_name=model_name,
                    model_type='prophet',
                    model_path=model_path,
                    metrics=metrics,
                    hyperparameters=hyperparameters or {},
                    data_version='v1.0',
                    tags=['prophet', 'forecasting'],
                    description='Prophet demand forecasting model',
                    set_as_production=set_as_production
                )
            
            # Record training history
            training_result = {
                'model_name': model_name,
                'model_type': 'prophet',
                'model_id': model_id,
                'metrics': metrics,
                'hyperparameters': hyperparameters or {},
                'trained_at': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
            self.training_history.append(training_result)
            
            logger.info(f"Prophet model trained successfully: {model_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training Prophet model: {e}")
            return {
                'model_name': model_name,
                'model_type': 'prophet',
                'status': 'failed',
                'error': str(e),
                'trained_at': datetime.utcnow().isoformat()
            }
    
    def train_xgboost(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        model_name: str = 'xgboost_demand_forecast',
        hyperparameters: Optional[Dict[str, Any]] = None,
        tune_hyperparameters: bool = False,
        register_model: bool = True,
        set_as_production: bool = False
    ) -> Dict[str, Any]:
        """
        Train XGBoost model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            model_name: Name for the model
            hyperparameters: Hyperparameters for the model
            tune_hyperparameters: Whether to perform hyperparameter tuning
            register_model: Whether to register the model
            set_as_production: Whether to set as production model
            
        Returns:
            Dictionary with training results
        """
        logger.info(f"Training XGBoost model: {model_name}")
        
        try:
            # Initialize model
            model = XGBoostModel(str(self.base_path))
            
            # Set hyperparameters
            if hyperparameters:
                for key, value in hyperparameters.items():
                    if hasattr(model, key):
                        setattr(model, key, value)
            
            # Fit model
            model.fit(df, target_col=target_col, tune_hyperparameters=tune_hyperparameters)
            
            # Get feature importance
            feature_importance = model.get_feature_importance()
            
            # Evaluate
            metrics = model.evaluate(df, target_col=target_col)
            
            # Save model
            model_filename = f'{model_name}.pkl'
            model.save_model(model_filename)
            model_path = str(self.base_path / 'ml-engine/saved_models' / model_filename)
            
            # Register model
            model_id = None
            if register_model:
                model_id = self.registry.register_model(
                    model_name=model_name,
                    model_type='xgboost',
                    model_path=model_path,
                    metrics=metrics,
                    hyperparameters=model.best_params or hyperparameters or {},
                    data_version='v1.0',
                    tags=['xgboost', 'forecasting'],
                    description='XGBoost demand forecasting model',
                    set_as_production=set_as_production
                )
            
            # Record training history
            training_result = {
                'model_name': model_name,
                'model_type': 'xgboost',
                'model_id': model_id,
                'metrics': metrics,
                'hyperparameters': model.best_params or hyperparameters or {},
                'feature_importance': feature_importance.to_dict() if hasattr(feature_importance, 'to_dict') else {},
                'trained_at': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
            self.training_history.append(training_result)
            
            logger.info(f"XGBoost model trained successfully: {model_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training XGBoost model: {e}")
            return {
                'model_name': model_name,
                'model_type': 'xgboost',
                'status': 'failed',
                'error': str(e),
                'trained_at': datetime.utcnow().isoformat()
            }
    
    def train_lstm(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        model_name: str = 'lstm_demand_forecast',
        hyperparameters: Optional[Dict[str, Any]] = None,
        register_model: bool = True,
        set_as_production: bool = False
    ) -> Dict[str, Any]:
        """
        Train LSTM model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            model_name: Name for the model
            hyperparameters: Hyperparameters for the model
            register_model: Whether to register the model
            set_as_production: Whether to set as production model
            
        Returns:
            Dictionary with training results
        """
        logger.info(f"Training LSTM model: {model_name}")
        
        try:
            # Initialize model
            model = LSTMModel(str(self.base_path))
            
            # Set hyperparameters
            if hyperparameters:
                for key, value in hyperparameters.items():
                    if hasattr(model, key):
                        setattr(model, key, value)
            
            # Fit model
            model.fit(df, target_col=target_col, epochs=50, verbose=0)
            
            # Evaluate
            metrics = model.evaluate(df, target_col=target_col)
            
            # Save model
            model_filename = model_name
            model.save_model(model_filename)
            model_path = str(self.base_path / 'ml-engine/saved_models' / f'{model_filename}.h5')
            
            # Register model
            model_id = None
            if register_model:
                model_id = self.registry.register_model(
                    model_name=model_name,
                    model_type='lstm',
                    model_path=model_path,
                    metrics=metrics,
                    hyperparameters=hyperparameters or {},
                    data_version='v1.0',
                    tags=['lstm', 'forecasting', 'deep-learning'],
                    description='LSTM demand forecasting model',
                    set_as_production=set_as_production
                )
            
            # Record training history
            training_result = {
                'model_name': model_name,
                'model_type': 'lstm',
                'model_id': model_id,
                'metrics': metrics,
                'hyperparameters': hyperparameters or {},
                'trained_at': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
            self.training_history.append(training_result)
            
            logger.info(f"LSTM model trained successfully: {model_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training LSTM model: {e}")
            return {
                'model_name': model_name,
                'model_type': 'lstm',
                'status': 'failed',
                'error': str(e),
                'trained_at': datetime.utcnow().isoformat()
            }
    
    def train_ensemble(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        model_name: str = 'ensemble_demand_forecast',
        ensemble_method: str = 'weighted_average',
        register_model: bool = True,
        set_as_production: bool = False
    ) -> Dict[str, Any]:
        """
        Train Ensemble model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            model_name: Name for the model
            ensemble_method: Method for combining predictions
            register_model: Whether to register the model
            set_as_production: Whether to set as production model
            
        Returns:
            Dictionary with training results
        """
        logger.info(f"Training Ensemble model: {model_name}")
        
        try:
            # Initialize model
            model = EnsembleModel(str(self.base_path), ensemble_method=ensemble_method)
            
            # Fit model
            model.fit(df, target_col=target_col, date_col=date_col, tune_weights=True)
            
            # Evaluate
            metrics = model.evaluate(df, target_col=target_col, date_col=date_col)
            
            # Save model
            model_filename = f'{model_name}.pkl'
            model.save_model(model_filename)
            model_path = str(self.base_path / 'ml-engine/saved_models' / model_filename)
            
            # Register model
            model_id = None
            if register_model:
                model_id = self.registry.register_model(
                    model_name=model_name,
                    model_type='ensemble',
                    model_path=model_path,
                    metrics=metrics,
                    hyperparameters={'ensemble_method': ensemble_method},
                    data_version='v1.0',
                    tags=['ensemble', 'forecasting'],
                    description='Ensemble demand forecasting model',
                    set_as_production=set_as_production
                )
            
            # Record training history
            training_result = {
                'model_name': model_name,
                'model_type': 'ensemble',
                'model_id': model_id,
                'metrics': metrics,
                'hyperparameters': {'ensemble_method': ensemble_method},
                'trained_at': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
            self.training_history.append(training_result)
            
            logger.info(f"Ensemble model trained successfully: {model_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training Ensemble model: {e}")
            return {
                'model_name': model_name,
                'model_type': 'ensemble',
                'status': 'failed',
                'error': str(e),
                'trained_at': datetime.utcnow().isoformat()
            }
    
    def train_cold_start(
        self,
        df: pd.DataFrame,
        model_name: str = 'cold_start_demand_forecast',
        register_model: bool = True,
        set_as_production: bool = False
    ) -> Dict[str, Any]:
        """
        Train Cold Start model.
        
        Args:
            df: Input DataFrame
            model_name: Name for the model
            register_model: Whether to register the model
            set_as_production: Whether to set as production model
            
        Returns:
            Dictionary with training results
        """
        logger.info(f"Training Cold Start model: {model_name}")
        
        try:
            # Initialize model
            model = ColdStartModel(str(self.base_path))
            
            # Fit model
            model.fit_category_models(df)
            
            # Evaluate
            metrics = model.evaluate(df)
            
            # Save model
            model_filename = f'{model_name}.pkl'
            model.save_model(model_filename)
            model_path = str(self.base_path / 'ml-engine/saved_models' / model_filename)
            
            # Register model
            model_id = None
            if register_model:
                model_id = self.registry.register_model(
                    model_name=model_name,
                    model_type='cold_start',
                    model_path=model_path,
                    metrics=metrics,
                    hyperparameters={},
                    data_version='v1.0',
                    tags=['cold_start', 'forecasting'],
                    description='Cold start demand forecasting model',
                    set_as_production=set_as_production
                )
            
            # Record training history
            training_result = {
                'model_name': model_name,
                'model_type': 'cold_start',
                'model_id': model_id,
                'metrics': metrics,
                'hyperparameters': {},
                'trained_at': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
            self.training_history.append(training_result)
            
            logger.info(f"Cold Start model trained successfully: {model_id}")
            return training_result
            
        except Exception as e:
            logger.error(f"Error training Cold Start model: {e}")
            return {
                'model_name': model_name,
                'model_type': 'cold_start',
                'status': 'failed',
                'error': str(e),
                'trained_at': datetime.utcnow().isoformat()
            }
    
    def train_all_models(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        set_best_as_production: bool = True
    ) -> Dict[str, Dict[str, Any]]:
        """
        Train all available models.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            set_best_as_production: Whether to set best model as production
            
        Returns:
            Dictionary with training results for all models
        """
        logger.info("Training all models...")
        
        results = {}
        
        # Train Prophet
        results['prophet'] = self.train_prophet(df, date_col=date_col, target_col=target_col)
        
        # Train XGBoost
        results['xgboost'] = self.train_xgboost(df, target_col=target_col)
        
        # Train LSTM
        results['lstm'] = self.train_lstm(df, target_col=target_col)
        
        # Train Ensemble
        results['ensemble'] = self.train_ensemble(df, target_col=target_col, date_col=date_col)
        
        # Train Cold Start
        results['cold_start'] = self.train_cold_start(df)
        
        # Set best model as production if requested
        if set_best_as_production:
            self._set_best_model_as_production(results)
        
        logger.info("All models trained")
        return results
    
    def _set_best_model_as_production(self, results: Dict[str, Dict[str, Any]]):
        """
        Set the best performing model as production.
        
        Args:
            results: Dictionary of training results
        """
        logger.info("Setting best model as production...")
        
        # Find best model based on MAE
        best_model = None
        best_mae = float('inf')
        
        for model_type, result in results.items():
            if result.get('status') == 'success' and 'metrics' in result:
                mae = result['metrics'].get('mae', float('inf'))
                if mae < best_mae:
                    best_mae = mae
                    best_model = result.get('model_id')
        
        if best_model:
            self.registry.set_production_model(best_model)
            logger.info(f"Best model set as production: {best_model}")
    
    def get_training_history(self) -> List[Dict[str, Any]]:
        """
        Get training history.
        
        Returns:
            List of training results
        """
        return self.training_history
    
    def compare_models(self) -> pd.DataFrame:
        """
        Compare all trained models.
        
        Returns:
            DataFrame with model comparison
        """
        successful_results = [
            result for result in self.training_history
            if result.get('status') == 'success'
        ]
        
        comparison_data = []
        for result in successful_results:
            comparison_data.append({
                'model_name': result['model_name'],
                'model_type': result['model_type'],
                'model_id': result.get('model_id'),
                'trained_at': result['trained_at'],
                **result.get('metrics', {})
            })
        
        return pd.DataFrame(comparison_data)


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    from data_pipeline.transformers import DataLoader
    
    base_path = Path(__file__).parent.parent.parent.parent
    loader = DataLoader(base_path)
    
    # Load forecast features
    df = loader.load_csv(base_path / 'data/features/forecast_features.csv')
    
    # Create trainer
    trainer = ModelTrainer(str(base_path))
    
    # Train all models
    results = trainer.train_all_models(df)
    
    # Print results
    print("\nTraining Results:")
    for model_type, result in results.items():
        print(f"\n{model_type.upper()}:")
        print(f"  Status: {result['status']}")
        if result['status'] == 'success':
            print(f"  Model ID: {result.get('model_id')}")
            print(f"  Metrics: {result.get('metrics')}")
    
    # Compare models
    comparison = trainer.compare_models()
    print("\nModel Comparison:")
    print(comparison)
