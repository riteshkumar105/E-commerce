"""
Unit Tests for Product Intelligence
Comprehensive unit tests for product intelligence models and engines.
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.product_intelligence.product_feature_engine import ProductFeatureEngine
from ml_engine.app.models.product_intelligence.product_ranking_engine import ProductRankingEngine
from ml_engine.app.models.product_intelligence.product_reports import ProductReportsGenerator


class TestProductFeatureEngine(unittest.TestCase):
    """Unit tests for ProductFeatureEngine."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.engine = ProductFeatureEngine(str(self.base_path))
        
        # Create sample data
        dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
        self.df = pd.DataFrame({
            'product_id': ['P1'] * 50 + ['P2'] * 50,
            'date': dates,
            'quantity': np.random.randint(1, 10, 100),
            'price': np.random.uniform(10, 100, 100),
            'customer_id': np.random.choice(['C1', 'C2', 'C3'], 100),
            'order_id': np.arange(100)
        })
    
    def test_initialization(self):
        """Test engine initialization."""
        self.assertIsNotNone(self.engine)
        self.assertEqual(self.engine.base_path, self.base_path)
    
    def test_calculate_sales_velocity(self):
        """Test sales velocity calculation."""
        velocity_df = self.engine.calculate_sales_velocity(self.df)
        self.assertIn('product_id', velocity_df.columns)
        self.assertIn('sales_velocity', velocity_df.columns)
        self.assertEqual(len(velocity_df), 2)  # 2 products
    
    def test_calculate_return_rate(self):
        """Test return rate calculation."""
        return_df = self.engine.calculate_return_rate(self.df)
        self.assertIn('product_id', return_df.columns)
        self.assertIn('return_rate', return_df.columns)
    
    def test_calculate_product_popularity(self):
        """Test product popularity calculation."""
        popularity_df = self.engine.calculate_product_popularity(self.df)
        self.assertIn('product_id', popularity_df.columns)
        self.assertIn('popularity_score', popularity_df.columns)
    
    def test_calculate_growth_rate(self):
        """Test growth rate calculation."""
        growth_df = self.engine.calculate_growth_rate(self.df)
        self.assertIn('product_id', growth_df.columns)
        self.assertIn('growth_rate', growth_df.columns)
    
    def test_calculate_revenue_contribution(self):
        """Test revenue contribution calculation."""
        revenue_df = self.engine.calculate_revenue_contribution(self.df)
        self.assertIn('product_id', revenue_df.columns)
        self.assertIn('revenue_contribution', revenue_df.columns)
    
    def test_generate_product_features(self):
        """Test complete feature generation."""
        features = self.engine.generate_product_features(self.df)
        self.assertIn('product_id', features.columns)
        self.assertIn('sales_velocity', features.columns)
        self.assertIn('return_rate', features.columns)
        self.assertIn('popularity_score', features.columns)


