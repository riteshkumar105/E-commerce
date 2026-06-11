"""
Model Drift Detector
Detects and monitors model drift in production forecasting models.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from scipy import stats
import json
import sys

try:
    from sklearn.metrics import mean_absolute_error, mean_squared_error
    from scipy.stats import ks_2samp, wasserstein_distance
    SCIKIT_AVAILABLE = True
except ImportError:
    SCIKIT_AVAILABLE = False
    logging.warning("Scipy/Scikit-learn not installed. Install with: pip install scipy scikit-learn")

logger = logging.getLogger(__name__)


class DriftDetector:
    """
    Detects and monitors model drift in production models.
    
    Features:
    - Data drift detection
    - Concept drift detection
    - Performance drift detection
    - Statistical tests
    - Alerting thresholds
    - Drift history tracking
    """
    
    def __init__(
        self,
        base_path: str = None,
        drift_threshold: float = 0.1,
        performance_threshold: float = 0.15
    ):
        """
        Initialize DriftDetector.
        
        Args:
            base_path: Base directory path for the project
            drift_threshold: Threshold for data drift detection
            performance_threshold: Threshold for performance degradation
        """
        if not SCIKIT_AVAILABLE:
            raise ImportError("Scipy/Scikit-learn required. Install with: pip install scipy scikit-learn")
        
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.drift_path = self.base_path / 'ml-engine/saved_models/drift_monitoring'
        self.drift_path.mkdir(parents=True, exist_ok=True)
        
        self.drift_threshold = drift_threshold
        self.performance_threshold = performance_threshold
        
        self.baseline_data = None
        self.baseline_metrics = None
        self.drift_history = []
        
        logger.info("DriftDetector initialized")
    
    def set_baseline(
        self,
        data: pd.DataFrame,
        predictions: np.ndarray,
        actuals: np.ndarray,
        feature_cols: List[str] = None
    ):
        """
        Set baseline data and metrics for drift detection.
        
        Args:
            data: Baseline feature data
            predictions: Baseline predictions
            actuals: Baseline actual values
            feature_cols: Feature columns to monitor
        """
        logger.info("Setting baseline data...")
        
        if feature_cols is None:
            feature_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        self.baseline_data = data[feature_cols].copy()
        self.baseline_predictions = predictions
        self.baseline_actuals = actuals
        
        # Calculate baseline metrics
        self.baseline_metrics = {
            'mae': mean_absolute_error(actuals, predictions),
            'rmse': np.sqrt(mean_squared_error(actuals, predictions)),
            'mean_error': np.mean(actuals - predictions),
            'std_error': np.std(actuals - predictions)
        }
        
        # Store baseline statistics
        self.baseline_stats = {
            col: {
                'mean': self.baseline_data[col].mean(),
                'std': self.baseline_data[col].std(),
                'min': self.baseline_data[col].min(),
                'max': self.baseline_data[col].max()
            }
            for col in feature_cols
        }
        
        logger.info("Baseline data set successfully")
    
    def detect_data_drift(
        self,
        current_data: pd.DataFrame,
        feature_cols: List[str] = None
    ) -> Dict[str, any]:
        """
        Detect data drift between baseline and current data.
        
        Args:
            current_data: Current feature data
            feature_cols: Feature columns to monitor
            
        Returns:
            Dictionary with drift detection results
        """
        if self.baseline_data is None:
            raise ValueError("Baseline data not set. Call set_baseline() first.")
        
        logger.info("Detecting data drift...")
        
        if feature_cols is None:
            feature_cols = current_data.select_dtypes(include=[np.number]).columns.tolist()
        
        drift_results = {
            'drift_detected': False,
            'drift_score': 0.0,
            'feature_drift': {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        total_drift_score = 0.0
        n_features = len(feature_cols)
        
        for col in feature_cols:
            if col not in self.baseline_data.columns or col not in current_data.columns:
                continue
            
            baseline_values = self.baseline_data[col].dropna()
            current_values = current_data[col].dropna()
            
            if len(baseline_values) == 0 or len(current_values) == 0:
                continue
            
            # Kolmogorov-Smirnov test
            ks_statistic, ks_pvalue = ks_2samp(baseline_values, current_values)
            
            # Wasserstein distance
            w_distance = wasserstein_distance(baseline_values, current_values)
            
            # Population Stability Index (PSI)
            psi = self._calculate_psi(baseline_values, current_values)
            
            # Mean shift
            mean_shift = abs(current_values.mean() - baseline_values.mean()) / (baseline_values.std() + 1e-8)
            
            feature_drift = {
                'ks_statistic': ks_statistic,
                'ks_pvalue': ks_pvalue,
                'wasserstein_distance': w_distance,
                'psi': psi,
                'mean_shift': mean_shift,
                'drift_detected': ks_pvalue < 0.05 or psi > 0.2 or mean_shift > 2.0
            }
            
            drift_results['feature_drift'][col] = feature_drift
            
            # Calculate overall drift score
            if feature_drift['drift_detected']:
                total_drift_score += 1.0
        
        drift_results['drift_score'] = total_drift_score / n_features if n_features > 0 else 0.0
        drift_results['drift_detected'] = drift_results['drift_score'] > self.drift_threshold
        
        logger.info(f"Data drift detection: {drift_results['drift_detected']}, score: {drift_results['drift_score']:.4f}")
        
        # Record in history
        self.drift_history.append({
            'type': 'data_drift',
            'results': drift_results,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return drift_results
    
    def detect_performance_drift(
        self,
        current_predictions: np.ndarray,
        current_actuals: np.ndarray
    ) -> Dict[str, any]:
        """
        Detect performance drift between baseline and current predictions.
        
        Args:
            current_predictions: Current model predictions
            current_actuals: Current actual values
            
        Returns:
            Dictionary with performance drift results
        """
        if self.baseline_metrics is None:
            raise ValueError("Baseline metrics not set. Call set_baseline() first.")
        
        logger.info("Detecting performance drift...")
        
        # Calculate current metrics
        current_mae = mean_absolute_error(current_actuals, current_predictions)
        current_rmse = np.sqrt(mean_squared_error(current_actuals, current_predictions))
        current_mean_error = np.mean(current_actuals - current_predictions)
        current_std_error = np.std(current_actuals - current_predictions)
        
        # Calculate relative degradation
        mae_degradation = (current_mae - self.baseline_metrics['mae']) / (self.baseline_metrics['mae'] + 1e-8)
        rmse_degradation = (current_rmse - self.baseline_metrics['rmse']) / (self.baseline_metrics['rmse'] + 1e-8)
        
        drift_results = {
            'drift_detected': False,
            'baseline_metrics': self.baseline_metrics,
            'current_metrics': {
                'mae': current_mae,
                'rmse': current_rmse,
                'mean_error': current_mean_error,
                'std_error': current_std_error
            },
            'degradation': {
                'mae': mae_degradation,
                'rmse': rmse_degradation
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Detect drift based on threshold
        drift_results['drift_detected'] = (
            mae_degradation > self.performance_threshold or
            rmse_degradation > self.performance_threshold
        )
        
        logger.info(f"Performance drift detection: {drift_results['drift_detected']}, MAE degradation: {mae_degradation:.4f}")
        
        # Record in history
        self.drift_history.append({
            'type': 'performance_drift',
            'results': drift_results,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return drift_results
    
    def detect_concept_drift(
        self,
        current_data: pd.DataFrame,
        current_predictions: np.ndarray,
        current_actuals: np.ndarray,
        feature_cols: List[str] = None
    ) -> Dict[str, any]:
        """
        Detect concept drift (relationship between features and target).
        
        Args:
            current_data: Current feature data
            current_predictions: Current model predictions
            current_actuals: Current actual values
            feature_cols: Feature columns to monitor
            
        Returns:
            Dictionary with concept drift results
        """
        if self.baseline_data is None or self.baseline_actuals is None:
            raise ValueError("Baseline data not set. Call set_baseline() first.")
        
        logger.info("Detecting concept drift...")
        
        if feature_cols is None:
            feature_cols = current_data.select_dtypes(include=[np.number]).columns.tolist()
        
        drift_results = {
            'drift_detected': False,
            'drift_score': 0.0,
            'feature_drift': {},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        total_drift_score = 0.0
        n_features = len(feature_cols)
        
        for col in feature_cols:
            if col not in self.baseline_data.columns or col not in current_data.columns:
                continue
            
            # Calculate correlation with target for baseline
            baseline_corr = self.baseline_data[col].corr(pd.Series(self.baseline_actuals))
            
            # Calculate correlation with target for current
            current_corr = current_data[col].corr(pd.Series(current_actuals))
            
            # Calculate correlation shift
            if not np.isnan(baseline_corr) and not np.isnan(current_corr):
                corr_shift = abs(current_corr - baseline_corr)
                drift_detected = corr_shift > 0.3  # Significant correlation change
            else:
                corr_shift = 0.0
                drift_detected = False
            
            feature_drift = {
                'baseline_correlation': baseline_corr,
                'current_correlation': current_corr,
                'correlation_shift': corr_shift,
                'drift_detected': drift_detected
            }
            
            drift_results['feature_drift'][col] = feature_drift
            
            if drift_detected:
                total_drift_score += 1.0
        
        drift_results['drift_score'] = total_drift_score / n_features if n_features > 0 else 0.0
        drift_results['drift_detected'] = drift_results['drift_score'] > self.drift_threshold
        
        logger.info(f"Concept drift detection: {drift_results['drift_detected']}, score: {drift_results['drift_score']:.4f}")
        
        # Record in history
        self.drift_history.append({
            'type': 'concept_drift',
            'results': drift_results,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return drift_results
    
    def _calculate_psi(
        self,
        baseline: np.ndarray,
        current: np.ndarray,
        bins: int = 10
    ) -> float:
        """
        Calculate Population Stability Index (PSI).
        
        Args:
            baseline: Baseline values
            current: Current values
            bins: Number of bins for PSI calculation
            
        Returns:
            PSI value
        """
        # Create bins based on baseline
        min_val = min(baseline.min(), current.min())
        max_val = max(baseline.max(), current.max())
        bin_edges = np.linspace(min_val, max_val, bins + 1)
        
        # Calculate distributions
        baseline_dist, _ = np.histogram(baseline, bins=bin_edges)
        current_dist, _ = np.histogram(current, bins=bin_edges)
        
        # Normalize to percentages
        baseline_pct = baseline_dist / len(baseline) + 1e-8
        current_pct = current_dist / len(current) + 1e-8
        
        # Calculate PSI
        psi = np.sum((baseline_pct - current_pct) * np.log(baseline_pct / current_pct))
        
        return psi
    
    def detect_all_drift(
        self,
        current_data: pd.DataFrame,
        current_predictions: np.ndarray,
        current_actuals: np.ndarray,
        feature_cols: List[str] = None
    ) -> Dict[str, any]:
        """
        Detect all types of drift.
        
        Args:
            current_data: Current feature data
            current_predictions: Current model predictions
            current_actuals: Current actual values
            feature_cols: Feature columns to monitor
            
        Returns:
            Dictionary with all drift detection results
        """
        logger.info("Detecting all types of drift...")
        
        results = {
            'data_drift': self.detect_data_drift(current_data, feature_cols),
            'performance_drift': self.detect_performance_drift(current_predictions, current_actuals),
            'concept_drift': self.detect_concept_drift(current_data, current_predictions, current_actuals, feature_cols),
            'overall_drift_detected': False,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Overall drift detection
        results['overall_drift_detected'] = (
            results['data_drift']['drift_detected'] or
            results['performance_drift']['drift_detected'] or
            results['concept_drift']['drift_detected']
        )
        
        logger.info(f"Overall drift detected: {results['overall_drift_detected']}")
        
        return results
    
    def get_drift_history(
        self,
        drift_type: Optional[str] = None,
        last_n: Optional[int] = None
    ) -> List[Dict[str, any]]:
        """
        Get drift detection history.
        
        Args:
            drift_type: Filter by drift type
            last_n: Get last n records
            
        Returns:
            List of drift detection records
        """
        history = self.drift_history
        
        if drift_type:
            history = [record for record in history if record['type'] == drift_type]
        
        if last_n:
            history = history[-last_n:]
        
        return history
    
    def save_drift_report(self, filename: str = None):
        """
        Save drift detection report to disk.
        
        Args:
            filename: Name of the file to save
        """
        if filename is None:
            filename = f'drift_report_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}.json'
        
        report_path = self.drift_path / filename
        
        report = {
            'baseline_metrics': self.baseline_metrics,
            'drift_history': self.drift_history,
            'thresholds': {
                'drift_threshold': self.drift_threshold,
                'performance_threshold': self.performance_threshold
            },
            'generated_at': datetime.utcnow().isoformat()
        }
        
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Drift report saved to {report_path}")
    
    def load_drift_report(self, filename: str):
        """
        Load drift detection report from disk.
        
        Args:
            filename: Name of the file to load
        """
        report_path = self.drift_path / filename
        
        with open(report_path, 'r') as f:
            report = json.load(f)
        
        self.baseline_metrics = report['baseline_metrics']
        self.drift_history = report['drift_history']
        self.drift_threshold = report['thresholds']['drift_threshold']
        self.performance_threshold = report['thresholds']['performance_threshold']
        
        logger.info(f"Drift report loaded from {report_path}")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    detector = DriftDetector(str(base_path))
    
    # Generate sample baseline data
    np.random.seed(42)
    baseline_data = pd.DataFrame({
        'feature1': np.random.normal(0, 1, 1000),
        'feature2': np.random.normal(10, 2, 1000),
        'feature3': np.random.normal(5, 1, 1000)
    })
    baseline_predictions = baseline_data['feature1'] * 2 + baseline_data['feature2'] * 0.5 + np.random.normal(0, 0.1, 1000)
    baseline_actuals = baseline_data['feature1'] * 2 + baseline_data['feature2'] * 0.5 + np.random.normal(0, 0.1, 1000)
    
    # Set baseline
    detector.set_baseline(baseline_data, baseline_predictions, baseline_actuals)
    
    # Generate current data with some drift
    current_data = pd.DataFrame({
        'feature1': np.random.normal(0.5, 1.2, 100),  # Drifted
        'feature2': np.random.normal(10, 2, 100),
        'feature3': np.random.normal(5, 1, 100)
    })
    current_predictions = current_data['feature1'] * 2 + current_data['feature2'] * 0.5 + np.random.normal(0, 0.1, 100)
    current_actuals = current_data['feature1'] * 2 + current_data['feature2'] * 0.5 + np.random.normal(0.2, 0.15, 100)  # Performance drift
    
    # Detect all drift
    results = detector.detect_all_drift(current_data, current_predictions, current_actuals)
    
    print("\nDrift Detection Results:")
    print(f"Overall drift detected: {results['overall_drift_detected']}")
    print(f"Data drift: {results['data_drift']['drift_detected']}")
    print(f"Performance drift: {results['performance_drift']['drift_detected']}")
    print(f"Concept drift: {results['concept_drift']['drift_detected']}")
    
    # Save report
    detector.save_drift_report()
