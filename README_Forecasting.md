# Demand Forecasting System Documentation

## Overview

The Demand Forecasting System provides production-grade models for predicting demand across multiple time horizons. The system includes five different forecasting approaches, comprehensive model management, drift detection, and automated retraining capabilities.

## Project Structure

```
ecommerce-analytics-platform/
├── ml-engine/
│   ├── app/models/forecasting/
│   │   ├── prophet_model.py              # Prophet forecasting model
│   │   ├── xgboost_model.py               # XGBoost forecasting model
│   │   ├── lstm_model.py                  # LSTM forecasting model
│   │   ├── ensemble_model.py              # Ensemble forecasting model
│   │   ├── cold_start_model.py            # Cold start forecasting model
│   │   ├── model_registry.py             # Model versioning registry
│   │   ├── model_trainer.py               # Training orchestration
│   │   ├── drift_detector.py              # Model drift detection
│   │   ├── retrainer.py                  # Automated retraining
│   │   └── test_forecasting_models.py     # Unit tests
│   └── saved_models/
│       ├── registry/                      # Model registry data
│       ├── drift_monitoring/              # Drift detection reports
│       └── retraining/                    # Retraining history
└── data/features/
    └── forecast_features.csv             # Input features for forecasting
```

## Forecasting Models

### 1. Prophet Model (`prophet_model.py`)

Facebook Prophet implementation for time series forecasting with automatic seasonality detection.

**Features:**
- Automatic seasonality detection (yearly, weekly, daily)
- Holiday effects
- Trend changepoints
- Cross-validation
- Uncertainty intervals
- Component analysis

**Key Methods:**
- `fit()` - Train the Prophet model
- `predict()` - Generate forecasts
- `evaluate()` - Evaluate model performance
- `save_model()` / `load_model()` - Model persistence
- `get_forecast_components()` - Extract trend and seasonality components

**Best For:**
- Time series with strong seasonality
- Business with holiday effects
- Need for interpretable components
- Medium-sized datasets

**Dependencies:**
```bash
pip install prophet
```

### 2. XGBoost Model (`xgboost_model.py`)

XGBoost implementation for time series forecasting with feature engineering and hyperparameter tuning.

**Features:**
- Feature importance analysis
- Hyperparameter tuning (randomized search)
- Time series cross-validation
- Lag and rolling window features
- Gradient boosting
- Missing value handling

**Key Methods:**
- `fit()` - Train with optional hyperparameter tuning
- `predict()` - Generate predictions
- `evaluate()` - Evaluate with train-test split
- `cross_validate()` - Time series CV
- `get_feature_importance()` - Feature importance scores
- `find_optimal_clusters()` - Elbow method for K selection

**Best For:**
- Large datasets
- Need for feature importance
- Complex feature interactions
- High accuracy requirements

**Dependencies:**
```bash
pip install xgboost scikit-learn
```

### 3. LSTM Model (`lstm_model.py`)

LSTM implementation using TensorFlow/Keras for multi-step forecasting with sequence modeling.

**Features:**
- Multi-step forecasting
- Sequence modeling
- Early stopping
- GPU compatibility
- Dropout regularization
- Learning rate scheduling

**Key Methods:**
- `fit()` - Train with early stopping
- `predict()` - Generate multi-step forecasts
- `evaluate()` - Evaluate model performance
- `save_model()` / `load_model()` - Save/load Keras models
- `_configure_gpu()` - GPU configuration

**Best For:**
- Complex temporal patterns
- Long-term dependencies
- Multi-step forecasting
- Large datasets with GPU

**Dependencies:**
```bash
pip install tensorflow
```

### 4. Ensemble Model (`ensemble_model.py`)

Ensemble implementation combining multiple base models with weighted averaging, stacking, and voting.

**Features:**
- Weighted averaging
- Stacking with meta-model
- Voting ensemble
- Dynamic weight adjustment
- Model performance tracking
- Base model management

**Key Methods:**
- `fit()` - Train ensemble with base models
- `predict()` - Generate ensemble predictions
- `evaluate()` - Evaluate ensemble performance
- `_weighted_average()` - Weighted averaging combination
- `_stacking()` - Stacking with meta-model
- `_voting()` - Simple voting combination

**Best For:**
- Improved accuracy through ensemble
- Robustness to model failures
- Combining different model types
- Production deployment

**Dependencies:**
```bash
pip install scikit-learn prophet xgboost tensorflow
```

### 5. Cold Start Model (`cold_start_model.py`)

Cold start forecasting for new products using similar products and category-level forecasting.

**Features:**
- Similar product forecasting
- Category-level forecasting
- Feature similarity matching
- Cosine similarity
- Ensemble of similar products
- Hierarchical forecasting

**Key Methods:**
- `fit_category_models()` - Train category-level models
- `forecast_new_product()` - Forecast for new products
- `find_similar_products()` - Find similar products
- `prepare_product_features()` - Product feature engineering
- `evaluate()` - Leave-one-out CV evaluation

**Best For:**
- New product launches
- Limited historical data
- Product catalog management
- Category-based forecasting

