"""
Cold Start Forecasting Model
Cold start forecasting for new products using similar products and category-level forecasting.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
from typing import Dict, Tuple, Optional, List, Union
from datetime import datetime, timedelta
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
import sys

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("Scikit-learn library not installed. Install with: pip install scikit-learn")

logger = logging.getLogger(__name__)


class ColdStartModel:
    """
    Cold start forecasting model for new products with limited historical data.
    
    Features:
    - Similar product forecasting
    - Category-level forecasting
    - Feature similarity matching
    - Ensemble of similar products
    - Hierarchical forecasting
    """
    
    def __init__(
        self,
        base_path: str = None,
        similarity_threshold: float = 0.7,
        min_similar_products: int = 3,
        max_similar_products: int = 10
    ):
        """
        Initialize ColdStartModel.
        
        Args:
            base_path: Base directory path for the project
            similarity_threshold: Minimum similarity score for similar products
            min_similar_products: Minimum number of similar products required
            max_similar_products: Maximum number of similar products to use
        """
        if not SKLEARN_AVAILABLE:
            raise ImportError("Scikit-learn library is required. Install with: pip install scikit-learn")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'ml-engine/saved_models'
        self.models_path.mkdir(parents=True, exist_ok=True)
        
        self.similarity_threshold = similarity_threshold
        self.min_similar_products = min_similar_products
        self.max_similar_products = max_similar_products
        
        self.product_features = None
        self.category_models = {}
        self.scaler = None
        self.feature_columns = None
        self.target_column = None
        
        logger.info("ColdStartModel initialized")
    
    def prepare_product_features(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        category_col: str = 'product_category_name',
        feature_cols: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Prepare product-level features for similarity matching.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            category_col: Product category column name
            feature_cols: List of feature columns to use
            
        Returns:
            DataFrame with product features
        """
        logger.info("Preparing product features...")
        
        # Select features
        if feature_cols is None:
            feature_cols = [col for col in df.columns 
                          if col not in [product_id_col, category_col] 
                          and pd.api.types.is_numeric_dtype(df[col])]
        
        # Aggregate by product
        product_features = df.groupby(product_id_col).agg({
            **{col: ['mean', 'std', 'min', 'max'] for col in feature_cols if col in df.columns}
        }).reset_index()
        
        # Flatten column names
        product_features.columns = [
            f"{col[0]}_{col[1]}" if col[1] else col[0] 
            for col in product_features.columns
        ]
        
        # Add category if available
        if category_col in df.columns:
            category_map = df[[product_id_col, category_col]].drop_duplicates()
            product_features = product_features.merge(category_map, on=product_id_col, how='left')
        
        # Fill NaN values
        product_features = product_features.fillna(0)
        
        self.feature_columns = [col for col in product_features.columns if col != product_id_col]
        
        logger.info(f"Product features prepared: {len(product_features)} products")
        return product_features
    
    def find_similar_products(
        self,
        target_product_id: str,
        product_features: pd.DataFrame,
        product_id_col: str = 'product_id',
        category_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Find similar products based on feature similarity.
        
        Args:
            target_product_id: Target product ID
            product_features: DataFrame with product features
            product_id_col: Product ID column name
            category_col: Product category column name
            
        Returns:
            DataFrame with similar products and similarity scores
        """
        logger.info(f"Finding similar products for {target_product_id}...")
        
        # Get target product features
        target_row = product_features[product_features[product_id_col] == target_product_id]
        
        if len(target_row) == 0:
            logger.warning(f"Product {target_product_id} not found in features")
            return pd.DataFrame()
        
        target_features = target_row[self.feature_columns].values
        
        # Get other products
        other_products = product_features[product_features[product_id_col] != target_product_id]
        
        if len(other_products) == 0:
            logger.warning("No other products available for similarity")
            return pd.DataFrame()
        
        # Calculate similarity
        other_features = other_products[self.feature_columns].values
        
        # Scale features if needed
        if self.scaler is None:
            self.scaler = StandardScaler()
            all_features = np.vstack([target_features, other_features])
            self.scaler.fit(all_features)
        
        target_scaled = self.scaler.transform(target_features)
        other_scaled = self.scaler.transform(other_features)
        
        # Calculate cosine similarity
        similarities = cosine_similarity(target_scaled, other_scaled).flatten()
        
        # Create result DataFrame
        similar_products = other_products[[product_id_col]].copy()
        similar_products['similarity'] = similarities
        
        # Filter by threshold
        similar_products = similar_products[similar_products['similarity'] >= self.similarity_threshold]
        
        # Sort by similarity
        similar_products = similar_products.sort_values('similarity', ascending=False)
        
        # Limit to max similar products
        similar_products = similar_products.head(self.max_similar_products)
        
        logger.info(f"Found {len(similar_products)} similar products")
        return similar_products
    
    def fit_category_models(
        self,
        df: pd.DataFrame,
        category_col: str = 'product_category_name',
        target_col: str = 'demand',
        date_col: str = 'date'
    ) -> 'ColdStartModel':
        """
        Train category-level forecasting models.
        
        Args:
            df: Input DataFrame
            category_col: Category column name
            target_col: Target column name
            date_col: Date column name
            
        Returns:
            Self
        """
        logger.info("Training category-level models...")
        
        # Ensure date is datetime
        if date_col in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        
        # Train model for each category
        for category in df[category_col].unique():
            category_data = df[df[category_col] == category].copy()
            
            if len(category_data) < 30:  # Minimum data requirement
                logger.warning(f"Insufficient data for category {category}")
                continue
            
            try:
                # Prepare features
                X = category_data.drop(columns=[target_col, category_col, date_col] if date_col in category_data.columns else [target_col, category_col])
                X = X.select_dtypes(include=[np.number]).fillna(0)
                y = category_data[target_col].fillna(0)
                
                # Train model
                model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
                model.fit(X, y)
                
                self.category_models[category] = model
                logger.info(f"Category model trained for {category}")
                
            except Exception as e:
                logger.warning(f"Could not train model for category {category}: {e}")
        
        self.target_column = target_col
        
        logger.info(f"Category models trained for {len(self.category_models)} categories")
        return self
    
    def forecast_new_product(
        self,
        new_product_data: pd.DataFrame,
        historical_data: pd.DataFrame,
        product_id_col: str = 'product_id',
        category_col: str = 'product_category_name',
        target_col: str = 'demand',
        forecast_periods: int = 30
    ) -> pd.DataFrame:
        """
        Forecast demand for a new product.
        
        Args:
            new_product_data: Data for the new product
            historical_data: Historical data for similar products
            product_id_col: Product ID column name
            category_col: Product category column name
            target_col: Target column name
            forecast_periods: Number of periods to forecast
            
        Returns:
            DataFrame with forecast
        """
        logger.info("Forecasting for new product...")
        
        # Get product category
        if category_col in new_product_data.columns:
            category = new_product_data[category_col].iloc[0]
        else:
            category = None
        
        # Prepare product features
        product_features = self.prepare_product_features(
            historical_data,
            product_id_col,
            category_col
        )
        
        # Find similar products
        new_product_id = new_product_data[product_id_col].iloc[0]
        similar_products = self.find_similar_products(
            new_product_id,
            product_features,
            product_id_col,
            category_col
        )
        
        # Forecast using similar products
        if len(similar_products) >= self.min_similar_products:
            forecast = self._forecast_from_similar_products(
                similar_products,
                historical_data,
                product_id_col,
                target_col,
                forecast_periods
            )
        else:
            logger.warning("Insufficient similar products, using category forecast")
            forecast = self._forecast_from_category(
                category,
                new_product_data,
                target_col,
                forecast_periods
            )
        
        return forecast
    
    def _forecast_from_similar_products(
        self,
        similar_products: pd.DataFrame,
        historical_data: pd.DataFrame,
        product_id_col: str,
        target_col: str,
        forecast_periods: int
    ) -> pd.DataFrame:
        """
        Forecast using similar products.
        
        Args:
            similar_products: DataFrame with similar products
            historical_data: Historical data
            product_id_col: Product ID column name
            target_col: Target column name
            forecast_periods: Number of periods to forecast
            
        Returns:
            DataFrame with forecast
        """
        logger.info("Forecasting from similar products...")
        
        similar_product_ids = similar_products[product_id_col].tolist()
        similarities = similar_products['similarity'].tolist()
        
        # Get historical data for similar products
        similar_data = historical_data[historical_data[product_id_col].isin(similar_product_ids)]
        
        # Aggregate demand by date
        if 'date' in similar_data.columns:
            similar_data['date'] = pd.to_datetime(similar_data['date'], errors='coerce')
            demand_by_date = similar_data.groupby('date')[target_col].sum().reset_index()
        else:
            demand_by_date = similar_data.groupby(similar_data.index)[target_col].sum().reset_index()
            demand_by_date.columns = ['date', target_col]
        
        # Calculate weighted average demand
        weighted_demand = []
        for _, row in demand_by_date.iterrows():
            product_demand = historical_data[
                historical_data[product_id_col].isin(similar_product_ids)
            ].groupby(product_id_col)[target_col].sum()
            
            # Weight by similarity
            weights = {pid: sim for pid, sim in zip(similar_product_ids, similarities)}
            weighted_sum = sum(product_demand.get(pid, 0) * weights.get(pid, 0) for pid in similar_product_ids)
            total_weight = sum(weights.values())
            
            weighted_demand.append(weighted_sum / total_weight if total_weight > 0 else 0)
        
        demand_by_date['forecast'] = weighted_demand
        
        # Simple trend extrapolation for forecast
        if len(demand_by_date) > 1:
            last_demand = demand_by_date['forecast'].iloc[-1]
            trend = (demand_by_date['forecast'].iloc[-1] - demand_by_date['forecast'].iloc[-2])
            
            forecast_dates = pd.date_range(
                start=demand_by_date['date'].iloc[-1] + timedelta(days=1),
                periods=forecast_periods,
                freq='D'
            )
            
            forecast_values = [last_demand + trend * (i + 1) for i in range(forecast_periods)]
            
            forecast_df = pd.DataFrame({
                'date': forecast_dates,
                'forecast': forecast_values
            })
        else:
            # Use last value if insufficient data
            last_demand = demand_by_date['forecast'].iloc[-1] if len(demand_by_date) > 0 else 0
            forecast_dates = pd.date_range(
                start=pd.Timestamp.now(),
                periods=forecast_periods,
                freq='D'
            )
            forecast_df = pd.DataFrame({
                'date': forecast_dates,
                'forecast': [last_demand] * forecast_periods
            })
        
        return forecast_df
    
    def _forecast_from_category(
        self,
        category: str,
        new_product_data: pd.DataFrame,
        target_col: str,
        forecast_periods: int
    ) -> pd.DataFrame:
        """
        Forecast using category-level model.
        
        Args:
            category: Product category
            new_product_data: Data for new product
            target_col: Target column name
            forecast_periods: Number of periods to forecast
            
        Returns:
            DataFrame with forecast
        """
        logger.info(f"Forecasting from category {category}...")
        
        if category not in self.category_models:
            logger.warning(f"No model for category {category}")
            # Return default forecast
            forecast_dates = pd.date_range(
                start=pd.Timestamp.now(),
                periods=forecast_periods,
                freq='D'
            )
            return pd.DataFrame({
                'date': forecast_dates,
                'forecast': [0] * forecast_periods
            })
        
        # Use category model for prediction
        model = self.category_models[category]
        
        # Prepare features
        X = new_product_data.drop(columns=[target_col, 'product_category_name'] if 'product_category_name' in new_product_data.columns else [target_col])
        X = X.select_dtypes(include=[np.number]).fillna(0)
        
        # Predict
        forecast_value = model.predict(X)[0]
        
        # Create forecast DataFrame
        forecast_dates = pd.date_range(
            start=pd.Timestamp.now(),
            periods=forecast_periods,
            freq='D'
        )
        
        forecast_df = pd.DataFrame({
            'date': forecast_dates,
            'forecast': [forecast_value] * forecast_periods
        })
        
        return forecast_df
    
    def evaluate(
        self,
        df: pd.DataFrame,
        product_id_col: str = 'product_id',
        category_col: str = 'product_category_name',
        target_col: str = 'demand',
        test_size: float = 0.2
    ) -> Dict[str, float]:
        """
        Evaluate cold start model using leave-one-out cross-validation.
        
        Args:
            df: Input DataFrame
            product_id_col: Product ID column name
            category_col: Category column name
            target_col: Target column name
            test_size: Proportion of products to use for testing
            
        Returns:
            Dictionary with evaluation metrics
        """
        logger.info("Evaluating cold start model...")
        
        # Get unique products
        unique_products = df[product_id_col].unique()
        n_test = int(len(unique_products) * test_size)
        
        # Randomly select test products
        np.random.shuffle(unique_products)
        test_products = unique_products[:n_test]
        
        predictions = []
        actuals = []
        
        for product_id in test_products:
            # Get product data
            product_data = df[df[product_id_col] == product_id].head(1)
            historical_data = df[df[product_id_col] != product_id]
            
            # Forecast
            try:
                forecast = self.forecast_new_product(
                    product_data,
                    historical_data,
                    product_id_col,
                    category_col,
                    target_col,
                    forecast_periods=1
                )
                
                predicted = forecast['forecast'].iloc[0]
                actual = df[df[product_id_col] == product_id][target_col].mean()
                
                predictions.append(predicted)
                actuals.append(actual)
            except Exception as e:
                logger.warning(f"Could not forecast for product {product_id}: {e}")
                continue
        
        if len(predictions) == 0:
            logger.warning("No successful predictions")
            return {'mae': np.nan, 'rmse': np.nan, 'mape': np.nan, 'r2': np.nan}
        
        # Calculate metrics
        metrics = self._calculate_metrics(np.array(actuals), np.array(predictions))
        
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
        # Remove NaN values
        mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
        y_true = y_true[mask]
        y_pred = y_pred[mask]
        
        # MAE
        mae = mean_absolute_error(y_true, y_pred)
        
        # RMSE
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        
        # MAPE
        mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100
        
        # R²
        r2 = r2_score(y_true, y_pred)
        
        return {
            'mae': mae,
            'rmse': rmse,
            'mape': mape,
            'r2': r2
        }
    
    def save_model(self, filename: str = 'cold_start_model.pkl'):
        """
        Save the trained model to disk.
        
        Args:
            filename: Name of the file to save
        """
        logger.info(f"Saving model to {filename}...")
        
        model_data = {
            'category_models': self.category_models,
            'scaler': self.scaler,
            'feature_columns': self.feature_columns,
            'target_column': self.target_column,
            'similarity_threshold': self.similarity_threshold,
            'min_similar_products': self.min_similar_products,
            'max_similar_products': self.max_similar_products
        }
        
        joblib.dump(model_data, self.models_path / filename)
        logger.info("Model saved successfully")
    
    def load_model(self, filename: str = 'cold_start_model.pkl'):
        """
        Load a trained model from disk.
        
        Args:
            filename: Name of the file to load
        """
        logger.info(f"Loading model from {filename}...")
        
        model_data = joblib.load(self.models_path / filename)
        
        self.category_models = model_data['category_models']
        self.scaler = model_data['scaler']
        self.feature_columns = model_data['feature_columns']
        self.target_column = model_data['target_column']
        self.similarity_threshold = model_data['similarity_threshold']
        self.min_similar_products = model_data['min_similar_products']
        self.max_similar_products = model_data['max_similar_products']
        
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
    model = ColdStartModel(str(base_path))
    model.fit_category_models(df)
    
    # Evaluate model
    metrics = model.evaluate(df)
    print(f"\nEvaluation Metrics:")
    print(metrics)
    
    # Save model
    model.save_model()
