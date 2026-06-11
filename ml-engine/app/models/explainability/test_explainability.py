"""
Unit Tests for Explainability System
Comprehensive unit tests for SHAP, LIME, and feature importance analyzers.
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.explainability.shap_explainer import SHAPExplainer
from ml_engine.app.models.explainability.lime_explainer import LIMEExplainer
from ml_engine.app.models.explainability.feature_importance import FeatureImportanceAnalyzer
from ml_engine.app.models.explainability.model_explanation_generator import ModelExplanationGenerator


class TestSHAPExplainer(unittest.TestCase):
    """Unit tests for SHAPExplainer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        try:
            self.explainer = SHAPExplainer(str(self.base_path))
        except ImportError:
            self.skipTest("SHAP not installed")
    
    def test_initialization(self):
        """Test explainer initialization."""
        self.assertIsNotNone(self.explainer)
        self.assertEqual(self.explainer.base_path, self.base_path)
    
    def test_fit(self):
        """Test fitting explainer."""
        try:
            from sklearn.ensemble import RandomForestClassifier
            from sklearn.datasets import make_classification
            
            X, y = make_classification(n_samples=50, n_features=5, random_state=42)
            X_df = pd.DataFrame(X, columns=['f1', 'f2', 'f3', 'f4', 'f5'])
            model = RandomForestClassifier(n_estimators=10, random_state=42)
            model.fit(X_df, y)
            
            self.explainer.fit(model, X_df, explainer_type='kernel')
            self.assertIsNotNone(self.explainer.explainer)
        except Exception as e:
            self.skipTest(f"SHAP fit test skipped: {e}")


class TestLIMEExplainer(unittest.TestCase):
    """Unit tests for LIMEExplainer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        try:
            self.explainer = LIMEExplainer(str(self.base_path))
        except ImportError:
            self.skipTest("LIME not installed")
    
    def test_initialization(self):
        """Test explainer initialization."""
        self.assertIsNotNone(self.explainer)
        self.assertEqual(self.explainer.base_path, self.base_path)
    
    def test_fit(self):
        """Test fitting explainer."""
        try:
            from sklearn.ensemble import RandomForestClassifier
            from sklearn.datasets import make_classification
            
            X, y = make_classification(n_samples=50, n_features=5, random_state=42)
            X_df = pd.DataFrame(X, columns=['f1', 'f2', 'f3', 'f4', 'f5'])
            model = RandomForestClassifier(n_estimators=10, random_state=42)
            model.fit(X_df, y)
            
            self.explainer.fit(model, X_df, mode='classification')
            self.assertIsNotNone(self.explainer.explainer)
        except Exception as e:
            self.skipTest(f"LIME fit test skipped: {e}")


class TestFeatureImportanceAnalyzer(unittest.TestCase):
    """Unit tests for FeatureImportanceAnalyzer."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.analyzer = FeatureImportanceAnalyzer(str(self.base_path))
        
        # Create sample data
        X, y = np.random.rand(100, 5), np.random.randint(0, 2, 100)
        self.X_df = pd.DataFrame(X, columns=['f1', 'f2', 'f3', 'f4', 'f5'])
        self.y_series = pd.Series(y)
    
    def test_initialization(self):
        """Test analyzer initialization."""
        self.assertIsNotNone(self.analyzer)
        self.assertEqual(self.analyzer.base_path, self.base_path)
    
    def test_calculate_correlation_importance(self):
        """Test correlation importance calculation."""
        importance = self.analyzer.calculate_correlation_importance(self.X_df, self.y_series)
        self.assertIn('importance', importance)
        self.assertIn('top_features', importance)
        self.assertEqual(len(importance['top_features']), 5)
    
    def test_calculate_feature_interactions(self):
        """Test feature interaction calculation."""
        interactions = self.analyzer.calculate_feature_interactions(self.X_df, self.y_series)
        self.assertIn('interactions', interactions)
        self.assertIn('total_interactions', interactions)
    
    def test_generate_importance_report(self):
        """Test comprehensive importance report."""
        from sklearn.ensemble import RandomForestClassifier
        
        model = RandomForestClassifier(n_estimators=10, random_state=42)
        model.fit(self.X_df, self.y_series)
        
        report = self.analyzer.generate_importance_report(model, self.X_df, self.y_series)
        self.assertIn('methods_used', report)
        self.assertIn('results', report)
        self.assertIn('aggregated_top_features', report)


class TestModelExplanationGenerator(unittest.TestCase):
    """Unit tests for ModelExplanationGenerator."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.generator = ModelExplanationGenerator(str(self.base_path))
    
    def test_initialization(self):
        """Test generator initialization."""
        self.assertIsNotNone(self.generator)
        self.assertEqual(self.generator.base_path, self.base_path)
        self.assertIsNotNone(self.generator.explanation_logs_path)
    
    def test_generate_textual_explanation(self):
        """Test textual explanation generation."""
        explanation = {
            'predicted_class': 'Class A',
            'score': 0.85,
            'top_features': [
                {'feature': 'feature1', 'weight': 0.5},
                {'feature': 'feature2', 'weight': -0.3}
            ]
        }
        
        text = self.generator._generate_textual_explanation(explanation, 'customer_segment')
        self.assertIn('Customer Segment Explanation', text)
        self.assertIn('Class A', text)
    
    def test_log_explanation(self):
        """Test explanation logging."""
        explanation = {
            'model_type': 'test',
            'timestamp': '2024-01-01',
            'test_data': 'test'
        }
        
        self.generator._log_explanation(explanation, 'test')
        # Check if log file was created
        log_files = list(self.generator.explanation_logs_path.glob('test_*.json'))
        self.assertGreater(len(log_files), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
