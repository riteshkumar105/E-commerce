# E-Commerce Analytics Platform - ETL Pipeline Documentation

## Overview

This document describes the production-quality ETL (Extract, Transform, Load) pipelines built for the E-Commerce Analytics Platform. The pipelines process three major e-commerce datasets: OLIST (Brazil), UK Retail, and Amazon product reviews.

## Project Structure

```
ecommerce-analytics-platform/
├── data/
│   ├── raw/                          # Input datasets
│   │   ├── olist/                    # OLIST Brazilian e-commerce data
│   │   ├── uk_retail/                # UK online retail data
│   │   └── amazon/                   # Amazon product reviews
│   └── processed/                    # Output cleaned datasets
│       ├── olist/
│       ├── uk_retail/
│       └── amazon/
├── data-pipeline/                    # Reusable ETL components
│   └── transformers/
│       ├── data_loader.py            # Data loading utilities
│       ├── data_validator.py         # Schema validation & quality checks
│       ├── data_cleaner.py           # Data cleaning operations
│       ├── data_transformer.py       # Feature engineering & transformations
│       └── pipeline_manager.py       # Pipeline orchestration
├── ml-engine/
│   └── app/
│       └── services/                 # Dataset-specific pipelines
│           ├── olist_pipeline.py     # OLIST dataset ETL
│           ├── uk_retail_pipeline.py # UK Retail dataset ETL
│           └── amazon_pipeline.py    # Amazon dataset ETL
└── run_pipelines.py                  # Master pipeline runner
```

## ETL Components

### Base ETL Classes

#### 1. DataLoader (`data-pipeline/transformers/data_loader.py`)

Handles loading datasets from various sources with error handling and logging.

**Features:**
- Load CSV, Excel, JSON, and Parquet files
- Batch loading of multiple files
- Save datasets to CSV or Parquet
- Automatic directory creation
- Comprehensive error handling

**Key Methods:**
- `load_csv()` - Load CSV files
- `load_excel()` - Load Excel files
- `load_json()` - Load JSON files
- `load_parquet()` - Load Parquet files
- `save_csv()` - Save to CSV
- `save_parquet()` - Save to Parquet

#### 2. DataValidator (`data-pipeline/transformers/data_validator.py`)

Validates data schema, checks for data quality issues, and generates validation reports.

**Features:**
- Schema validation with Pydantic models
- Data quality scoring (0-100)
- Missing value analysis
- Duplicate detection
- Data type verification
- Validation report generation (text and JSON)

**Key Methods:**
- `validate_schema()` - Validate against expected schema
- `check_data_quality()` - Comprehensive quality checks
- `generate_validation_report()` - Save validation reports

#### 3. DataCleaner (`data-pipeline/transformers/data_cleaner.py`)

Handles data cleaning operations including missing values, duplicates, and type conversions.

**Features:**
- Duplicate removal
- Missing value handling (drop, fill, forward/backward fill)
- Data type conversion
- Date normalization
- Outlier removal (IQR, Z-score)
- Text standardization
- Column name cleaning

**Key Methods:**
- `remove_duplicates()` - Remove duplicate rows
- `handle_missing_values()` - Handle missing data
- `convert_dtypes()` - Convert data types
- `normalize_dates()` - Normalize date columns
- `remove_outliers()` - Remove outliers
- `standardize_text()` - Standardize text columns
- `clean_column_names()` - Clean column names

#### 4. DataTransformer (`data-pipeline/transformers/data_transformer.py`)

Handles data transformation operations including feature engineering and aggregations.

**Features:**
- DataFrame merging
- Data aggregation
- Datetime feature extraction
- Time delta calculations
- Ratio calculations
- Numeric binning
- One-hot encoding
- Normalization (minmax, zscore, robust)
- Custom function application
- Data pivoting

**Key Methods:**
- `merge_dataframes()` - Merge DataFrames
- `aggregate_data()` - Group and aggregate
- `create_datetime_features()` - Extract date features
- `calculate_time_delta()` - Calculate time differences
- `create_ratios()` - Create ratio features
- `bin_numeric_column()` - Bin numeric data
- `one_hot_encode()` - One-hot encoding
- `normalize_columns()` - Normalize numeric columns

