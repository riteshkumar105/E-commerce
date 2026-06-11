"""
K-Prototypes Clustering Model
Customer segmentation using K-Prototypes clustering for mixed data types.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, Tuple, Optional, List
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from kmodes.kprototypes import KPrototypes
    KPROTOTYPES_AVAILABLE = True
except ImportError:
    KPROTOTYPES_AVAILABLE = False
    logging.warning("kmodes library not installed. K-Prototypes model will not be available.")

logger = logging.getLogger(__name__)


class KPrototypesSegmentationModel:
    """
    K-Prototypes clustering model for customer segmentation with mixed data types.
    """
    
    def __init__(self, base_path: str = None, n_clusters: int = 6):
        """
        Initialize KPrototypesSegmentationModel.
        
        Args:
            base_path: Base directory path for the project
            n_clusters: Number of clusters to create
        """
        if not KPROTOTYPES_AVAILABLE:
            raise ImportError("kmodes library is required. Install with: pip install kmodes")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.n_clusters = n_clusters
        self.model = None
        self.scaler = None
        self.label_encoders = None
        self.feature_columns = None
        self.numeric_columns = None
        self.categorical_columns = None
        self.categorical_indices = None
        self.segment_mapping = None
        self.segment_names = None
        
        logger.info(f"KPrototypesSegmentationModel initialized with {n_clusters} clusters")
    
    def prepare_features(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value',
        include_categorical: bool = True
    ) -> pd.DataFrame:
        """
        Prepare features for clustering (numeric and categorical).
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            include_categorical: Whether to include categorical features
            
        Returns:
            DataFrame with prepared features
        """
        logger.info("Preparing features for K-Prototypes clustering...")
        
        # Ensure date column is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Calculate RFM metrics
        from datetime import datetime, timedelta
        reference_date = df[date_col].max() + timedelta(days=1)
        
        features = df.groupby(customer_id_col).agg({
            date_col: lambda x: (reference_date - x.max()).days,  # Recency
            'order_id': 'nunique',  # Frequency
            value_col: ['sum', 'mean', 'std'],  # Monetary metrics
            'price': ['mean', 'std']  # Price metrics
        }).reset_index()
        
        # Flatten column names
        features.columns = [
            customer_id_col, 'recency', 'frequency',
            'monetary_sum', 'monetary_mean', 'monetary_std',
            'price_mean', 'price_std'
        ]
        
        # Add categorical features if requested
        if include_categorical:
            # Most common state
            if 'customer_state' in df.columns:
                most_common_state = df.groupby(customer_id_col)['customer_state'].agg(
                    lambda x: x.mode()[0] if len(x.mode()) > 0 else 'Unknown'
                )
                features = features.merge(
                    most_common_state.reset_index(),
                    on=customer_id_col,
                    how='left'
                )
            
            # Most common product category
            if 'product_category_name' in df.columns:
                most_common_category = df.groupby(customer_id_col)['product_category_name'].agg(
                    lambda x: x.mode()[0] if len(x.mode()) > 0 else 'Unknown'
                )
                features = features.merge(
                    most_common_category.reset_index(),
                    on=customer_id_col,
                    how='left'
                )
        
        # Fill NaN values
        features = features.fillna(0)
        
        # Identify numeric and categorical columns
        self.numeric_columns = [
            col for col in features.columns 
            if col != customer_id_col and pd.api.types.is_numeric_dtype(features[col])
        ]
        
        self.categorical_columns = [
            col for col in features.columns 
            if col != customer_id_col and not pd.api.types.is_numeric_dtype(features[col])
        ]
        
        self.feature_columns = self.numeric_columns + self.categorical_columns
        
        logger.info(f"Features prepared: {len(features)} customers, "
                   f"{len(self.numeric_columns)} numeric, {len(self.categorical_columns)} categorical")
        return features
    
    def fit(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value',
        scale_features: bool = True,
        random_state: int = 42,
        max_iter: int = 100
    ) -> 'KPrototypesSegmentationModel':
        """
        Fit the K-Prototypes clustering model.
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            scale_features: Whether to scale numeric features
            random_state: Random state for reproducibility
            max_iter: Maximum number of iterations
            
        Returns:
            Self
        """
        logger.info("Fitting K-Prototypes clustering model...")
        
        # Prepare features
        features_df = self.prepare_features(df, customer_id_col, date_col, value_col)
        
        # Extract customer IDs
        customer_ids = features_df[customer_id_col].values
        
        # Separate numeric and categorical features
        X_numeric = features_df[self.numeric_columns].values
        X_categorical = features_df[self.categorical_columns].values if self.categorical_columns else None
        
        # Scale numeric features if requested
        if scale_features and len(self.numeric_columns) > 0:
            self.scaler = StandardScaler()
            X_numeric_scaled = self.scaler.fit_transform(X_numeric)
        else:
            X_numeric_scaled = X_numeric
        
        # Encode categorical features
        if X_categorical is not None and len(self.categorical_columns) > 0:
            self.label_encoders = {}
            X_categorical_encoded = np.zeros_like(X_categorical, dtype=float)
            
            for i, col in enumerate(self.categorical_columns):
                le = LabelEncoder()
                X_categorical_encoded[:, i] = le.fit_transform(X_categorical[:, i].astype(str))
                self.label_encoders[col] = le
        else:
            X_categorical_encoded = None
        
        # Combine features
        if X_categorical_encoded is not None:
            X_combined = np.hstack([X_numeric_scaled, X_categorical_encoded])
            # Indices of categorical columns in combined array
            self.categorical_indices = list(range(len(self.numeric_columns), X_combined.shape[1]))
        else:
            X_combined = X_numeric_scaled
            self.categorical_indices = []
        
        # Fit K-Prototypes
        self.model = KPrototypes(
            n_clusters=self.n_clusters,
            random_state=random_state,
            max_iter=max_iter,
            n_init=10
        )
        
        if self.categorical_indices:
            segments = self.model.fit_predict(X_combined, categorical=self.categorical_indices)
        else:
            segments = self.model.fit_predict(X_combined)
        
        # Assign segments
        self.segment_mapping = dict(zip(customer_ids, segments))
        
        # Assign segment names based on cluster characteristics
        self.segment_names = self._assign_segment_names(features_df, segments)
        
        logger.info("K-Prototypes clustering model fitted successfully")
        return self
    
    def _assign_segment_names(
        self,
        features_df: pd.DataFrame,
        segments: np.ndarray
    ) -> Dict[int, str]:
        """
        Assign meaningful names to segments based on cluster characteristics.
        
        Args:
            features_df: DataFrame with features
            segments: Cluster labels
            
        Returns:
            Dictionary mapping cluster IDs to segment names
        """
        features_df['cluster'] = segments
        
        # Calculate cluster statistics
        cluster_stats = features_df.groupby('cluster').agg({
            'recency': 'mean',
            'frequency': 'mean',
            'monetary_sum': 'mean'
        }).reset_index()
        
        # Sort clusters by monetary value
        cluster_stats = cluster_stats.sort_values('monetary_sum', ascending=False)
        
        # Assign segment names
        segment_names = {}
        for idx, row in cluster_stats.iterrows():
            cluster_id = int(row['cluster'])
            recency = row['recency']
            frequency = row['frequency']
            monetary = row['monetary_sum']
            
            if recency < 30 and frequency > 5 and monetary > cluster_stats['monetary_sum'].quantile(0.75):
                segment_names[cluster_id] = 'Champions'
            elif frequency > 3 and monetary > cluster_stats['monetary_sum'].quantile(0.5):
                segment_names[cluster_id] = 'Loyal Customers'
            elif recency < 60 and frequency > 2:
                segment_names[cluster_id] = 'Potential Loyalists'
            elif recency < 30 and frequency <= 2:
                segment_names[cluster_id] = 'New Customers'
            elif recency > 90 and frequency > 2:
                segment_names[cluster_id] = 'At Risk'
            else:
                segment_names[cluster_id] = 'Lost Customers'
        
        return segment_names
    
    def predict(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value'
    ) -> pd.DataFrame:
        """
        Predict customer segments.
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            
        Returns:
            DataFrame with customer segments
        """
        logger.info("Predicting customer segments...")
        
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Prepare features
        features_df = self.prepare_features(df, customer_id_col, date_col, value_col)
        
        # Extract customer IDs
        customer_ids = features_df[customer_id_col].values
        
        # Separate numeric and categorical features
        X_numeric = features_df[self.numeric_columns].values
        X_categorical = features_df[self.categorical_columns].values if self.categorical_columns else None
        
        # Scale numeric features if scaler exists
        if self.scaler is not None:
            X_numeric_scaled = self.scaler.transform(X_numeric)
        else:
            X_numeric_scaled = X_numeric
        
        # Encode categorical features
        if X_categorical is not None and self.label_encoders is not None:
            X_categorical_encoded = np.zeros_like(X_categorical, dtype=float)
            
            for i, col in enumerate(self.categorical_columns):
                if col in self.label_encoders:
                    le = self.label_encoders[col]
                    # Handle unseen categories
                    X_categorical_encoded[:, i] = le.transform(
                        [str(x) if str(x) in le.classes_ else le.classes_[0] 
                         for x in X_categorical[:, i]]
                    )
        else:
            X_categorical_encoded = None
        
        # Combine features
        if X_categorical_encoded is not None:
            X_combined = np.hstack([X_numeric_scaled, X_categorical_encoded])
        else:
            X_combined = X_numeric_scaled
        
        # Predict segments
        if self.categorical_indices:
            segments = self.model.predict(X_combined, categorical=self.categorical_indices)
        else:
            segments = self.model.predict(X_combined)
        
        # Create result DataFrame
        result = pd.DataFrame({
            customer_id_col: customer_ids,
            'cluster': segments,
            'segment': [self.segment_names.get(s, 'Unknown') for s in segments]
        })
        
        return result
    
    def evaluate(self, X: pd.DataFrame) -> Dict[str, float]:
        """
        Evaluate clustering quality using various metrics.
        
        Args:
            X: DataFrame with features
            
        Returns:
            Dictionary with evaluation metrics
        """
        logger.info("Evaluating K-Prototypes clustering...")
        
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Extract features
        X_numeric = X[self.numeric_columns].values
        X_categorical = X[self.categorical_columns].values if self.categorical_columns else None
        
        # Scale numeric features if scaler exists
        if self.scaler is not None:
            X_numeric_scaled = self.scaler.transform(X_numeric)
        else:
            X_numeric_scaled = X_numeric
        
        # Encode categorical features
        if X_categorical is not None and self.label_encoders is not None:
            X_categorical_encoded = np.zeros_like(X_categorical, dtype=float)
            
            for i, col in enumerate(self.categorical_columns):
                if col in self.label_encoders:
                    le = self.label_encoders[col]
                    X_categorical_encoded[:, i] = le.transform(
                        [str(x) if str(x) in le.classes_ else le.classes_[0] 
                         for x in X_categorical[:, i]]
                    )
        else:
            X_categorical_encoded = None
        
        # Combine features
        if X_categorical_encoded is not None:
            X_combined = np.hstack([X_numeric_scaled, X_categorical_encoded])
        else:
            X_combined = X_numeric_scaled
        
        # Get cluster labels
        if self.categorical_indices:
            labels = self.model.predict(X_combined, categorical=self.categorical_indices)
        else:
            labels = self.model.predict(X_combined)
        
        # Calculate metrics (using only numeric features for sklearn metrics)
        metrics = {}
        
        try:
            metrics['silhouette_score'] = silhouette_score(X_numeric_scaled, labels)
        except Exception as e:
            logger.warning(f"Could not calculate silhouette score: {e}")
            metrics['silhouette_score'] = None
        
        try:
            metrics['davies_bouldin_score'] = davies_bouldin_score(X_numeric_scaled, labels)
        except Exception as e:
            logger.warning(f"Could not calculate Davies-Bouldin score: {e}")
            metrics['davies_bouldin_score'] = None
        
        try:
            metrics['calinski_harabasz_score'] = calinski_harabasz_score(X_numeric_scaled, labels)
        except Exception as e:
            logger.warning(f"Could not calculate Calinski-Harabasz score: {e}")
            metrics['calinski_harabasz_score'] = None
        
        # Add cost (K-Prototypes specific)
        metrics['cost'] = self.model.cost_
        
        logger.info(f"Evaluation metrics: {metrics}")
        return metrics
    
    def find_optimal_clusters(
        self,
        df: pd.DataFrame,
        customer_id_col: str = 'customer_id',
        date_col: str = 'order_purchase_timestamp',
        value_col: str = 'order_value',
        max_clusters: int = 10,
        scale_features: bool = True,
        random_state: int = 42
    ) -> Tuple[List[int], List[float]]:
        """
        Find optimal number of clusters using cost analysis.
        
        Args:
            df: Input DataFrame with transaction data
            customer_id_col: Customer ID column name
            date_col: Date column name
            value_col: Transaction value column name
            max_clusters: Maximum number of clusters to try
            scale_features: Whether to scale features
            random_state: Random state for reproducibility
            
        Returns:
            Tuple of (cluster_range, costs)
        """
        logger.info("Finding optimal number of clusters...")
        
        # Prepare features
        features_df = self.prepare_features(df, customer_id_col, date_col, value_col)
        
        # Extract features
        X_numeric = features_df[self.numeric_columns].values
        X_categorical = features_df[self.categorical_columns].values if self.categorical_columns else None
        
        # Scale numeric features if requested
        if scale_features:
            scaler = StandardScaler()
            X_numeric_scaled = scaler.fit_transform(X_numeric)
        else:
            X_numeric_scaled = X_numeric
        
        # Encode categorical features
        if X_categorical is not None:
            label_encoders = {}
            X_categorical_encoded = np.zeros_like(X_categorical, dtype=float)
            
            for i, col in enumerate(self.categorical_columns):
                le = LabelEncoder()
                X_categorical_encoded[:, i] = le.fit_transform(X_categorical[:, i].astype(str))
                label_encoders[col] = le
        else:
            X_categorical_encoded = None
        
        # Combine features
        if X_categorical_encoded is not None:
            X_combined = np.hstack([X_numeric_scaled, X_categorical_encoded])
            categorical_indices = list(range(len(self.numeric_columns), X_combined.shape[1]))
        else:
            X_combined = X_numeric_scaled
            categorical_indices = []
        
        cluster_range = range(2, max_clusters + 1)
        costs = []
        
        for n_clusters in cluster_range:
            kproto = KPrototypes(
                n_clusters=n_clusters,
                random_state=random_state,
                max_iter=100,
                n_init=5
            )
            
            if categorical_indices:
                kproto.fit(X_combined, categorical=categorical_indices)
            else:
                kproto.fit(X_combined)
            
            costs.append(kproto.cost_)
        
        logger.info("Optimal cluster analysis completed")
        return list(cluster_range), costs
    
    def save_model(self, filename: str = 'kprototypes_segmentation_model.pkl'):
        """
        Save the trained model to disk.
        
        Args:
            filename: Name of the file to save
        """
        logger.info(f"Saving model to {filename}...")
        
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_columns': self.feature_columns,
            'numeric_columns': self.numeric_columns,
            'categorical_columns': self.categorical_columns,
            'categorical_indices': self.categorical_indices,
            'segment_mapping': self.segment_mapping,
            'segment_names': self.segment_names,
            'n_clusters': self.n_clusters
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'kprototypes_segmentation_model.pkl'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_columns = model_data['feature_columns']
        self.numeric_columns = model_data['numeric_columns']
        self.categorical_columns = model_data['categorical_columns']
        self.categorical_indices = model_data['categorical_indices']
        self.segment_mapping = model_data['segment_mapping']
        self.segment_names = model_data['segment_names']
        self.n_clusters = model_data['n_clusters']
        
        logger.info("Model loaded successfully")
    
    def get_segment_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Get a summary of customer segments.
        
        Args:
            df: Input DataFrame with transaction data
            
        Returns:
            DataFrame with segment summary statistics
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Predict segments
        predictions = self.predict(df)
        
        # Prepare features for summary
        features_df = self.prepare_features(df)
        features_df['segment'] = predictions['segment']
        
        # Calculate summary statistics
        summary = features_df.groupby('segment').agg({
            'customer_id': 'count',
            'recency': ['mean', 'median', 'std'],
            'frequency': ['mean', 'median', 'std'],
            'monetary_sum': ['mean', 'median', 'std']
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
        if self.segment_mapping is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        # Count segments
        segment_counts = {}
        for cluster_id in self.segment_mapping.values():
            segment_name = self.segment_names.get(cluster_id, 'Unknown')
            segment_counts[segment_name] = segment_counts.get(segment_name, 0) + 1
        
        return segment_counts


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
    model = KPrototypesSegmentationModel(str(base_path), n_clusters=6)
    model.fit(df)
    
    # Get segment summary
    summary = model.get_segment_summary(df)
    print("\nSegment Summary:")
    print(summary)
    
    # Evaluate model
    features_df = model.prepare_features(df)
    metrics = model.evaluate(features_df)
    print("\nEvaluation Metrics:")
    print(metrics)
    
    # Save model
    model.save_model()
