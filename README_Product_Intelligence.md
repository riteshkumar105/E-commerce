# Product Intelligence System Documentation

## Overview

The Product Intelligence System provides comprehensive analytics and insights for product performance, including sales velocity, return rates, popularity metrics, growth analysis, and revenue contribution. The system includes feature calculation engines, ranking algorithms, frontend widgets, backend services, and automated report generation.

## Project Structure

```
ecommerce-analytics-platform/
├── ml-engine/
│   ├── app/models/product_intelligence/
│   │   ├── product_feature_engine.py       # Product feature calculation
│   │   ├── product_ranking_engine.py       # Product ranking algorithms
│   │   ├── product_reports.py              # Report generation
│   │   ├── generate_product_features.py    # Feature generation script
│   │   └── test_product_intelligence.py    # Unit tests
│   └── reports/product_intelligence/        # Generated reports
├── frontend/src/components/product/
│   ├── ProductCard.tsx                      # Product card widget
│   ├── InventoryBar.tsx                     # Inventory status widget
│   ├── ReturnRateWidget.tsx                 # Return rate widget
│   ├── LifecycleStage.tsx                   # Lifecycle stage widget
│   └── CrossSellWidget.tsx                  # Cross-sell widget
├── backend/src/services/product/
│   ├── product.service.ts                  # Product service layer
│   ├── product.controller.ts                # Product controller
│   └── product.routes.ts                   # Product routes
└── data/features/
    └── product_features.csv                 # Generated product features
```

## Product Features

### Calculated Metrics

The system calculates the following product intelligence features:

1. **Sales Velocity**: Units sold per day
2. **Return Rate**: Percentage of returned orders
3. **Product Popularity**: Score based on unique customers and total quantity
4. **Product Growth Rate**: Percentage change in sales over time
5. **Average Rating**: Mean customer rating
6. **Revenue Contribution**: Percentage of total revenue

### Feature Engine (`product_feature_engine.py`)

Calculates comprehensive product intelligence features from transaction data.

**Key Methods:**
- `calculate_sales_velocity()` - Units sold per day
- `calculate_return_rate()` - Returned orders / total orders
- `calculate_product_popularity()` - Popularity score based on customers and quantity
- `calculate_growth_rate()` - Percentage change in sales
- `calculate_average_rating()` - Mean customer rating
- `calculate_revenue_contribution()` - Revenue percentage contribution
- `generate_product_features()` - Complete feature generation pipeline

**Usage:**
```python
from ml_engine.app.models.product_intelligence.product_feature_engine import ProductFeatureEngine

engine = ProductFeatureEngine()
features = engine.generate_product_features(df)
engine.save_features(features)
```

## Product Ranking Engine

### Ranking Algorithms (`product_ranking_engine.py`)

Provides intelligent product ranking based on various criteria.

**Ranking Categories:**
- **Top Products**: Best performing by revenue, sales velocity, popularity, etc.
- **Underperforming Products**: Lowest performing products
- **Fast Moving Products**: High sales velocity and growth
- **Slow Moving Products**: Low sales velocity

**Key Methods:**
- `rank_top_products()` - Rank top N products by criteria
- `rank_underperforming_products()` - Rank bottom N products
- `rank_fast_moving_products()` - Rank by velocity and growth
- `rank_slow_moving_products()` - Rank by low velocity
- `rank_by_custom_criteria()` - Custom weighted ranking
- `get_product_lifecycle_stage()` - Determine lifecycle stage

**Usage:**
```python
from ml_engine.app.models.product_intelligence.product_ranking_engine import ProductRankingEngine

engine = ProductRankingEngine()
df = engine.load_features()

# Get top products
top_products = engine.rank_top_products(df, criteria='revenue_contribution', top_n=10)

# Get fast moving products
fast_moving = engine.rank_fast_moving_products(df, velocity_threshold=10, top_n=10)

# Get lifecycle stage
stage = engine.get_product_lifecycle_stage(df, product_id='P123')
```

## Frontend Widgets

### ProductCard (`ProductCard.tsx`)

Displays comprehensive product information with key metrics.

