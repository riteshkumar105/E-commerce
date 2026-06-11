"""
Master Pipeline Runner
Executes all ETL pipelines for the E-Commerce Analytics Platform.
"""

import sys
from pathlib import Path
import logging
import argparse

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from ml_engine.app.services.olist_pipeline import OlistPipeline
from ml_engine.app.services.uk_retail_pipeline import UkRetailPipeline
from ml_engine.app.services.amazon_pipeline import AmazonPipeline


def setup_logging(log_level: str = 'INFO'):
    """Setup logging configuration."""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(project_root / 'pipeline_execution.log'),
            logging.StreamHandler()
        ]
    )


def run_olist_pipeline():
    """Run OLIST dataset pipeline."""
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("RUNNING OLIST DATASET PIPELINE")
    logger.info("=" * 80)
    
    try:
        pipeline = OlistPipeline(str(project_root))
        pipeline.run_full_pipeline()
        logger.info("OLIST pipeline completed successfully")
        return True
    except Exception as e:
        logger.error(f"OLIST pipeline failed: {e}")
        return False


def run_uk_retail_pipeline():
    """Run UK Retail dataset pipeline."""
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("RUNNING UK RETAIL DATASET PIPELINE")
    logger.info("=" * 80)
    
    try:
        pipeline = UkRetailPipeline(str(project_root))
        pipeline.run_full_pipeline()
        logger.info("UK Retail pipeline completed successfully")
        return True
    except Exception as e:
        logger.error(f"UK Retail pipeline failed: {e}")
        return False


def run_amazon_pipeline():
    """Run Amazon dataset pipeline."""
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("RUNNING AMAZON DATASET PIPELINE")
    logger.info("=" * 80)
    
    try:
        pipeline = AmazonPipeline(str(project_root))
        pipeline.run_full_pipeline()
        logger.info("Amazon pipeline completed successfully")
        return True
    except Exception as e:
        logger.error(f"Amazon pipeline failed: {e}")
        return False


def run_all_pipelines():
    """Run all ETL pipelines."""
    logger = logging.getLogger(__name__)
    logger.info("=" * 80)
    logger.info("STARTING ALL ETL PIPELINES")
    logger.info("=" * 80)
    
    results = {
        'olist': run_olist_pipeline(),
        'uk_retail': run_uk_retail_pipeline(),
        'amazon': run_amazon_pipeline()
    }
    
    logger.info("=" * 80)
    logger.info("PIPELINE EXECUTION SUMMARY")
    logger.info("=" * 80)
    
    for pipeline_name, success in results.items():
        status = "✓ SUCCESS" if success else "✗ FAILED"
        logger.info(f"{pipeline_name.upper()}: {status}")
    
    all_success = all(results.values())
    
    if all_success:
        logger.info("All pipelines completed successfully!")
    else:
        logger.warning("Some pipelines failed. Check logs for details.")
    
    return all_success


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Run ETL pipelines for E-Commerce Analytics Platform'
    )
    parser.add_argument(
        '--pipeline',
        choices=['olist', 'uk_retail', 'amazon', 'all'],
        default='all',
        help='Which pipeline to run (default: all)'
    )
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    # Run selected pipeline
    if args.pipeline == 'olist':
        success = run_olist_pipeline()
    elif args.pipeline == 'uk_retail':
        success = run_uk_retail_pipeline()
    elif args.pipeline == 'amazon':
        success = run_amazon_pipeline()
    else:  # all
        success = run_all_pipelines()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
