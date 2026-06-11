"""
SHAP Explainer
SHAP (SHapley Additive exPlanations) for model explainability.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any, Union
import sys

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False
    logging.warning("SHAP library not installed. Install with: pip install shap")

logger = logging.getLogger(__name__)


class SHAPExplainer:
    """
    SHAP explainer for model interpretability.
    
    Features:
    - SHAP value calculation
    - Feature importance ranking
    - Individual prediction explanations
    - Global model explanations
    - Visual explanations
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize SHAPExplainer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.explainer = None
        self.model = None
        self.feature_names = None
        
        if not SHAP_AVAILABLE:
            raise ImportError("SHAP library is required. Install with: pip install shap")
        
        logger.info("SHAPExplainer initialized")
    
    def fit(
        self,
        model: Any,
        X_train: pd.DataFrame,
        explainer_type: str = 'tree'
    ):
        """
        Fit SHAP explainer to the model.
        
        Args:
            model: Trained model to explain
            X_train: Training data features
            explainer_type: Type of explainer ('tree', 'linear', 'deep', 'kernel')
        """
        logger.info(f"Fitting SHAP explainer ({explainer_type})...")
        
        self.model = model
        self.feature_names = X_train.columns.tolist()
        
        # Create appropriate explainer based on model type
        if explainer_type == 'tree':
            self.explainer = shap.TreeExplainer(model)
        elif explainer_type == 'linear':
            self.explainer = shap.LinearExplainer(model, X_train)
        elif explainer_type == 'deep':
            self.explainer = shap.DeepExplainer(model, X_train)
        elif explainer_type == 'kernel':
            self.explainer = shap.KernelExplainer(model.predict, X_train)
        else:
            raise ValueError(f"Unknown explainer type: {explainer_type}")
        
        logger.info("SHAP explainer fitted successfully")
    
    def explain_instance(
        self,
        instance: pd.DataFrame,
        return_plot: bool = False
    ) -> Dict[str, Any]:
        """
        Explain a single prediction instance.
        
        Args:
            instance: Single instance to explain
            return_plot: Whether to return plot data
            
        Returns:
            Dictionary with explanation data
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Explaining instance...")
        
        # Calculate SHAP values
        shap_values = self.explainer.shap_values(instance)
        
        # Handle multi-class outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]  # Use first class for binary classification
        
        # Calculate base value
        base_value = self.explainer.expected_value
        if isinstance(base_value, list):
            base_value = base_value[0]
        
        # Create feature importance
        feature_importance = {}
        for i, feature in enumerate(self.feature_names):
            feature_importance[feature] = {
                'shap_value': float(shap_values[0][i]),
                'feature_value': float(instance.iloc[0][i]) if len(instance) == 1 else float(instance.iloc[0][i])
            }
        
        # Sort by absolute SHAP value
        sorted_importance = sorted(
            feature_importance.items(),
            key=lambda x: abs(x[1]['shap_value']),
            reverse=True
        )
        
        explanation = {
            'base_value': float(base_value),
            'predicted_value': float(base_value + shap_values[0].sum()),
            'feature_importance': dict(sorted_importance),
            'top_features': [
                {'feature': k, 'shap_value': v['shap_value'], 'feature_value': v['feature_value']}
                for k, v in sorted_importance[:5]
            ]
        }
        
        if return_plot:
            explanation['plot_data'] = {
                'shap_values': shap_values.tolist(),
                'feature_values': instance.iloc[0].tolist()
            }
        
        logger.info("Instance explanation completed")
        return explanation
    
    def explain_global(
        self,
        X: pd.DataFrame,
        max_display: int = 20
    ) -> Dict[str, Any]:
        """
        Generate global model explanations.
        
        Args:
            X: Data to explain
            max_display: Maximum number of features to display
            
        Returns:
            Dictionary with global explanation data
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Generating global explanations...")
        
        # Calculate SHAP values for all instances
        shap_values = self.explainer.shap_values(X)
        
        # Handle multi-class outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Calculate mean absolute SHAP values for feature importance
        mean_shap = np.abs(shap_values).mean(axis=0)
        
        # Create feature importance ranking
        feature_importance = {}
        for i, feature in enumerate(self.feature_names):
            feature_importance[feature] = float(mean_shap[i])
        
        # Sort by importance
        sorted_importance = sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )[:max_display]
        
        explanation = {
            'feature_importance': dict(sorted_importance),
            'top_features': [
                {'feature': k, 'importance': v}
                for k, v in sorted_importance[:10]
            ],
            'total_features': len(self.feature_names)
        }
        
        logger.info("Global explanation completed")
        return explanation
    
    def get_feature_importance(
        self,
        X: pd.DataFrame,
        plot_type: str = 'bar'
    ) -> pd.DataFrame:
        """
        Get feature importance as DataFrame.
        
        Args:
            X: Data to explain
            plot_type: Type of plot ('bar', 'summary', 'dependence')
            
        Returns:
            DataFrame with feature importance
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Calculating feature importance...")
        
        # Calculate SHAP values
        shap_values = self.explainer.shap_values(X)
        
        # Handle multi-class outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Calculate mean absolute SHAP values
        mean_shap = np.abs(shap_values).mean(axis=0)
        
        # Create DataFrame
        importance_df = pd.DataFrame({
            'feature': self.feature_names,
            'importance': mean_shap
        }).sort_values('importance', ascending=False)
        
        logger.info("Feature importance calculated")
        return importance_df
    
    def generate_summary_plot(
        self,
        X: pd.DataFrame,
        save_path: str = None
    ):
        """
        Generate SHAP summary plot.
        
        Args:
            X: Data to plot
            save_path: Path to save plot
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info("Generating summary plot...")
        
        # Calculate SHAP values
        shap_values = self.explainer.shap_values(X)
        
        # Handle multi-class outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Create plot
        shap.summary_plot(shap_values, X, show=False)
        
        if save_path:
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            import matplotlib.pyplot as plt
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Summary plot saved to {save_path}")
        
        import matplotlib.pyplot as plt
        plt.close()
    
    def generate_dependence_plot(
        self,
        X: pd.DataFrame,
        feature: str,
        save_path: str = None
    ):
        """
        Generate SHAP dependence plot for a feature.
        
        Args:
            X: Data to plot
            feature: Feature name
            save_path: Path to save plot
        """
        if self.explainer is None:
            raise ValueError("Explainer not fitted. Call fit() first.")
        
        logger.info(f"Generating dependence plot for {feature}...")
        
        # Calculate SHAP values
        shap_values = self.explainer.shap_values(X)
        
        # Handle multi-class outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]
        
        # Get feature index
        feature_idx = self.feature_names.index(feature)
        
        # Create plot
        shap.dependence_plot(feature_idx, shap_values, X, show=False)
        
        if save_path:
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            import matplotlib.pyplot as plt
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Dependence plot saved to {save_path}")
        
        import matplotlib.pyplot as plt
        plt.close()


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
        explainer = SHAPExplainer(str(base_path))
        explainer.fit(model, X_df, explainer_type='tree')
        
        # Explain instance
        instance = X_df.iloc[[0]]
        explanation = explainer.explain_instance(instance)
        print(f"\nInstance Explanation:")
        print(f"Predicted value: {explanation['predicted_value']:.2f}")
        print(f"Top features: {explanation['top_features'][:3]}")
        
        # Global explanation
        global_exp = explainer.explain_global(X_df)
        print(f"\nGlobal Explanation:")
        print(f"Top features: {global_exp['top_features'][:3]}")
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install required packages: pip install shap scikit-learn")
