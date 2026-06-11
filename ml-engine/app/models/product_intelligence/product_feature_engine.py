"""
Product Feature Engine
Calculates product intelligence features including sales velocity, return rate, popularity, growth rate, ratings, and revenue contribution.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import sys

logger = logging.getLogger(__name__)


class ProductFeatureEngine:
    """
    Product intelligence feature calculation engine.
    
    Features:
    - Sales velocity
    - Return rate
    - Product popularity
    - Product growth rate
    - Average rating
    - Revenue contribution
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ProductFeatureEngine.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        logger.info("ProductFeatureEngine initialized")
    
    def calculate_sales_velocity(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        date_col: str = 'date',
        quantity_col: str = 'quantity',
        window_days: int = 30
    ) -> pd.DataFrame:
        """
        Calculate sales velocity (units sold per day).
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            date_col: Date column name
            quantity_col: Quantity column name
            window_days: Time window for velocity calculation
            
        Returns:
            DataFrame with sales velocity
        """
        logger.info("Calculating sales velocity...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Group by product and date
        df_grouped = df.groupby([product_id_col, date_col])[quantity_col].sum().reset_index()
        
        # Calculate rolling sum for each product
        df_grouped = df_grouped.sort_values([product_id_col, date_col])
        df_grouped['sales_velocity'] = df_grouped.groupby(product_id_col)[quantity_col].transform(
            lambda x: x.rolling(window=window_days, min_periods=1).sum() / window_days
        )
        
        # Get latest velocity per product
        velocity_df = df_grouped.groupby(product_id_col)['sales_velocity'].last().reset_index()
        
        logger.info("Sales velocity calculated")
        return velocity_df
    
    def calculate_return_rate(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        order_id_col: str = 'order_id',
        return_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calculate return rate (returned orders / total orders).
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            order_id_col: Order ID column name
            return_col: Return status column name (if None, assumes all orders are valid)
            
        Returns:
            DataFrame with return rates
        """
        logger.info("Calculating return rate...")
        
        # Count total orders per product
        total_orders = df.groupby(product_id_col)[order_id_col].nunique().reset_index()
        total_orders.columns = [product_id_col, 'total_orders']
        
        # Calculate return rate
        if return_col and return_col in df.columns:
            # Count returned orders
            returned_orders = df[df[return_col] == True].groupby(product_id_col)[order_id_col].nunique().reset_index()
            returned_orders.columns = [product_id_col, 'returned_orders']
            
            # Merge and calculate rate
            return_df = total_orders.merge(returned_orders, on=product_id_col, how='left')
            return_df['returned_orders'] = return_df['returned_orders'].fillna(0)
            return_df['return_rate'] = return_df['returned_orders'] / return_df['total_orders']
        else:
            # Assume no returns if column not present
            return_df = total_orders.copy()
            return_df['returned_orders'] = 0
            return_df['return_rate'] = 0.0
        
        logger.info("Return rate calculated")
        return return_df
    
    def calculate_product_popularity(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        customer_id_col: str = 'customer_id',
        quantity_col: str = 'quantity'
    ) -> pd.DataFrame:
        """
        Calculate product popularity based on number of unique customers and total quantity sold.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            customer_id_col: Customer ID column name
            quantity_col: Quantity column name
            
        Returns:
            DataFrame with popularity scores
        """
        logger.info("Calculating product popularity...")
        
        # Count unique customers per product
        unique_customers = df.groupby(product_id_col)[customer_id_col].nunique().reset_index()
        unique_customers.columns = [product_id_col, 'unique_customers']
        
        # Sum quantity per product
        total_quantity = df.groupby(product_id_col)[quantity_col].sum().reset_index()
        total_quantity.columns = [product_id_col, 'total_quantity']
        
        # Merge
        popularity_df = unique_customers.merge(total_quantity, on=product_id_col)
        
        # Calculate popularity score (normalized)
        popularity_df['popularity_score'] = (
            (popularity_df['unique_customers'] / popularity_df['unique_customers'].max()) * 0.5 +
            (popularity_df['total_quantity'] / popularity_df['total_quantity'].max()) * 0.5
        )
        
        logger.info("Product popularity calculated")
        return popularity_df
    
    def calculate_growth_rate(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        date_col: str = 'date',
        quantity_col: str = 'quantity',
        period_days: int = 30
    ) -> pd.DataFrame:
        """
        Calculate product growth rate (percentage change in sales over time).
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            date_col: Date column name
            quantity_col: Quantity column name
            period_days: Period for growth calculation
            
        Returns:
            DataFrame with growth rates
        """
        logger.info("Calculating growth rate...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Group by product and date
        df_grouped = df.groupby([product_id_col, date_col])[quantity_col].sum().reset_index()
        df_grouped = df_grouped.sort_values([product_id_col, date_col])
        
        # Calculate period sums
        df_grouped['period'] = df_grouped[date_col].dt.to_period('D')
        df_grouped['period_start'] = df_grouped['period'].dt.start_time
        
        # Calculate sales per period
        period_sales = df_grouped.groupby([product_id_col, 'period_start'])[quantity_col].sum().reset_index()
        period_sales = period_sales.sort_values([product_id_col, 'period_start'])
        
        # Calculate growth rate
        period_sales['prev_sales'] = period_sales.groupby(product_id_col)[quantity_col].shift(1)
        period_sales['growth_rate'] = (
            (period_sales[quantity_col] - period_sales['prev_sales']) / period_sales['prev_sales']
        ).fillna(0) * 100
        
        # Get latest growth rate per product
        growth_df = period_sales.groupby(product_id_col)['growth_rate'].last().reset_index()
        
        logger.info("Growth rate calculated")
        return growth_df
    
    def calculate_average_rating(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        rating_col: str = 'review_score'
    ) -> pd.DataFrame:
        """
        Calculate average rating per product.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            rating_col: Rating column name
            
        Returns:
            DataFrame with average ratings
        """
        logger.info("Calculating average rating...")
        
        if rating_col not in df.columns:
            logger.warning(f"Rating column {rating_col} not found")
            # Return empty DataFrame with default ratings
            unique_products = df[product_id_col].unique()
            return pd.DataFrame({
                product_id_col: unique_products,
                'average_rating': 0.0,
                'rating_count': 0
            })
        
        # Calculate average rating
        rating_df = df.groupby(product_id_col)[rating_col].agg(['mean', 'count']).reset_index()
        rating_df.columns = [product_id_col, 'average_rating', 'rating_count']
        
        logger.info("Average rating calculated")
        return rating_df
    
    def calculate_revenue_contribution(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        price_col: str = 'price',
        quantity_col: str = 'quantity'
    ) -> pd.DataFrame:
        """
        Calculate revenue contribution per product.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            price_col: Price column name
            quantity_col: Quantity column name
            
        Returns:
            DataFrame with revenue contribution
        """
        logger.info("Calculating revenue contribution...")
        
        # Calculate revenue per transaction
        df['revenue'] = df[price_col] * df[quantity_col]
        
        # Sum revenue per product
        revenue_df = df.groupby(product_id_col)['revenue'].sum().reset_index()
        revenue_df.columns = [product_id_col, 'total_revenue']
        
        # Calculate contribution percentage
        total_revenue = revenue_df['total_revenue'].sum()
        revenue_df['revenue_contribution'] = (revenue_df['total_revenue'] / total_revenue) * 100
        
        logger.info("Revenue contribution calculated")
        return revenue_df
    
    def generate_product_features(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        date_col: str = 'date',
        quantity_col: str = 'quantity',
        price_col: str = 'price',
        customer_id_col: str = 'customer_id',
        rating_col: str = 'review_score',
        return_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Generate all product intelligence features.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            date_col: Date column name
            quantity_col: Quantity column name
            price_col: Price column name
            customer_id_col: Customer ID column name
            rating_col: Rating column name
            return_col: Return status column name
            
        Returns:
            DataFrame with all product features
        """
        logger.info("Generating product intelligence features...")
        
        # Calculate individual features
        sales_velocity = self.calculate_sales_velocity(df, product_id_col, date_col, quantity_col)
        return_rate = self.calculate_return_rate(df, product_id_col, 'order_id', return_col)
        popularity = self.calculate_product_popularity(df, product_id_col, customer_id_col, quantity_col)
        growth_rate = self.calculate_growth_rate(df, product_id_col, date_col, quantity_col)
        ratings = self.calculate_average_rating(df, product_id_col, rating_col)
        revenue_contribution = self.calculate_revenue_contribution(df, product_id_col, price_col, quantity_col)
        
        # Merge all features
        features = sales_velocity
        for feature_df in [return_rate, popularity, growth_rate, ratings, revenue_contribution]:
            features = features.merge(feature_df, on=product_id_col, how='outer')
        
        # Fill NaN values
        features = features.fillna(0)
        
        logger.info("Product features generated successfully")
        return features
    
    def save_features(
        self,
        features: pd.DataFrame,
        output_path: str = None
    ):
        """
        Save product features to CSV.
        
        Args:
            features: DataFrame with product features
            output_path: Path to save output CSV
        """
        if output_path is None:
            output_path = self.base_path / 'data/features/product_features.csv'
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        features.to_csv(output_path, index=False)
        logger.info(f"Product features saved to {output_path}")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    from data_pipeline.transformers import DataLoader
    
    base_path = Path(__file__).parent.parent.parent.parent
    loader = DataLoader(str(base_path))
    
    # Load data
    df = loader.load_csv(base_path / 'data/processed/olist/merged_dataset.csv')
    
    # Generate features
    engine = ProductFeatureEngine(str(base_path))
    features = engine.generate_product_features(df)
    
    print(f"\nProduct Features:")
    print(features.head())
    
    # Save features
    engine.save_features(features)
