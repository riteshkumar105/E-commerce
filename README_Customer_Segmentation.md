# Customer Segmentation System Documentation

## Overview

The Customer Segmentation System provides production-grade models for segmenting customers based on their purchasing behavior. The system implements three different clustering approaches: RFM (Recency, Frequency, Monetary) analysis, KMeans clustering, and K-Prototypes clustering for mixed data types.

## Project Structure

```
ecommerce-analytics-platform/
├── models/
│   ├── rfm_model.py                      # RFM segmentation model
│   ├── kmeans_model.py                   # KMeans clustering model
│   ├── kprototypes_model.py              # K-Prototypes clustering model
│   ├── customer_segmentation_pipeline.py # Pipeline orchestrator
│   └── reports/                          # Generated reports and visualizations
│       ├── olist_segmentation_comparison.txt
│       ├── olist_segment_distribution.png
│       ├── olist_monetary_by_segment.png
│       └── olist_recency_by_segment.png
```

## Customer Segments

The system identifies the following customer segments:

- **Champions**: High recency, high frequency, high monetary value customers
- **Loyal Customers**: High frequency and monetary value
- **Potential Loyalists**: Recent customers with good frequency
- **New Customers**: Very recent customers with low frequency
- **At Risk**: Low recency but high frequency/monetary value
- **Lost Customers**: Low recency, low frequency, low monetary value

## Models

### 1. RFM Segmentation Model (`models/rfm_model.py`)

RFM (Recency, Frequency, Monetary) is a classic marketing technique used to analyze customer behavior.

**Features:**
- Recency: Days since last purchase
- Frequency: Number of unique orders
- Monetary: Total amount spent

**Scoring:**
- Each RFM dimension is scored on a 1-5 scale
- Scores are combined to create RFM segments
- Customer segments are assigned based on score combinations

**Key Methods:**
- `calculate_rfm()` - Calculate RFM metrics
- `fit()` - Fit the segmentation model
- `predict()` - Predict customer segments
- `evaluate()` - Evaluate clustering quality
- `save_model()` / `load_model()` - Model persistence
- `get_segment_summary()` - Get segment statistics

**Advantages:**
- Simple and interpretable
- No need for hyperparameter tuning
- Works well with small datasets
- Easy to explain to stakeholders

**Limitations:**
- Only uses three dimensions
- May miss complex patterns
- Manual segment assignment

### 2. KMeans Clustering Model (`models/kmeans_model.py`)

KMeans is an unsupervised clustering algorithm that partitions customers into K clusters based on feature similarity.

**Features:**
- Recency, Frequency, Monetary (sum, mean, std)
- Price metrics (mean, std)
- Feature scaling with StandardScaler
- Automatic segment naming based on cluster characteristics

**Key Methods:**
- `prepare_features()` - Prepare features for clustering
- `fit()` - Fit the KMeans model
- `predict()` - Predict customer segments
- `evaluate()` - Evaluate clustering quality
- `find_optimal_clusters()` - Find optimal K using elbow method
- `save_model()` / `load_model()` - Model persistence
- `get_segment_summary()` - Get segment statistics

**Advantages:**
- Can use multiple features
- Automatic cluster discovery
- Scales well to large datasets
- Works well with numeric data

**Limitations:**
- Requires specifying number of clusters
- Sensitive to outliers
- Assumes spherical clusters
- Only works with numeric data

### 3. K-Prototypes Clustering Model (`models/kprototypes_model.py`)

K-Prototypes is an extension of KMeans that can handle mixed data types (numeric and categorical).

**Features:**
- Numeric features: Recency, Frequency, Monetary, Price
- Categorical features: Customer state, Product category
- Handles mixed data types seamlessly
- Automatic segment naming

**Key Methods:**
- `prepare_features()` - Prepare features (numeric + categorical)
- `fit()` - Fit the K-Prototypes model
- `predict()` - Predict customer segments
- `evaluate()` - Evaluate clustering quality
- `find_optimal_clusters()` - Find optimal K using cost analysis
- `save_model()` / `load_model()` - Model persistence
- `get_segment_summary()` - Get segment statistics

