# Sentiment Analysis System Documentation

## Overview

The Sentiment Analysis System provides production-grade models for analyzing customer reviews and extracting sentiment features. The system includes two main sentiment analysis approaches (VADER and BERT), comprehensive text preprocessing, and feature extraction capabilities for downstream machine learning tasks.

## Project Structure

```
ecommerce-analytics-platform/
├── ml-engine/
│   ├── app/models/sentiment/
│   │   ├── text_preprocessor.py          # Text preprocessing utilities
│   │   ├── vader_sentiment.py            # VADER sentiment model
│   │   ├── bert_sentiment.py             # BERT sentiment model
│   │   ├── review_analyzer.py            # Review analyzer with feature extraction
│   │   ├── generate_sentiment_features.py # Script to generate sentiment features
│   │   └── test_sentiment_models.py      # Unit tests
│   ├── api/
│   │   └── sentiment_routes.py            # FastAPI routes for sentiment analysis
│   └── saved_models/                     # Saved model configurations
└── data/features/
    └── sentiment_features.csv            # Generated sentiment features
```

## Sentiment Models

### 1. Text Preprocessor (`text_preprocessor.py`)

Text preprocessing utilities for sentiment analysis including tokenization, stopword removal, and lemmatization.

**Features:**
- Text cleaning (URLs, HTML, special characters)
- Tokenization
- Stopword removal
- Lemmatization with POS tagging
- Lowercasing
- Punctuation removal
- Text statistics

**Key Methods:**
- `clean_text()` - Clean text by removing special characters
- `tokenize()` - Tokenize text into words
- `remove_stopwords_from_tokens()` - Remove stopwords
- `lemmatize_tokens()` - Lemmatize tokens with POS tagging
- `preprocess_text()` - Complete preprocessing pipeline
- `preprocess_dataframe()` - Preprocess text column in DataFrame
- `get_text_statistics()` - Get text statistics

**Best For:**
- Preparing text for sentiment analysis
- Cleaning noisy review data
- Standardizing text format
- Feature engineering

**Dependencies:**
```bash
pip install nltk
```

### 2. VADER Sentiment Model (`vader_sentiment.py`)

VADER (Valence Aware Dictionary and sEntiment Reasoner) implementation for rule-based sentiment analysis.

**Features:**
- Polarity scoring (positive, negative, neutral, compound)
- Sentiment confidence calculation
- Text preprocessing integration
- Batch processing
- Model persistence

**Key Methods:**
- `analyze_sentiment()` - Analyze sentiment of single text
- `analyze_batch()` - Analyze sentiment for batch of texts
- `analyze_dataframe()` - Analyze sentiment in DataFrame
- `evaluate()` - Evaluate model performance
- `save_model()` / `load_model()` - Model persistence
- `get_sentiment_distribution()` - Get sentiment distribution

**Best For:**
- Fast sentiment analysis
- Social media text
- Short reviews
- Real-time analysis
- Rule-based approach

**Dependencies:**
```bash
pip install vaderSentiment
```

### 3. BERT Sentiment Model (`bert_sentiment.py`)

BERT-based sentiment analysis using Hugging Face transformers for accurate sentiment classification.

**Features:**
- Pre-trained BERT model for sentiment analysis
- Polarity and confidence scoring
- Batch processing
- GPU support
- Text preprocessing integration
- Model persistence

**Key Methods:**
- `analyze_sentiment()` - Analyze sentiment using BERT
- `analyze_batch()` - Analyze sentiment for batch
- `analyze_dataframe()` - Analyze sentiment in DataFrame
- `evaluate()` - Evaluate model performance
- `save_model()` / `load_model_config()` - Model persistence
- `get_sentiment_distribution()` - Get sentiment distribution

**Best For:**
- High accuracy sentiment analysis
- Complex sentiment patterns
- Long-form reviews
- Context-aware analysis
- Multilingual support

**Dependencies:**
```bash
pip install transformers torch
```

### 4. Review Analyzer (`review_analyzer.py`)

Comprehensive review analyzer with sentiment feature extraction using multiple models.

**Features:**
- Polarity and subjectivity extraction (TextBlob)
- VADER sentiment scores
- BERT sentiment scores
- Sentiment label assignment
- Sentiment confidence calculation
- Batch processing
- Feature generation for ML
- Model comparison

