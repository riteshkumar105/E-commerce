# Feature Engineering Layer Documentation

## Overview

The Feature Engineering Layer generates advanced features for machine learning and analytics from the processed ETL datasets. This layer implements RFM analysis, time series forecasting features, sentiment analysis, and product-level metrics.

## Project Structure

```
ecommerce-analytics-platform/
├── data/
│   ├── features/                      # Generated feature datasets
│   │   ├── rfm_features.csv
│   │   ├── forecast_features.csv
│   │   ├── sentiment_features.csv
│   │   ├── olist_sentiment_features.csv
│   │   └── product_features.csv
├── ml-engine/
│   └── app/
│       └── services/
│           └── feature_engineering.py # Feature engineering pipeline
```

## Feature Engineering Components

### 1. RFMFeatureEngineer

RFM (Recency, Frequency, Monetary) analysis for customer segmentation.

**Features Generated:**
- `recency` - Days since last purchase
- `frequency` - Number of unique orders
- `monetary` - Total amount spent
- `recency_score` - Recency score (1-5)
- `frequency_score` - Frequency score (1-5)
- `monetary_score` - Monetary score (1-5)
- `rfm_segment` - Combined RFM segment string
- `rfm_score` - Total RFM score
- `customer_segment` - Customer category (Lost, At Risk, Loyal, Champions)

**Key Methods:**
- `calculate_rfm()` - Calculate RFM metrics from transaction data
- `generate_rfm_from_olist()` - Generate RFM from OLIST processed data

**Customer Segmentation:**
- **Lost**: Low RFM score (0-5)
- **At Risk**: Medium-low RFM score (5-9)
- **Loyal**: Medium-high RFM score (9-13)
- **Champions**: High RFM score (13-17)

### 2. ForecastFeatureEngineer

Time series forecasting features for demand prediction.

**Features Generated:**

**Lag Features:**
- `total_sales_lag_1` - Sales 1 day ago
- `total_sales_lag_7` - Sales 7 days ago
- `total_sales_lag_14` - Sales 14 days ago
- `total_sales_lag_30` - Sales 30 days ago

**Rolling Window Features:**
- `total_sales_rolling_7_mean` - 7-day rolling average
- `total_sales_rolling_7_std` - 7-day rolling std
- `total_sales_rolling_7_min` - 7-day rolling minimum
- `total_sales_rolling_7_max` - 7-day rolling maximum
- Similar features for 14-day and 30-day windows

**Seasonality Features:**
- `order_purchase_timestamp_day_of_week` - Day of week (0-6)
- `order_purchase_timestamp_day_of_month` - Day of month (1-31)
- `order_purchase_timestamp_month` - Month (1-12)
- `order_purchase_timestamp_quarter` - Quarter (1-4)
- `order_purchase_timestamp_week_of_year` - Week of year (1-53)
- `order_purchase_timestamp_day_of_week_sin` - Cyclical sine
- `order_purchase_timestamp_day_of_week_cos` - Cyclical cosine
- `order_purchase_timestamp_month_sin` - Monthly sine
- `order_purchase_timestamp_month_cos` - Monthly cosine
- `order_purchase_timestamp_is_weekend` - Weekend indicator
- `order_purchase_timestamp_is_month_start` - Month start indicator
- `order_purchase_timestamp_is_month_end` - Month end indicator

**Holiday Features:**
- `order_purchase_timestamp_is_black_friday` - Black Friday indicator
- `order_purchase_timestamp_is_cyber_monday` - Cyber Monday indicator
- `order_purchase_timestamp_is_christmas_season` - Christmas season indicator
- `order_purchase_timestamp_is_new_year_period` - New Year period indicator

**Key Methods:**
- `create_lag_features()` - Create lag features
- `create_rolling_features()` - Create rolling window features
- `create_seasonality_features()` - Create seasonality features
- `create_holiday_features()` - Create holiday indicators
- `generate_forecast_features_from_olist()` - Generate all forecast features

### 3. SentimentFeatureEngineer

Sentiment analysis features from customer reviews.

**Features Generated:**

