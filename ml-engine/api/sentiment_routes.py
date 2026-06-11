"""
Sentiment API Routes
FastAPI routes for sentiment analysis endpoints.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import pandas as pd
import logging
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from ml_engine.app.models.sentiment.vader_sentiment import VaderSentimentModel
from ml_engine.app.models.sentiment.bert_sentiment import BertSentimentModel
from ml_engine.app.models.sentiment.review_analyzer import ReviewAnalyzer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sentiment", tags=["sentiment"])

# Initialize models (lazy loading)
base_path = Path(__file__).parent.parent.parent
vader_model = None
bert_model = None
review_analyzer = None


def get_vader_model():
    """Get or initialize VADER model."""
    global vader_model
    if vader_model is None:
        vader_model = VaderSentimentModel(str(base_path))
    return vader_model


def get_bert_model():
    """Get or initialize BERT model."""
    global bert_model
    if bert_model is None:
        bert_model = BertSentimentModel(str(base_path))
    return bert_model


def get_review_analyzer():
    """Get or initialize review analyzer."""
    global review_analyzer
    if review_analyzer is None:
        review_analyzer = ReviewAnalyzer(str(base_path), use_bert=False)
    return review_analyzer


# Request/Response Models
class SentimentRequest(BaseModel):
    """Request model for single text sentiment analysis."""
    text: str = Field(..., description="Text to analyze for sentiment")
    model: str = Field(default="vader", description="Model to use (vader or bert)")
    use_preprocessing: bool = Field(default=True, description="Whether to use text preprocessing")


class BatchSentimentRequest(BaseModel):
    """Request model for batch sentiment analysis."""
    texts: List[str] = Field(..., description="List of texts to analyze")
    model: str = Field(default="vader", description="Model to use (vader or bert)")
    use_preprocessing: bool = Field(default=True, description="Whether to use text preprocessing")


class SentimentResponse(BaseModel):
    """Response model for sentiment analysis."""
    sentiment: str = Field(..., description="Sentiment label (positive, negative, neutral)")
    confidence: float = Field(..., description="Confidence score")
    scores: Dict[str, float] = Field(..., description="Detailed sentiment scores")
    model: str = Field(..., description="Model used for analysis")


class BatchSentimentResponse(BaseModel):
    """Response model for batch sentiment analysis."""
    results: List[SentimentResponse] = Field(..., description="List of sentiment analysis results")
    model: str = Field(..., description="Model used for analysis")
    total_analyzed: int = Field(..., description="Total number of texts analyzed")


class FeatureExtractionRequest(BaseModel):
    """Request model for feature extraction."""
    text: str = Field(..., description="Text to extract features from")
    include_vader: bool = Field(default=True, description="Include VADER features")
    include_bert: bool = Field(default=False, description="Include BERT features")
    include_textblob: bool = Field(default=True, description="Include TextBlob features")


class FeatureExtractionResponse(BaseModel):
    """Response model for feature extraction."""
    features: Dict[str, Any] = Field(..., description="Extracted sentiment features")


# API Endpoints
@router.post("/analyze", response_model=SentimentResponse)
async def analyze_sentiment(request: SentimentRequest):
    """
    Analyze sentiment of a single text.
    
    Args:
        request: Sentiment analysis request
        
    Returns:
        Sentiment analysis response
    """
    try:
        logger.info(f"Analyzing sentiment with {request.model} model")
        
        if request.model == "vader":
            model = get_vader_model()
            result = model.analyze_sentiment(request.text)
            
            return SentimentResponse(
                sentiment=result['sentiment'],
                confidence=result['confidence'],
                scores={
                    'negative': result['neg'],
                    'neutral': result['neu'],
                    'positive': result['pos'],
                    'compound': result['compound']
                },
                model="vader"
            )
        
        elif request.model == "bert":
            model = get_bert_model()
            result = model.analyze_sentiment(request.text)
            
            return SentimentResponse(
                sentiment=result['sentiment'],
                confidence=result['confidence'],
                scores={
                    'negative': result['negative'],
                    'neutral': result['neutral'],
                    'positive': result['positive']
                },
                model="bert"
            )
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown model: {request.model}")
    
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze/batch", response_model=BatchSentimentResponse)
async def analyze_sentiment_batch(request: BatchSentimentRequest):
    """
    Analyze sentiment for a batch of texts.
    
    Args:
        request: Batch sentiment analysis request
        
    Returns:
        Batch sentiment analysis response
    """
    try:
        logger.info(f"Analyzing sentiment for {len(request.texts)} texts with {request.model} model")
        
        if request.model == "vader":
            model = get_vader_model()
            results_df = model.analyze_batch(request.texts)
            
            results = []
            for _, row in results_df.iterrows():
                results.append(SentimentResponse(
                    sentiment=row['sentiment'],
                    confidence=row['confidence'],
                    scores={
                        'negative': row['neg'],
                        'neutral': row['neu'],
                        'positive': row['pos'],
                        'compound': row['compound']
                    },
                    model="vader"
                ))
            
            return BatchSentimentResponse(
                results=results,
                model="vader",
                total_analyzed=len(request.texts)
            )
        
        elif request.model == "bert":
            model = get_bert_model()
            results_df = model.analyze_batch(request.texts)
            
            results = []
            for _, row in results_df.iterrows():
                results.append(SentimentResponse(
                    sentiment=row['sentiment'],
                    confidence=row['confidence'],
                    scores={
                        'negative': row['negative'],
                        'neutral': row['neutral'],
                        'positive': row['positive']
                    },
                    model="bert"
                ))
            
            return BatchSentimentResponse(
                results=results,
                model="bert",
                total_analyzed=len(request.texts)
            )
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown model: {request.model}")
    
    except Exception as e:
        logger.error(f"Error analyzing batch sentiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract-features", response_model=FeatureExtractionResponse)
async def extract_features(request: FeatureExtractionRequest):
    """
    Extract sentiment features from text.
    
    Args:
        request: Feature extraction request
        
    Returns:
        Feature extraction response
    """
    try:
        logger.info("Extracting sentiment features")
        
        analyzer = get_review_analyzer()
        features = analyzer.extract_features(
            request.text,
            include_vader=request.include_vader,
            include_bert=request.include_bert,
            include_textblob=request.include_textblob
        )
        
        return FeatureExtractionResponse(features=features)
    
    except Exception as e:
        logger.error(f"Error extracting features: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "models": {
            "vader": vader_model is not None,
            "bert": bert_model is not None,
            "review_analyzer": review_analyzer is not None
        }
    }


@router.get("/models")
async def list_models():
    """List available sentiment models."""
    return {
        "models": [
            {
                "name": "vader",
                "description": "VADER (Valence Aware Dictionary and sEntiment Reasoner)",
                "available": True
            },
            {
                "name": "bert",
                "description": "BERT-based sentiment analysis",
                "available": bert_model is not None
            }
        ]
    }


@router.post("/compare")
async def compare_models(text: str):
    """
    Compare sentiment analysis results from different models.
    
    Args:
        text: Text to analyze
        
    Returns:
        Comparison results from all available models
    """
    try:
        logger.info("Comparing sentiment models")
        
        results = {}
        
        # VADER
        try:
            vader = get_vader_model()
            vader_result = vader.analyze_sentiment(text)
            results['vader'] = {
                'sentiment': vader_result['sentiment'],
                'confidence': vader_result['confidence'],
                'compound': vader_result['compound']
            }
        except Exception as e:
            logger.warning(f"VADER comparison failed: {e}")
        
        # BERT (optional)
        try:
            bert = get_bert_model()
            bert_result = bert.analyze_sentiment(text)
            results['bert'] = {
                'sentiment': bert_result['sentiment'],
                'confidence': bert_result['confidence']
            }
        except Exception as e:
            logger.warning(f"BERT comparison failed: {e}")
        
        return {
            "text": text,
            "results": results
        }
    
    except Exception as e:
        logger.error(f"Error comparing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))
