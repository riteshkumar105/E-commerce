"""
Prophet Forecasting Model
Facebook Prophet implementation for time series forecasting with seasonality and holiday effects.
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
    from prophet import Prophet
    from prophet.diagnostics import cross_validation, performance_metrics
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logging.warning("Prophet library not installed. Install with: pip install prophet")

logger = logging.getLogger(__name__)


class ProphetModel:
    """
    Prophet forecasting model for time series demand prediction.
    
    Features:
    - Automatic seasonality detection
    - Holiday effects
    - Trend changepoints
    - Cross-validation
    - Uncertainty intervals
    """
    
    def __init__(
        self,
        base_path: str = None,
        growth: str = 'linear',
        seasonality_mode: str = 'additive',
        yearly_seasonality: bool = True,
        weekly_seasonality: bool = True,
        daily_seasonality: bool = False,
        holidays: Optional[pd.DataFrame] = None
    ):
        """
        Initialize ProphetModel.
        
        Args:
            base_path: Base directory path for the project
            growth: Type of trend ('linear' or 'logistic')
            seasonality_mode: 'additive' or 'multiplicative'
            yearly_seasonality: Whether to include yearly seasonality
            weekly_seasonality: Whether to include weekly seasonality
            daily_seasonality: Whether to include daily seasonality
            holidays: DataFrame with holiday information
        """
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet library is required. Install with: pip install prophet")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.growth = growth
        self.seasonality_mode = seasonality_mode
        self.yearly_seasonality = yearly_seasonality
        self.weekly_seasonality = weekly_seasonality
        self.daily_seasonality = daily_seasonality
        self.holidays = holidays
        
        self.model = None
        self.feature_columns = None
        self.target_column = None
        
        logger.info("ProphetModel initialized")
    
    def prepare_data(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        target_col: str = 'demand',
        product_id_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Prepare data for Prophet model.
        
        Args:
            df: Input DataFrame
            date_col: Date column name
            target_col: Target column name
            product_id_col: Product ID column name (for multi-product forecasting)
            
        Returns:
            DataFrame prepared for Prophet
        """
        logger.info("Preparing data for Prophet model...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Prophet requires columns named 'ds' and 'y'
        prophet_df = df[[date_col, target_col]].copy()
        prophet_df.columns = ['ds', 'y']
        
        # Remove null values
        prophet_df = prophet_df.dropna()
        
        # Sort by date
        prophet_df = prophet_df.sort_values('ds')
        
        self.target_column = target_col
        
        logger.info(f"Data prepared: {len(prophet_df)} rows")
        return prophet_df
    
    def fit(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        target_col: str = 'demand',
        changepoint_prior_scale: float = 0.05,
        seasonality_prior_scale: float = 10.0,
        holidays_prior_scale: float = 10.0,
        interval_width: float = 0.8
    ) -> 'ProphetModel':
        """
        Fit the Prophet model.
        
        Args:
            df: Input DataFrame
            date_col: Date column name
            target_col: Target column name
            changepoint_prior_scale: Flexibility of the trend
            seasonality_prior_scale: Strength of seasonality
            holidays_prior_scale: Strength of holiday effects
            interval_width: Width of uncertainty intervals
            
        Returns:
            Self
        """
        logger.info("Fitting Prophet model...")
        
        # Prepare data
        prophet_df = self.prepare_data(df, date_col, target_col)
        
        # Initialize Prophet model
        self.model = Prophet(
            growth=self.growth,
            seasonality_mode=self.seasonality_mode,
            yearly_seasonality=self.yearly_seasonality,
            weekly_seasonality=self.weekly_seasonality,
            daily_seasonality=self.daily_seasonality,
            holidays=self.holidays,
            changepoint_prior_scale=changepoint_prior_scale,
            seasonality_prior_scale=seasonality_prior_scale,
            holidays_prior_scale=holidays_prior_scale,
            interval_width=interval_width
        )
        
        # Fit model
        self.model.fit(prophet_df)
        
        logger.info("Prophet model fitted successfully")
        return self
    
    def predict(
        self,
        periods: int = 30,
        freq: str = 'D',
        include_history: bool = True
    ) -> pd.DataFrame:
        """
        Make predictions using the fitted model.
        
        Args:
            periods: Number of periods to forecast
            freq: Frequency of predictions ('D', 'W', 'M', etc.)
            include_history: Whether to include historical data
            
        Returns:
            DataFrame with predictions
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info(f"Making predictions for {periods} periods...")
        
        # Create future dataframe
        future = self.model.make_future_dataframe(periods=periods, freq=freq)
        
        # Make predictions
        forecast = self.model.predict(future)
        
        if not include_history:
            # Return only future predictions
            forecast = forecast[forecast['ds'] > forecast['ds'].max() - pd.Timedelta(days=periods)]
        
        logger.info("Predictions generated successfully")
        return forecast
    
    def evaluate(
        self,
        df: pd.DataFrame,
        date_col: str = 'date',
        target_col: str = 'demand',
        horizon: str = '30 days',
        initial: str = '730 days',
        period: str = '180 days'
    ) -> Dict[str, float]:
        """
        Evaluate model using cross-validation.
        
        Args:
            df: Input DataFrame
            date_col: Date column name
            target_col: Target column name
            horizon: Forecast horizon for CV
            initial: Initial training period
            period: Spacing between cutoff dates
            
        Returns:
            Dictionary with evaluation metrics
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info("Evaluating Prophet model...")
        
        # Prepare data
        prophet_df = self.prepare_data(df, date_col, target_col)
        
        # Perform cross-validation
        try:
            cv_results = cross_validation(
                self.model,
                initial=initial,
                period=period,
                horizon=horizon
            )
            
            # Calculate performance metrics
            metrics = performance_metrics(cv_results)
            
            # Extract key metrics
            eval_metrics = {
                'mae': metrics['mae'].mean(),
                'rmse': metrics['rmse'].mean(),
                'mape': metrics['mape'].mean(),
                'coverage': metrics['coverage'].mean()
            }
            
            logger.info(f"Evaluation metrics: {eval_metrics}")
            return eval_metrics
            
        except Exception as e:
            logger.warning(f"Cross-validation failed: {e}")
            # Fallback to simple evaluation
            return self._simple_evaluate(prophet_df)
    
    def _simple_evaluate(self, prophet_df: pd.DataFrame) -> Dict[str, float]:
        """
        Simple evaluation without cross-validation.
        
        Args:
            prophet_df: Prepared Prophet DataFrame
            
        Returns:
            Dictionary with evaluation metrics
        """
        # Use last 20% for testing
        split_idx = int(len(prophet_df) * 0.8)
        train = prophet_df.iloc[:split_idx]
        test = prophet_df.iloc[split_idx:]
        
        # Refit on training data
        temp_model = Prophet(
            growth=self.growth,
            seasonality_mode=self.seasonality_mode,
            yearly_seasonality=self.yearly_seasonality,
            weekly_seasonality=self.weekly_seasonality
        )
        temp_model.fit(train)
        
        # Predict on test period
        future = temp_model.make_future_dataframe(periods=len(test))
        forecast = temp_model.predict(future)
        
        # Get predictions for test period
        test_forecast = forecast.iloc[-len(test):]
        
        # Calculate metrics
        y_true = test['y'].values
        y_pred = test_forecast['yhat'].values
        
        metrics = self._calculate_metrics(y_true, y_pred)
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
        mae = np.mean(np.abs(y_true - y_pred))
        
        # RMSE
        rmse = np.sqrt(np.mean((y_true - y_pred) ** 2))
        
        # MAPE
        mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100
        
        # R²
        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
        r2 = 1 - (ss_res / (ss_tot + 1e-8))
        
        return {
            'mae': mae,
            'rmse': rmse,
            'mape': mape,
            'r2': r2
        }
    
    def save_model(self, filename: str = 'prophet_model.pkl'):
        """
        Save the trained model to disk.
        
        Args:
            filename: Name of the file to save
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info(f"Saving model to {filename}...")
        
        model_data = {
            'model': self.model,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'growth': self.growth,
            'seasonality_mode': self.seasonality_mode,
            'yearly_seasonality': self.yearly_seasonality,
            'weekly_seasonality': self.weekly_seasonality,
            'daily_seasonality': self.daily_seasonality
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'prophet_model.pkl'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.model = model_data['model']
        self.feature_columns = model_data['feature_columns']
        self.target_column = model_data['target_column']
        self.growth = model_data['growth']
        self.seasonality_mode = model_data['seasonality_mode']
        self.yearly_seasonality = model_data['yearly_seasonality']
        self.weekly_seasonality = model_data['weekly_seasonality']
        self.daily_seasonality = model_data['daily_seasonality']
        
        logger.info("Model loaded successfully")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """
        Get feature importance from the model.
        
        Returns:
            Dictionary with feature importance scores
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Prophet doesn't have traditional feature importance
        # Return component contributions instead
        importance = {
            'trend': 1.0,
            'yearly_seasonality': 1.0 if self.yearly_seasonality else 0.0,
            'weekly_seasonality': 1.0 if self.weekly_seasonality else 0.0,
            'daily_seasonality': 1.0 if self.daily_seasonality else 0.0,
            'holidays': 1.0 if self.holidays is not None else 0.0
        }
        
        return importance
    
    def get_forecast_components(self, forecast: pd.DataFrame) -> pd.DataFrame:
        """
        Extract forecast components (trend, seasonality, holidays).
        
        Args:
            forecast: Forecast DataFrame from predict()
            
        Returns:
            DataFrame with forecast components
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        components = self.model.predict_components(forecast)
        return components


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
    
    # Create and fit model
    model = ProphetModel(str(base_path))
    model.fit(df, date_col='date', target_col='demand')
    
    # Make predictions
    forecast = model.predict(periods=30)
    print(f"\nForecast for next 30 days:")
    print(forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail())
    
    # Evaluate model
    metrics = model.evaluate(df)
    print(f"\nEvaluation Metrics:")
    print(metrics)
    
    # Save model
    model.save_model()
