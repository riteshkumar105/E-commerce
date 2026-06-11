"""
RFM Segmentation Model
Customer segmentation using Recency, Frequency, Monetary analysis.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, Tuple, Optional
from datetime import datetime, timedelta
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score

logger = logging.getLogger(__name__)


class RFMSegmentationModel:
    """
    RFM (Recency, Frequency, Monetary) customer segmentation model.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize RFMSegmentationModel.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.model = None
        self.segment_mapping = None
        self.feature_columns = None
        
        logger.info("RFMSegmentationModel initialized")
    
    def calculate_rfm(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value',
        reference_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Calculate RFM metrics for customers.
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            reference_date: Reference date for recency calculation
            
        Returns:
            DataFrame with RFM features
        """
        logger.info("Calculating RFM metrics...")
        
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
        rfm['customer_segment'] = self._assign_segments(rfm)
        
        self.feature_columns = ['recency', 'frequency', 'monetary']
        
        logger.info(f"RFM metrics calculated for {len(rfm)} customers")
        return rfm
    
    def _assign_segments(self, rfm_df: pd.DataFrame) -> pd.Series:
        """
        Assign customer segments based on RFM scores.
        
        Args:
            rfm_df: DataFrame with RFM scores
            
        Returns:
            Series with customer segments
        """
        segments = []
        
        for _, row in rfm_df.iterrows():
            r_score = row['recency_score']
            f_score = row['frequency_score']
            m_score = row['monetary_score']
            rfm_total = row['rfm_score']
            
            # Champions: High recency, high frequency, high monetary
            if r_score >= 4 and f_score >= 4 and m_score >= 4:
                segments.append('Champions')
            # Loyal Customers: High frequency and monetary
            elif f_score >= 4 and m_score >= 3:
                segments.append('Loyal Customers')
            # Potential Loyalists: Recent customers with good frequency
            elif r_score >= 4 and f_score >= 3:
                segments.append('Potential Loyalists')
            # New Customers: Very recent, low frequency
            elif r_score >= 4 and f_score <= 2:
                segments.append('New Customers')
            # At Risk: Low recency, high frequency/monetary
            elif r_score <= 2 and f_score >= 3:
                segments.append('At Risk')
            # Lost Customers: Low recency, low frequency, low monetary
            else:
                segments.append('Lost Customers')
        
        return pd.Series(segments, index=rfm_df.index)
    
    def fit(self, df: pd.DataFrame, **kwargs) -> 'RFMSegmentationModel':
        """
        Fit the RFM segmentation model.
        
        Args:
            df: Input DataFrame with transaction data
            **kwargs: Additional arguments for calculate_rfm
            
        Returns:
            Self
        """
        logger.info("Fitting RFM segmentation model...")
        
        # Calculate RFM
        rfm_df = self.calculate_rfm(df, **kwargs)
        
        # Store model data
        self.model = {
            'rfm_data': rfm_df,
            'segment_counts': rfm_df['customer_segment'].value_counts().to_dict(),
            'segment_stats': rfm_df.groupby('customer_segment').agg({
                'recency': 'mean',
                'frequency': 'mean',
                'monetary': 'mean'
            }).to_dict()
        }
        
        # Create segment mapping
        self.segment_mapping = rfm_df.set_index('customer_id')['customer_segment'].to_dict()
        
        logger.info("RFM segmentation model fitted successfully")
        return self
    
    def predict(self, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
        """
        Predict customer segments.
        
        Args:
            df: Input DataFrame with transaction data
            **kwargs: Additional arguments for calculate_rfm
            
        Returns:
            DataFrame with customer segments
        """
        logger.info("Predicting customer segments...")
        
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Calculate RFM
        rfm_df = self.calculate_rfm(df, **kwargs)
        
        # Return segments
        return rfm_df[[self.feature_columns[0], 'customer_segment']]
    
    def evaluate(self, X: pd.DataFrame) -> Dict[str, float]:
        """
        Evaluate clustering quality using various metrics.
        
        Args:
            X: DataFrame with RFM features
            
        Returns:
            Dictionary with evaluation metrics
        """
        logger.info("Evaluating RFM segmentation...")
        
        # Prepare features
        features = X[self.feature_columns]
        
        # Create numeric labels for segments
        segment_labels = X['customer_segment'].astype('category').cat.codes
        
        # Calculate metrics
        metrics = {}
        
        try:
            metrics['silhouette_score'] = silhouette_score(features, segment_labels)
        except Exception as e:
            logger.warning(f"Could not calculate silhouette score: {e}")
            metrics['silhouette_score'] = None
        
        try:
            metrics['davies_bouldin_score'] = davies_bouldin_score(features, segment_labels)
        except Exception as e:
            logger.warning(f"Could not calculate Davies-Bouldin score: {e}")
            metrics['davies_bouldin_score'] = None
        
        try:
            metrics['calinski_harabasz_score'] = calinski_harabasz_score(features, segment_labels)
        except Exception as e:
            logger.warning(f"Could not calculate Calinski-Harabasz score: {e}")
            metrics['calinski_harabasz_score'] = None
        
        logger.info(f"Evaluation metrics: {metrics}")
        return metrics
    
    def save_model(self, filename: str = 'rfm_segmentation_model.pkl'):
        """
        Save the trained model to disk.
        
        Args:
            filename: Name of the file to save
        """
        logger.info(f"Saving model to {filename}...")
        
        model_data = {
            'model': self.model,
            'segment_mapping': self.segment_mapping,
            'feature_columns': self.feature_columns
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'rfm_segmentation_model.pkl'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.model = model_data['model']
        self.segment_mapping = model_data['segment_mapping']
        self.feature_columns = model_data['feature_columns']
        
        logger.info("Model loaded successfully")
    
    def get_segment_summary(self) -> pd.DataFrame:
        """
        Get a summary of customer segments.
        
        Returns:
            DataFrame with segment summary statistics
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        rfm_data = self.model['rfm_data']
        
        summary = rfm_data.groupby('customer_segment').agg({
            'customer_id': 'count',
            'recency': ['mean', 'median', 'std'],
            'frequency': ['mean', 'median', 'std'],
            'monetary': ['mean', 'median', 'std']
        }).reset_index()
        
        summary.columns = [
            'Segment', 'Count', 'Recency_Mean', 'Recency_Median', 'Recency_Std',
            'Frequency_Mean', 'Frequency_Median', 'Frequency_Std',
            'Monetary_Mean', 'Monetary_Median', 'Monetary_Std'
        ]
        
        return summary
    
    def get_segment_distribution(self) -> Dict[str, int]:
        """
        Get the distribution of customers across segments.
        
        Returns:
            Dictionary with segment counts
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        return self.model['segment_counts']


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    from data_pipeline.transformers import DataLoader
    
    base_path = Path(__file__).parent.parent
    loader = DataLoader(base_path)
    
    # Load processed OLIST data
    df = loader.load_csv(base_path / 'data/processed/olist/merged_dataset.csv')
    
    # Create and fit model
    model = RFMSegmentationModel(str(base_path))
    model.fit(df)
    
    # Get segment summary
    summary = model.get_segment_summary()
    print("\nSegment Summary:")
    print(summary)
    
    # Save model
    model.save_model()
