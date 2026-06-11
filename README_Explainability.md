# AI Explainability System Documentation

## Overview

The AI Explainability System provides comprehensive model interpretability and explainability features using SHAP (SHapley Additive exPlanations) and LIME (Local Interpretable Model-agnostic Explanations). The system generates explanations for demand forecasts, customer segments, sentiment predictions, and product recommendations, with both visual and textual explanations.

## Project Structure

```
ecommerce-analytics-platform/
├── ml-engine/
│   ├── app/models/explainability/
│   │   ├── shap_explainer.py                  # SHAP-based model explainer
│   │   ├── lime_explainer.py                  # LIME-based model explainer
│   │   ├── feature_importance.py              # Feature importance analyzer
│   │   ├── model_explanation_generator.py     # Unified explanation generator
│   │   └── test_explainability.py             # Unit tests
│   └── logs/explanations/                      # Explanation logs
├── frontend/src/components/explainability/
│   ├── SHAPChart.tsx                          # SHAP values visualization
│   ├── ExplainCard.tsx                        # Explanation card component
│   ├── ModelConfidence.tsx                    # Model confidence display
│   ├── AuditTrail.tsx                         # Audit trail component
│   └── TrustScore.tsx                         # Trust score calculator
```

## Explainers

### 1. SHAP Explainer (`shap_explainer.py`)

SHAP (SHapley Additive exPlanations) for global and local model interpretability.

**Features:**
- SHAP value calculation for individual predictions
- Global feature importance ranking
- Summary plots and dependence plots
- Support for tree, linear, deep, and kernel explainers
- Visual explanations

**Key Methods:**
- `fit()` - Fit SHAP explainer to model
- `explain_instance()` - Explain single prediction
- `explain_global()` - Generate global explanations
- `get_feature_importance()` - Get feature importance DataFrame
- `generate_summary_plot()` - Generate SHAP summary plot
- `generate_dependence_plot()` - Generate dependence plot

**Usage:**
```python
from ml_engine.app.models.explainability.shap_explainer import SHAPExplainer

explainer = SHAPExplainer()
explainer.fit(model, X_train, explainer_type='tree')
explanation = explainer.explain_instance(instance)
```

### 2. LIME Explainer (`lime_explainer.py`)

LIME (Local Interpretable Model-agnostic Explanations) for local model interpretability.

**Features:**
- Local prediction explanations
- Feature importance for individual predictions
- Textual explanations
- Model-agnostic explanations
- Batch explanation support

**Key Methods:**
- `fit()` - Fit LIME explainer to model
- `explain_instance()` - Explain single prediction
- `explain_instance_with_text()` - Generate textual explanation
- `explain_batch()` - Explain multiple instances
- `get_feature_importance_summary()` - Get aggregated importance

**Usage:**
```python
from ml_engine.app.models.explainability.lime_explainer import LIMEExplainer

explainer = LIMEExplainer()
explainer.fit(model, X_train, mode='classification')
explanation = explainer.explain_instance(instance)
```

### 3. Feature Importance Analyzer (`feature_importance.py`)

Analyzes and visualizes feature importance for model interpretability.

**Features:**
- Permutation importance calculation
- Tree-based feature importance
- Correlation-based importance
- Feature interaction analysis
- Visual importance plots

**Key Methods:**
- `calculate_permutation_importance()` - Calculate permutation importance
- `calculate_tree_importance()` - Calculate tree-based importance
- `calculate_correlation_importance()` - Calculate correlation importance
- `calculate_feature_interactions()` - Calculate feature interactions
- `generate_importance_report()` - Generate comprehensive report
- `plot_importance()` - Plot feature importance

**Usage:**
```python
from ml_engine.app.models.explainability.feature_importance import FeatureImportanceAnalyzer

analyzer = FeatureImportanceAnalyzer()
report = analyzer.generate_importance_report(model, X, y)
```

### 4. Model Explanation Generator (`model_explanation_generator.py`)

Unified explanation generator for different model types.

**Features:**
- Demand forecast explanations
- Customer segment explanations
- Sentiment prediction explanations
- Product recommendation explanations
- Explanation logging
- Visual and textual explanations

**Key Methods:**
- `explain_demand_forecast()` - Explain demand forecast
- `explain_customer_segment()` - Explain customer segment
- `explain_sentiment_prediction()` - Explain sentiment prediction
- `explain_product_recommendation()` - Explain product recommendation
- `get_explanation_history()` - Get explanation history

**Usage:**
```python
from ml_engine.app.models.explainability.model_explanation_generator import ModelExplanationGenerator

generator = ModelExplanationGenerator()
explanation = generator.explain_demand_forecast(model, instance, feature_names)
```

## Frontend Components

### SHAPChart (`SHAPChart.tsx`)

Displays SHAP values visualization for model explainability.

**Features:**
- Horizontal bar chart of SHAP values
- Predicted value and base value display
- Color-coded positive/negative contributions
- Top 10 features display

### ExplainCard (`SHAPChart.tsx`)

Displays model explanation with textual and visual representation.

**Features:**
- Prediction result display
- Confidence score
- Top contributing features
- Expandable detailed explanation
- Textual explanation display

### ModelConfidence (`ModelConfidence.tsx`)

Displays model confidence score with visual indicator.

**Features:**
- Confidence score percentage
- Confidence level badge (High, Medium, Low)
- Visual progress bar
- Threshold-based warnings
- Model type display

### AuditTrail (`AuditTrail.tsx`)

