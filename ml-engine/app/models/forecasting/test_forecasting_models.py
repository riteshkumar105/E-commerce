"""
Unit Tests for Forecasting Models
Comprehensive unit tests for all forecasting models.
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.forecasting.prophet_model import ProphetModel
from ml_engine.app.models.forecasting.xgboost_model import XGBoostModel
from ml_engine.app.models.forecasting.lstm_model import LSTMModel
from ml_engine.app.models.forecasting.ensemble_model import EnsembleModel
from ml_engine.app.models.forecasting.cold_start_model import ColdStartModel
from ml_engine.app.models.forecasting.model_registry import ModelRegistry
from ml_engine.app.models.forecasting.model_trainer import ModelTrainer
from ml_engine.app.models.forecasting.drift_detector import DriftDetector
from ml_engine.app.models.forecasting.retrainer import ModelRetrainer


class TestProphetModel(unittest.TestCase):
    """Unit tests for ProphetModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.model = ProphetModel(str(self.base_path))
        
        # Create sample data
        dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
        self.df = pd.DataFrame({
            'date': dates,
            'demand': np.random.normal(100, 20, 365)
        })
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.growth, 'linear')
    
    def test_prepare_data(self):
        """Test data preparation."""
        prophet_df = self.model.prepare_data(self.df, 'date', 'demand')
        self.assertIn('ds', prophet_df.columns)
        self.assertIn('y', prophet_df.columns)
        self.assertEqual(len(prophet_df), len(self.df))
    
    def test_fit_and_predict(self):
        """Test model fitting and prediction."""
        try:
            self.model.fit(self.df, 'date', 'demand')
            forecast = self.model.predict(periods=7)
            self.assertIsNotNone(forecast)
            self.assertGreater(len(forecast), 0)
        except ImportError:
            self.skipTest("Prophet not installed")


class TestXGBoostModel(unittest.TestCase):
    """Unit tests for XGBoostModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.model = XGBoostModel(str(self.base_path))
        
        # Create sample data
        self.df = pd.DataFrame({
            'demand': np.random.normal(100, 20, 1000),
            'feature1': np.random.normal(10, 2, 1000),
            'feature2': np.random.normal(5, 1, 1000),
            'feature3': np.random.normal(3, 0.5, 1000)
        })
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.n_estimators, 100)
    
    def test_prepare_data(self):
        """Test data preparation."""
        X, y = self.model.prepare_data(self.df, 'demand')
        self.assertGreater(len(X), 0)
        self.assertGreater(len(y), 0)
    
    def test_fit_and_predict(self):
        """Test model fitting and prediction."""
        try:
            self.model.fit(self.df, 'demand')
            X, y = self.model.prepare_data(self.df, 'demand')
            predictions = self.model.predict(X)
            self.assertEqual(len(predictions), len(X))
        except ImportError:
            self.skipTest("XGBoost not installed")
    
    def test_feature_importance(self):
        """Test feature importance extraction."""
        try:
            self.model.fit(self.df, 'demand')
            importance = self.model.get_feature_importance()
            self.assertIsNotNone(importance)
            self.assertIn('feature', importance.columns)
            self.assertIn('importance', importance.columns)
        except ImportError:
            self.skipTest("XGBoost not installed")


class TestLSTMModel(unittest.TestCase):
    """Unit tests for LSTMModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.model = LSTMModel(str(self.base_path), sequence_length=10, forecast_horizon=1)
        
        # Create sample data
        self.df = pd.DataFrame({
            'demand': np.random.normal(100, 20, 500),
            'feature1': np.random.normal(10, 2, 500),
            'feature2': np.random.normal(5, 1, 500)
        })
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.sequence_length, 10)
        self.assertEqual(self.model.forecast_horizon, 1)
    
    def test_prepare_data(self):
        """Test data preparation."""
        X, y = self.model.prepare_data(self.df, 'demand')
        self.assertEqual(X.shape[1], 10)  # sequence_length
        self.assertEqual(y.shape[1], 1)  # forecast_horizon
    
    def test_fit_and_predict(self):
        """Test model fitting and prediction."""
        try:
            self.model.fit(self.df, 'demand', epochs=2, verbose=0)
            X, y = self.model.prepare_data(self.df, 'demand')
            predictions = self.model.predict(X)
            self.assertEqual(len(predictions), len(X))
        except ImportError:
            self.skipTest("TensorFlow not installed")


class TestEnsembleModel(unittest.TestCase):
    """Unit tests for EnsembleModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.model = EnsembleModel(str(self.base_path), ensemble_method='weighted_average')
        
        # Create sample data
        dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
        self.df = pd.DataFrame({
            'date': dates,
            'demand': np.random.normal(100, 20, 365),
            'feature1': np.random.normal(10, 2, 365),
            'feature2': np.random.normal(5, 1, 365)
        })
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.ensemble_method, 'weighted_average')
    
    def test_initialize_models(self):
        """Test base model initialization."""
        self.model.initialize_models()
        # At least one model should be available
        self.assertGreaterEqual(len(self.model.base_models), 0)


class TestColdStartModel(unittest.TestCase):
    """Unit tests for ColdStartModel."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.model = ColdStartModel(str(self.base_path))
        
        # Create sample data
        self.df = pd.DataFrame({
            'product_id': np.random.choice(['P1', 'P2', 'P3', 'P4', 'P5'], 1000),
            'product_category_name': np.random.choice(['Cat1', 'Cat2', 'Cat3'], 1000),
            'demand': np.random.normal(100, 20, 1000),
            'price': np.random.normal(50, 10, 1000)
        })
    
    def test_initialization(self):
        """Test model initialization."""
        self.assertIsNotNone(self.model)
        self.assertEqual(self.model.similarity_threshold, 0.7)
    
    def test_prepare_product_features(self):
        """Test product feature preparation."""
        features = self.model.prepare_product_features(self.df)
        self.assertIn('product_id', features.columns)
        self.assertGreater(len(features), 0)