#### 5. PipelineManager (`data-pipeline/transformers/pipeline_manager.py`)

Orchestrates ETL pipelines with logging, error handling, and progress tracking.

**Features:**
- Pipeline step execution
- Progress tracking
- Error handling
- Pipeline reporting
- Batch processing
- Complete pipeline automation

**Key Methods:**
- `run_pipeline()` - Execute pipeline steps
- `create_pipeline_report()` - Generate execution reports
- `load_validate_clean_save()` - Complete pipeline automation
- `batch_process()` - Process multiple files

## Dataset-Specific Pipelines

### 1. OLIST Pipeline (`ml-engine/app/services/olist_pipeline.py`)

Processes OLIST Brazilian e-commerce dataset with 7 tables.

**Input Files:**
- `olist_orders_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_sellers_dataset.csv`
- `olist_order_payments_dataset.csv`
- `olist_order_reviews_dataset.csv`

**Processing Steps:**
1. Load and clean each dataset individually
2. Normalize date columns
3. Handle missing values
4. Remove duplicates
5. Convert data types
6. Merge all tables using proper joins
7. Calculate derived metrics:
   - Order value (price + freight)
   - Delivery time (purchase to delivery)
   - Delivery delay (estimated vs actual)
   - Approval time
   - Date features (year, month, day, weekday, hour)

**Output Files:**
- `data/processed/olist/orders_cleaned.csv`
- `data/processed/olist/customers_cleaned.csv`
- `data/processed/olist/products_cleaned.csv`
- `data/processed/olist/sellers_cleaned.csv`
- `data/processed/olist/order_items_cleaned.csv`
- `data/processed/olist/order_payments_cleaned.csv`
- `data/processed/olist/reviews_cleaned.csv`
- `data/processed/olist/merged_dataset.csv`
- Validation reports for each dataset

**Key Metrics Calculated:**
- Order value per transaction
- Delivery time in days
- Delivery delay days
- Approval time in hours
- Purchase date features

### 2. UK Retail Pipeline (`ml-engine/app/services/uk_retail_pipeline.py`)

Processes UK online retail dataset.

**Input File:**
- `online_retail_II.csv`

**Processing Steps:**
1. Load and clean dataset
2. Remove cancellations (invoices starting with 'C')
3. Remove negative quantities
4. Remove zero or negative prices
5. Normalize country names
6. Calculate transaction metrics:
   - Total amount per transaction
   - Invoice-level metrics (total, average, item count)
   - Customer-level metrics (purchase count, total spent, average spent)
   - Date features (year, month, day, weekday, hour)

**Output Files:**
- `data/processed/uk_retail/retail_cleaned.csv`
- `data/processed/uk_retail/retail_filtered.csv`
- Validation reports for both datasets

**Key Metrics Calculated:**
- Total amount (quantity × price)
- Invoice total amount
- Invoice average amount
- Invoice item count
- Customer purchase count
- Customer total spent
- Customer average spent

### 3. Amazon Pipeline (`ml-engine/app/services/amazon_pipeline.py`)

Processes Amazon product reviews dataset.

**Input File:**
- `amazon.csv`

**Processing Steps:**
1. Load and clean dataset
2. Clean review text (remove HTML, URLs, special characters)
3. Normalize ratings (clip to 1-5 range)
4. Remove duplicate products
5. Perform sentiment analysis:
   - Rule-based sentiment from rating
   - Sentiment score (-1 to 1)
   - Sentiment category (Positive/Neutral/Negative)
   - Helpfulness ratio
   - Review length features

**Output Files:**
- `data/processed/amazon/amazon_cleaned.csv`
- `data/processed/amazon/amazon_sentiment.csv`
- Validation reports for both datasets

