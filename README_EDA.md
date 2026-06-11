# EDA Notebooks Documentation

## Overview

This document describes the Exploratory Data Analysis (EDA) notebooks created for the E-Commerce Analytics Platform. These notebooks provide comprehensive analysis of the OLIST, UK Retail, and Amazon datasets with automatic chart export functionality.

## Project Structure

```
ecommerce-analytics-platform/
├── notebooks/
│   ├── olist/
│   │   └── olist_eda.ipynb              # OLIST dataset EDA
│   ├── uk_retail/
│   │   └── uk_retail_eda.ipynb         # UK Retail dataset EDA
│   ├── amazon/
│   │   └── amazon_eda.ipynb            # Amazon dataset EDA
│   └── outputs/                        # Generated visualizations
│       ├── olist/
│       ├── uk_retail/
│       └── amazon/
```

## Notebooks Overview

### 1. OLIST EDA Notebook (`notebooks/olist/olist_eda.ipynb`)

**Dataset:** OLIST Brazilian e-commerce dataset (7 tables merged)

**Analyses Performed:**
- Missing value analysis
- Correlation analysis with heatmap
- Customer behavior analysis (states, cities, order status)
- Product analysis (categories, price distribution, freight distribution)
- Revenue analysis (daily/monthly trends, payment types)
- Seasonal trends (day of week, hour of day, month)
- Geographic trends (revenue by state, seller distribution)
- Review analysis (score distribution, scores by category)
- Additional visualizations (price vs freight, order value boxplot)

**Generated Visualizations:**
- Missing values bar charts
- Correlation heatmap
- Customer states/cities distribution
- Order status pie chart
- Product categories distribution
- Price/freight histograms
- Daily/monthly revenue trends
- Revenue by payment type
- Orders by day/hour/month
- Revenue by state
- Seller states distribution
- Review scores distribution
- Price vs freight scatterplot
- Order value boxplot

**Output Directory:** `notebooks/outputs/olist/`

### 2. UK Retail EDA Notebook (`notebooks/uk_retail/uk_retail_eda.ipynb`)

**Dataset:** UK online retail dataset

**Analyses Performed:**
- Missing value analysis
- Correlation analysis with heatmap
- Customer behavior analysis (top customers, purchase distribution)
- Product analysis (top products, price/quantity distribution)
- Revenue analysis (daily/monthly trends, by country)
- Seasonal trends (day of week, hour of day, month)
- Geographic trends (orders by country, average order value)
- Additional visualizations (quantity vs price, total amount boxplot)

**Generated Visualizations:**
- Missing values bar chart
- Correlation heatmap
- Top customers bar chart
- Customer purchase distribution histogram
- Top products bar chart
- Price/quantity histograms
- Daily/monthly revenue trends
- Revenue by country
- Orders by day/hour/month
- Orders by country
- Average order value by country
- Quantity vs price scatterplot
- Total amount boxplot

**Output Directory:** `notebooks/outputs/uk_retail/`

### 3. Amazon EDA Notebook (`notebooks/amazon/amazon_eda.ipynb`)

**Dataset:** Amazon product reviews dataset

**Analyses Performed:**
- Missing value analysis
- Correlation analysis with heatmap
- Product analysis (top products, categories)
- Rating analysis (distribution, pie chart, by category)
- Review analysis (title/content length distribution)
- Sentiment analysis (distribution, score distribution, by rating)
- Helpfulness analysis (positive/total votes, helpfulness by rating)
- Temporal analysis (reviews over time, average rating over time)
- Additional visualizations (rating vs length, rating by category boxplot)

**Generated Visualizations:**
- Missing values bar chart
- Correlation heatmap
- Top products/categories bar charts
- Rating distribution (bar & pie)
- Average rating by category
- Title/content length histograms
- Sentiment distribution
- Sentiment score distribution
- Sentiment by rating boxplot
- Positive/total votes histograms
- Helpfulness by rating boxplot
- Reviews over time line chart
- Average rating over time line chart
- Rating vs length scatterplot
- Rating by category boxplot

**Output Directory:** `notebooks/outputs/amazon/`

## Running the Notebooks

### Prerequisites

Ensure the ETL pipelines have been executed to generate the processed datasets:

```bash
python run_pipelines.py
```

### Running Individual Notebooks

**Using Jupyter Notebook:**
```bash
jupyter notebook notebooks/olist/olist_eda.ipynb
jupyter notebook notebooks/uk_retail/uk_retail_eda.ipynb
jupyter notebook notebooks/amazon/amazon_eda.ipynb
```

**Using JupyterLab:**
```bash
jupyter lab
```

Then navigate to the desired notebook.

### Running All Notebooks Programmatically

You can run all notebooks programmatically using `nbconvert`:

```bash
# Convert and run all notebooks
jupyter nbconvert --to notebook --execute notebooks/olist/olist_eda.ipynb
jupyter nbconvert --to notebook --execute notebooks/uk_retail/uk_retail_eda.ipynb
jupyter nbconvert --to notebook --execute notebooks/amazon/amazon_eda.ipynb
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
seaborn>=0.12.0
jupyter>=1.0.0
ipykernel>=6.0.0
```

Install dependencies:

```bash
pip install pandas numpy matplotlib seaborn jupyter ipykernel
```

## Automatic Chart Export

All notebooks include automatic chart export functionality:

- Charts are saved as high-resolution PNG files (300 DPI)
- Output directory: `notebooks/outputs/{dataset}/`
- File naming convention: `{chart_name}.png`
- Automatic directory creation if it doesn't exist

**Example:**
```python
plt.savefig(OUTPUT_PATH / 'chart_name.png', dpi=300, bbox_inches='tight')
```