**Dependencies:**
```bash
pip install scikit-learn
```

## Supporting Infrastructure

### Model Registry (`model_registry.py`)

Centralized registry for managing model versions, metadata, and lifecycle.

**Features:**
- Model versioning
- Metadata tracking
- Production model management
- Model comparison
- Model lineage tracking
- Import/export functionality

**Key Methods:**
- `register_model()` - Register a new model
- `get_model()` - Get model by ID
- `get_production_model()` - Get production model
- `list_models()` - List models with filters
- `compare_models()` - Compare multiple models
- `set_production_model()` - Set model as production
- `delete_model()` - Delete model from registry

**Usage:**
```python
from ml_engine.app.models.forecasting.model_registry import ModelRegistry

registry = ModelRegistry()
model_id = registry.register_model(
    model_name='demand_forecast',
    model_type='xgboost',
    model_path='ml-engine/saved_models/xgboost_model.pkl',
    metrics={'mae': 10.5, 'rmse': 15.2},
    hyperparameters={'n_estimators': 100},
    data_version='v1.0',
    set_as_production=True
)
```

### Model Trainer (`model_trainer.py`)

Orchestrates training of forecasting models with hyperparameter tuning and evaluation.

**Features:**
- Multi-model training
- Hyperparameter tuning
- Model evaluation
- Model registration
- Training history tracking
- Automatic best model selection

**Key Methods:**
- `train_prophet()` - Train Prophet model
- `train_xgboost()` - Train XGBoost model
- `train_lstm()` - Train LSTM model
- `train_ensemble()` - Train Ensemble model
- `train_cold_start()` - Train Cold Start model
- `train_all_models()` - Train all models
- `compare_models()` - Compare trained models

**Usage:**
```python
from ml_engine.app.models.forecasting.model_trainer import ModelTrainer

trainer = ModelTrainer()
results = trainer.train_all_models(df)
comparison = trainer.compare_models()
```

### Drift Detector (`drift_detector.py`)

Detects and monitors model drift in production forecasting models.

**Features:**
- Data drift detection
- Concept drift detection
- Performance drift detection
- Statistical tests (KS test, PSI)
- Alerting thresholds
- Drift history tracking

**Key Methods:**
- `set_baseline()` - Set baseline data and metrics
- `detect_data_drift()` - Detect data distribution drift
- `detect_performance_drift()` - Detect performance degradation
- `detect_concept_drift()` - Detect concept drift
- `detect_all_drift()` - Detect all drift types
- `get_drift_history()` - Get drift detection history

**Drift Metrics:**
- Kolmogorov-Smirnov test
- Wasserstein distance
- Population Stability Index (PSI)
- Mean shift
- Correlation shift

**Usage:**
```python
from ml_engine.app.models.forecasting.drift_detector import DriftDetector

detector = DriftDetector()
detector.set_baseline(baseline_data, baseline_predictions, baseline_actuals)
drift_results = detector.detect_all_drift(current_data, current_predictions, current_actuals)
```

### Model Retrainer (`retrainer.py`)

Automated retraining of forecasting models based on drift detection and performance thresholds.

**Features:**
- Drift-based retraining triggers
- Scheduled retraining
- Performance threshold monitoring
- Automatic model promotion
- Retraining history
- Rollback capability

**Key Methods:**
- `check_retrain_needed()` - Check if retraining is needed
- `retrain_model()` - Retrain a specific model
- `schedule_retrain()` - Schedule periodic retraining
- `check_scheduled_retrains()` - Check scheduled retrains
- `rollback_model()` - Rollback to previous version
- `generate_retrain_report()` - Generate retraining statistics

**Usage:**
```python
from ml_engine.app.models.forecasting.retrainer import ModelRetrainer

retrainer = ModelRetrainer()
retrain_decision = retrainer.check_retrain_needed(model_name, current_data, predictions, actuals)
if retrain_decision['retrain_needed']:
    retrainer.retrain_model(model_name, df)
```

## Evaluation Metrics

All models are evaluated using the following metrics:

### MAE (Mean Absolute Error)
- Range: 0 to infinity
- Lower is better
- Measures average absolute difference between predictions and actuals

### RMSE (Root Mean Squared Error)
- Range: 0 to infinity
- Lower is better
- Measures square root of average squared differences
- Penalizes large errors more heavily

### MAPE (Mean Absolute Percentage Error)
- Range: 0 to infinity
- Lower is better
- Measures average percentage error
- Scale-independent metric

### R² (R-Squared)
- Range: -infinity to 1
- Higher is better
- Measures proportion of variance explained
- 1 = perfect fit, 0 = no better than mean

## Running the Models

### Individual Model Training

**Prophet:**
```bash
python ml-engine/app/models/forecasting/prophet_model.py
```

**XGBoost:**
```bash
python ml-engine/app/models/forecasting/xgboost_model.py
```

**LSTM:**
```bash
python ml-engine/app/models/forecasting/lstm_model.py
```

**Ensemble:**
```bash
python ml-engine/app/models/forecasting/ensemble_model.py
```