class TestProductRankingEngine(unittest.TestCase):
    """Unit tests for ProductRankingEngine."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.engine = ProductRankingEngine(str(self.base_path))
        
        # Create sample features
        self.features = pd.DataFrame({
            'product_id': ['P1', 'P2', 'P3', 'P4', 'P5'],
            'sales_velocity': [10, 5, 15, 2, 8],
            'return_rate': [0.05, 0.15, 0.03, 0.25, 0.08],
            'popularity_score': [0.8, 0.6, 0.9, 0.3, 0.7],
            'growth_rate': [20, -5, 15, -10, 5],
            'average_rating': [4.5, 3.5, 4.8, 3.0, 4.2],
            'total_revenue': [10000, 5000, 15000, 2000, 8000],
            'revenue_contribution': [25, 12.5, 37.5, 5, 20]
        })
    
    def test_initialization(self):
        """Test engine initialization."""
        self.assertIsNotNone(self.engine)
        self.assertEqual(self.engine.base_path, self.base_path)
    
    def test_rank_top_products(self):
        """Test top products ranking."""
        top_products = self.engine.rank_top_products(self.features, 'revenue_contribution', 3)
        self.assertEqual(len(top_products), 3)
        self.assertIn('rank', top_products.columns)
        self.assertEqual(top_products.iloc[0]['product_id'], 'P3')  # Highest revenue
    
    def test_rank_underperforming_products(self):
        """Test underperforming products ranking."""
        underperforming = self.engine.rank_underperforming_products(self.features, 'sales_velocity', 2)
        self.assertEqual(len(underperforming), 2)
        self.assertIn('rank', underperforming.columns)
    
    def test_rank_fast_moving_products(self):
        """Test fast moving products ranking."""
        fast_moving = self.engine.rank_fast_moving_products(self.features, velocity_threshold=5, top_n=3)
        self.assertGreaterEqual(len(fast_moving), 0)
    
    def test_rank_slow_moving_products(self):
        """Test slow moving products ranking."""
        slow_moving = self.engine.rank_slow_moving_products(self.features, velocity_threshold=5, top_n=3)
        self.assertGreaterEqual(len(slow_moving), 0)
    
    def test_get_product_lifecycle_stage(self):
        """Test lifecycle stage determination."""
        stage = self.engine.get_product_lifecycle_stage(self.features, 'P1')
        self.assertIn(stage, ['introduction', 'growth', 'maturity', 'decline', 'unknown'])
    
    def test_rank_by_custom_criteria(self):
        """Test custom criteria ranking."""
        custom_ranked = self.engine.rank_by_custom_criteria(
            self.features,
            {'revenue_contribution': 0.7, 'average_rating': 0.3},
            top_n=3
        )
        self.assertEqual(len(custom_ranked), 3)
        self.assertIn('custom_score', custom_ranked.columns)


class TestProductReportsGenerator(unittest.TestCase):
    """Unit tests for ProductReportsGenerator."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.base_path = Path(__file__).parent.parent.parent.parent
        self.generator = ProductReportsGenerator(str(self.base_path))
        
        # Create sample features
        self.features = pd.DataFrame({
            'product_id': ['P1', 'P2', 'P3'],
            'sales_velocity': [10, 5, 15],
            'return_rate': [0.05, 0.15, 0.03],
            'popularity_score': [0.8, 0.6, 0.9],
            'growth_rate': [20, -5, 15],
            'average_rating': [4.5, 3.5, 4.8],
            'total_revenue': [10000, 5000, 15000],
            'revenue_contribution': [33.3, 16.7, 50.0]
        })
    
    def test_initialization(self):
        """Test generator initialization."""
        self.assertIsNotNone(self.generator)
        self.assertEqual(self.generator.base_path, self.base_path)
    
    def test_generate_top_products_report(self):
        """Test top products report generation."""
        report = self.generator.generate_top_products_report(self.features, save=False)
        self.assertIn('criteria', report)
        self.assertIn('top_products', report)
        self.assertIn('summary', report)
    
    def test_generate_underperforming_products_report(self):
        """Test underperforming products report generation."""
        report = self.generator.generate_underperforming_products_report(self.features, save=False)
        self.assertIn('criteria', report)
        self.assertIn('underperforming_products', report)
        self.assertIn('summary', report)
    
    def test_generate_lifecycle_analysis_report(self):
        """Test lifecycle analysis report generation."""
        report = self.generator.generate_lifecycle_analysis_report(self.features, save=False)
        self.assertIn('lifecycle_distribution', report)
        self.assertIn('by_stage', report)
    
    def test_generate_revenue_contribution_report(self):
        """Test revenue contribution report generation."""
        report = self.generator.generate_revenue_contribution_report(self.features, save=False)
        self.assertIn('total_revenue', report)
        self.assertIn('pareto_analysis', report)
        self.assertIn('top_contributors', report)


if __name__ == '__main__':
    unittest.main(verbosity=2)