**Key Methods:**
- `extract_features()` - Extract sentiment features from text
- `extract_features_batch()` - Extract features for batch
- `analyze_dataframe()` - Analyze sentiment in DataFrame
- `generate_sentiment_features()` - Generate sentiment features CSV
- `get_sentiment_summary()` - Get sentiment summary statistics
- `compare_models()` - Compare model performance

**Best For:**
- Comprehensive sentiment analysis
- Feature extraction for ML
- Model comparison
- Batch processing
- Production deployment

**Dependencies:**
```bash
pip install textblob vaderSentiment transformers torch
```

## Sentiment Features

The system extracts the following sentiment features:

### TextBlob Features
- **polarity**: Polarity score (-1 to 1, negative to positive)
- **subjectivity**: Subjectivity score (0 to 1, objective to subjective)

### VADER Features
- **vader_neg**: Negative sentiment score (0 to 1)
- **vader_neu**: Neutral sentiment score (0 to 1)
- **vader_pos**: Positive sentiment score (0 to 1)
- **vader_compound**: Compound sentiment score (-1 to 1)
- **vader_sentiment**: Sentiment label (positive, negative, neutral)
- **vader_confidence**: Confidence score (0 to 1)

### BERT Features
- **bert_negative**: Negative sentiment score (0 to 1)
- **bert_neutral**: Neutral sentiment score (0 to 1)
- **bert_positive**: Positive sentiment score (0 to 1)
- **bert_sentiment**: Sentiment label (positive, negative, neutral)
- **bert_confidence**: Confidence score (0 to 1)

### Text Features
- **sentiment_label**: Combined sentiment label
- **text_length**: Length of text in characters
- **word_count**: Number of words in text

## Evaluation Metrics

All models are evaluated using the following metrics:

### Accuracy
- Range: 0 to 1
- Higher is better
- Proportion of correct predictions

### Precision
- Range: 0 to 1
- Higher is better
- Weighted average precision across classes

### Recall
- Range: 0 to 1
- Higher is better
- Weighted average recall across classes

### F1 Score
- Range: 0 to 1
- Higher is better
- Harmonic mean of precision and recall

## Running the Models

### Text Preprocessing

```python
from ml_engine.app.models.sentiment.text_preprocessor import TextPreprocessor

preprocessor = TextPreprocessor()
text = "This is an AMAZING product! I love it."
preprocessed = preprocessor.preprocess_text(text)
```

### VADER Sentiment Analysis

```python
from ml_engine.app.models.sentiment.vader_sentiment import VaderSentimentModel

model = VaderSentimentModel()
result = model.analyze_sentiment("This product is amazing!")
print(f"Sentiment: {result['sentiment']}")
print(f"Confidence: {result['confidence']}")
```

### BERT Sentiment Analysis

```python
from ml_engine.app.models.sentiment.bert_sentiment import BertSentimentModel

model = BertSentimentModel()
result = model.analyze_sentiment("This product is amazing!")
print(f"Sentiment: {result['sentiment']}")
print(f"Confidence: {result['confidence']}")
```

### Review Analysis

```python
from ml_engine.app.models.sentiment.review_analyzer import ReviewAnalyzer

analyzer = ReviewAnalyzer(use_bert=False)
features = analyzer.extract_features("This product is amazing!")
print(f"Sentiment: {features['sentiment_label']}")
print(f"Polarity: {features['polarity']}")
```

### Generate Sentiment Features

```bash
python ml-engine/app/models/sentiment/generate_sentiment_features.py
```

### Using with DataFrame

```python
import pandas as pd
from ml_engine.app.models.sentiment.review_analyzer import ReviewAnalyzer

df = pd.DataFrame({'review_text': ['Great product', 'Terrible product']})
analyzer = ReviewAnalyzer()
df_analyzed = analyzer.analyze_dataframe(df, 'review_text')
```

## API Endpoints

The system provides FastAPI endpoints for sentiment analysis:

### POST /api/sentiment/analyze
Analyze sentiment of a single text.

**Request:**
```json
{
  "text": "This product is amazing!",
  "model": "vader",
  "use_preprocessing": true
}
```

**Response:**
```json
{
  "sentiment": "positive",
  "confidence": 0.85,
  "scores": {
    "negative": 0.0,
    "neutral": 0.15,
    "positive": 0.85,
    "compound": 0.85
  },
  "model": "vader"
}
```