## Visualization Types

### Heatmaps
- Correlation matrices showing relationships between numeric variables
- Color-coded for easy interpretation
- Annotations showing correlation coefficients

### Histograms
- Distribution analysis for continuous variables
- KDE (Kernel Density Estimation) overlays
- Outlier detection through visual inspection

### Bar Charts
- Categorical data visualization
- Top N analysis (e.g., top 20 products)
- Horizontal orientation for long labels

### Pie Charts
- Proportion visualization
- Order status distribution
- Rating distribution

### Boxplots
- Distribution summary with quartiles
- Outlier identification
- Comparison across categories

### Scatterplots
- Relationship between two continuous variables
- Outlier detection
- Correlation visualization

### Line Charts
- Time series trends
- Revenue over time
- Rating trends

## Customization

### Changing Chart Styles

The notebooks use seaborn style. To change:

```python
# Available styles: 'seaborn-v0_8-darkgrid', 'seaborn-v0_8-whitegrid', 
# 'seaborn-v0_8-dark', 'seaborn-v0_8-white', 'seaborn-v0_8-ticks'
plt.style.use('seaborn-v0_8-darkgrid')
```

### Changing Color Palettes

```python
# Available palettes: 'husl', 'viridis', 'magma', 'rocket', 'Set2', 'Spectral', etc.
sns.set_palette('husl')
```

### Adjusting Chart Resolution

```python
# Change DPI for higher/lower resolution
plt.savefig(OUTPUT_PATH / 'chart_name.png', dpi=300, bbox_inches='tight')
```

### Modifying Output Path

```python
# Change output directory
OUTPUT_PATH = BASE_PATH / 'notebooks/outputs/custom_folder'
```

## Output Files

### OLIST Output Files
- `missing_values.png`
- `correlation_heatmap.png`
- `customer_states.png`
- `customer_cities.png`
- `order_status_pie.png`
- `product_categories.png`
- `price_distribution.png`
- `freight_distribution.png`
- `daily_revenue_trend.png`
- `monthly_revenue_trend.png`
- `revenue_by_payment.png`
- `orders_by_day.png`
- `orders_by_hour.png`
- `orders_by_month.png`
- `revenue_by_state.png`
- `seller_states.png`
- `review_scores.png`
- `review_scores_by_category.png`
- `price_vs_freight.png`
- `order_value_boxplot.png`

### UK Retail Output Files
- `missing_values.png`
- `correlation_heatmap.png`
- `top_customers.png`
- `customer_purchase_dist.png`
- `top_products.png`
- `price_distribution.png`
- `quantity_distribution.png`
- `daily_revenue_trend.png`
- `monthly_revenue_trend.png`
- `revenue_by_country.png`
- `orders_by_day.png`
- `orders_by_hour.png`
- `orders_by_month.png`
- `orders_by_country.png`
- `avg_order_by_country.png`
- `quantity_vs_price.png`
- `total_amount_boxplot.png`
- `invoice_total_boxplot.png`

### Amazon Output Files
- `missing_values.png`
- `correlation_heatmap.png`
- `top_products.png`
- `top_categories.png`
- `rating_distribution.png`
- `rating_pie.png`
- `avg_rating_by_category.png`
- `title_length_dist.png`
- `content_length_dist.png`
- `sentiment_distribution.png`
- `sentiment_score_dist.png`
- `sentiment_by_rating.png`
- `positive_votes_dist.png`
- `total_votes_dist.png`
- `helpfulness_by_rating.png`
- `reviews_over_time.png`
- `avg_rating_over_time.png`
- `rating_vs_length.png`
- `rating_by_category_boxplot.png`

## Best Practices

1. **Run ETL First**: Always execute ETL pipelines before running EDA notebooks
2. **Check Output**: Verify charts are saved in the correct output directory
3. **Review Charts**: Examine generated charts for data quality issues
4. **Customize as Needed**: Modify notebooks to add domain-specific analyses
5. **Save Results**: Export notebook to HTML/PDF for sharing
6. **Version Control**: Commit notebooks and generated charts separately

## Extending Notebooks

To add custom analyses:

```python
# Add new analysis cell
plt.figure(figsize=(12, 6))
sns.barplot(x=your_data.values, y=your_data.index, palette='viridis')
plt.title('Your Custom Analysis', fontsize=14, fontweight='bold')
plt.xlabel('X-axis Label')
plt.ylabel('Y-axis Label')
plt.tight_layout()
plt.savefig(OUTPUT_PATH / 'custom_analysis.png', dpi=300, bbox_inches='tight')
plt.show()
```

## Troubleshooting

### Common Issues

**Issue**: ModuleNotFoundError
- **Solution**: Install required packages with `pip install pandas numpy matplotlib seaborn jupyter`

**Issue**: File not found error
- **Solution**: Run ETL pipelines first to generate processed datasets

**Issue**: Charts not saving
- **Solution**: Check OUTPUT_PATH directory exists and has write permissions

**Issue**: Memory error with large datasets
- **Solution**: Use sampling: `df.sample(n=10000)` for visualizations

**Issue**: Date parsing errors
- **Solution**: Ensure date columns are in correct format in processed data

## Integration with Reports

Generated charts can be used in:
- Business reports
- Presentations
- Documentation
- Dashboards
- ML model documentation

## Performance Considerations

- **Sampling**: Use data sampling for large datasets to improve performance
- **Caching**: Consider caching processed data for repeated notebook runs
- **Parallel Processing**: Not applicable for sequential notebook execution
- **Memory Usage**: Monitor memory usage with large datasets

## Version History

- **v1.0.0** - Initial release with OLIST, UK Retail, and Amazon EDA notebooks
