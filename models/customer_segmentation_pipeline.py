"""
Customer Segmentation Pipeline
Orchestrates RFM, KMeans, and K-Prototypes segmentation models.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import sys
from typing import Dict, Optional
import matplotlib.pyplot as plt
import seaborn as sns

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from data_pipeline.transformers import DataLoader
from models.rfm_model import RFMSegmentationModel
from models.kmeans_model import KMeansSegmentationModel
from models.kprototypes_model import KPrototypesSegmentationModel

logger = logging.getLogger(__name__)


class CustomerSegmentationPipeline:
    """
    Orchestrates customer segmentation using multiple models.
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize CustomerSegmentationPipeline.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent
        
        self.base_path = Path(base_path)
        self.models_path = self.base_path / 'models'
        self.reports_path = self.base_path / 'models/reports'
        self.reports_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize models
        self.rfm_model = RFMSegmentationModel(str(base_path))
        self.kmeans_model = KMeansSegmentationModel(str(base_path), n_clusters=6)
        
        try:
            self.kprototypes_model = KPrototypesSegmentationModel(str(base_path), n_clusters=6)
            self.kprototypes_available = True
        except ImportError:
            self.kprototypes_available = False
            logger.warning("K-Prototypes model not available (kmodes not installed)")
        
        self.loader = DataLoader(base_path)
        
        logger.info("CustomerSegmentationPipeline initialized")
    
    def run_full_pipeline(
        self,
        dataset: str = 'olist',
        n_clusters: int = 6,
        save_models: bool = True,
        generate_reports: bool = True
    ):
        """
        Run the complete customer segmentation pipeline.
        
        Args:
            dataset: Dataset to use ('olist', 'uk_retail', 'amazon')
            n_clusters: Number of clusters for KMeans and K-Prototypes
            save_models: Whether to save trained models
            generate_reports: Whether to generate reports and visualizations
        """
        logger.info("=" * 60)
        logger.info("Starting Customer Segmentation Pipeline")
        logger.info("=" * 60)
        
        # Load data
        df = self._load_dataset(dataset)
        
        # Run RFM segmentation
        logger.info("\n" + "=" * 60)
        logger.info("Running RFM Segmentation")
        logger.info("=" * 60)
        self.rfm_model.fit(df)
        rfm_summary = self.rfm_model.get_segment_summary()
        rfm_metrics = self.rfm_model.evaluate(self.rfm_model.model['rfm_data'])
        
        print("\nRFM Segment Summary:")
        print(rfm_summary)
        print("\nRFM Evaluation Metrics:")
        print(rfm_metrics)
        
        if save_models:
            self.rfm_model.save_model()
        
        # Run KMeans segmentation
        logger.info("\n" + "=" * 60)
        logger.info("Running KMeans Segmentation")
        logger.info("=" * 60)
        self.kmeans_model.n_clusters = n_clusters
        self.kmeans_model.fit(df)
        kmeans_summary = self.kmeans_model.get_segment_summary(df)
        features_df = self.kmeans_model.prepare_features(df)
        kmeans_metrics = self.kmeans_model.evaluate(features_df)
        
        print("\nKMeans Segment Summary:")
        print(kmeans_summary)
        print("\nKMeans Evaluation Metrics:")
        print(kmeans_metrics)
        
        if save_models:
            self.kmeans_model.save_model()
        
        # Run K-Prototypes segmentation if available
        if self.kprototypes_available:
            logger.info("\n" + "=" * 60)
            logger.info("Running K-Prototypes Segmentation")
            logger.info("=" * 60)
            self.kprototypes_model.n_clusters = n_clusters
            self.kprototypes_model.fit(df)
            kprototypes_summary = self.kprototypes_model.get_segment_summary(df)
            kprototypes_features_df = self.kprototypes_model.prepare_features(df)
            kprototypes_metrics = self.kprototypes_model.evaluate(kprototypes_features_df)
            
            print("\nK-Prototypes Segment Summary:")
            print(kprototypes_summary)
            print("\nK-Prototypes Evaluation Metrics:")
            print(kprototypes_metrics)
            
            if save_models:
                self.kprototypes_model.save_model()
        else:
            kprototypes_summary = None
            kprototypes_metrics = None
        
        # Generate reports
        if generate_reports:
            self._generate_reports(
                rfm_summary, rfm_metrics,
                kmeans_summary, kmeans_metrics,
                kprototypes_summary, kprototypes_metrics,
                dataset
            )
        
        logger.info("=" * 60)
        logger.info("Customer Segmentation Pipeline Completed Successfully")
        logger.info("=" * 60)
    
    def _load_dataset(self, dataset: str) -> pd.DataFrame:
        """
        Load the specified dataset.
        
        Args:
            dataset: Dataset name
            
        Returns:
            DataFrame with the loaded data
        """
        logger.info(f"Loading {dataset} dataset...")
        
        if dataset == 'olist':
            df = self.loader.load_csv(self.base_path / 'data/processed/olist/merged_dataset.csv')
        elif dataset == 'uk_retail':
            df = self.loader.load_csv(self.base_path / 'data/processed/uk_retail/retail_filtered.csv')
        elif dataset == 'amazon':
            df = self.loader.load_csv(self.base_path / 'data/processed/amazon/amazon_cleaned.csv')
        else:
            raise ValueError(f"Unknown dataset: {dataset}")
        
        logger.info(f"Loaded {len(df)} rows")
        return df
    
    def _generate_reports(
        self,
        rfm_summary: pd.DataFrame,
        rfm_metrics: Dict,
        kmeans_summary: pd.DataFrame,
        kmeans_metrics: Dict,
        kprototypes_summary: Optional[pd.DataFrame],
        kprototypes_metrics: Optional[Dict],
        dataset: str
    ):
        """
        Generate segmentation reports and visualizations.
        
        Args:
            rfm_summary: RFM segment summary
            rfm_metrics: RFM evaluation metrics
            kmeans_summary: KMeans segment summary
            kmeans_metrics: KMeans evaluation metrics
            kprototypes_summary: K-Prototypes segment summary
            kprototypes_metrics: K-Prototypes evaluation metrics
            dataset: Dataset name
        """
        logger.info("Generating segmentation reports...")
        
        # Set style
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette('husl')
        
        # Generate comparison report
        self._generate_comparison_report(
            rfm_summary, rfm_metrics,
            kmeans_summary, kmeans_metrics,
            kprototypes_summary, kprototypes_metrics,
            dataset
        )
        
        # Generate visualizations
        self._generate_visualizations(
            rfm_summary, kmeans_summary,
            kprototypes_summary, dataset
        )
        
        logger.info("Reports generated successfully")
    
    def _generate_comparison_report(
        self,
        rfm_summary: pd.DataFrame,
        rfm_metrics: Dict,
        kmeans_summary: pd.DataFrame,
        kmeans_metrics: Dict,
        kprototypes_summary: Optional[pd.DataFrame],
        kprototypes_metrics: Optional[Dict],
        dataset: str
    ):
        """
        Generate a comparison report of all models.
        
        Args:
            rfm_summary: RFM segment summary
            rfm_metrics: RFM evaluation metrics
            kmeans_summary: KMeans segment summary
            kmeans_metrics: KMeans evaluation metrics
            kprototypes_summary: K-Prototypes segment summary
            kprototypes_metrics: K-Prototypes evaluation metrics
            dataset: Dataset name
        """
        report_path = self.reports_path / f'{dataset}_segmentation_comparison.txt'
        
        with open(report_path, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write(f"CUSTOMER SEGMENTATION COMPARISON REPORT - {dataset.upper()}\n")
            f.write("=" * 80 + "\n\n")
            
            # RFM Results
            f.write("RFM SEGMENTATION RESULTS\n")
            f.write("-" * 80 + "\n")
            f.write(str(rfm_summary) + "\n\n")
            f.write("Evaluation Metrics:\n")
            for metric, value in rfm_metrics.items():
                if value is not None:
                    f.write(f"  {metric}: {value:.4f}\n")
            f.write("\n")
            
            # KMeans Results
            f.write("KMEANS SEGMENTATION RESULTS\n")
            f.write("-" * 80 + "\n")
            f.write(str(kmeans_summary) + "\n\n")
            f.write("Evaluation Metrics:\n")
            for metric, value in kmeans_metrics.items():
                if value is not None:
                    f.write(f"  {metric}: {value:.4f}\n")
            f.write("\n")
            
            # K-Prototypes Results
            if kprototypes_summary is not None:
                f.write("K-PROTOTYPES SEGMENTATION RESULTS\n")
                f.write("-" * 80 + "\n")
                f.write(str(kprototypes_summary) + "\n\n")
                f.write("Evaluation Metrics:\n")
                for metric, value in kprototypes_metrics.items():
                    if value is not None:
                        f.write(f"  {metric}: {value:.4f}\n")
                f.write("\n")
            
            # Comparison
            f.write("MODEL COMPARISON\n")
            f.write("-" * 80 + "\n")
            f.write("Silhouette Scores (higher is better):\n")
            f.write(f"  RFM: {rfm_metrics.get('silhouette_score', 'N/A')}\n")
            f.write(f"  KMeans: {kmeans_metrics.get('silhouette_score', 'N/A')}\n")
            if kprototypes_metrics:
                f.write(f"  K-Prototypes: {kprototypes_metrics.get('silhouette_score', 'N/A')}\n")
            f.write("\n")
            
            f.write("Davies-Bouldin Scores (lower is better):\n")
            f.write(f"  RFM: {rfm_metrics.get('davies_bouldin_score', 'N/A')}\n")
            f.write(f"  KMeans: {kmeans_metrics.get('davies_bouldin_score', 'N/A')}\n")
            if kprototypes_metrics:
                f.write(f"  K-Prototypes: {kprototypes_metrics.get('davies_bouldin_score', 'N/A')}\n")
            f.write("\n")
            
            f.write("Calinski-Harabasz Scores (higher is better):\n")
            f.write(f"  RFM: {rfm_metrics.get('calinski_harabasz_score', 'N/A')}\n")
            f.write(f"  KMeans: {kmeans_metrics.get('calinski_harabasz_score', 'N/A')}\n")
            if kprototypes_metrics:
                f.write(f"  K-Prototypes: {kprototypes_metrics.get('calinski_harabasz_score', 'N/A')}\n")
            f.write("\n")
        
        logger.info(f"Comparison report saved to {report_path}")
    
    def _generate_visualizations(
        self,
        rfm_summary: pd.DataFrame,
        kmeans_summary: pd.DataFrame,
        kprototypes_summary: Optional[pd.DataFrame],
        dataset: str
    ):
        """
        Generate segmentation visualizations.
        
        Args:
            rfm_summary: RFM segment summary
            kmeans_summary: KMeans segment summary
            kprototypes_summary: K-Prototypes segment summary
            dataset: Dataset name
        """
        logger.info("Generating visualizations...")
        
        # Segment distribution comparison
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        
        # RFM
        axes[0].bar(rfm_summary['Segment'], rfm_summary['Count'], color='steelblue')
        axes[0].set_title('RFM Segmentation', fontweight='bold')
        axes[0].set_xlabel('Segment')
        axes[0].set_ylabel('Count')
        axes[0].tick_params(axis='x', rotation=45)
        
        # KMeans
        axes[1].bar(kmeans_summary['Segment'], kmeans_summary['Count'], color='coral')
        axes[1].set_title('KMeans Segmentation', fontweight='bold')
        axes[1].set_xlabel('Segment')
        axes[1].set_ylabel('Count')
        axes[1].tick_params(axis='x', rotation=45)
        
        # K-Prototypes
        if kprototypes_summary is not None:
            axes[2].bar(kprototypes_summary['Segment'], kprototypes_summary['Count'], color='mediumseagreen')
            axes[2].set_title('K-Prototypes Segmentation', fontweight='bold')
            axes[2].set_xlabel('Segment')
            axes[2].set_ylabel('Count')
            axes[2].tick_params(axis='x', rotation=45)
        else:
            axes[2].text(0.5, 0.5, 'K-Prototypes\nNot Available', 
                        ha='center', va='center', fontsize=12)
            axes[2].set_title('K-Prototypes Segmentation', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(self.reports_path / f'{dataset}_segment_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # Monetary value by segment
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        
        # RFM
        axes[0].bar(rfm_summary['Segment'], rfm_summary['Monetary_Mean'], color='steelblue')
        axes[0].set_title('RFM - Average Monetary Value', fontweight='bold')
        axes[0].set_xlabel('Segment')
        axes[0].set_ylabel('Average Monetary Value')
        axes[0].tick_params(axis='x', rotation=45)
        
        # KMeans
        axes[1].bar(kmeans_summary['Segment'], kmeans_summary['Monetary_Mean'], color='coral')
        axes[1].set_title('KMeans - Average Monetary Value', fontweight='bold')
        axes[1].set_xlabel('Segment')
        axes[1].set_ylabel('Average Monetary Value')
        axes[1].tick_params(axis='x', rotation=45)
        
        # K-Prototypes
        if kprototypes_summary is not None:
            axes[2].bar(kprototypes_summary['Segment'], kprototypes_summary['Monetary_Mean'], color='mediumseagreen')
            axes[2].set_title('K-Prototypes - Average Monetary Value', fontweight='bold')
            axes[2].set_xlabel('Segment')
            axes[2].set_ylabel('Average Monetary Value')
            axes[2].tick_params(axis='x', rotation=45)
        else:
            axes[2].text(0.5, 0.5, 'K-Prototypes\nNot Available', 
                        ha='center', va='center', fontsize=12)
        
        plt.tight_layout()
        plt.savefig(self.reports_path / f'{dataset}_monetary_by_segment.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # Recency by segment
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        
        # RFM
        axes[0].bar(rfm_summary['Segment'], rfm_summary['Recency_Mean'], color='steelblue')
        axes[0].set_title('RFM - Average Recency', fontweight='bold')
        axes[0].set_xlabel('Segment')
        axes[0].set_ylabel('Average Recency (Days)')
        axes[0].tick_params(axis='x', rotation=45)
        
        # KMeans
        axes[1].bar(kmeans_summary['Segment'], kmeans_summary['Recency_Mean'], color='coral')
        axes[1].set_title('KMeans - Average Recency', fontweight='bold')
        axes[1].set_xlabel('Segment')
        axes[1].set_ylabel('Average Recency (Days)')
        axes[1].tick_params(axis='x', rotation=45)
        
        # K-Prototypes
        if kprototypes_summary is not None:
            axes[2].bar(kprototypes_summary['Segment'], kprototypes_summary['Recency_Mean'], color='mediumseagreen')
            axes[2].set_title('K-Prototypes - Average Recency', fontweight='bold')
            axes[2].set_xlabel('Segment')
            axes[2].set_ylabel('Average Recency (Days)')
            axes[2].tick_params(axis='x', rotation=45)
        else:
            axes[2].text(0.5, 0.5, 'K-Prototypes\nNot Available', 
                        ha='center', va='center', fontsize=12)
        
        plt.tight_layout()
        plt.savefig(self.reports_path / f'{dataset}_recency_by_segment.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Visualizations generated successfully")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run pipeline
    pipeline = CustomerSegmentationPipeline()
    pipeline.run_full_pipeline(dataset='olist', n_clusters=6)