### POST /api/sentiment/analyze/batch
Analyze sentiment for a batch of texts.

**Request:**
```json
{
  "texts": ["Great product", "Terrible product"],
  "model": "vader"
}
```

### POST /api/sentiment/extract-features
Extract comprehensive sentiment features.

**Request:**
```json
{
  "text": "This product is amazing!",
  "include_vader": true,
  "include_bert": false,
  "include_textblob": true
}
```

### GET /api/sentiment/health
Health check endpoint.

### GET /api/sentiment/models
List available sentiment models.

### POST /api/sentiment/compare
Compare sentiment analysis results from different models.

## Dependencies

Required Python packages:

```txt
pandas>=2.0.0
numpy>=1.24.0
nltk>=3.8.0
vaderSentiment>=3.3.2
textblob>=0.17.0
transformers>=4.30.0
torch>=2.0.0
scikit-learn>=1.3.0
fastapi>=0.100.0
pydantic>=2.0.0
```

Install dependencies:

```bash
pip install pandas numpy nltk vaderSentiment textblob transformers torch scikit-learn fastapi pydantic
```

## Model Storage

Model configurations are stored in `ml-engine/saved_models/`:
- `vader_sentiment_model.pkl` - VADER model configuration
- `bert_sentiment_model.pkl` - BERT model configuration

## Generated Features

Sentiment features are generated and stored in `data/features/`:
- `sentiment_features_amazon.csv` - Amazon review sentiment features
- `sentiment_features_olist.csv` - OLIST review sentiment features
- `sentiment_features.csv` - Combined sentiment features

## Unit Tests

Run unit tests to verify model functionality:

```bash
python ml-engine/app/models/sentiment/test_sentiment_models.py
```

Test coverage includes:
- Text preprocessing
- VADER sentiment analysis
- BERT sentiment analysis
- Review analyzer
- Feature extraction

## Best Practices

1. **Data Preparation**: Ensure review data is cleaned and formatted before analysis
2. **Model Selection**: Use VADER for fast analysis, BERT for high accuracy
3. **Preprocessing**: Enable text preprocessing for better results
4. **Batch Processing**: Use batch processing for large datasets
5. **Feature Selection**: Select relevant features for your ML task
6. **Model Comparison**: Compare models to choose the best for your use case
7. **API Usage**: Use API endpoints for production deployment
8. **Error Handling**: Handle missing or invalid text gracefully

## Troubleshooting

### Common Issues

**Issue**: NLTK data not downloaded
- **Solution**: Run `python -m nltk.downloader punkt stopwords wordnet averaged_perceptron_tagger`

**Issue**: BERT model loading fails
- **Solution**: Ensure PyTorch is installed and sufficient memory available

**Issue**: Memory error with large datasets
- **Solution**: Process in batches or increase available memory

**Issue**: Poor sentiment accuracy
- **Solution**: Try BERT model, enable preprocessing, or fine-tune model

**Issue**: TextBlob not installed
- **Solution**: Install with `pip install textblob`

## Performance Considerations

- **VADER**: Very fast, suitable for real-time analysis
- **BERT**: Slower but more accurate, requires GPU for large datasets
- **TextBlob**: Fast, good for polarity/subjectivity
- **Batch Processing**: Significantly faster than individual processing
- **GPU**: BERT benefits from GPU acceleration

## Extending the System

To add a new sentiment model:

1. Create new model file in `ml-engine/app/models/sentiment/`
2. Implement required methods: `analyze_sentiment()`, `analyze_batch()`, `evaluate()`
3. Add to `ReviewAnalyzer` as optional model
4. Add to API routes with new endpoint
5. Add unit tests in `test_sentiment_models.py`
6. Update documentation

## Integration with Production

Use the sentiment analysis system for:
- **Customer Feedback Analysis**: Analyze customer reviews and feedback
- **Product Quality Monitoring**: Track sentiment for product reviews
- **Customer Support**: Prioritize negative sentiment reviews
- **Marketing Analysis**: Analyze campaign sentiment
- **Brand Monitoring**: Track brand sentiment across platforms
- **Feature Engineering**: Use sentiment features for ML models

## Version History

- **v1.0.0** - Initial release with VADER, BERT, TextBlob, and comprehensive feature extraction
