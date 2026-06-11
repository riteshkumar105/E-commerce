"""
LIME Explainer
LIME (Local Interpretable Model-agnostic Explanations) for local model explainability.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any, Union
import sys

try:
    import lime
    import lime.lime_tabular
    LIME_AVAILABLE = True
except ImportError:
    LIME_AVAILABLE = False
    logging.warning("LIME library not installed. Install with: pip install lime")

logger = logging.getLogger(__name__)


class LIMEExplainer:
    """
    LIME explainer for local model interpretability.
    
    Features:
    - Local prediction explanations
    - Feature importance for individual predictions
    - Visual explanations
    - Model-agnostic explanations
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize LIMEExplainer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.explainer = None
        self.model = None
        self.feature_names = None
        self.class_names = None
        
        if not LIME_AVAILABLE:
            raise ImportError("LIME library is required. Install with: pip install lime")
        
        logger.info("LIMEExplainer initialized")
    
    def fit(
        self,
        model: Any,
        X_train: pd.DataFrame,
        mode: str = 'classification',
        class_names: Optional[List[str]] = None,
        discretize_continuous: bool = True
    ):
        """
        Fit LIME explainer to the model.
        
        Args:
            model: Trained model to explain
            X_train: Training data features
            mode: Mode ('classification' or 'regression')
            class_names: Names of classes for classification
            discretize_continuous: Whether to discretize continuous features
        """
        logger.info(f"Fitting LIME explainer ({mode})...")
        
        self.model = model
        self.feature_names = X_train.columns.tolist()
        self.class_names = class_names
        
        # Create LIME explainer
        self.explainer = lime.lime_tabular.LimeTabularExplainer(
            X_train.values,
            feature_names=self.feature_names,
            class_names=class_names,
            mode=mode,
            discretize_continuous=discretize_continuous,
            random_state=42
        )
        
        logger.info("LIME explainer fitted successfully")
    
    def explain_instance(
        self,
        instance: pd.DataFrame,
        num_features: int = 10,
        num_samples: int = 5000
    ) -> Dict[str, Any]:
        """
        Explain a single prediction instance.
        
        Args:
            instance: Single instance to explain
            num_features: Number of features to include in explanation
            num_samples: Number of samples for LIME
            
        Returns:
            Dictionary with explanation data
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Explaining instance with LIME...")
        
        # Get instance as numpy array
        instance_array = instance.values[0] if len(instance) == 1 else instance.values
        
        # Generate explanation
        exp = self.explainer.explain_instance(
            instance_array,
            self.model.predict_proba if hasattr(self.model, 'predict_proba') else self.model.predict,
            num_features=num_features,
            num_samples=num_samples
        )
        
        # Get prediction
        if hasattr(self.model, 'predict_proba'):
            prediction = self.model.predict_proba(instance_array.reshape(1, -1))[0]
            predicted_class = np.argmax(prediction)
            predicted_label = self.class_names[predicted_class] if self.class_names else str(predicted_class)
        else:
            prediction = self.model.predict(instance_array.reshape(1, -1))[0]
            predicted_class = prediction
            predicted_label = str(prediction)
        
        # Extract feature importance
        feature_importance = []
        for feature, weight in exp.as_list():
            feature_importance.append({
                'feature': feature,
                'weight': float(weight),
                'contribution': 'positive' if weight > 0 else 'negative'
            })
        
        explanation = {
            'predicted_class': predicted_label,
            'predicted_value': float(predicted_class),
            'prediction_probabilities': prediction.tolist() if hasattr(prediction, 'tolist') else [float(prediction)],
            'feature_importance': feature_importance,
            'top_features': feature_importance[:5],
            'intercept': float(exp.intercept[0]) if isinstance(exp.intercept, list) else float(exp.intercept),
            'score': float(exp.score)
        }
        
        logger.info("LIME instance explanation completed")
        return explanation
    
    def explain_instance_with_text(
        self,
        instance: pd.DataFrame,
        num_features: int = 10
    ) -> str:
        """
        Generate textual explanation for an instance.
        
        Args:
            instance: Single instance to explain
            num_features: Number of features to include
            
        Returns:
            Textual explanation
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Generating textual explanation...")
        
        # Get explanation
        explanation = self.explain_instance(instance, num_features)
        
        # Build textual explanation
        text_parts = []
        
        text_parts.append(f"Predicted: {explanation['predicted_class']}")
        text_parts.append(f"Confidence: {explanation['score']:.2f}")
        text_parts.append("\nTop contributing features:")
        
        for feature in explanation['top_features']:
            direction = "increases" if feature['contribution'] == 'positive' else "decreases"
            text_parts.append(f"- {feature['feature']}: {direction} prediction (weight: {feature['weight']:.3f})")
        
        return "\n".join(text_parts)
    
    def explain_batch(
        self,
        instances: pd.DataFrame,
        num_features: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Explain multiple instances.
        
        Args:
            instances: Multiple instances to explain
            num_features: Number of features to include
            
        Returns:
            List of explanation dictionaries
        """
        logger.info(f"Explaining {len(instances)} instances...")
        
        explanations = []
        for idx, instance in instances.iterrows():
            explanation = self.explain_instance(
                instance.to_frame().T,
                num_features=num_features
            )
            explanation['instance_id'] = idx
            explanations.append(explanation)
        
        logger.info("Batch explanation completed")
        return explanations
    
    def get_feature_importance_summary(
        self,
        instances: pd.DataFrame,
        num_features: int = 10
    ) -> Dict[str, float]:
        """
        Get aggregated feature importance across multiple instances.
        
        Args:
            instances: Multiple instances to explain
            num_features: Number of features to include
            
        Returns:
            Dictionary with aggregated feature importance
        """
        logger.info("Calculating aggregated feature importance...")
        
        # Explain all instances
        explanations = self.explain_batch(instances, num_features)
        
        # Aggregate feature importance
        feature_weights = {}
        for exp in explanations:
            for feature in exp['feature_importance']:
                feature_name = feature['feature']
                weight = abs(feature['weight'])
                
                if feature_name not in feature_weights:
                    feature_weights[feature_name] = []
                feature_weights[feature_name].append(weight)
        
        # Calculate mean importance
        aggregated_importance = {}
        for feature, weights in feature_weights.items():
            aggregated_importance[feature] = np.mean(weights)
        
        # Sort by importance
        sorted_importance = sorted(
            aggregated_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        logger.info("Aggregated feature importance calculated")
        return dict(sorted_importance)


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
        
        # Create explainer
        base_path = Path(__file__).parent.parent.parent.parent
        explainer = LIMEExplainer(str(base_path))
        explainer.fit(model, X_df, mode='classification', class_names=['Class 0', 'Class 1'])
        
        # Explain instance
        instance = X_df.iloc[[0]]
        explanation = explainer.explain_instance(instance)
        print(f"\nInstance Explanation:")
        print(f"Predicted: {explanation['predicted_class']}")
        print(f"Score: {explanation['score']:.2f}")
        print(f"Top features: {explanation['top_features'][:3]}")
        
        # Textual explanation
        text_exp = explainer.explain_instance_with_text(instance)
        print(f"\nTextual Explanation:")
        print(text_exp)
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install required packages: pip install lime scikit-learn")