Displays audit trail of model explanations and predictions.

**Features:**
- Chronological audit log
- Model type and method display
- Timestamp and user tracking
- Action categorization
- Entry limit and pagination

### TrustScore (`TrustScore.tsx`)

Displays trust score for model predictions based on explainability and confidence.

**Features:**
- Weighted trust score calculation
- Factor breakdown (confidence, explainability, accuracy, data quality)
- Trust level indicator
- Visual progress bars for each factor
- Trust score calculation formula

## Explanation Types

### Demand Forecast Explanations

Explains demand forecast predictions using SHAP or LIME.

**Key Factors:**
- Historical demand patterns
- Seasonal trends
- Product features
- External factors
- Time-based features

**Output:**
- Predicted demand value
- SHAP values for each feature
- Top contributing features
- Textual explanation

### Customer Segment Explanations

Explains customer segment assignments.

**Key Factors:**
- RFM metrics
- Purchase behavior
- Demographic features
- Engagement metrics
- Loyalty indicators

**Output:**
- Predicted segment
- Confidence score
- Feature contributions
- Segment characteristics

### Sentiment Prediction Explanations

Explains sentiment predictions for reviews.

**Key Factors:**
- Text features
- Sentiment indicators
- Product context
- Customer history
- Review metadata

**Output:**
- Predicted sentiment (positive, negative, neutral)
- Confidence score
- Key sentiment indicators
- Feature contributions

### Product Recommendation Explanations

Explains product recommendations.

**Key Factors:**
- Purchase history
- Product similarity
- Customer preferences
- Collaborative filtering signals
- Content-based features

**Output:**
- Recommended products
- Recommendation confidence
- Feature contributions
- Reason for recommendation

## Explanation Logging

All explanations are automatically logged to `ml-engine/logs/explanations/` with the following structure:

```
ml-engine/logs/explanations/
├── demand_forecast_20240101_120000.json
├── customer_segment_20240101_120001.json
├── sentiment_prediction_20240101_120002.json
└── product_recommendation_20240101_120003.json
```

Each log file contains:
- Model type
- Explanation method (SHAP/LIME)
- Timestamp
- Instance ID
- Explanation data
- Textual explanation

## Running the System

### Generate Explanations

```python
from ml_engine.app.models.explainability.model_explanation_generator import ModelExplanationGenerator

generator = ModelExplanationGenerator()

# Explain demand forecast
explanation = generator.explain_demand_forecast(model, instance, feature_names)

# Explain customer segment
explanation = generator.explain_customer_segment(model, instance, feature_names, segment_names)

# Explain sentiment prediction
explanation = generator.explain_sentiment_prediction(model, instance, feature_names, sentiment_labels)

# Explain product recommendation
explanation = generator.explain_product_recommendation(model, instance, feature_names, recommended_products)
```

### Run Unit Tests

```bash
python ml-engine/app/models/explainability/test_explainability.py
```

## Dependencies

Required Python packages:

```txt
shap>=0.42.0
lime>=0.2.0
scikit-learn>=1.3.0
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
```

Required Node.js packages:

```txt
react>=18.0.0
recharts>=2.8.0
lucide-react>=0.300.0
```

Install Python dependencies:
```bash
pip install shap lime scikit-learn pandas numpy matplotlib
```

Install Node.js dependencies:
```bash
npm install react recharts lucide-react
```

## Best Practices

1. **Model Selection**: Use SHAP for global explanations, LIME for local explanations
2. **Feature Engineering**: Ensure features are interpretable and meaningful
3. **Explanation Logging**: Regularly review explanation logs for model monitoring
4. **Trust Thresholds**: Set appropriate trust thresholds for your use case
5. **Visual Explanations**: Use visual explanations for stakeholder communication
6. **Textual Explanations**: Provide clear, non-technical textual explanations
7. **Audit Trail**: Maintain audit trail for compliance and debugging
8. **Performance**: Consider computational cost of explanation generation

## Troubleshooting

### Common Issues

**Issue**: SHAP library not installed
- **Solution**: Install with `pip install shap`

**Issue**: LIME library not installed
- **Solution**: Install with `pip install lime`

**Issue**: Model doesn't have required attributes
- **Solution**: Ensure model has `predict` or `predict_proba` methods

**Issue**: Explanation generation slow
- **Solution**: Use fewer samples or simpler explainer type

**Issue**: Explanation logs not saving
- **Solution**: Check directory permissions and disk space

## Performance Considerations

- **SHAP**: Tree explainers are faster than kernel explainers
- **LIME**: Reduce `num_samples` for faster explanations
- **Batch Processing**: Use batch methods for multiple instances
- **Caching**: Cache explanations for repeated instances
- **GPU**: SHAP doesn't benefit from GPU, but model training might

## Extending the System

To add new explanation types:

1. Add explanation method to `ModelExplanationGenerator`
2. Create corresponding frontend component
3. Add logging support
4. Add unit tests
5. Update documentation

## Integration with Production

Use the Explainability System for:
- **Model Debugging**: Understand why models make specific predictions
- **Regulatory Compliance**: Provide explanations for automated decisions
- **User Trust**: Build trust with transparent AI
- **Model Monitoring**: Track explanation patterns over time
- **Feature Engineering**: Identify important features for model improvement
- **Stakeholder Communication**: Visual explanations for non-technical stakeholders

## Version History

- **v1.0.0** - Initial release with SHAP, LIME, and feature importance analyzers