**Features:**
- Product name and ID
- Lifecycle stage badge
- Revenue display
- Sales velocity with progress bar
- Growth rate with trend indicator
- Average rating
- Return rate with color coding
- Revenue contribution percentage

### InventoryBar (`InventoryBar.tsx`)

Displays inventory level with status indicators.

**Features:**
- Stock level display
- Inventory percentage bar
- Sales velocity
- Status badges (Critical, Low, Moderate, Healthy)
- Days of stock calculation

### ReturnRateWidget (`ReturnRateWidget.tsx`)

Displays return rate analysis with visual indicators.

**Features:**
- Return rate percentage
- Status indicator (Excellent, Good, Moderate, High)
- Total orders count
- Returned orders count
- Visual progress bar

### LifecycleStage (`LifecycleStage.tsx`)

Displays product lifecycle stage with timeline.

**Features:**
- Lifecycle stage badge
- Stage description
- Growth rate and sales velocity
- Visual timeline
- Stage indicators (Introduction, Growth, Maturity, Decline)

### CrossSellWidget (`CrossSellWidget.tsx`)

Displays cross-sell product recommendations.

**Features:**
- Similar product list
- Similarity scores
- Purchase frequency
- Average ratings
- Add to cart buttons

## Backend Services

### Product Service (`product.service.ts`)

Service layer for product intelligence operations.

**Methods:**
- `getProductFeatures()` - Get features for specific product
- `getAllProductFeatures()` - Get all product features
- `getTopProducts()` - Get top products by criteria
- `getUnderperformingProducts()` - Get underperforming products
- `getFastMovingProducts()` - Get fast moving products
- `getSlowMovingProducts()` - Get slow moving products
- `getProductLifecycleStage()` - Get lifecycle stage
- `getRankingReport()` - Get comprehensive ranking report
- `searchProducts()` - Search products by filters

### Product Controller (`product.controller.ts`)

REST API controller for product endpoints.

**Endpoints:**
- `GET /api/products/:productId/features` - Get product features
- `GET /api/products/features/all` - Get all product features
- `GET /api/products/ranking/top` - Get top products
- `GET /api/products/ranking/underperforming` - Get underperforming products
- `GET /api/products/ranking/fast-moving` - Get fast moving products
- `GET /api/products/ranking/slow-moving` - Get slow moving products
- `GET /api/products/:productId/lifecycle` - Get lifecycle stage
- `GET /api/products/ranking/report` - Get ranking report
- `GET /api/products/search` - Search products

### Product Routes (`product.routes.ts`)

Route definitions and module configuration.

## Reports and Visualizations

### Report Generator (`product_reports.py`)

Generates comprehensive product intelligence reports and visualizations.

**Report Types:**
- Top Products Report
- Underperforming Products Report
- Lifecycle Analysis Report
- Revenue Contribution Report
- Comprehensive Dashboard

**Visualizations:**
- Revenue distribution histogram
- Sales velocity vs growth rate scatter plot
- Rating distribution
- Return rate distribution
- Top 10 products bar chart
- Cumulative revenue contribution (Pareto)

**Usage:**
```python
from ml_engine.app.models.product_intelligence.product_reports import ProductReportsGenerator

generator = ProductReportsGenerator()
report = generator.generate_comprehensive_report()
```

## Running the System

### Generate Product Features

```bash
python ml-engine/app/models/product_intelligence/generate_product_features.py
```

### Generate Reports

```python
from ml_engine.app.models.product_intelligence.product_reports import ProductReportsGenerator

generator = ProductReportsGenerator()
report = generator.generate_comprehensive_report()
```

### Run Unit Tests

```bash
python ml-engine/app/models/product_intelligence/test_product_intelligence.py
```

### Start Backend API

```bash
# With NestJS
cd backend
npm run start:dev
```

### Start Frontend

```bash
# With React/Vite
cd frontend
npm run dev
```

## Product Lifecycle Stages

The system determines product lifecycle stages based on growth rate and sales velocity:

