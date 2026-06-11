"""
Product Reports Generator
Generates comprehensive product intelligence reports and visualizations.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Optional
import matplotlib.pyplot as plt
import seaborn as sns
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.product_intelligence.product_feature_engine import ProductFeatureEngine
from ml_engine.app.models.product_intelligence.product_ranking_engine import ProductRankingEngine

logger = logging.getLogger(__name__)


class ProductReportsGenerator:
    """
    Product intelligence reports and visualizations generator.
    
    Features:
    - Top products report
    - Underperforming products report
    - Fast/Slow moving products report
    - Product lifecycle analysis
    - Revenue contribution analysis
    - Visualizations
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ProductReportsGenerator.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.reports_path = self.base_path / 'ml-engine/reports/product_intelligence'
        self.reports_path.mkdir(parents=True, exist_ok=True)
        
        self.feature_engine = ProductFeatureEngine(str(base_path))
        self.ranking_engine = ProductRankingEngine(str(base_path))
        
        logger.info("ProductReportsGenerator initialized")
    
    def load_features(self) -> pd.DataFrame:
        """Load product features."""
        features_path = self.base_path / 'data/features/product_features.csv'
        if not features_path.exists():
            raise FileNotFoundError(f"Features file not found: {features_path}")
        
        df = pd.read_csv(features_path)
        logger.info(f"Loaded {len(df)} product features")
        return df
    
    def generate_top_products_report(
        self,
        df: pd.DataFrame,
        criteria: str = 'revenue_contribution',
        top_n: int = 10,
        save: bool = True
    ) -> Dict:
        """
        Generate top products report.
        
        Args:
            df: DataFrame with product features
            criteria: Ranking criteria
            top_n: Number of top products
            save: Whether to save report
            
        Returns:
            Dictionary with report data
        """
        logger.info(f"Generating top products report by {criteria}...")
        
        top_products = self.ranking_engine.rank_top_products(df, criteria, top_n)
        
        report = {
            'criteria': criteria,
            'top_products': top_products.to_dict('records'),
            'summary': {
                'total_products': len(df),
                'top_n': top_n,
                'avg_revenue': top_products['total_revenue'].mean(),
                'avg_rating': top_products['average_rating'].mean(),
                'avg_growth_rate': top_products['growth_rate'].mean()
            }
        }
        
        if save:
            import json
            report_path = self.reports_path / f'top_products_{criteria}.json'
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Top products report saved to {report_path}")
        
        return report
    
    def generate_underperforming_products_report(
        self,
        df: pd.DataFrame,
        criteria: str = 'sales_velocity',
        bottom_n: int = 10,
        save: bool = True
    ) -> Dict:
        """
        Generate underperforming products report.
        
        Args:
            df: DataFrame with product features
            criteria: Ranking criteria
            bottom_n: Number of underperforming products
            save: Whether to save report
            
        Returns:
            Dictionary with report data
        """
        logger.info(f"Generating underperforming products report by {criteria}...")
        
        underperforming = self.ranking_engine.rank_underperforming_products(df, criteria, bottom_n)
        
        report = {
            'criteria': criteria,
            'underperforming_products': underperforming.to_dict('records'),
            'summary': {
                'total_products': len(df),
                'bottom_n': bottom_n,
                'avg_return_rate': underperforming['return_rate'].mean(),
                'avg_sales_velocity': underperforming['sales_velocity'].mean(),
                'avg_rating': underperforming['average_rating'].mean()
            }
        }
        
        if save:
            import json
            report_path = self.reports_path / f'underperforming_products_{criteria}.json'
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Underperforming products report saved to {report_path}")
        
        return report
    
    def generate_lifecycle_analysis_report(
        self,
        df: pd.DataFrame,
        save: bool = True
    ) -> Dict:
        """
        Generate product lifecycle analysis report.
        
        Args:
            df: DataFrame with product features
            save: Whether to save report
            
        Returns:
            Dictionary with report data
        """
        logger.info("Generating lifecycle analysis report...")
        
        # Determine lifecycle stages
        lifecycle_stages = []
        for _, row in df.iterrows():
            stage = self.ranking_engine.get_product_lifecycle_stage(df, row['product_id'])
            lifecycle_stages.append(stage)
        
        df['lifecycle_stage'] = lifecycle_stages
        
        # Count by stage
        stage_counts = df['lifecycle_stage'].value_counts().to_dict()
        
        report = {
            'lifecycle_distribution': stage_counts,
            'by_stage': {}
        }
        
        for stage in stage_counts.keys():
            stage_df = df[df['lifecycle_stage'] == stage]
            report['by_stage'][stage] = {
                'count': len(stage_df),
                'avg_revenue': stage_df['total_revenue'].mean(),
                'avg_growth_rate': stage_df['growth_rate'].mean(),
                'avg_rating': stage_df['average_rating'].mean()
            }
        
        if save:
            import json
            report_path = self.reports_path / 'lifecycle_analysis.json'
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Lifecycle analysis report saved to {report_path}")
        
        return report
    
    def generate_revenue_contribution_report(
        self,
        df: pd.DataFrame,
        save: bool = True
    ) -> Dict:
        """
        Generate revenue contribution analysis report.
        
        Args:
            df: DataFrame with product features
            save: Whether to save report
            
        Returns:
            Dictionary with report data
        """
        logger.info("Generating revenue contribution report...")
        
        # Sort by revenue contribution
        df_sorted = df.sort_values('revenue_contribution', ascending=False)
        
        # Calculate cumulative contribution
        df_sorted['cumulative_contribution'] = df_sorted['revenue_contribution'].cumsum()
        
        # Pareto analysis (80/20 rule)
        total_products = len(df_sorted)
        top_20_percent = int(total_products * 0.2)
        top_20_contribution = df_sorted.head(top_20_percent)['revenue_contribution'].sum()
        
        report = {
            'total_revenue': df['total_revenue'].sum(),
            'pareto_analysis': {
                'top_20_percent_products': top_20_percent,
                'top_20_percent_contribution': top_20_contribution,
                'is_pareto_valid': top_20_contribution >= 80
            },
            'top_contributors': df_sorted.head(10)[['product_id', 'total_revenue', 'revenue_contribution']].to_dict('records'),
            'summary': {
                'total_products': total_products,
                'avg_revenue_per_product': df['total_revenue'].mean(),
                'median_revenue': df['total_revenue'].median()
            }
        }
        
        if save:
            import json
            report_path = self.reports_path / 'revenue_contribution.json'
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            logger.info(f"Revenue contribution report saved to {report_path}")
        
        return report
    
    def generate_visualizations(self, df: pd.DataFrame, save: bool = True):
        """
        Generate product intelligence visualizations.
        
        Args:
            df: DataFrame with product features
            save: Whether to save visualizations
        """
        logger.info("Generating visualizations...")
        
        # Set style
        sns.set_style("whitegrid")
        
        # Create figure with subplots
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle('Product Intelligence Dashboard', fontsize=16, fontweight='bold')
        
        # 1. Revenue Distribution
        axes[0, 0].hist(df['total_revenue'], bins=30, color='skyblue', edgecolor='black')
        axes[0, 0].set_title('Revenue Distribution')
        axes[0, 0].set_xlabel('Revenue')
        axes[0, 0].set_ylabel('Frequency')
        
        # 2. Sales Velocity vs Growth Rate
        scatter = axes[0, 1].scatter(df['sales_velocity'], df['growth_rate'], 
                                      c=df['total_revenue'], cmap='viridis', alpha=0.6)
        axes[0, 1].set_title('Sales Velocity vs Growth Rate')
        axes[0, 1].set_xlabel('Sales Velocity')
        axes[0, 1].set_ylabel('Growth Rate (%)')
        plt.colorbar(scatter, ax=axes[0, 1], label='Revenue')
        
        # 3. Rating Distribution
        axes[0, 2].hist(df['average_rating'], bins=20, color='lightgreen', edgecolor='black')
        axes[0, 2].set_title('Rating Distribution')
        axes[0, 2].set_xlabel('Average Rating')
        axes[0, 2].set_ylabel('Frequency')
        
        # 4. Return Rate Distribution
        axes[1, 0].hist(df['return_rate'], bins=30, color='salmon', edgecolor='black')
        axes[1, 0].set_title('Return Rate Distribution')
        axes[1, 0].set_xlabel('Return Rate')
        axes[1, 0].set_ylabel('Frequency')
        
        # 5. Top 10 Products by Revenue
        top_10 = df.nlargest(10, 'total_revenue')
        axes[1, 1].barh(range(len(top_10)), top_10['total_revenue'], color='steelblue')
        axes[1, 1].set_yticks(range(len(top_10)))
        axes[1, 1].set_yticklabels(top_10['product_id'].str[:15], fontsize=8)
        axes[1, 1].set_title('Top 10 Products by Revenue')
        axes[1, 1].set_xlabel('Revenue')
        
        # 6. Revenue Contribution (Pareto)
        df_sorted = df.sort_values('revenue_contribution', ascending=False)
        axes[1, 2].plot(range(len(df_sorted)), df_sorted['cumulative_contribution'], 
                        color='purple', linewidth=2)
        axes[1, 2].axhline(y=80, color='red', linestyle='--', label='80% Threshold')
        axes[1, 2].set_title('Cumulative Revenue Contribution')
        axes[1, 2].set_xlabel('Product Rank')
        axes[1, 2].set_ylabel('Cumulative Contribution (%)')
        axes[1, 2].legend()
        
        plt.tight_layout()
        
        if save:
            viz_path = self.reports_path / 'product_intelligence_dashboard.png'
            plt.savefig(viz_path, dpi=300, bbox_inches='tight')
            logger.info(f"Visualization saved to {viz_path}")
        
        plt.close()
    
    def generate_comprehensive_report(self, save: bool = True):
        """
        Generate comprehensive product intelligence report.
        
        Args:
            save: Whether to save report
        """
        logger.info("Generating comprehensive product intelligence report...")
        
        # Load features
        df = self.load_features()
        
        # Generate all reports
        top_products_report = self.generate_top_products_report(df, 'revenue_contribution', 10, save)
        underperforming_report = self.generate_underperforming_products_report(df, 'sales_velocity', 10, save)
        lifecycle_report = self.generate_lifecycle_analysis_report(df, save)
        revenue_report = self.generate_revenue_contribution_report(df, save)
        
        # Generate visualizations
        self.generate_visualizations(df, save)
        
        # Combine into comprehensive report
        comprehensive_report = {
            'generated_at': pd.Timestamp.now().isoformat(),
            'total_products': len(df),
            'top_products': top_products_report,
            'underperforming_products': underperforming_report,
            'lifecycle_analysis': lifecycle_report,
            'revenue_contribution': revenue_report
        }
        
        if save:
            import json
            report_path = self.reports_path / 'comprehensive_product_intelligence_report.json'
            with open(report_path, 'w') as f:
                json.dump(comprehensive_report, f, indent=2, default=str)
            logger.info(f"Comprehensive report saved to {report_path}")
        
        return comprehensive_report


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    generator = ProductReportsGenerator(str(base_path))
    
    # Generate comprehensive report
    report = generator.generate_comprehensive_report()
    
    print(f"\nComprehensive Report Generated:")
    print(f"Total Products: {report['total_products']}")
    print(f"Top Products: {len(report['top_products']['top_products'])}")
    print(f"Underperforming Products: {len(report['underperforming_products']['underperforming_products'])}")
