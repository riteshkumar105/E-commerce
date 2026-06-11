"""
Feature Importance Analyzer
Analyzes and visualizes feature importance for model interpretability.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Any, Union
import sys

try:
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.inspection import permutation_importance
    from sklearn.metrics import accuracy_score, r2_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("Scikit-learn library not installed. Install with: pip install scikit-learn")

logger = logging.getLogger(__name__)


class FeatureImportanceAnalyzer:
    """
    Feature importance analyzer for model interpretability.
    
    Features:
    - Permutation importance
    - Tree-based feature importance
    - Correlation analysis
    - Feature interaction analysis
    - Visual importance plots
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize FeatureImportanceAnalyzer.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        
        if not SKLEARN_AVAILABLE:
            raise ImportError("Scikit-learn library is required. Install with: pip install scikit-learn")
        
        logger.info("FeatureImportanceAnalyzer initialized")
    
    def calculate_permutation_importance(
        self,
        model: Any,
        X: pd.DataFrame,
        y: pd.Series,
        n_repeats: int = 10,
        random_state: int = 42
    ) -> Dict[str, Any]:
        """
        Calculate permutation importance.
        
        Args:
            model: Trained model
            X: Feature data
            y: Target data
            n_repeats: Number of permutation repeats
            random_state: Random state for reproducibility
            
        Returns:
            Dictionary with permutation importance results
        """
        logger.info("Calculating permutation importance...")
        
        # Calculate permutation importance
        result = permutation_importance(
            model,
            X.values,
            y.values,
            n_repeats=n_repeats,
            random_state=random_state
        )
        
        # Create importance DataFrame
        importance_df = pd.DataFrame({
            'feature': X.columns,
            'importance': result.importances_mean,
            'std': result.importances_std
        }).sort_values('importance', ascending=False)
        
        explanation = {
            'importance': importance_df.to_dict('records'),
            'top_features': importance_df.head(10).to_dict('records'),
            'total_features': len(X.columns),
            'method': 'permutation_importance'
        }
        
        logger.info("Permutation importance calculated")
        return explanation
    
    def calculate_tree_importance(
        self,
        model: Any,
        feature_names: List[str]
    ) -> Dict[str, Any]:
        """
        Calculate tree-based feature importance.
        
        Args:
            model: Tree-based model (RandomForest, XGBoost, etc.)
            feature_names: List of feature names
            
        Returns:
            Dictionary with tree-based importance results
        """
        logger.info("Calculating tree-based feature importance...")
        
        # Check if model has feature_importances_ attribute
        if not hasattr(model, 'feature_importances_'):
            raise ValueError("Model does not have feature_importances_ attribute")
        
        # Get importance
        importance = model.feature_importances_
        
        # Create DataFrame
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': importance
        }).sort_values('importance', ascending=False)
        
        explanation = {
            'importance': importance_df.to_dict('records'),
            'top_features': importance_df.head(10).to_dict('records'),
            'total_features': len(feature_names),
            'method': 'tree_importance'
        }
        
        logger.info("Tree-based importance calculated")
        return explanation
    
    def calculate_correlation_importance(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        method: str = 'pearson'
    ) -> Dict[str, Any]:
        """
        Calculate correlation-based feature importance.
        
        Args:
            X: Feature data
            y: Target data
            method: Correlation method ('pearson', 'spearman', 'kendall')
            
        Returns:
            Dictionary with correlation importance results
        """
        logger.info(f"Calculating correlation importance ({method})...")
        
        # Calculate correlation with target
        correlations = []
        for feature in X.columns:
            corr = X[feature].corr(y, method=method)
            correlations.append({
                'feature': feature,
                'importance': abs(corr),
                'correlation': corr
            })
        
        # Sort by absolute correlation
        correlations.sort(key=lambda x: x['importance'], reverse=True)
        
        explanation = {
            'importance': correlations,
            'top_features': correlations[:10],
            'total_features': len(X.columns),
            'method': 'correlation_importance'
        }
        
        logger.info("Correlation importance calculated")
        return explanation
    
    def calculate_feature_interactions(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        top_n: int = 10
    ) -> Dict[str, Any]:
        """
        Calculate feature interactions using correlation matrix.
        
        Args:
            X: Feature data
            y: Target data
            top_n: Number of top interactions to return
            
        Returns:
            Dictionary with feature interaction results
        """
        logger.info("Calculating feature interactions...")
        
        # Calculate correlation matrix
        corr_matrix = X.corr()
        
        # Get upper triangle (excluding diagonal)
        interactions = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                feature1 = corr_matrix.columns[i]
                feature2 = corr_matrix.columns[j]
                correlation = corr_matrix.iloc[i, j]
                
                if abs(correlation) > 0.3:  # Threshold for significant interaction
                    interactions.append({
                        'feature1': feature1,
                        'feature2': feature2,
                        'correlation': correlation,
                        'interaction_strength': abs(correlation)
                    })
        
        # Sort by interaction strength
        interactions.sort(key=lambda x: x['interaction_strength'], reverse=True)
        
        explanation = {
            'interactions': interactions[:top_n],
            'total_interactions': len(interactions),
            'method': 'correlation_interaction'
        }
        
        logger.info("Feature interactions calculated")
        return explanation
    
    def generate_importance_report(
        self,
        model: Any,
        X: pd.DataFrame,
        y: pd.Series,
        methods: List[str] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive feature importance report.
        
        Args:
            model: Trained model
            X: Feature data
            y: Target data
            methods: List of methods to use ('permutation', 'tree', 'correlation')
            
        Returns:
            Dictionary with comprehensive importance report
        """
        logger.info("Generating comprehensive importance report...")
        
        if methods is None:
            methods = ['permutation', 'correlation']
        
        report = {
            'methods_used': methods,
            'total_features': len(X.columns),
            'results': {}
        }
        
        # Permutation importance
        if 'permutation' in methods:
            try:
                report['results']['permutation'] = self.calculate_permutation_importance(
                    model, X, y
                )
            except Exception as e:
                logger.warning(f"Permutation importance failed: {e}")
        
        # Tree importance
        if 'tree' in methods and hasattr(model, 'feature_importances_'):
            try:
                report['results']['tree'] = self.calculate_tree_importance(
                    model, X.columns.tolist()
                )
            except Exception as e:
                logger.warning(f"Tree importance failed: {e}")
        
        # Correlation importance
        if 'correlation' in methods:
            try:
                report['results']['correlation'] = self.calculate_correlation_importance(
                    X, y
                )
            except Exception as e:
                logger.warning(f"Correlation importance failed: {e}")
        
        # Feature interactions
        try:
            report['results']['interactions'] = self.calculate_feature_interactions(
                X, y
            )
        except Exception as e:
            logger.warning(f"Feature interactions failed: {e}")
        
        # Aggregate top features across methods
        all_features = {}
        for method, result in report['results'].items():
            if 'top_features' in result:
                for feature in result['top_features']:
                    feature_name = feature['feature']
                    if feature_name not in all_features:
                        all_features[feature_name] = 0
                    all_features[feature_name] += 1
        
        # Sort by frequency
        aggregated_importance = sorted(
            all_features.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        report['aggregated_top_features'] = [
            {'feature': k, 'method_count': v}
            for k, v in aggregated_importance[:10]
        ]
        
        logger.info("Comprehensive importance report generated")
        return report
    
    def plot_importance(
        self,
        importance_data: Dict[str, Any],
        save_path: str = None,
        title: str = "Feature Importance"
    ):
        """
        Plot feature importance.
        
        Args:
            importance_data: Importance data from calculate methods
            save_path: Path to save plot
            title: Plot title
        """
        logger.info("Generating importance plot...")
        
        import matplotlib.pyplot as plt
        
        # Get importance data
        features = [item['feature'] for item in importance_data['top_features']]
        importance = [item['importance'] for item in importance_data['top_features']]
        
        # Create plot
        plt.figure(figsize=(10, 6))
        plt.barh(range(len(features)), importance)
        plt.yticks(range(len(features)), features)
        plt.xlabel('Importance')
        plt.title(title)
        plt.tight_layout()
        
        if save_path:
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Importance plot saved to {save_path}")
        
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
        y_series = pd.Series(y)
        
        # Train model
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_df, y_series)
        
        # Create analyzer
        base_path = Path(__file__).parent.parent.parent.parent
        analyzer = FeatureImportanceAnalyzer(str(base_path))
        
        # Generate comprehensive report
        report = analyzer.generate_importance_report(model, X_df, y_series)
        print(f"\nFeature Importance Report:")
        print(f"Methods used: {report['methods_used']}")
        print(f"Aggregated top features: {report['aggregated_top_features'][:3]}")
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install required packages: pip install scikit-learn")