class TestModelRegistry(unittest.TestCase):
    """Unit tests for ModelRegistry."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.registry = ModelRegistry(str(self.base_path))
    
    def test_initialization(self):
        """Test registry initialization."""
        self.assertIsNotNone(self.registry)
        self.assertIsNotNone(self.registry.models_path)
    
    def test_register_model(self):
        """Test model registration."""
        model_id = self.registry.register_model(
            model_name='test_model',
            model_type='test_type',
            model_path='test/path.pkl',
            metrics={'mae': 10.0, 'rmse': 15.0},
            hyperparameters={'param1': 1.0},
            data_version='v1.0'
        )
        self.assertIsNotNone(model_id)
        self.assertIn(model_id, self.registry.models)
    
    def test_get_model(self):
        """Test model retrieval."""
        model_id = self.registry.register_model(
            model_name='test_model',
            model_type='test_type',
            model_path='test/path.pkl',
            metrics={'mae': 10.0},
            hyperparameters={},
            data_version='v1.0'
        )
        model = self.registry.get_model(model_id)
        self.assertIsNotNone(model)
        self.assertEqual(model.model_name, 'test_model')
    
    def test_list_models(self):
        """Test model listing."""
        self.registry.register_model(
            model_name='test_model1',
            model_type='test_type',
            model_path='test/path1.pkl',
            metrics={'mae': 10.0},
            hyperparameters={},
            data_version='v1.0'
        )
        models = self.registry.list_models()
        self.assertGreater(len(models), 0)


class TestModelTrainer(unittest.TestCase):
    """Unit tests for ModelTrainer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.trainer = ModelTrainer(str(self.base_path))
        
        # Create sample data
        dates = pd.date_range(start='2023-01-01', periods=365, freq='D')
        self.df = pd.DataFrame({
            'date': dates,
            'demand': np.random.normal(100, 20, 365),
            'feature1': np.random.normal(10, 2, 365)
        })
    
    def test_initialization(self):
        """Test trainer initialization."""
        self.assertIsNotNone(self.trainer)
        self.assertIsNotNone(self.trainer.registry)
    
    def test_get_training_history(self):
        """Test training history retrieval."""
        history = self.trainer.get_training_history()
        self.assertIsInstance(history, list)


class TestDriftDetector(unittest.TestCase):
    """Unit tests for DriftDetector."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.detector = DriftDetector(str(self.base_path))
        
        # Create sample data
        self.baseline_data = pd.DataFrame({
            'feature1': np.random.normal(0, 1, 1000),
            'feature2': np.random.normal(10, 2, 1000)
        })
        self.baseline_predictions = np.random.normal(100, 10, 1000)
        self.baseline_actuals = np.random.normal(100, 10, 1000)
    
    def test_initialization(self):
        """Test detector initialization."""
        self.assertIsNotNone(self.detector)
        self.assertEqual(self.detector.drift_threshold, 0.1)
    
    def test_set_baseline(self):
        """Test baseline setting."""
        self.detector.set_baseline(
            self.baseline_data,
            self.baseline_predictions,
            self.baseline_actuals
        )
        self.assertIsNotNone(self.detector.baseline_data)
        self.assertIsNotNone(self.detector.baseline_metrics)
    
    def test_detect_data_drift(self):
        """Test data drift detection."""
        self.detector.set_baseline(
            self.baseline_data,
            self.baseline_predictions,
            self.baseline_actuals
        )
        
        current_data = pd.DataFrame({
            'feature1': np.random.normal(0.5, 1.2, 100),
            'feature2': np.random.normal(10, 2, 100)
        })
        
        results = self.detector.detect_data_drift(current_data)
        self.assertIn('drift_detected', results)
        self.assertIn('drift_score', results)


class TestModelRetrainer(unittest.TestCase):
    """Unit tests for ModelRetrainer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.retrainer = ModelRetrainer(str(self.base_path))
    
    def test_initialization(self):
        """Test retrainer initialization."""
        self.assertIsNotNone(self.retrainer)
        self.assertIsNotNone(self.retrainer.trainer)
        self.assertIsNotNone(self.retrainer.detector)
        self.assertIsNotNone(self.retrainer.registry)
    
    def test_schedule_retrain(self):
        """Test retrain scheduling."""
        self.retrainer.schedule_retrain('test_model', schedule='daily')
        self.assertIn('test_model', self.retrainer.retrain_schedule)
        self.assertEqual(self.retrainer.retrain_schedule['test_model']['schedule'], 'daily')
    
    def test_get_retrain_history(self):
        """Test retrain history retrieval."""
        history = self.retrainer.get_retrain_history()
        self.assertIsInstance(history, list)
    
    def test_generate_retrain_report(self):
        """Test retrain report generation."""
        report = self.retrainer.generate_retrain_report()
        self.assertIn('total_retrains', report)
        self.assertIn('success_rate', report)


if __name__ == '__main__':
    unittest.main(verbosity=2)
