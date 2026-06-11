"""
Product Ranking Engine
Ranks products based on various criteria: Top Products, Underperforming Products, Fast Moving Products, Slow Moving Products.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
from enum import Enum
import sys

logger = logging.getLogger(__name__)


class RankingCriteria(Enum):
    """Ranking criteria for products."""
    REVENUE = 'revenue'
    SALES_VELOCITY = 'sales_velocity'
    POPULARITY = 'popularity'
    GROWTH_RATE = 'growth_rate'
    RATING = 'rating'
    RETURN_RATE = 'return_rate'


class ProductRankingEngine:
    """
    Product ranking engine for intelligent product categorization.
    
    Features:
    - Top Products ranking
    - Underperforming Products ranking
    - Fast Moving Products ranking
    - Slow Moving Products ranking
    - Custom ranking criteria
    - Multi-factor ranking
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ProductRankingEngine.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        logger.info("ProductRankingEngine initialized")
    
    def load_features(self, features_path: str = None) -> pd.DataFrame:
        """
        Load product features from CSV.
        
        Args:
            features_path: Path to features CSV
            
        Returns:
            DataFrame with product features
        """
        if features_path is None:
            features_path = self.base_path / 'data/features/product_features.csv'
        
        features_path = Path(features_path)
        
        if not features_path.exists():
            raise FileNotFoundError(f"Features file not found: {features_path}")
        
        df = pd.read_csv(features_path)
        logger.info(f"Loaded {len(df)} product features")
        return df
    
    def rank_top_products(
        self,
        df: pd.DataFrame,
        criteria: str = 'revenue_contribution',
        top_n: int = 10,
        min_rating: float = 0.0
    ) -> pd.DataFrame:
        """
        Rank top products based on specified criteria.
        
        Args:
            df: DataFrame with product features
            criteria: Ranking criteria (revenue_contribution, sales_velocity, popularity, etc.)
            top_n: Number of top products to return
            min_rating: Minimum rating threshold
            
        Returns:
            DataFrame with top ranked products
        """
        logger.info(f"Ranking top products by {criteria}...")
        
        # Filter by minimum rating if specified
        if min_rating > 0 and 'average_rating' in df.columns:
            df = df[df['average_rating'] >= min_rating]
        
        # Sort by criteria
        if criteria in df.columns:
            df_sorted = df.sort_values(by=criteria, ascending=False)
        else:
            logger.warning(f"Criteria {criteria} not found in DataFrame")
            df_sorted = df
        
        # Get top N
        top_products = df_sorted.head(top_n)
        
        # Add rank
        top_products = top_products.copy()
        top_products['rank'] = range(1, len(top_products) + 1)
        
        logger.info(f"Top {len(top_products)} products ranked")
        return top_products
    
    def rank_underperforming_products(
        self,
        df: pd.DataFrame,
        criteria: str = 'sales_velocity',
        bottom_n: int = 10,
        max_return_rate: float = 0.5
    ) -> pd.DataFrame:
        """
        Rank underperforming products based on specified criteria.
        
        Args:
            df: DataFrame with product features
            criteria: Ranking criteria
            bottom_n: Number of underperforming products to return
            max_return_rate: Maximum return rate threshold
            
        Returns:
            DataFrame with underperforming products
        """
        logger.info(f"Ranking underperforming products by {criteria}...")
        
        # Filter by return rate if specified
        if max_return_rate < 1.0 and 'return_rate' in df.columns:
            df = df[df['return_rate'] <= max_return_rate]
        
        # Sort by criteria (ascending for underperforming)
        if criteria in df.columns:
            df_sorted = df.sort_values(by=criteria, ascending=True)
        else:
            logger.warning(f"Criteria {criteria} not found in DataFrame")
            df_sorted = df
        
        # Get bottom N
        underperforming = df_sorted.head(bottom_n)
        
        # Add rank
        underperforming = underperforming.copy()
        underperforming['rank'] = range(1, len(underperforming) + 1)
        
        logger.info(f"Bottom {len(underperforming)} products ranked")
        return underperforming
    
    def rank_fast_moving_products(
        self,
        df: pd.DataFrame,
        velocity_threshold: float = 10.0,
        growth_threshold: float = 0.0,
        top_n: int = 10
    ) -> pd.DataFrame:
        """
        Rank fast moving products based on sales velocity and growth rate.
        
        Args:
            df: DataFrame with product features
            velocity_threshold: Minimum sales velocity threshold
            growth_threshold: Minimum growth rate threshold
            top_n: Number of fast moving products to return
            
        Returns:
            DataFrame with fast moving products
        """
        logger.info("Ranking fast moving products...")
        
        # Filter by thresholds
        fast_moving = df.copy()
        
        if 'sales_velocity' in fast_moving.columns:
            fast_moving = fast_moving[fast_moving['sales_velocity'] >= velocity_threshold]
        
        if 'growth_rate' in fast_moving.columns:
            fast_moving = fast_moving[fast_moving['growth_rate'] >= growth_threshold]
        
        # Sort by sales velocity
        if 'sales_velocity' in fast_moving.columns:
            fast_moving = fast_moving.sort_values(by='sales_velocity', ascending=False)
        
        # Get top N
        fast_moving = fast_moving.head(top_n)
        
        # Add rank
        fast_moving['rank'] = range(1, len(fast_moving) + 1)
        
        logger.info(f"Fast moving products ranked: {len(fast_moving)}")
        return fast_moving
    
    def rank_slow_moving_products(
        self,
        df: pd.DataFrame,
        velocity_threshold: float = 1.0,
        top_n: int = 10
    ) -> pd.DataFrame:
        """
        Rank slow moving products based on low sales velocity.
        
        Args:
            df: DataFrame with product features
            velocity_threshold: Maximum sales velocity threshold
            top_n: Number of slow moving products to return
            
        Returns:
            DataFrame with slow moving products
        """
        logger.info("Ranking slow moving products...")
        
        # Filter by threshold
        slow_moving = df.copy()
        
        if 'sales_velocity' in slow_moving.columns:
            slow_moving = slow_moving[slow_moving['sales_velocity'] <= velocity_threshold]
        
        # Sort by sales velocity (ascending)
        if 'sales_velocity' in slow_moving.columns:
            slow_moving = slow_moving.sort_values(by='sales_velocity', ascending=True)
        
        # Get top N
        slow_moving = slow_moving.head(top_n)
        
        # Add rank
        slow_moving['rank'] = range(1, len(slow_moving) + 1)
        
        logger.info(f"Slow moving products ranked: {len(slow_moving)}")
        return slow_moving
    
    def rank_by_custom_criteria(
        self,
        df: pd.DataFrame,
        criteria_weights: Dict[str, float],
        top_n: int = 10,
        ascending: bool = False
    ) -> pd.DataFrame:
        """
        Rank products by custom weighted criteria.
        
        Args:
            df: DataFrame with product features
            criteria_weights: Dictionary of criteria and their weights
            top_n: Number of products to return
            ascending: Sort order
            
        Returns:
            DataFrame with ranked products
        """
        logger.info("Ranking products by custom criteria...")
        
        df = df.copy()
        
        # Calculate weighted score
        df['custom_score'] = 0.0
        total_weight = 0.0
        
        for criteria, weight in criteria_weights.items():
            if criteria in df.columns:
                # Normalize the criteria
                max_val = df[criteria].max()
                min_val = df[criteria].min()
                if max_val > min_val:
                    normalized = (df[criteria] - min_val) / (max_val - min_val)
                else:
                    normalized = 0.0
                
                df['custom_score'] += normalized * weight
                total_weight += weight
        
        # Normalize final score
        if total_weight > 0:
            df['custom_score'] = df['custom_score'] / total_weight
        
        # Sort by custom score
        df_sorted = df.sort_values(by='custom_score', ascending=ascending)
        
        # Get top N
        ranked = df_sorted.head(top_n)
        
        # Add rank
        ranked = ranked.copy()
        ranked['rank'] = range(1, len(ranked) + 1)
        
        logger.info(f"Products ranked by custom criteria: {len(ranked)}")
        return ranked
    
    def get_product_lifecycle_stage(
        self,
        df: pd.DataFrame,
        product_id: str
    ) -> str:
        """
        Determine lifecycle stage of a product.
        
        Args:
            df: DataFrame with product features
            product_id: Product ID
            
        Returns:
            Lifecycle stage (introduction, growth, maturity, decline)
        """
        product = df[df['product_id'] == product_id]
        
        if len(product) == 0:
            return 'unknown'
        
        product = product.iloc[0]
        
        # Determine lifecycle stage based on growth rate and sales velocity
        growth_rate = product.get('growth_rate', 0)
        sales_velocity = product.get('sales_velocity', 0)
        
        if growth_rate > 20 and sales_velocity < 10:
            return 'introduction'
        elif growth_rate > 10 and sales_velocity >= 10:
            return 'growth'
        elif growth_rate >= 0 and growth_rate <= 10 and sales_velocity >= 10:
            return 'maturity'
        elif growth_rate < 0:
            return 'decline'
        else:
            return 'unknown'
    
    def generate_ranking_report(
        self,
        df: pd.DataFrame,
        output_path: str = None
    ):
        """
        Generate comprehensive ranking report.
        
        Args:
            df: DataFrame with product features
            output_path: Path to save report
        """
        logger.info("Generating ranking report...")
        
        # Generate all rankings
        top_products = self.rank_top_products(df, criteria='revenue_contribution', top_n=10)
        underperforming = self.rank_underperforming_products(df, criteria='sales_velocity', bottom_n=10)
        fast_moving = self.rank_fast_moving_products(df, top_n=10)
        slow_moving = self.rank_slow_moving_products(df, top_n=10)
        
        # Create report
        report = {
            'top_products': top_products.to_dict('records'),
            'underperforming_products': underperforming.to_dict('records'),
            'fast_moving_products': fast_moving.to_dict('records'),
            'slow_moving_products': slow_moving.to_dict('records'),
            'generated_at': pd.Timestamp.now().isoformat()
        }
        
        # Save report
        if output_path is None:
            output_path = self.base_path / 'ml-engine/saved_models/product_ranking_report.json'
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        import json
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Ranking report saved to {output_path}")
        return report


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    engine = ProductRankingEngine(str(base_path))
    
    # Load features
    df = engine.load_features()
    
    # Rank top products
    top_products = engine.rank_top_products(df, criteria='revenue_contribution', top_n=5)
    print(f"\nTop 5 Products:")
    print(top_products[['product_id', 'revenue_contribution', 'average_rating']])
    
    # Rank underperforming products
    underperforming = engine.rank_underperforming_products(df, criteria='sales_velocity', bottom_n=5)
    print(f"\nUnderperforming Products:")
    print(underperforming[['product_id', 'sales_velocity', 'return_rate']])
    
    # Rank fast moving products
    fast_moving = engine.rank_fast_moving_products(df, top_n=5)
    print(f"\nFast Moving Products:")
    print(fast_moving[['product_id', 'sales_velocity', 'growth_rate']])
    
    # Rank slow moving products
    slow_moving = engine.rank_slow_moving_products(df, top_n=5)
    print(f"\nSlow Moving Products:")
    print(slow_moving[['product_id', 'sales_velocity']])
    
    # Generate report
    engine.generate_ranking_report(df)