- **Introduction**: High growth rate (>20%) and low sales velocity (<10)
- **Growth**: High growth rate (>10%) and moderate/high sales velocity (>=10)
- **Maturity**: Stable growth rate (0-10%) and high sales velocity (>=10)
- **Decline**: Negative growth rate (<0)

## Ranking Criteria

Available ranking criteria:

- `revenue_contribution` - Revenue percentage
- `sales_velocity` - Units sold per day
- `popularity_score` - Popularity metric
- `growth_rate` - Percentage growth
- `average_rating` - Customer rating
- `return_rate` - Return percentage

## API Examples

### Get Top Products

```bash
GET /api/products/ranking/top?criteria=revenue_contribution&limit=10
```

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "product_id": "P123",
      "revenue_contribution": 25.5,
      "total_revenue": 50000,
      "rank": 1
    }
  ],
  "criteria": "revenue_contribution",
  "count": 10
}
```

### Get Product Lifecycle Stage

```bash
GET /api/products/P123/lifecycle
```

**Response:**
```json
{
  "success": true,
  "data": {
    "product_id": "P123",
    "lifecycle_stage": "growth"
  }
}
```

### Search Products

```bash
GET /api/products/search?minRating=4&maxReturnRate=0.1&minGrowthRate=5
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
seaborn>=0.12.0
```

Required Node.js packages:

```txt
react>=18.0.0
@nestjs/common>=10.0.0
lucide-react>=0.300.0
```

Install Python dependencies:
```bash
pip install pandas numpy matplotlib seaborn
```

Install Node.js dependencies:
```bash
npm install react @nestjs/common lucide-react
```

## Scalable Architecture

The system follows a scalable architecture:

1. **Separation of Concerns**: Clear separation between feature calculation, ranking, and reporting
2. **Reusable Services**: Backend services are reusable across different endpoints
3. **Modular Components**: Frontend widgets are independent and reusable
4. **API Layer**: RESTful API for easy integration
5. **Data Pipeline**: Automated feature generation pipeline
6. **Caching Strategy**: Features can be cached for performance
7. **Async Processing**: Support for async operations in backend

## Best Practices

1. **Data Preparation**: Ensure transaction data is cleaned and formatted
2. **Feature Generation**: Run feature generation regularly for up-to-date insights
3. **Ranking Criteria**: Choose appropriate ranking criteria for your use case
4. **Lifecycle Monitoring**: Monitor product lifecycle stages for strategic decisions
5. **API Usage**: Use appropriate pagination for large datasets
6. **Frontend Optimization**: Use lazy loading for product lists
7. **Report Scheduling**: Schedule automated report generation
8. **Error Handling**: Implement proper error handling in production

## Troubleshooting

### Common Issues

**Issue**: Features file not found
- **Solution**: Run `generate_product_features.py` to generate features

**Issue**: Empty ranking results
- **Solution**: Check if features are calculated and data is available

**Issue**: Visualization errors
- **Solution**: Ensure matplotlib and seaborn are installed

**Issue**: API connection errors
- **Solution**: Check backend service is running and ports are correct

## Performance Considerations

- **Feature Calculation**: Batch processing for large datasets
- **Ranking**: Use indexes for faster sorting
- **API Response**: Implement pagination for large result sets
- **Frontend**: Use virtual scrolling for large product lists
- **Caching**: Cache frequently accessed product features
- **Database**: Consider database indexing for product queries

## Extending the System

To add new features:

1. Add calculation method to `ProductFeatureEngine`
2. Add ranking method to `ProductRankingEngine`
3. Add API endpoint in `ProductController`
4. Create frontend widget if needed
5. Add unit tests
6. Update documentation

## Integration with Production

Use the Product Intelligence System for:
- **Inventory Management**: Optimize stock levels based on sales velocity
- **Product Strategy**: Identify top and underperforming products
- **Marketing**: Focus on products in growth stage
- **Pricing**: Adjust pricing based on lifecycle stage
- **Cross-selling**: Recommend related products
- **Revenue Optimization**: Focus on high-contribution products

## Version History

- **v1.0.0** - Initial release with feature calculation, ranking, and reporting
