"""
Feature Engineering Module
Generates RFM, forecast, sentiment, and product features for E-Commerce Analytics Platform.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Union, Optional, List, Dict, Any
import logging
from datetime import datetime, timedelta
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from data_pipeline.transformers import DataLoader, DataValidator, DataTransformer

# Import text processing libraries
try:
    from textblob import TextBlob
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    TEXT_PROCESSING_AVAILABLE = True
except ImportError:
    TEXT_PROCESSING_AVAILABLE = False
    logging.warning("TextBlob or VADER not installed. Sentiment features will be limited.")

logger = logging.getLogger(__name__)


class RFMFeatureEngineer:
    """
    RFM (Recency, Frequency, Monetary) feature engineering.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize RFMFeatureEngineer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.loader = DataLoader(self.base_path)
        self.transformer = DataTransformer()
        
        logger.info("RFMFeatureEngineer initialized")
    
    def calculate_rfm(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value',
        reference_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Calculate RFM features for customers.
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            reference_date: Reference date for recency calculation
            
        Returns:
            DataFrame with RFM features
        """
        logger.info("Calculating RFM features...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Set reference date
        if reference_date is None:
            reference_date = df[date_col].max() + timedelta(days=1)
        
        # Calculate RFM metrics
        rfm = df.groupby(customer_id_col).agg({
            date_col: lambda x: (reference_date - x.max()).days,  # Recency
            'order_id': 'nunique',  # Frequency
            value_col: 'sum'  # Monetary
        }).reset_index()
        
        rfm.columns = [customer_id_col, 'recency', 'frequency', 'monetary']
        
        # Calculate RFM scores (1-5 scale)
        rfm['recency_score'] = pd.qcut(rfm['recency'], 5, labels=[5, 4, 3, 2, 1], duplicates='drop')
        rfm['frequency_score'] = pd.qcut(rfm['frequency'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5], duplicates='drop')
        rfm['monetary_score'] = pd.qcut(rfm['monetary'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5], duplicates='drop')
        
        # Convert scores to numeric
        rfm['recency_score'] = rfm['recency_score'].astype(float)
        rfm['frequency_score'] = rfm['frequency_score'].astype(float)
        rfm['monetary_score'] = rfm['monetary_score'].astype(float)
        
        # Calculate RFM segment
        rfm['rfm_segment'] = (
            rfm['recency_score'].astype(str) +
            rfm['frequency_score'].astype(str) +
            rfm['monetary_score'].astype(str)
        )
        
        # Calculate RFM score
        rfm['rfm_score'] = rfm['recency_score'] + rfm['frequency_score'] + rfm['monetary_score']
        
        # Segment customers
        rfm['customer_segment'] = pd.cut(
            rfm['rfm_score'],
            bins=[0, 5, 9, 13, 17],
            labels=['Lost', 'At Risk', 'Loyal', 'Champions']
        )
        
        logger.info(f"RFM features calculated for {len(rfm)} customers")
        return rfm
    
    def generate_rfm_from_olist(self) -> pd.DataFrame:
        """
        Generate RFM features from OLIST processed data.
        
        Returns:
            DataFrame with RFM features
        """
        logger.info("Generating RFM features from OLIST data...")
        
        # Load processed OLIST data
        df = self.loader.load_csv(self.base_path / 'data/processed/olist/merged_dataset.csv')
        
        # Calculate RFM
        rfm = self.calculate_rfm(
            df,
            customer_id_col='customer_id',
            date_col='order_purchase_timestamp',
            value_col='order_value'
        )
        
        return rfm


class ForecastFeatureEngineer:
    """
    Time series forecast feature engineering.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ForecastFeatureEngineer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.loader = DataLoader(self.base_path)
        self.transformer = DataTransformer()
        
        logger.info("ForecastFeatureEngineer initialized")
    
    def create_lag_features(
        self,
        df: pd.DataFrame,
        value_col: str,
        group_col: str,
        lags: List[int] = [1, 7, 14, 30]
    ) -> pd.DataFrame:
        """
        Create lag features for time series forecasting.
        
        Args:
            df: Input DataFrame
            value_col: Value column to create lags for
            group_col: Grouping column
            lags: List of lag periods
            
        Returns:
            DataFrame with lag features
        """
        logger.info(f"Creating lag features: {lags}")
        
        df = df.sort_values(group_col)
        
        for lag in lags:
            df[f'{value_col}_lag_{lag}'] = df.groupby(group_col)[value_col].shift(lag)
        
        return df
    
    def create_rolling_features(
        self,
        df: pd.DataFrame,
        value_col: str,
        group_col: str,
        windows: List[int] = [7, 14, 30],
        functions: List[str] = ['mean', 'std', 'min', 'max']
    ) -> pd.DataFrame:
        """
        Create rolling window features.
        
        Args:
            df: Input DataFrame
            value_col: Value column
            group_col: Grouping column
            windows: List of window sizes
            functions: List of aggregation functions
            
        Returns:
            DataFrame with rolling features
        """
        logger.info(f"Creating rolling features: windows={windows}, functions={functions}")
        
        df = df.sort_values(group_col)
        
        for window in windows:
            for func in functions:
                if func == 'mean':
                    df[f'{value_col}_rolling_{window}_mean'] = df.groupby(group_col)[value_col].transform(
                        lambda x: x.rolling(window, min_periods=1).mean()
                    )
                elif func == 'std':
                    df[f'{value_col}_rolling_{window}_std'] = df.groupby(group_col)[value_col].transform(
                        lambda x: x.rolling(window, min_periods=1).std()
                    )
                elif func == 'min':
                    df[f'{value_col}_rolling_{window}_min'] = df.groupby(group_col)[value_col].transform(
                        lambda x: x.rolling(window, min_periods=1).min()
                    )
                elif func == 'max':
                    df[f'{value_col}_rolling_{window}_max'] = df.groupby(group_col)[value_col].transform(
                        lambda x: x.rolling(window, min_periods=1).max()
                    )
        
        return df
    
    def create_seasonality_features(
        self,
        df: pd.DataFrame,
        date_col: str
    ) -> pd.DataFrame:
        """
        Create seasonality features (weekly, monthly, quarterly).
        
        Args:
            df: Input DataFrame
            date_col: Date column
            
        Returns:
            DataFrame with seasonality features
        """
        logger.info("Creating seasonality features...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Extract date features
        df[f'{date_col}_day_of_week'] = df[date_col].dt.dayofweek
        df[f'{date_col}_day_of_month'] = df[date_col].dt.day
        df[f'{date_col}_month'] = df[date_col].dt.month
        df[f'{date_col}_quarter'] = df[date_col].dt.quarter
        df[f'{date_col}_week_of_year'] = df[date_col].dt.isocalendar().week
        
        # Create cyclical features
        df[f'{date_col}_day_of_week_sin'] = np.sin(2 * np.pi * df[f'{date_col}_day_of_week'] / 7)
        df[f'{date_col}_day_of_week_cos'] = np.cos(2 * np.pi * df[f'{date_col}_day_of_week'] / 7)
        df[f'{date_col}_month_sin'] = np.sin(2 * np.pi * df[f'{date_col}_month'] / 12)
        df[f'{date_col}_month_cos'] = np.cos(2 * np.pi * df[f'{date_col}_month'] / 12)
        
        # Weekend indicator
        df[f'{date_col}_is_weekend'] = (df[f'{date_col}_day_of_week'] >= 5).astype(int)
        
        # Month start/end indicators
        df[f'{date_col}_is_month_start'] = (df[f'{date_col}_day_of_month'] <= 3).astype(int)
        df[f'{date_col}_is_month_end'] = (df[f'{date_col}_day_of_month'] >= 28).astype(int)
        
        logger.info("Seasonality features created")
        return df
    
    def create_holiday_features(
        self,
        df: pd.DataFrame,
        date_col: str,
        country: str = 'US'
    ) -> pd.DataFrame:
        """
        Create holiday indicator features.
        
        Args:
            df: Input DataFrame
            date_col: Date column
            country: Country for holidays
            
        Returns:
            DataFrame with holiday features
        """
        logger.info(f"Creating holiday features for {country}...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Simple holiday indicators (can be extended with holidays library)
        # For now, create generic holiday periods
        df[f'{date_col}_is_holiday'] = 0  # Placeholder
        
        # Black Friday (fourth Friday in November)
        df[f'{date_col}_is_black_friday'] = (
            (df[date_col].dt.month == 11) & 
            (df[date_col].dt.dayofweek == 4) & 
            (df[date_col].dt.day >= 22) & 
            (df[date_col].dt.day <= 28)
        ).astype(int)
        
        # Cyber Monday (Monday after Black Friday)
        df[f'{date_col}_is_cyber_monday'] = (
            (df[date_col].dt.month == 11) & 
            (df[date_col].dt.dayofweek == 0) & 
            (df[date_col].dt.day >= 23) & 
            (df[date_col].dt.day <= 29)
        ).astype(int)
        
        # Christmas season (December 20-31)
        df[f'{date_col}_is_christmas_season'] = (
            (df[date_col].dt.month == 12) & 
            (df[date_col].dt.day >= 20)
        ).astype(int)
        
        # New Year period (December 31 - January 2)
        df[f'{date_col}_is_new_year_period'] = (
            ((df[date_col].dt.month == 12) & (df[date_col].dt.day >= 31)) |
            ((df[date_col].dt.month == 1) & (df[date_col].dt.day <= 2))
        ).astype(int)
        
        logger.info("Holiday features created")
        return df
    
    def generate_forecast_features_from_olist(self) -> pd.DataFrame:
        """
        Generate forecast features from OLIST processed data.
        
        Returns:
            DataFrame with forecast features
        """
        logger.info("Generating forecast features from OLIST data...")
        
        # Load processed OLIST data
        df = self.loader.load_csv(self.base_path / 'data/processed/olist/merged_dataset.csv')
        
        # Aggregate daily sales
        df_daily = df.groupby('order_purchase_timestamp').agg({
            'order_value': 'sum',
            'order_id': 'count'
        }).reset_index()
        df_daily.columns = ['date', 'total_sales', 'order_count']
        
        # Create features
        df_daily = self.create_seasonality_features(df_daily, 'date')
        df_daily = self.create_holiday_features(df_daily, 'date')
        
        # Sort by date
        df_daily = df_daily.sort_values('date')
        
        # Create lag features
        df_daily = self.create_lag_features(df_daily, 'total_sales', 'date', lags=[1, 7, 14, 30])
        
        # Create rolling features
        df_daily = self.create_rolling_features(df_daily, 'total_sales', 'date', windows=[7, 14, 30])
        
        return df_daily


class SentimentFeatureEngineer:
    """
    Sentiment analysis feature engineering.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize SentimentFeatureEngineer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.loader = DataLoader(self.base_path)
        
        if TEXT_PROCESSING_AVAILABLE:
            self.vader_analyzer = SentimentIntensityAnalyzer()
            logger.info("SentimentFeatureEngineer initialized with TextBlob and VADER")
        else:
            self.vader_analyzer = None
            logger.warning("SentimentFeatureEngineer initialized without text processing libraries")
    
    def calculate_textblob_sentiment(self, text: str) -> Dict[str, float]:
        """
        Calculate TextBlob sentiment scores.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with polarity and subjectivity
        """
        if not TEXT_PROCESSING_AVAILABLE or pd.isna(text) or text == '':
            return {'polarity': 0.0, 'subjectivity': 0.0}
        
        try:
            blob = TextBlob(str(text))
            return {
                'polarity': blob.sentiment.polarity,
                'subjectivity': blob.sentiment.subjectivity
            }
        except:
            return {'polarity': 0.0, 'subjectivity': 0.0}
    
    def calculate_vader_sentiment(self, text: str) -> Dict[str, float]:
        """
        Calculate VADER sentiment scores.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with VADER scores
        """
        if not TEXT_PROCESSING_AVAILABLE or self.vader_analyzer is None:
            return {'neg': 0.0, 'neu': 0.0, 'pos': 0.0, 'compound': 0.0}
        
        if pd.isna(text) or text == '':
            return {'neg': 0.0, 'neu': 0.0, 'pos': 0.0, 'compound': 0.0}
        
        try:
            scores = self.vader_analyzer.polarity_scores(str(text))
            return scores
        except:
            return {'neg': 0.0, 'neu': 0.0, 'pos': 0.0, 'compound': 0.0}
    
    def create_sentiment_features(
        self,
        df: pd.DataFrame,
        text_col: str = 'review_content'
    ) -> pd.DataFrame:
        """
        Create sentiment features from text column.
        
        Args:
            df: Input DataFrame
            text_col: Text column name
            
        Returns:
            DataFrame with sentiment features
        """
        logger.info("Creating sentiment features...")
        
        # TextBlob sentiment
        if TEXT_PROCESSING_AVAILABLE:
            sentiment_scores = df[text_col].apply(self.calculate_textblob_sentiment)
            df['sentiment_polarity'] = sentiment_scores.apply(lambda x: x['polarity'])
            df['sentiment_subjectivity'] = sentiment_scores.apply(lambda x: x['subjectivity'])
        else:
            # Fallback to simple rule-based sentiment
            df['sentiment_polarity'] = 0.0
            df['sentiment_subjectivity'] = 0.0
        
        # VADER sentiment
        if TEXT_PROCESSING_AVAILABLE:
            vader_scores = df[text_col].apply(self.calculate_vader_sentiment)
            df['vader_neg'] = vader_scores.apply(lambda x: x['neg'])
            df['vader_neu'] = vader_scores.apply(lambda x: x['neu'])
            df['vader_pos'] = vader_scores.apply(lambda x: x['pos'])
            df['vader_compound'] = vader_scores.apply(lambda x: x['compound'])
        else:
            df['vader_neg'] = 0.0
            df['vader_neu'] = 0.0
            df['vader_pos'] = 0.0
            df['vader_compound'] = 0.0
        
        # Sentiment categories
        df['sentiment_category'] = pd.cut(
            df['sentiment_polarity'],
            bins=[-1.1, -0.33, 0.33, 1.1],
            labels=['Negative', 'Neutral', 'Positive']
        )
        
        logger.info("Sentiment features created")
        return df
    
    def generate_sentiment_features_from_amazon(self) -> pd.DataFrame:
        """
        Generate sentiment features from Amazon processed data.
        
        Returns:
            DataFrame with sentiment features
        """
        logger.info("Generating sentiment features from Amazon data...")
        
        # Load processed Amazon data
        df = self.loader.load_csv(self.base_path / 'data/processed/amazon/amazon_cleaned.csv')
        
        # Create sentiment features
        df = self.create_sentiment_features(df, 'review_content')
        
        return df
    
    def generate_sentiment_features_from_olist(self) -> pd.DataFrame:
        """
        Generate sentiment features from OLIST processed data.
        
        Returns:
            DataFrame with sentiment features
        """
        logger.info("Generating sentiment features from OLIST data...")
        
        # Load processed OLIST data
        df = self.loader.load_csv(self.base_path / 'data/processed/olist/reviews_cleaned.csv')
        
        # Create sentiment features from review comments
        df = self.create_sentiment_features(df, 'review_comment_message')
        
        return df


class ProductFeatureEngineer:
    """
    Product-level feature engineering.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ProductFeatureEngineer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.loader = DataLoader(self.base_path)
        self.transformer = DataTransformer()
        
        logger.info("ProductFeatureEngineer initialized")
    
    def calculate_sales_velocity(
        self,
        df: pd.DataFrame,
        product_col: str = 'product_id',
        date_col: str = 'order_purchase_timestamp',
        quantity_col: str = 'quantity'
    ) -> pd.DataFrame:
        """
        Calculate sales velocity (units sold per day).
        
        Args:
            df: Input DataFrame
            product_col: Product ID column
            date_col: Date column
            quantity_col: Quantity column
            
        Returns:
            DataFrame with sales velocity
        """
        logger.info("Calculating sales velocity...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Calculate total quantity and date range per product
        product_stats = df.groupby(product_col).agg({
            quantity_col: 'sum',
            date_col: ['min', 'max']
        }).reset_index()
        
        product_stats.columns = [product_col, 'total_quantity', 'first_sale_date', 'last_sale_date']
        
        # Calculate days in market
        product_stats['days_in_market'] = (
            product_stats['last_sale_date'] - product_stats['first_sale_date']
        ).dt.days + 1
        
        # Calculate sales velocity (units per day)
        product_stats['sales_velocity'] = product_stats['total_quantity'] / product_stats['days_in_market']
        
        return product_stats
    
    def calculate_return_rate(
        self,
        df: pd.DataFrame,
        product_col: str = 'product_id',
        status_col: str = 'order_status'
    ) -> pd.DataFrame:
        """
        Calculate return rate per product.
        
        Args:
            df: Input DataFrame
            product_col: Product ID column
            status_col: Order status column
            
        Returns:
            DataFrame with return rate
        """
        logger.info("Calculating return rate...")
        
        # Calculate total orders and returned orders per product
        product_returns = df.groupby(product_col).agg({
            'order_id': 'count',
            status_col: lambda x: (x == 'canceled').sum()
        }).reset_index()
        
        product_returns.columns = [product_col, 'total_orders', 'returned_orders']
        
        # Calculate return rate
        product_returns['return_rate'] = product_returns['returned_orders'] / product_returns['total_orders']
        
        return product_returns
    
    def calculate_average_rating(
        self,
        df: pd.DataFrame,
        product_col: str = 'product_id',
        rating_col: str = 'review_score'
    ) -> pd.DataFrame:
        """
        Calculate average rating per product.
        
        Args:
            df: Input DataFrame
            product_col: Product ID column
            rating_col: Rating column
            
        Returns:
            DataFrame with average rating
        """
        logger.info("Calculating average rating...")
        
        # Calculate rating statistics per product
        product_ratings = df.groupby(product_col).agg({
            rating_col: ['mean', 'count', 'std']
        }).reset_index()
        
        product_ratings.columns = [product_col, 'avg_rating', 'review_count', 'rating_std']
        
        return product_ratings
    
    def calculate_popularity_score(
        self,
        df: pd.DataFrame,
        product_col: str = 'product_id',
        quantity_col: str = 'quantity',
        rating_col: str = 'review_score'
    ) -> pd.DataFrame:
        """
        Calculate product popularity score (combination of sales and ratings).
        
        Args:
            df: Input DataFrame
            product_col: Product ID column
            quantity_col: Quantity column
            rating_col: Rating column
            
        Returns:
            DataFrame with popularity score
        """
        logger.info("Calculating popularity score...")
        
        # Calculate sales and rating metrics
        product_metrics = df.groupby(product_col).agg({
            quantity_col: 'sum',
            rating_col: ['mean', 'count']
        }).reset_index()
        
        product_metrics.columns = [product_col, 'total_sales', 'avg_rating', 'review_count']
        
        # Normalize metrics
        product_metrics['sales_normalized'] = (
            (product_metrics['total_sales'] - product_metrics['total_sales'].min()) /
            (product_metrics['total_sales'].max() - product_metrics['total_sales'].min())
        )
        
        product_metrics['rating_normalized'] = (
            (product_metrics['avg_rating'] - product_metrics['avg_rating'].min()) /
            (product_metrics['avg_rating'].max() - product_metrics['avg_rating'].min())
        )
        
        # Calculate popularity score (weighted average)
        product_metrics['popularity_score'] = (
            0.7 * product_metrics['sales_normalized'] +
            0.3 * product_metrics['rating_normalized']
        )
        
        return product_metrics
    
    def generate_product_features_from_olist(self) -> pd.DataFrame:
        """
        Generate product features from OLIST processed data.
        
        Returns:
            DataFrame with product features
        """
        logger.info("Generating product features from OLIST data...")
        
        # Load processed OLIST data
        df = self.loader.load_csv(self.base_path / 'data/processed/olist/merged_dataset.csv')
        
        # Calculate sales velocity
        sales_velocity = self.calculate_sales_velocity(df)
        
        # Calculate return rate
        return_rate = self.calculate_return_rate(df)
        
        # Calculate average rating
        avg_rating = self.calculate_average_rating(df)
        
        # Calculate popularity score
        popularity = self.calculate_popularity_score(df)
        
        # Merge all features
        product_features = sales_velocity.merge(
            return_rate, on='product_id', how='left'
        ).merge(
            avg_rating, on='product_id', how='left'
        ).merge(
            popularity, on='product_id', how='left'
        )
        
        return product_features


class FeatureEngineeringPipeline:
    """
    Main feature engineering pipeline orchestrator.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize FeatureEngineeringPipeline.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.features_path = self.base_path / 'data/features'
        self.features_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize feature engineers
        self.rfm_engineer = RFMFeatureEngineer(base_path)
        self.forecast_engineer = ForecastFeatureEngineer(base_path)
        self.sentiment_engineer = SentimentFeatureEngineer(base_path)
        self.product_engineer = ProductFeatureEngineer(base_path)
        
        self.loader = DataLoader(base_path)
        self.validator = DataValidator()
        
        logger.info("FeatureEngineeringPipeline initialized")
    
    def run_full_pipeline(self):
        """
        Run the complete feature engineering pipeline.
        """
        logger.info("=" * 60)
        logger.info("Starting Feature Engineering Pipeline")
        logger.info("=" * 60)
        
        # Generate RFM features
        rfm_features = self.rfm_engineer.generate_rfm_from_olist()
        self.loader.save_csv(rfm_features, self.features_path / 'rfm_features.csv')
        logger.info("RFM features saved")
        
        # Generate forecast features
        forecast_features = self.forecast_engineer.generate_forecast_features_from_olist()
        self.loader.save_csv(forecast_features, self.features_path / 'forecast_features.csv')
        logger.info("Forecast features saved")
        
        # Generate sentiment features from Amazon
        try:
            amazon_sentiment = self.sentiment_engineer.generate_sentiment_features_from_amazon()
            self.loader.save_csv(amazon_sentiment, self.features_path / 'sentiment_features.csv')
            logger.info("Amazon sentiment features saved")
        except Exception as e:
            logger.warning(f"Failed to generate Amazon sentiment features: {e}")
        
        # Generate sentiment features from OLIST
        try:
            olist_sentiment = self.sentiment_engineer.generate_sentiment_features_from_olist()
            self.loader.save_csv(olist_sentiment, self.features_path / 'olist_sentiment_features.csv')
            logger.info("OLIST sentiment features saved")
        except Exception as e:
            logger.warning(f"Failed to generate OLIST sentiment features: {e}")
        
        # Generate product features
        product_features = self.product_engineer.generate_product_features_from_olist()
        self.loader.save_csv(product_features, self.features_path / 'product_features.csv')
        logger.info("Product features saved")
        
        # Generate validation reports
        self.generate_validation_reports(
            rfm_features, forecast_features, product_features
        )
        
        logger.info("=" * 60)
        logger.info("Feature Engineering Pipeline Completed Successfully")
        logger.info("=" * 60)
    
    def generate_validation_reports(
        self,
        rfm_features: pd.DataFrame,
        forecast_features: pd.DataFrame,
        product_features: pd.DataFrame
    ):
        """Generate validation reports for feature datasets."""
        logger.info("Generating feature validation reports...")
        
        # RFM validation report
        self.validator.generate_validation_report(
            rfm_features,
            self.features_path / 'rfm_features_validation_report.txt',
            'rfm_features'
        )
        
        # Forecast validation report
        self.validator.generate_validation_report(
            forecast_features,
            self.features_path / 'forecast_features_validation_report.txt',
            'forecast_features'
        )
        
        # Product validation report
        self.validator.generate_validation_report(
            product_features,
            self.features_path / 'product_features_validation_report.txt',
            'product_features'
        )
        
        logger.info("Feature validation reports generated")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run pipeline
    pipeline = FeatureEngineeringPipeline()
    pipeline.run_full_pipeline()