**Cold Start:**
```bash
python ml-engine/app/models/forecasting/cold_start_model.py
```

### Training All Models

```python
from ml_engine.app.models.forecasting.model_trainer import ModelTrainer
from data_pipeline.transformers import DataLoader

base_path = '/path/to/project'
loader = DataLoader(base_path)
df = loader.load_csv(base_path / 'data/features/forecast_features.csv')

trainer = ModelTrainer(base_path)
results = trainer.train_all_models(df)
```

### Using Model Registry

```python
from ml_engine.app.models.forecasting.model_registry import ModelRegistry

registry = ModelRegistry()
models = registry.list_models()
production_model = registry.get_production_model('demand_forecast')
```

### Monitoring Model Drift

```python
from ml_engine.app.models.forecasting.drift_detector import DriftDetector

detector = DriftDetector()
detector.set_baseline(baseline_data, baseline_predictions, baseline_actuals)
drift_results = detector.detect_all_drift(current_data, current_predictions, current_actuals)
```

### Automated Retraining

```python
from ml-engine.app.models.forecasting.retrainer import ModelRetrainer

retrainer = ModelRetrainer()
retrainer.schedule_retrain('demand_forecast', schedule='weekly')
models_to_retrain = retrainer.check_scheduled_retrains()
```

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
prophet>=2.0.0
xgboost>=2.0.0
tensorflow>=2.13.0
scikit-learn>=1.3.0
scipy>=1.11.0
joblib>=1.3.0
```

Install dependencies:

```bash
pip install pandas numpy prophet xgboost tensorflow scikit-learn scipy joblib
```

## Model Storage

Trained models are stored in `ml-engine/saved_models/`:

- `prophet_model.pkl` - Prophet model
- `xgboost_model.pkl` - XGBoost model
- `lstm_model.h5` - LSTM model (Keras format)
- `ensemble_model.pkl` - Ensemble model
- `cold_start_model.pkl` - Cold Start model

Registry data is stored in `ml-engine/saved_models/registry/`:
- `model_registry.json` - Model registry database

Drift monitoring data is stored in `ml-engine/saved_models/drift_monitoring/`:
- `drift_report_*.json` - Drift detection reports

Retraining history is stored in `ml-engine/saved_models/retraining/`:
- `retrain_history.json` - Retraining history

## Unit Tests

Run unit tests to verify model functionality:

```bash
python ml-engine/app/models/forecasting/test_forecasting_models.py
```

Test coverage includes:
- Model initialization
- Data preparation
- Model fitting and prediction
- Feature importance extraction
- Model registration
- Drift detection
- Retraining logic

## Best Practices

1. **Data Preparation**: Ensure forecast features are generated before training
2. **Model Selection**: Choose model based on data characteristics and requirements
3. **Hyperparameter Tuning**: Use built-in tuning for XGBoost and LSTM
4. **Model Versioning**: Always register models in the registry
5. **Drift Monitoring**: Regularly check for model drift in production
6. **Automated Retraining**: Schedule periodic retraining for production models
7. **Performance Tracking**: Monitor evaluation metrics over time
8. **Rollback Strategy**: Keep previous model versions for rollback capability

## Troubleshooting

### Common Issues

**Issue**: Prophet not installed
- **Solution**: Install with `pip install prophet`

**Issue**: TensorFlow GPU not detected
- **Solution**: Install CUDA/cuDNN or use CPU mode in LSTM model

**Issue**: Memory error with large datasets
- **Solution**: Reduce batch size, use sampling, or increase available memory

**Issue**: Poor forecasting accuracy
- **Solution**: Try different models, tune hyperparameters, or add more features

**Issue**: Model drift detected
- **Solution**: Retrain model with recent data or adjust drift thresholds

**Issue**: Cold start model insufficient similar products
- **Solution**: Lower similarity threshold or use category-level forecasting

## Performance Considerations

- **Prophet**: Fast, suitable for real-time forecasting
- **XGBoost**: Moderate speed, good for batch processing
- **LSTM**: Slower, requires GPU for large datasets
- **Ensemble**: Slowest due to multiple model predictions
- **Cold Start**: Moderate speed, depends on similarity search

## Extending the System

To add a new forecasting model:

1. Create new model file in `ml-engine/app/models/forecasting/`
2. Implement required methods: `fit()`, `predict()`, `evaluate()`, `save_model()`, `load_model()`
3. Add to `ModelTrainer` with training method
4. Add to `EnsembleModel` as base model
5. Add unit tests in `test_forecasting_models.py`
6. Update documentation

## Integration with Production

Use the forecasting system for:
- **Demand Planning**: Forecast future demand for inventory management
- **Capacity Planning**: Plan production capacity based on forecasts
- **Supply Chain**: Optimize supply chain operations
- **Pricing**: Dynamic pricing based on demand forecasts
- **Marketing**: Allocate marketing budget based on forecasted demand

## Version History

- **v1.0.0** - Initial release with Prophet, XGBoost, LSTM, Ensemble, and Cold Start models