**TextBlob Sentiment:**
- `sentiment_polarity` - Polarity score (-1 to 1)
- `sentiment_subjectivity` - Subjectivity score (0 to 1)
- `sentiment_category` - Category (Negative, Neutral, Positive)

**VADER Sentiment:**
- `vader_neg` - Negative sentiment score
- `vader_neu` - Neutral sentiment score
- `vader_pos` - Positive sentiment score
- `vader_compound` - Compound sentiment score

**Key Methods:**
- `calculate_textblob_sentiment()` - Calculate TextBlob sentiment
- `calculate_vader_sentiment()` - Calculate VADER sentiment
- `create_sentiment_features()` - Create all sentiment features
- `generate_sentiment_features_from_amazon()` - Generate from Amazon data
- `generate_sentiment_features_from_olist()` - Generate from OLIST data

**Dependencies:**
- `textblob` - For TextBlob sentiment analysis
- `vaderSentiment` - For VADER sentiment analysis

### 4. ProductFeatureEngineer

Product-level metrics and features.

**Features Generated:**

**Sales Velocity:**
- `total_quantity` - Total units sold
- `first_sale_date` - First sale date
- `last_sale_date` - Last sale date
- `days_in_market` - Days product has been available
- `sales_velocity` - Units sold per day

**Return Rate:**
- `total_orders` - Total orders
- `returned_orders` - Returned/canceled orders
- `return_rate` - Return rate (0-1)

**Average Rating:**
- `avg_rating` - Average rating
- `review_count` - Number of reviews
- `rating_std` - Rating standard deviation

**Popularity Score:**
- `total_sales` - Total sales amount
- `avg_rating` - Average rating
- `review_count` - Review count
- `sales_normalized` - Normalized sales (0-1)
- `rating_normalized` - Normalized rating (0-1)
- `popularity_score` - Weighted popularity score (0-1)

**Key Methods:**
- `calculate_sales_velocity()` - Calculate sales velocity
- `calculate_return_rate()` - Calculate return rate
- `calculate_average_rating()` - Calculate average rating
- `calculate_popularity_score()` - Calculate popularity score
- `generate_product_features_from_olist()` - Generate all product features

### 5. FeatureEngineeringPipeline

Main orchestrator for all feature engineering tasks.

**Key Methods:**
- `run_full_pipeline()` - Execute complete feature engineering pipeline
- `generate_validation_reports()` - Generate validation reports for features

## Pipeline Execution

### Running Feature Engineering Pipeline

To run the complete feature engineering pipeline:

```bash
python ml-engine/app/services/feature_engineering.py
```

### Using Individual Feature Engineers

```python
from ml_engine.app.services.feature_engineering import (
    RFMFeatureEngineer,
    ForecastFeatureEngineer,
    SentimentFeatureEngineer,
    ProductFeatureEngineer
)

# RFM Features
rfm_engineer = RFMFeatureEngineer()
rfm_features = rfm_engineer.generate_rfm_from_olist()

# Forecast Features
forecast_engineer = ForecastFeatureEngineer()
forecast_features = forecast_engineer.generate_forecast_features_from_olist()

# Sentiment Features
sentiment_engineer = SentimentFeatureEngineer()
sentiment_features = sentiment_engineer.generate_sentiment_features_from_amazon()

# Product Features
product_engineer = ProductFeatureEngineer()
product_features = product_engineer.generate_product_features_from_olist()
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
textblob>=0.17.0
vaderSentiment>=3.3.2
python-dateutil>=2.8.0
```

Install dependencies:

```bash
pip install pandas numpy textblob vaderSentiment python-dateutil
```

Download TextBlob corpora:

```bash
python -m textblob.download_corpora
```

## Output Files

### RFM Features
- `data/features/rfm_features.csv` - Customer RFM analysis
- `data/features/rfm_features_validation_report.txt` - Validation report

### Forecast Features
- `data/features/forecast_features.csv` - Time series forecasting features
- `data/features/forecast_features_validation_report.txt` - Validation report