**Advantages:**
- Handles mixed data types
- Can incorporate categorical variables
- More flexible than KMeans
- Better for complex customer profiles

**Limitations:**
- Requires kmodes library
- Slower than KMeans
- Requires specifying number of clusters
- More complex to interpret

## Evaluation Metrics

All models are evaluated using three clustering quality metrics:

### Silhouette Score
- Range: -1 to 1
- Higher is better
- Measures how similar an object is to its own cluster compared to other clusters
- Values close to 1 indicate well-separated clusters

### Davies-Bouldin Score
- Range: 0 to infinity
- Lower is better
- Measures average similarity between each cluster and its most similar cluster
- Values close to 0 indicate compact, well-separated clusters

### Calinski-Harabasz Score
- Range: 0 to infinity
- Higher is better
- Ratio of between-cluster dispersion to within-cluster dispersion
- Higher values indicate better defined clusters

## Pipeline Orchestrator

The `CustomerSegmentationPipeline` orchestrates all three models and generates comprehensive reports.

**Key Features:**
- Runs all three segmentation models
- Compares model performance
- Generates comparison reports
- Creates visualizations
- Saves trained models

**Usage:**
```python
from models.customer_segmentation_pipeline import CustomerSegmentationPipeline

pipeline = CustomerSegmentationPipeline()
pipeline.run_full_pipeline(dataset='olist', n_clusters=6)
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
scikit-learn>=1.3.0
joblib>=1.3.0
matplotlib>=3.7.0
seaborn>=0.12.0
kmodes>=0.12.0  # For K-Prototypes
```

Install dependencies:

```bash
pip install pandas numpy scikit-learn joblib matplotlib seaborn kmodes
```

## Running the Models

### Running Individual Models

**RFM Model:**
```bash
python models/rfm_model.py
```

**KMeans Model:**
```bash
python models/kmeans_model.py
```

**K-Prototypes Model:**
```bash
python models/kprototypes_model.py
```

### Running the Full Pipeline

```bash
python models/customer_segmentation_pipeline.py
```

### Using in Python Code

```python
from models.rfm_model import RFMSegmentationModel
from models.kmeans_model import KMeansSegmentationModel
from models.customer_segmentation_pipeline import CustomerSegmentationPipeline
from data_pipeline.transformers import DataLoader

# Load data
base_path = '/path/to/project'
loader = DataLoader(base_path)
df = loader.load_csv(base_path / 'data/processed/olist/merged_dataset.csv')

# RFM Segmentation
rfm_model = RFMSegmentationModel(base_path)
rfm_model.fit(df)
rfm_summary = rfm_model.get_segment_summary()
print(rfm_summary)

# KMeans Segmentation
kmeans_model = KMeansSegmentationModel(base_path, n_clusters=6)
kmeans_model.fit(df)
kmeans_summary = kmeans_model.get_segment_summary(df)
print(kmeans_summary)

# Full Pipeline
pipeline = CustomerSegmentationPipeline(base_path)
pipeline.run_full_pipeline(dataset='olist', n_clusters=6)
```

## Model Persistence

All models support saving and loading:

```python
# Save model
model.save_model('my_model.pkl')

# Load model
model.load_model('my_model.pkl')

# Predict with loaded model
predictions = model.predict(new_data)
```

## Output Files

### Trained Models
- `models/rfm_segmentation_model.pkl`
- `models/kmeans_segmentation_model.pkl`
- `models/kprototypes_segmentation_model.pkl`

### Reports
- `models/reports/{dataset}_segmentation_comparison.txt` - Text comparison report
- `models/reports/{dataset}_segment_distribution.png` - Segment distribution visualization
- `models/reports/{dataset}_monetary_by_segment.png` - Monetary value by segment
- `models/reports/{dataset}_recency_by_segment.png` - Recency by segment

