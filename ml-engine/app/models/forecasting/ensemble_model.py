"""
Ensemble Forecasting Model
Ensemble implementation combining multiple forecasting models with weighted averaging, stacking, and voting.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, Tuple, Optional, List, Union
from datetime import datetime, timedelta
import sys

try:
    from sklearn.linear_model import LinearRegression, Ridge
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.model_selection import train_test_split
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("Scikit-learn library not installed. Install with: pip install scikit-learn")

from .prophet_model import ProphetModel
from .xgboost_model import XGBoostModel
from .lstm_model import LSTMModel

logger = logging.getLogger(__name__)


class EnsembleModel:
    """
    Ensemble forecasting model combining multiple base models.
    
    Features:
    - Weighted averaging
    - Stacking
    - Voting
    - Model performance tracking
    - Dynamic weight adjustment
    """
    
    def __init__(
        self,
        base_path: str = None,
        ensemble_method: str = 'weighted_average',
        models: Optional[List[str]] = None
    ):
        """
        Initialize EnsembleModel.
        
        Args:
            base_path: Base directory path for the project
            ensemble_method: Method for combining predictions ('weighted_average', 'stacking', 'voting')
            models: List of model names to include in ensemble
        """
        if not SKLEARN_AVAILABLE:
            raise ImportError("Scikit-learn library is required. Install with: pip install scikit-learn")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.ensemble_method = ensemble_method
        
        if models is None:
            self.models = ['prophet', 'xgboost', 'lstm']
        else:
            self.models = models
        
        self.base_models = {}
        self.weights = None
        self.meta_model = None
        self.feature_columns = None
        self.target_column = None
        
        logger.info(f"EnsembleModel initialized with method: {ensemble_method}")
    
    def initialize_models(self):
        """Initialize base models."""
        logger.info("Initializing base models...")
        
        if 'prophet' in self.models:
            try:
                self.base_models['prophet'] = ProphetModel(str(self.base_path))
                logger.info("Prophet model initialized")
            except ImportError:
                logger.warning("Prophet model not available")
        
        if 'xgboost' in self.models:
            try:
                self.base_models['xgboost'] = XGBoostModel(str(self.base_path))
                logger.info("XGBoost model initialized")
            except ImportError:
                logger.warning("XGBoost model not available")
        
        if 'lstm' in self.models:
            try:
                self.base_models['lstm'] = LSTMModel(str(self.base_path))
                logger.info("LSTM model initialized")
            except ImportError:
                logger.warning("LSTM model not available")
    
    def fit(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        feature_cols: Optional[List[str]] = None,
        tune_weights: bool = True
    ) -> 'EnsembleModel':
        """
        Fit the ensemble model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: List of feature columns to use
            tune_weights: Whether to tune ensemble weights
            
        Returns:
            Self
        """
        logger.info("Fitting ensemble model...")
        
        # Initialize models
        self.initialize_models()
        
        # Fit each base model
        for model_name, model in self.base_models.items():
            logger.info(f"Fitting {model_name} model...")
            
            try:
                if model_name == 'prophet':
                    model.fit(df, date_col=date_col, target_col=target_col)
                else:
                    model.fit(df, target_col=target_col, feature_cols=feature_cols)
            except Exception as e:
                logger.error(f"Error fitting {model_name}: {e}")
                continue
        
        # Calculate weights based on performance
        if tune_weights and self.ensemble_method == 'weighted_average':
            self._calculate_weights(df, target_col, date_col, feature_cols)
        elif self.ensemble_method == 'weighted_average':
            # Equal weights if not tuning
            self.weights = {name: 1.0 / len(self.base_models) for name in self.base_models.keys()}
        
        # Train meta model for stacking
        if self.ensemble_method == 'stacking':
            self._train_meta_model(df, target_col, date_col, feature_cols)
        
        self.target_column = target_col
        
        logger.info("Ensemble model fitted successfully")
        return self
    
    def _calculate_weights(
        self,
        df: pd.DataFrame,
        target_col: str,
        date_col: str,
        feature_cols: Optional[List[str]]
    ):
        """
        Calculate ensemble weights based on model performance.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: Feature column names
        """
        logger.info("Calculating ensemble weights...")
        
        performance_scores = {}
        
        for model_name, model in self.base_models.items():
            try:
                metrics = model.evaluate(df, target_col=target_col, date_col=date_col, feature_cols=feature_cols)
                # Use inverse of MAE as weight (lower MAE = higher weight)
                performance_scores[model_name] = 1.0 / (metrics['mae'] + 1e-8)
            except Exception as e:
                logger.warning(f"Could not evaluate {model_name}: {e}")
                performance_scores[model_name] = 0.0
        
        # Normalize weights
        total = sum(performance_scores.values())
        if total > 0:
            self.weights = {name: score / total for name, score in performance_scores.items()}
        else:
            # Equal weights if all evaluations failed
            self.weights = {name: 1.0 / len(self.base_models) for name in self.base_models.keys()}
        
        logger.info(f"Ensemble weights: {self.weights}")
    
    def _train_meta_model(
        self,
        df: pd.DataFrame,
        target_col: str,
        date_col: str,
        feature_cols: Optional[List[str]]
    ):
        """
        Train meta model for stacking.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: Feature column names
        """
        logger.info("Training meta model for stacking...")
        
        # Get predictions from base models
        predictions = self._get_base_predictions(df, target_col, date_col, feature_cols)
        
        if predictions is None or len(predictions) == 0:
            logger.warning("Could not get predictions from base models")
            return
        
        # Prepare meta features
        X_meta = pd.DataFrame(predictions)
        y_meta = df[target_col].values[-len(X_meta):]
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_meta, y_meta, test_size=0.2, random_state=42
        )
        
        # Train meta model
        self.meta_model = Ridge(alpha=1.0)
        self.meta_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.meta_model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        logger.info(f"Meta model MAE: {mae:.4f}")
    
    def _get_base_predictions(
        self,
        df: pd.DataFrame,
        target_col: str,
        date_col: str,
        feature_cols: Optional[List[str]]
    ) -> Dict[str, np.ndarray]:
        """
        Get predictions from all base models.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: Feature column names
            
        Returns:
            Dictionary of model predictions
        """
        predictions = {}
        
        for model_name, model in self.base_models.items():
            try:
                if model_name == 'prophet':
                    # Prophet returns full forecast
                    forecast = model.predict(periods=len(df))
                    pred = forecast['yhat'].values[-len(df):]
                else:
                    # XGBoost and LSTM need features
                    X, y = model.prepare_data(df, target_col, feature_cols)
                    pred = model.predict(X)
                
                predictions[model_name] = pred
            except Exception as e:
                logger.warning(f"Could not get predictions from {model_name}: {e}")
        
        return predictions
    
    def predict(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        feature_cols: Optional[List[str]] = None,
        periods: int = 30
    ) -> np.ndarray:
        """
        Make predictions using the ensemble.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: Feature column names
            periods: Number of periods to forecast
            
        Returns:
            Array of ensemble predictions
        """
        if not self.base_models:
            raise ValueError("No base models available. Call fit() first.")
        
        logger.info("Making ensemble predictions...")
        
        # Get predictions from base models
        predictions = self._get_base_predictions(df, target_col, date_col, feature_cols)
        
        if not predictions:
            raise ValueError("Could not get predictions from any base model")
        
        # Combine predictions based on ensemble method
        if self.ensemble_method == 'weighted_average':
            ensemble_pred = self._weighted_average(predictions)
        elif self.ensemble_method == 'stacking':
            ensemble_pred = self._stacking(predictions)
        elif self.ensemble_method == 'voting':
            ensemble_pred = self._voting(predictions)
        else:
            raise ValueError(f"Unknown ensemble method: {self.ensemble_method}")
        
        logger.info("Ensemble predictions generated successfully")
        return ensemble_pred
    
    def _weighted_average(self, predictions: Dict[str, np.ndarray]) -> np.ndarray:
        """
        Combine predictions using weighted averaging.
        
        Args:
            predictions: Dictionary of model predictions
            
        Returns:
            Weighted average predictions
        """
        if self.weights is None:
            # Equal weights
            weights = {name: 1.0 / len(predictions) for name in predictions.keys()}
        else:
            weights = self.weights
        
        # Find minimum length
        min_len = min(len(pred) for pred in predictions.values())
        
        # Calculate weighted average
        ensemble_pred = np.zeros(min_len)
        for model_name, pred in predictions.items():
            ensemble_pred += weights[model_name] * pred[:min_len]
        
        return ensemble_pred
    
    def _stacking(self, predictions: Dict[str, np.ndarray]) -> np.ndarray:
        """
        Combine predictions using stacking with meta model.
        
        Args:
            predictions: Dictionary of model predictions
            
        Returns:
            Stacked predictions
        """
        if self.meta_model is None:
            logger.warning("Meta model not trained, falling back to weighted average")
            return self._weighted_average(predictions)
        
        # Prepare meta features
        X_meta = pd.DataFrame(predictions)
        
        # Predict with meta model
        ensemble_pred = self.meta_model.predict(X_meta)
        
        return ensemble_pred
    
    def _voting(self, predictions: Dict[str, np.ndarray]) -> np.ndarray:
        """
        Combine predictions using voting (simple average).
        
        Args:
            predictions: Dictionary of model predictions
            
        Returns:
            Voting predictions
        """
        # Find minimum length
        min_len = min(len(pred) for pred in predictions.values())
        
        # Calculate simple average
        ensemble_pred = np.zeros(min_len)
        for pred in predictions.values():
            ensemble_pred += pred[:min_len]
        
        ensemble_pred /= len(predictions)
        
        return ensemble_pred
    
    def evaluate(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        date_col: str = 'date',
        feature_cols: Optional[List[str]] = None,
        test_size: float = 0.2
    ) -> Dict[str, float]:
        """
        Evaluate ensemble model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            date_col: Date column name
            feature_cols: Feature column names
            test_size: Proportion of data for testing
            
        Returns:
            Dictionary with evaluation metrics
        """
        logger.info("Evaluating ensemble model...")
        
        # Make predictions
        predictions = self.predict(df, target_col, date_col, feature_cols)
        
        # Get true values
        split_idx = int(len(df) * (1 - test_size))
        y_true = df[target_col].values[split_idx:split_idx + len(predictions)]
        
        # Calculate metrics
        metrics = self._calculate_metrics(y_true, predictions)
        
        logger.info(f"Evaluation metrics: {metrics}")
        return metrics
    
    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """
        Calculate evaluation metrics.
        
        Args:
            y_true: True values
            y_pred: Predicted values
            
        Returns:
            Dictionary with metrics
        """
        # Remove NaN values
        mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
        y_true = y_true[mask]
        y_pred = y_pred[mask]
        
        # MAE
        mae = mean_absolute_error(y_true, y_pred)
        
        # RMSE
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        
        # MAPE
        mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100
        
        # R²
        r2 = r2_score(y_true, y_pred)
        
        return {
            'mae': mae,
            'rmse': rmse,
            'mape': mape,
            'r2': r2
        }
    
    def save_model(self, filename: str = 'ensemble_model.pkl'):
        """
        Save the ensemble model to disk.
        
        Args:
            filename: Name of the file to save
        """
        if not self.base_models:
            raise ValueError("No base models available. Call fit() first.")
        
        logger.info(f"Saving ensemble model to {filename}...")
        
        model_data = {
            'ensemble_method': self.ensemble_method,
            'weights': self.weights,
            'meta_model': self.meta_model,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'models': self.models
        }
        
        joblib.dump(model_data, self.models_path / filename)
        
        # Save base models
        for model_name, model in self.base_models.items():
            model.save_model(f'{model_name}_for_ensemble.pkl')
        
        logger.info("Ensemble model saved successfully")
    
    def load_model(self, filename: str = 'ensemble_model.pkl'):
        """
        Load an ensemble model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading ensemble model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.ensemble_method = model_data['ensemble_method']
        self.weights = model_data['weights']
        self.meta_model = model_data['meta_model']
        self.feature_columns = model_data['feature_columns']
        self.target_column = model_data['target_column']
        self.models = model_data['models']
        
        # Load base models
        self.initialize_models()
        for model_name in self.models:
            if model_name in self.base_models:
                try:
                    self.base_models[model_name].load_model(f'{model_name}_for_ensemble.pkl')
                except Exception as e:
                    logger.warning(f"Could not load {model_name}: {e}")
        
        logger.info("Ensemble model loaded successfully")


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
    
    # Create and fit ensemble model
    model = EnsembleModel(str(base_path), ensemble_method='weighted_average')
    model.fit(df, target_col='demand', tune_weights=True)
    
    # Evaluate model
    metrics = model.evaluate(df)
    print(f"\nEvaluation Metrics:")
    print(metrics)
    
    # Save model
    model.save_model()
