"""
XGBoost Forecasting Model
XGBoost implementation for time series forecasting with feature importance and hyperparameter tuning.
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
    import xgboost as xgb
    from sklearn.model_selection import TimeSeriesSplit, GridSearchCV, RandomizedSearchCV
    from sklearn.preprocessing import StandardScaler
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    logging.warning("XGBoost library not installed. Install with: pip install xgboost scikit-learn")

logger = logging.getLogger(__name__)


class XGBoostModel:
    """
    XGBoost forecasting model for time series demand prediction.
    
    Features:
    - Feature importance analysis
    - Hyperparameter tuning
    - Cross-validation with time series split
    - Gradient boosting
    - Handle missing values
    """
    
    def __init__(
        self,
        base_path: str = None,
        n_estimators: int = 100,
        max_depth: int = 6,
        learning_rate: float = 0.1,
        objective: str = 'reg:squarederror'
    ):
        """
        Initialize XGBoostModel.
        
        Args:
            base_path: Base directory path for the project
            n_estimators: Number of boosting rounds
            max_depth: Maximum tree depth
            learning_rate: Learning rate
            objective: Learning objective
        """
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost library is required. Install with: pip install xgboost scikit-learn")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.objective = objective
        
        self.model = None
        self.scaler = None
        self.feature_columns = None
        self.target_column = None
        self.best_params = None
        
        logger.info("XGBoostModel initialized")
    
    def prepare_data(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        lag_features: bool = True,
        rolling_features: bool = True,
        scale_features: bool = True
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Prepare data for XGBoost model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            lag_features: Whether to create lag features
            rolling_features: Whether to create rolling window features
            scale_features: Whether to scale features
            
        Returns:
            Tuple of (features DataFrame, target Series)
        """
        logger.info("Preparing data for XGBoost model...")
        
        # Ensure date column is datetime if exists
        if 'date' in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df['date']):
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
        
        # Select features
        if feature_cols is None:
            # Use all numeric columns except target
            feature_cols = [col for col in df.columns 
                          if col != target_col and pd.api.types.is_numeric_dtype(df[col])]
        
        # Create lag features if requested
        if lag_features and target_col in df.columns:
            for lag in [1, 7, 14, 30]:
                df[f'{target_col}_lag_{lag}'] = df[target_col].shift(lag)
                feature_cols.append(f'{target_col}_lag_{lag}')
        
        # Create rolling features if requested
        if rolling_features and target_col in df.columns:
            for window in [7, 14, 30]:
                df[f'{target_col}_rolling_mean_{window}'] = df[target_col].rolling(window=window).mean()
                df[f'{target_col}_rolling_std_{window}'] = df[target_col].rolling(window=window).std()
                feature_cols.extend([f'{target_col}_rolling_mean_{window}', f'{target_col}_rolling_std_{window}'])
        
        # Remove rows with NaN
        df_clean = df[feature_cols + [target_col]].dropna()
        
        # Extract features and target
        X = df_clean[feature_cols]
        y = df_clean[target_col]
        
        # Scale features if requested
        if scale_features:
            self.scaler = StandardScaler()
            X_scaled = self.scaler.fit_transform(X)
            X = pd.DataFrame(X_scaled, columns=X.columns, index=X.index)
        
        self.feature_columns = feature_cols
        self.target_column = target_col
        
        logger.info(f"Data prepared: {len(X)} samples, {len(feature_cols)} features")
        return X, y
    
    def fit(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        tune_hyperparameters: bool = False,
        cv_folds: int = 5,
        random_state: int = 42
    ) -> 'XGBoostModel':
        """
        Fit the XGBoost model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            tune_hyperparameters: Whether to perform hyperparameter tuning
            cv_folds: Number of cross-validation folds
            random_state: Random state for reproducibility
            
        Returns:
            Self
        """
        logger.info("Fitting XGBoost model...")
        
        # Prepare data
        X, y = self.prepare_data(df, target_col, feature_cols)
        
        if tune_hyperparameters:
            logger.info("Performing hyperparameter tuning...")
            self.model = self._tune_hyperparameters(X, y, cv_folds, random_state)
        else:
            # Initialize model with default parameters
            self.model = xgb.XGBRegressor(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                learning_rate=self.learning_rate,
                objective=self.objective,
                random_state=random_state,
                n_jobs=-1
            )
            
            # Fit model
            self.model.fit(X, y)
        
        logger.info("XGBoost model fitted successfully")
        return self
    
    def _tune_hyperparameters(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        cv_folds: int,
        random_state: int
    ) -> xgb.XGBRegressor:
        """
        Perform hyperparameter tuning using randomized search.
        
        Args:
            X: Feature DataFrame
            y: Target Series
            cv_folds: Number of CV folds
            random_state: Random state
            
        Returns:
            Best model from tuning
        """
        # Define parameter grid
        param_grid = {
            'n_estimators': [50, 100, 200, 300],
            'max_depth': [3, 5, 7, 9],
            'learning_rate': [0.01, 0.05, 0.1, 0.2],
            'subsample': [0.6, 0.8, 1.0],
            'colsample_bytree': [0.6, 0.8, 1.0],
            'min_child_weight': [1, 3, 5]
        }
        
        # Time series cross-validation
        tscv = TimeSeriesSplit(n_splits=cv_folds)
        
        # Randomized search
        model = xgb.XGBRegressor(
            objective=self.objective,
            random_state=random_state,
            n_jobs=-1
        )
        
        random_search = RandomizedSearchCV(
            model,
            param_distributions=param_grid,
            n_iter=50,
            cv=tscv,
            scoring='neg_mean_absolute_error',
            n_jobs=-1,
            random_state=random_state,
            verbose=1
        )
        
        random_search.fit(X, y)
        
        self.best_params = random_search.best_params_
        logger.info(f"Best parameters: {self.best_params}")
        
        return random_search.best_estimator_
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Make predictions using the fitted model.
        
        Args:
            X: Feature DataFrame
            
        Returns:
            Array of predictions
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info("Making predictions...")
        
        # Scale features if scaler exists
        if self.scaler is not None:
            X_scaled = self.scaler.transform(X)
            X = pd.DataFrame(X_scaled, columns=X.columns, index=X.index)
        
        # Make predictions
        predictions = self.model.predict(X)
        
        logger.info("Predictions generated successfully")
        return predictions
    
    def evaluate(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        test_size: float = 0.2
    ) -> Dict[str, float]:
        """
        Evaluate model using train-test split.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            test_size: Proportion of data to use for testing
            
        Returns:
            Dictionary with evaluation metrics
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info("Evaluating XGBoost model...")
        
        # Prepare data
        X, y = self.prepare_data(df, target_col, feature_cols)
        
        # Split data
        split_idx = int(len(X) * (1 - test_size))
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        # Fit on training data
        temp_model = xgb.XGBRegressor(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            objective=self.objective,
            random_state=42
        )
        temp_model.fit(X_train, y_train)
        
        # Predict on test data
        y_pred = temp_model.predict(X_test)
        
        # Calculate metrics
        metrics = self._calculate_metrics(y_test.values, y_pred)
        
        logger.info(f"Evaluation metrics: {metrics}")
        return metrics
    
    def cross_validate(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        cv_folds: int = 5
    ) -> Dict[str, float]:
        """
        Perform time series cross-validation.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            cv_folds: Number of CV folds
            
        Returns:
            Dictionary with cross-validation metrics
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info("Performing cross-validation...")
        
        # Prepare data
        X, y = self.prepare_data(df, target_col, feature_cols)
        
        # Time series cross-validation
        tscv = TimeSeriesSplit(n_splits=cv_folds)
        
        cv_scores = {
            'mae': [],
            'rmse': [],
            'mape': [],
            'r2': []
        }
        
        for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
            X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
            
            # Fit model
            temp_model = xgb.XGBRegressor(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                learning_rate=self.learning_rate,
                objective=self.objective,
                random_state=42
            )
            temp_model.fit(X_train, y_train)
            
            # Predict
            y_pred = temp_model.predict(X_test)
            
            # Calculate metrics
            metrics = self._calculate_metrics(y_test.values, y_pred)
            
            for key in cv_scores:
                cv_scores[key].append(metrics[key])
        
        # Calculate mean metrics
        cv_metrics = {key: np.mean(values) for key, values in cv_scores.items()}
        
        logger.info(f"Cross-validation metrics: {cv_metrics}")
        return cv_metrics
    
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
    
    def get_feature_importance(self) -> pd.DataFrame:
        """
        Get feature importance from the model.
        
        Returns:
            DataFrame with feature importance scores
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        importance = self.model.feature_importances_
        
        importance_df = pd.DataFrame({
            'feature': self.feature_columns,
            'importance': importance
        }).sort_values('importance', ascending=False)
        
        return importance_df
    
    def save_model(self, filename: str = 'xgboost_model.pkl'):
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
            'scaler': self.scaler,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'best_params': self.best_params,
            'n_estimators': self.n_estimators,
            'max_depth': self.max_depth,
            'learning_rate': self.learning_rate,
            'objective': self.objective
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'xgboost_model.pkl'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.feature_columns = model_data['feature_columns']
        self.target_column = model_data['target_column']
        self.best_params = model_data['best_params']
        self.n_estimators = model_data['n_estimators']
        self.max_depth = model_data['max_depth']
        self.learning_rate = model_data['learning_rate']
        self.objective = model_data['objective']
        
        logger.info("Model loaded successfully")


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
    model = XGBoostModel(str(base_path))
    model.fit(df, target_col='demand', tune_hyperparameters=True)
    
    # Get feature importance
    importance = model.get_feature_importance()
    print(f"\nFeature Importance:")
    print(importance.head(10))
    
    # Evaluate model
    metrics = model.evaluate(df)
    print(f"\nEvaluation Metrics:")
    print(metrics)
    
    # Cross-validation
    cv_metrics = model.cross_validate(df)
    print(f"\nCross-Validation Metrics:")
    print(cv_metrics)
    
    # Save model
    model.save_model()