### Sentiment Features
- `data/features/sentiment_features.csv` - Amazon sentiment features
- `data/features/olist_sentiment_features.csv` - OLIST sentiment features

### Product Features
- `data/features/product_features.csv` - Product-level features
- `data/features/product_features_validation_report.txt` - Validation report

## Feature Validation Reports

Each feature dataset generates a validation report with:

- Total rows and columns
- Missing values (count and percentage)
- Duplicate rows
- Data types
- Memory usage
- Empty columns
- Constant columns
- Data quality score (0-100)

## Use Cases

### Customer Segmentation
Use RFM features to segment customers for targeted marketing:
```python
# Identify champions
champions = rfm_features[rfm_features['customer_segment'] == 'Champions']

# Identify at-risk customers
at_risk = rfm_features[rfm_features['customer_segment'] == 'At Risk']
```

### Demand Forecasting
Use forecast features for time series prediction:
```python
# Prepare features for ML model
X = forecast_features.drop(['total_sales', 'date'], axis=1)
y = forecast_features['total_sales']
```

### Sentiment Analysis
Use sentiment features for review analysis:
```python
# Analyze sentiment distribution
sentiment_dist = sentiment_features['sentiment_category'].value_counts()

# Identify negative reviews
negative_reviews = sentiment_features[sentiment_features['sentiment_category'] == 'Negative']
```

### Product Analytics
Use product features for inventory and pricing decisions:
```python
# Identify popular products
popular = product_features[product_features['popularity_score'] > 0.8]

# Identify high return rate products
high_returns = product_features[product_features['return_rate'] > 0.2]
```

## Best Practices

1. **Run ETL First**: Ensure ETL pipelines have been executed before feature engineering
2. **Check Validation Reports**: Review validation reports for data quality issues
3. **Handle Missing Values**: Some features may have missing values (e.g., new products)
4. **Normalize Features**: Consider normalizing features before ML model training
5. **Feature Selection**: Use domain knowledge to select relevant features
6. **Monitor Drift**: Monitor feature distributions over time for concept drift

## Extending Feature Engineering

To add new feature engineers:

```python
class CustomFeatureEngineer:
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path) if base_path else Path.cwd()
        self.loader = DataLoader(self.base_path)
    
    def generate_custom_features(self, df: pd.DataFrame) -> pd.DataFrame:
        # Implement custom feature logic
        return df
```

Then add to `FeatureEngineeringPipeline`:

```python
class FeatureEngineeringPipeline:
    def __init__(self, base_path: str = None):
        # ... existing code ...
        self.custom_engineer = CustomFeatureEngineer(base_path)
    
    def run_full_pipeline(self):
        # ... existing code ...
        custom_features = self.custom_engineer.generate_custom_features(df)
        self.loader.save_csv(custom_features, self.features_path / 'custom_features.csv')
```

## Performance Considerations

- **Memory Usage**: Large datasets may require chunked processing
- **Computation Time**: Rolling features can be computationally expensive
- **Caching**: Consider caching intermediate results for repeated runs
- **Parallel Processing**: Use parallel processing for independent feature calculations

## Troubleshooting

### Common Issues

**Issue**: TextBlob/VADER not installed
- **Solution**: Install with `pip install textblob vaderSentiment` and download corpora

**Issue**: Missing processed data
- **Solution**: Run ETL pipelines first to generate processed datasets

**Issue**: Memory error with large datasets
- **Solution**: Process data in chunks or increase available memory

**Issue**: Date parsing errors
- **Solution**: Ensure date columns are in correct format in processed data

## Integration with ML Pipelines

Features generated by this layer can be used directly in ML pipelines:

```python
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

# Load features
rfm = pd.read_csv('data/features/rfm_features.csv')
forecast = pd.read_csv('data/features/forecast_features.csv')

# Prepare data for ML
X = forecast.drop(['total_sales', 'date'], axis=1)
y = forecast['total_sales']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)

# Train model
model = RandomForestRegressor()
model.fit(X_train, y_train)
```

## Version History

- **v1.0.0** - Initial release with RFM, forecast, sentiment, and product features