**Key Metrics Calculated:**
- Sentiment (Positive/Neutral/Negative)
- Sentiment score (-1 to 1)
- Sentiment category
- Helpfulness ratio
- Review length
- Review word count
- Title length

## Pipeline Execution

### Running All Pipelines

To run all ETL pipelines:

```bash
python run_pipelines.py
```

### Running Specific Pipeline

To run a specific pipeline:

```bash
# OLIST only
python run_pipelines.py --pipeline olist

# UK Retail only
python run_pipelines.py --pipeline uk_retail

# Amazon only
python run_pipelines.py --pipeline amazon
```

### Setting Log Level

To change the logging level:

```bash
python run_pipelines.py --log-level DEBUG
```

Options: DEBUG, INFO, WARNING, ERROR

### Running Individual Pipeline Scripts

You can also run individual pipeline scripts directly:

```bash
# OLIST
python ml-engine/app/services/olist_pipeline.py

# UK Retail
python ml-engine/app/services/uk_retail_pipeline.py

# Amazon
python ml-engine/app/services/amazon_pipeline.py
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
pydantic>=2.0.0
python-dateutil>=2.8.0
```

Install dependencies:

```bash
pip install pandas numpy pydantic python-dateutil
```

## Validation Reports

Each pipeline generates validation reports in the processed data directories:

- Text reports (`.txt`) - Human-readable summaries
- JSON reports (`.json`) - Machine-readable metrics

**Report Contents:**
- Total rows and columns
- Missing values (count and percentage)
- Duplicate rows
- Data types
- Memory usage
- Empty columns
- Constant columns
- Data quality score (0-100)

## Logging

All pipeline operations are logged to:
- Console output
- `pipeline_execution.log` (master runner)
- `etl_pipeline.log` (individual components)

Log format:
```
YYYY-MM-DD HH:MM:SS - logger_name - LEVEL - message
```

## Data Quality Metrics

Each pipeline calculates and reports:

1. **Completeness**: Percentage of non-null values
2. **Uniqueness**: Percentage of non-duplicate rows
3. **Validity**: Conformance to expected schema
4. **Consistency**: Data type consistency
5. **Overall Quality Score**: Composite score (0-100)

## Error Handling

All pipelines include comprehensive error handling:
- File not found errors
- Data type conversion errors
- Missing value handling
- Schema validation errors
- Merge operation errors

Errors are logged with detailed context for debugging.

## Best Practices

1. **Always check validation reports** after pipeline execution
2. **Review logs** for any warnings or errors
3. **Verify output files** exist and contain expected data
4. **Monitor memory usage** for large datasets
5. **Use appropriate log levels** (DEBUG for development, INFO for production)

## Troubleshooting

### Common Issues

**Issue**: File not found error
- **Solution**: Verify input files exist in `data/raw/` directory

**Issue**: Memory error with large datasets
- **Solution**: Process data in chunks or increase available memory

**Issue**: Data type conversion error
- **Solution**: Check validation report for type mismatches

**Issue**: Pipeline fails silently
- **Solution**: Check log files for error details

## Extending the Pipelines

To add new datasets or transformations:

1. Create a new pipeline class in `ml-engine/app/services/`
2. Inherit from base ETL components
3. Implement dataset-specific logic
4. Add to master runner if needed
5. Update documentation

Example:

```python
from data_pipeline.transformers import DataLoader, DataValidator, DataCleaner, DataTransformer

class NewDatasetPipeline:
    def __init__(self, base_path: str = None):
        self.loader = DataLoader(base_path)
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()
    
    def run_full_pipeline(self):
        # Implement pipeline logic
        pass
```

## Performance Considerations

- Use `dtype` parameter when loading large datasets to reduce memory
- Consider using Parquet format for intermediate files
- Enable categorical dtypes for low-cardinality columns
- Use chunked processing for very large datasets

## Support

For issues or questions:
1. Check log files for error details
2. Review validation reports
3. Verify input data format
4. Check dependencies are installed correctly

## Version History

- **v1.0.0** - Initial release with OLIST, UK Retail, and Amazon pipelines
