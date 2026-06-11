"""
LSTM Forecasting Model
LSTM implementation for time series forecasting with multi-step forecasting and early stopping.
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
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras.models import Sequential, Model
    from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
    from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
    from tensorflow.keras.optimizers import Adam
    from sklearn.preprocessing import MinMaxScaler, StandardScaler
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    logging.warning("TensorFlow library not installed. Install with: pip install tensorflow")

logger = logging.getLogger(__name__)


class LSTMModel:
    """
    LSTM forecasting model for time series demand prediction.
    
    Features:
    - Multi-step forecasting
    - Early stopping
    - GPU compatible
    - Sequence modeling
    - Dropout for regularization
    """
    
    def __init__(
        self,
        base_path: str = None,
        sequence_length: int = 30,
        forecast_horizon: int = 7,
        lstm_units: List[int] = [64, 32],
        dropout_rate: float = 0.2,
        learning_rate: float = 0.001,
        use_gpu: bool = True
    ):
        """
        Initialize LSTMModel.
        
        Args:
            base_path: Base directory path for the project
            sequence_length: Length of input sequences
            forecast_horizon: Number of steps to forecast
            lstm_units: List of LSTM units per layer
            dropout_rate: Dropout rate for regularization
            learning_rate: Learning rate for optimizer
            use_gpu: Whether to use GPU if available
        """
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow library is required. Install with: pip install tensorflow")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.sequence_length = sequence_length
        self.forecast_horizon = forecast_horizon
        self.lstm_units = lstm_units
        self.dropout_rate = dropout_rate
        self.learning_rate = learning_rate
        self.use_gpu = use_gpu
        
        # Configure GPU
        if use_gpu:
            self._configure_gpu()
        
        self.model = None
        self.scaler = None
        self.feature_columns = None
        self.target_column = None
        
        logger.info("LSTMModel initialized")
    
    def _configure_gpu(self):
        """Configure GPU settings."""
        try:
            gpus = tf.config.list_physical_devices('GPU')
            if gpus:
                for gpu in gpus:
                    tf.config.experimental.set_memory_growth(gpu, True)
                logger.info(f"GPU configured: {len(gpus)} device(s)")
            else:
                logger.info("No GPU found, using CPU")
        except Exception as e:
            logger.warning(f"GPU configuration failed: {e}")
    
    def prepare_data(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        scale_features: bool = True
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare data for LSTM model with sequences.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            scale_features: Whether to scale features
            
        Returns:
            Tuple of (X sequences, y sequences)
        """
        logger.info("Preparing data for LSTM model...")
        
        # Select features
        if feature_cols is None:
            feature_cols = [col for col in df.columns 
                          if col != target_col and pd.api.types.is_numeric_dtype(df[col])]
        
        # Extract features and target
        data = df[feature_cols + [target_col]].copy()
        data = data.fillna(0)
        
        # Scale features
        if scale_features:
            self.scaler = MinMaxScaler()
            data_scaled = self.scaler.fit_transform(data)
            data = pd.DataFrame(data_scaled, columns=data.columns, index=data.index)
        
        # Create sequences
        X, y = self._create_sequences(data, target_col, feature_cols)
        
        self.feature_columns = feature_cols
        self.target_column = target_col
        
        logger.info(f"Data prepared: {len(X)} sequences, shape: {X.shape}")
        return X, y
    
    def _create_sequences(
        self,
        data: pd.DataFrame,
        target_col: str,
        feature_cols: List[str]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create sequences for LSTM training.
        
        Args:
            data: Scaled DataFrame
            target_col: Target column name
            feature_cols: Feature column names
            
        Returns:
            Tuple of (X sequences, y sequences)
        """
        X, y = [], []
        
        target_idx = data.columns.get_loc(target_col)
        
        for i in range(len(data) - self.sequence_length - self.forecast_horizon + 1):
            # Input sequence
            X.append(data.iloc[i:i + self.sequence_length].values)
            
            # Output sequence (multi-step)
            y.append(data.iloc[i + self.sequence_length:i + self.sequence_length + self.forecast_horizon, target_idx].values)
        
        return np.array(X), np.array(y)
    
    def build_model(self, input_shape: Tuple[int, int]) -> Model:
        """
        Build LSTM model architecture.
        
        Args:
            input_shape: Shape of input data (sequence_length, n_features)
            
        Returns:
            Compiled Keras model
        """
        logger.info("Building LSTM model...")
        
        model = Sequential()
        
        # First LSTM layer
        model.add(LSTM(
            self.lstm_units[0],
            return_sequences=True if len(self.lstm_units) > 1 else False,
            input_shape=input_shape
        ))
        model.add(Dropout(self.dropout_rate))
        
        # Additional LSTM layers
        for i, units in enumerate(self.lstm_units[1:], 1):
            return_sequences = i < len(self.lstm_units) - 1
            model.add(LSTM(units, return_sequences=return_sequences))
            model.add(Dropout(self.dropout_rate))
        
        # Output layer
        model.add(Dense(self.forecast_horizon))
        
        # Compile model
        optimizer = Adam(learning_rate=self.learning_rate)
        model.compile(
            optimizer=optimizer,
            loss='mse',
            metrics=['mae']
        )
        
        logger.info(f"Model built with {model.count_params()} parameters")
        return model
    
    def fit(
        self,
        df: pd.DataFrame,
        target_col: str = 'demand',
        feature_cols: Optional[List[str]] = None,
        epochs: int = 100,
        batch_size: int = 32,
        validation_split: float = 0.2,
        early_stopping_patience: int = 10,
        verbose: int = 1
    ) -> 'LSTMModel':
        """
        Fit the LSTM model.
        
        Args:
            df: Input DataFrame
            target_col: Target column name
            feature_cols: List of feature columns to use
            epochs: Number of training epochs
            batch_size: Batch size for training
            validation_split: Proportion of data for validation
            early_stopping_patience: Patience for early stopping
            verbose: Verbosity level
            
        Returns:
            Self
        """
        logger.info("Fitting LSTM model...")
        
        # Prepare data
        X, y = self.prepare_data(df, target_col, feature_cols)
        
        # Build model
        self.model = self.build_model((X.shape[1], X.shape[2]))
        
        # Callbacks
        callbacks = [
            EarlyStopping(
                monitor='val_loss',
                patience=early_stopping_patience,
                restore_best_weights=True,
                verbose=1
            ),
            ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6,
                verbose=1
            )
        ]
        
        # Fit model
        history = self.model.fit(
            X, y,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=callbacks,
            verbose=verbose
        )
        
        logger.info("LSTM model fitted successfully")
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Make predictions using the fitted model.
        
        Args:
            X: Input sequences
            
        Returns:
            Array of predictions
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info("Making predictions...")
        
        # Make predictions
        predictions = self.model.predict(X, verbose=0)
        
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
        
        logger.info("Evaluating LSTM model...")
        
        # Prepare data
        X, y = self.prepare_data(df, target_col, feature_cols)
        
        # Split data
        split_idx = int(len(X) * (1 - test_size))
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Fit on training data
        temp_model = self.build_model((X_train.shape[1], X_train.shape[2]))
        
        callbacks = [
            EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
        ]
        
        temp_model.fit(
            X_train, y_train,
            epochs=50,
            batch_size=32,
            validation_split=0.2,
            callbacks=callbacks,
            verbose=0
        )
        
        # Predict on test data
        y_pred = temp_model.predict(X_test, verbose=0)
        
        # Calculate metrics
        metrics = self._calculate_metrics(y_test, y_pred)
        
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
        # Flatten arrays
        y_true = y_true.flatten()
        y_pred = y_pred.flatten()
        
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
    
    def save_model(self, filename: str = 'lstm_model'):
        """
        Save the trained model to disk.
        
        Args:
            filename: Name of the file to save (without extension)
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        logger.info(f"Saving model to {filename}...")
        
        # Save Keras model
        model_path = self.models_path / f'{filename}.h5'
        self.model.save(model_path)
        
        # Save metadata
        metadata = {
            'scaler': self.scaler,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'sequence_length': self.sequence_length,
            'forecast_horizon': self.forecast_horizon,
            'lstm_units': self.lstm_units,
            'dropout_rate': self.dropout_rate,
            'learning_rate': self.learning_rate
        }
        
        metadata_path = self.models_path / f'{filename}_metadata.pkl'
        joblib.dump(metadata, metadata_path)
        
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'lstm_model'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load (without extension)
        """
        logger.info(f"Loading model from {filename}...")
        
        # Load Keras model
        model_path = self.models_path / f'{filename}.h5'
        self.model = keras.models.load_model(model_path)
        
        # Load metadata
        metadata_path = self.models_path / f'{filename}_metadata.pkl'
        metadata = joblib.load(metadata_path)
        
        self.scaler = metadata['scaler']
        self.feature_columns = metadata['feature_columns']
        self.target_column = metadata['target_column']
        self.sequence_length = metadata['sequence_length']
        self.forecast_horizon = metadata['forecast_horizon']
        self.lstm_units = metadata['lstm_units']
        self.dropout_rate = metadata['dropout_rate']
        self.learning_rate = metadata['learning_rate']
        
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
    model = LSTMModel(str(base_path), sequence_length=30, forecast_horizon=7)
    model.fit(df, target_col='demand', epochs=50, verbose=1)
    
    # Evaluate model
    metrics = model.evaluate(df)
    print(f"\nEvaluation Metrics:")
    print(metrics)
    
    # Save model
    model.save_model()