## Finding Optimal Clusters

### KMeans Elbow Method

```python
from models.kmeans_model import KMeansSegmentationModel

model = KMeansSegmentationModel()
cluster_range, inertias, silhouette_scores = model.find_optimal_clusters(
    df, max_clusters=10
)

# Plot elbow curve
import matplotlib.pyplot as plt
plt.plot(cluster_range, inertias, 'bo-')
plt.xlabel('Number of clusters')
plt.ylabel('Inertia')
plt.title('Elbow Method')
plt.show()
```

### K-Prototypes Cost Analysis

```python
from models.kprototypes_model import KPrototypesSegmentationModel

model = KPrototypesSegmentationModel()
cluster_range, costs = model.find_optimal_clusters(
    df, max_clusters=10
)

# Plot cost curve
import matplotlib.pyplot as plt
plt.plot(cluster_range, costs, 'bo-')
plt.xlabel('Number of clusters')
plt.ylabel('Cost')
plt.title('Cost Analysis')
plt.show()
```

## Customization

### Changing Number of Clusters

```python
# KMeans with 8 clusters
kmeans_model = KMeansSegmentationModel(base_path, n_clusters=8)

# K-Prototypes with 8 clusters
kprototypes_model = KPrototypesSegmentationModel(base_path, n_clusters=8)
```

### Custom Segment Names

Modify the `_assign_segment_names` method in each model to customize segment naming logic.

### Adding Custom Features

Modify the `prepare_features` method to include additional features relevant to your business.

## Best Practices

1. **Data Preparation**: Ensure ETL pipelines have been executed before running segmentation
2. **Feature Scaling**: Use feature scaling for KMeans and K-Prototypes
3. **Cluster Selection**: Use elbow method and silhouette analysis to choose optimal K
4. **Model Comparison**: Compare all three models to choose the best for your use case
5. **Segment Validation**: Validate segments with domain experts
6. **Regular Updates**: Re-train models periodically with new data

## Troubleshooting

### Common Issues

**Issue**: ImportError for kmodes
- **Solution**: Install with `pip install kmodes`

**Issue**: File not found error
- **Solution**: Run ETL pipelines first to generate processed datasets

**Issue**: Memory error with large datasets
- **Solution**: Use sampling or increase available memory

**Issue**: Poor clustering results
- **Solution**: Try different number of clusters, feature combinations, or preprocessing

**Issue**: K-Prototypes not available
- **Solution**: Install kmodes library or use only RFM and KMeans models

## Integration with Marketing

Use customer segments for:

- **Targeted Marketing**: Tailor campaigns to specific segments
- **Customer Retention**: Focus on at-risk and lost customers
- **Upselling/Cross-selling**: Target champions and loyal customers
- **Customer Acquisition**: Understand characteristics of high-value segments
- **Resource Allocation**: Prioritize segments based on value

## Performance Considerations

- **RFM**: Fast, suitable for real-time segmentation
- **KMeans**: Moderate speed, good for batch processing
- **K-Prototypes**: Slower due to categorical handling
- **Memory**: All models can handle large datasets with appropriate hardware
- **Scalability**: KMeans scales best for very large datasets

## Extending the System

To add new segmentation models:

```python
class CustomSegmentationModel:
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path) if base_path else Path.cwd()
        self.models_path = self.base_path / 'models'
    
    def fit(self, df: pd.DataFrame):
        # Implement custom logic
        pass
    
    def predict(self, df: pd.DataFrame):
        # Implement custom logic
        pass
    
    def evaluate(self, X: pd.DataFrame):
        # Return evaluation metrics
        pass
    
    def save_model(self, filename: str):
        # Save model
        pass
    
    def load_model(self, filename: str):
        # Load model
        pass
```

Then add to `CustomerSegmentationPipeline`.

## Version History

- **v1.0.0** - Initial release with RFM, KMeans, and K-Prototypes models
