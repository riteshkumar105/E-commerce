"""
Model Explanation Generator
Generates explanations for different model types: demand forecasts, customer segments, sentiment predictions, product recommendations.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import json
import sys

from .shap_explainer import SHAPExplainer
from .lime_explainer import LIMEExplainer
from .feature_importance import FeatureImportanceAnalyzer

logger = logging.getLogger(__name__)


class ModelExplanationGenerator:
    """
    Unified explanation generator for different model types.
    
    Features:
    - Demand forecast explanations
    - Customer segment explanations
    - Sentiment prediction explanations
    - Product recommendation explanations
    - Explanation logging
    - Visual and textual explanations
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ModelExplanationGenerator.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.explanation_logs_path = self.base_path / 'ml-engine/logs/explanations'
        self.explanation_logs_path.mkdir(parents=True, exist_ok=True)
        
        self.shap_explainer = None
        self.lime_explainer = None
        self.importance_analyzer = FeatureImportanceAnalyzer(str(base_path))
        
        logger.info("ModelExplanationGenerator initialized")
    
    def explain_demand_forecast(
        self,
        model: Any,
        instance: pd.DataFrame,
        feature_names: List[str],
        method: str = 'shap'
    ) -> Dict[str, Any]:
        """
        Generate explanation for demand forecast prediction.
        
        Args:
            model: Trained forecasting model
            instance: Instance to explain
            feature_names: List of feature names
            method: Explanation method ('shap' or 'lime')
            
        Returns:
            Dictionary with explanation data
        """
        logger.info("Generating demand forecast explanation...")
        
        explanation = {
            'model_type': 'demand_forecast',
            'method': method,
            'timestamp': datetime.now().isoformat(),
            'instance_id': instance.index[0] if len(instance) == 1 else 'batch'
        }
        
        try:
            if method == 'shap':
                if self.shap_explainer is None:
                    self.shap_explainer = SHAPExplainer(str(self.base_path))
                
                # Fit explainer if not fitted
                if self.shap_explainer.explainer is None:
                    # Need training data - use instance as fallback
                    self.shap_explainer.fit(model, instance, explainer_type='kernel')
                
                shap_exp = self.shap_explainer.explain_instance(instance)
                explanation.update(shap_exp)
                
            elif method == 'lime':
                if self.lime_explainer is None:
                    self.lime_explainer = LIMEExplainer(str(self.base_path))
                
                # Fit explainer if not fitted
                if self.lime_explainer.explainer is None:
                    self.lime_explainer.fit(model, instance, mode='regression')
                
                lime_exp = self.lime_explainer.explain_instance(instance)
                explanation.update(lime_exp)
            
            # Add textual explanation
            explanation['textual_explanation'] = self._generate_textual_explanation(
                explanation, 'demand_forecast'
            )
            
            logger.info("Demand forecast explanation generated")
            
        except Exception as e:
            logger.error(f"Error generating demand forecast explanation: {e}")
            explanation['error'] = str(e)
        
        # Log explanation
        self._log_explanation(explanation, 'demand_forecast')
        
        return explanation
    
    def explain_customer_segment(
        self,
        model: Any,
        instance: pd.DataFrame,
        feature_names: List[str],
        segment_names: Optional[List[str]] = None,
        method: str = 'shap'
    ) -> Dict[str, Any]:
        """
        Generate explanation for customer segment assignment.
        
        Args:
            model: Trained segmentation model
            instance: Instance to explain
            feature_names: List of feature names
            segment_names: Names of customer segments
            method: Explanation method ('shap' or 'lime')
            
        Returns:
            Dictionary with explanation data
        """
        logger.info("Generating customer segment explanation...")
        
        explanation = {
            'model_type': 'customer_segment',
            'method': method,
            'timestamp': datetime.now().isoformat(),
            'instance_id': instance.index[0] if len(instance) == 1 else 'batch'
        }
        
        try:
            if method == 'shap':
                if self.shap_explainer is None:
                    self.shap_explainer = SHAPExplainer(str(self.base_path))
                
                if self.shap_explainer.explainer is None:
                    self.shap_explainer.fit(model, instance, explainer_type='kernel')
                
                shap_exp = self.shap_explainer.explain_instance(instance)
                explanation.update(shap_exp)
                
            elif method == 'lime':
                if self.lime_explainer is None:
                    self.lime_explainer = LIMEExplainer(str(self.base_path))
                
                if self.lime_explainer.explainer is None:
                    self.lime_explainer.fit(
                        model, instance, mode='classification',
                        class_names=segment_names or ['Segment 0', 'Segment 1']
                    )
                
                lime_exp = self.lime_explainer.explain_instance(instance)
                explanation.update(lime_exp)
            
            # Add textual explanation
            explanation['textual_explanation'] = self._generate_textual_explanation(
                explanation, 'customer_segment'
            )
            
            logger.info("Customer segment explanation generated")
            
        except Exception as e:
            logger.error(f"Error generating customer segment explanation: {e}")
            explanation['error'] = str(e)
        
        # Log explanation
        self._log_explanation(explanation, 'customer_segment')
        
        return explanation
    
    def explain_sentiment_prediction(
        self,
        model: Any,
        instance: pd.DataFrame,
        feature_names: List[str],
        sentiment_labels: Optional[List[str]] = None,
        method: str = 'lime'
    ) -> Dict[str, Any]:
        """
        Generate explanation for sentiment prediction.
        
        Args:
            model: Trained sentiment model
            instance: Instance to explain (text features)
            feature_names: List of feature names
            sentiment_labels: Sentiment labels (positive, negative, neutral)
            method: Explanation method ('shap' or 'lime')
            
        Returns:
            Dictionary with explanation data
        """
        logger.info("Generating sentiment prediction explanation...")
        
        explanation = {
            'model_type': 'sentiment_prediction',
            'method': method,
            'timestamp': datetime.now().isoformat(),
            'instance_id': instance.index[0] if len(instance) == 1 else 'batch'
        }
        
        try:
            if method == 'lime':
                if self.lime_explainer is None:
                    self.lime_explainer = LIMEExplainer(str(self.base_path))
                
                if self.lime_explainer.explainer is None:
                    self.lime_explainer.fit(
                        model, instance, mode='classification',
                        class_names=sentiment_labels or ['Negative', 'Neutral', 'Positive']
                    )
                
                lime_exp = self.lime_explainer.explain_instance(instance)
                explanation.update(lime_exp)
                
            elif method == 'shap':
                if self.shap_explainer is None:
                    self.shap_explainer = SHAPExplainer(str(self.base_path))
                
                if self.shap_explainer.explainer is None:
                    self.shap_explainer.fit(model, instance, explainer_type='kernel')
                
                shap_exp = self.shap_explainer.explain_instance(instance)
                explanation.update(shap_exp)
            
            # Add textual explanation
            explanation['textual_explanation'] = self._generate_textual_explanation(
                explanation, 'sentiment_prediction'
            )
            
            logger.info("Sentiment prediction explanation generated")
            
        except Exception as e:
            logger.error(f"Error generating sentiment prediction explanation: {e}")
            explanation['error'] = str(e)
        
        # Log explanation
        self._log_explanation(explanation, 'sentiment_prediction')
        
        return explanation
    
    def explain_product_recommendation(
        self,
        model: Any,
        instance: pd.DataFrame,
        feature_names: List[str],
        recommended_products: List[str],
        method: str = 'lime'
    ) -> Dict[str, Any]:
        """
        Generate explanation for product recommendation.
        
        Args:
            model: Trained recommendation model
            instance: Instance to explain (user features)
            feature_names: List of feature names
            recommended_products: List of recommended product IDs
            method: Explanation method ('shap' or 'lime')
            
        Returns:
            Dictionary with explanation data
        """
        logger.info("Generating product recommendation explanation...")
        
        explanation = {
            'model_type': 'product_recommendation',
            'method': method,
            'timestamp': datetime.now().isoformat(),
            'instance_id': instance.index[0] if len(instance) == 1 else 'batch',
            'recommended_products': recommended_products
        }
        
        try:
            if method == 'lime':
                if self.lime_explainer is None:
                    self.lime_explainer = LIMEExplainer(str(self.base_path))
                
                if self.lime_explainer.explainer is None:
                    self.lime_explainer.fit(model, instance, mode='regression')
                
                lime_exp = self.lime_explainer.explain_instance(instance)
                explanation.update(lime_exp)
                
            elif method == 'shap':
                if self.shap_explainer is None:
                    self.shap_explainer = SHAPExplainer(str(self.base_path))
                
                if self.shap_explainer.explainer is None:
                    self.shap_explainer.fit(model, instance, explainer_type='kernel')
                
                shap_exp = self.shap_explainer.explain_instance(instance)
                explanation.update(shap_exp)
            
            # Add textual explanation
            explanation['textual_explanation'] = self._generate_textual_explanation(
                explanation, 'product_recommendation'
            )
            
            logger.info("Product recommendation explanation generated")
            
        except Exception as e:
            logger.error(f"Error generating product recommendation explanation: {e}")
            explanation['error'] = str(e)
        
        # Log explanation
        self._log_explanation(explanation, 'product_recommendation')
        
        return explanation
    
    def _generate_textual_explanation(
        self,
        explanation: Dict[str, Any],
        model_type: str
    ) -> str:
        """
        Generate textual explanation from explanation data.
        
        Args:
            explanation: Explanation dictionary
            model_type: Type of model
            
        Returns:
            Textual explanation
        """
        text_parts = []
        
        if model_type == 'demand_forecast':
            text_parts.append("Demand Forecast Explanation:")
            text_parts.append(f"Predicted demand: {explanation.get('predicted_value', 'N/A')}")
            text_parts.append("\nKey factors influencing the forecast:")
            
            for feature in explanation.get('top_features', [])[:5]:
                direction = "increases" if feature.get('shap_value', 0) > 0 else "decreases"
                text_parts.append(f"- {feature['feature']}: {direction} demand")
        
        elif model_type == 'customer_segment':
            text_parts.append("Customer Segment Explanation:")
            text_parts.append(f"Predicted segment: {explanation.get('predicted_class', 'N/A')}")
            text_parts.append(f"Confidence: {explanation.get('score', 0):.2f}")
            text_parts.append("\nKey factors for this segment:")
            
            for feature in explanation.get('top_features', [])[:5]:
                direction = "increases" if feature.get('weight', 0) > 0 else "decreases"
                text_parts.append(f"- {feature['feature']}: {direction} likelihood of this segment")
        
        elif model_type == 'sentiment_prediction':
            text_parts.append("Sentiment Prediction Explanation:")
            text_parts.append(f"Predicted sentiment: {explanation.get('predicted_class', 'N/A')}")
            text_parts.append(f"Confidence: {explanation.get('score', 0):.2f}")
            text_parts.append("\nKey sentiment indicators:")
            
            for feature in explanation.get('top_features', [])[:5]:
                direction = "positive" if feature.get('weight', 0) > 0 else "negative"
                text_parts.append(f"- {feature['feature']}: {direction} sentiment indicator")
        
        elif model_type == 'product_recommendation':
            text_parts.append("Product Recommendation Explanation:")
            text_parts.append(f"Recommended products: {', '.join(explanation.get('recommended_products', []))}")
            text_parts.append("\nKey factors for these recommendations:")
            
            for feature in explanation.get('top_features', [])[:5]:
                direction = "increases" if feature.get('weight', 0) > 0 else "decreases"
                text_parts.append(f"- {feature['feature']}: {direction} recommendation score")
        
        return "\n".join(text_parts)
    
    def _log_explanation(
        self,
        explanation: Dict[str, Any],
        model_type: str
    ):
        """
        Log explanation to file.
        
        Args:
            explanation: Explanation dictionary
            model_type: Type of model
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_file = self.explanation_logs_path / f'{model_type}_{timestamp}.json'
            
            with open(log_file, 'w') as f:
                json.dump(explanation, f, indent=2, default=str)
            
            logger.info(f"Explanation logged to {log_file}")
        except Exception as e:
            logger.error(f"Error logging explanation: {e}")
    
    def get_explanation_history(
        self,
        model_type: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get explanation history for a model type.
        
        Args:
            model_type: Type of model
            limit: Number of recent explanations to return
            
        Returns:
            List of explanation dictionaries
        """
        logger.info(f"Retrieving explanation history for {model_type}...")
        
        # Get all explanation files for model type
        pattern = f'{model_type}_*.json'
        log_files = sorted(self.explanation_logs_path.glob(pattern), reverse=True)[:limit]
        
        explanations = []
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    explanation = json.load(f)
                    explanations.append(explanation)
            except Exception as e:
                logger.error(f"Error reading explanation file {log_file}: {e}")
        
        logger.info(f"Retrieved {len(explanations)} explanations")
        return explanations


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.datasets import make_classification
        
        # Create sample data
        X, y = make_classification(n_samples=100, n_features=10, n_informative=5, random_state=42)
        feature_names = [f'feature_{i}' for i in range(10)]
        X_df = pd.DataFrame(X, columns=feature_names)
        
        # Train model
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_df, y)
        
        # Create generator
        base_path = Path(__file__).parent.parent.parent.parent
        generator = ModelExplanationGenerator(str(base_path))
        
        # Explain customer segment
        instance = X_df.iloc[[0]]
        explanation = generator.explain_customer_segment(
            model, instance, feature_names,
            segment_names=['High Value', 'Low Value'],
            method='lime'
        )
        print(f"\nCustomer Segment Explanation:")
        print(explanation['textual_explanation'])
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install required packages: pip install scikit-learn lime shap")
