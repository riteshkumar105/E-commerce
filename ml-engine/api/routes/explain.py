"""
Explain Routes
Model explainability endpoints.
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import sys
from pathlib import Path
import numpy as np

sys.path.append(str(Path(__file__).parent.parent.parent))

from api.security.jwt import optional_auth

logger = logging.getLogger(__name__)

router = APIRouter()


class ExplainRequest(BaseModel):
    """Explain request model."""
    model_type: str = Field(..., description="Type of model (demand_forecast, customer_segment, sentiment, product_recommendation)")
    instance_id: str = Field(..., description="Instance ID to explain")
    method: str = Field(default="shap", description="Explanation method (shap or lime)")
    features: Optional[Dict[str, float]] = Field(default=None, description="Instance features")


class ExplainResponse(BaseModel):
    """Explain response model."""
    success: bool
    model_type: str
    instance_id: str
    method: str
    explanation: Dict[str, Any]
    textual_explanation: str
    metadata: Dict[str, Any]


@router.post("/predict", response_model=ExplainResponse)
async def explain_prediction(
    request: ExplainRequest,
    user: Optional[Dict[str, Any]] = Depends(optional_auth)
):
    """
    Generate explanation for a model prediction.
    
    Args:
        request: Explain request with model type and instance ID
        user: Optional authenticated user
        
    Returns:
        Explanation with feature importance and textual explanation
    """
    try:
        logger.info(f"Explain request for {request.model_type}: {request.instance_id}")
        
        # TODO: Integrate with actual explainability models
        # For now, return mock data
        top_features = []
        for i in range(5):
            top_features.append({
                "feature": f"feature_{i}",
                "weight": round(np.random.uniform(-1, 1), 3),
                "contribution": "positive" if np.random.random() > 0.5 else "negative"
            })
        
        # Generate textual explanation
        textual_explanation = f"""
Model Type: {request.model_type}
Instance ID: {request.instance_id}
Method: {request.method}

Top Contributing Features:
"""
        for feature in top_features[:3]:
            direction = "increases" if feature["contribution"] == "positive" else "decreases"
            textual_explanation += f"- {feature['feature']}: {direction} prediction (weight: {feature['weight']})\n"
        
        explanation = {
            "predicted_value": round(np.random.uniform(0, 1), 3),
            "confidence": round(np.random.uniform(0.7, 0.95), 3),
            "top_features": top_features,
            "base_value": round(np.random.uniform(0, 1), 3)
        }
        
        return ExplainResponse(
            success=True,
            model_type=request.model_type,
            instance_id=request.instance_id,
            method=request.method,
            explanation=explanation,
            textual_explanation=textual_explanation.strip(),
            metadata={
                "model_version": "1.0.0",
                "generated_at": str(pd.Timestamp.now())
            }
        )
    except Exception as e:
        logger.error(f"Error generating explanation: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate explanation")


@router.get("/history/{model_type}")
async def explanation_history(
    model_type: str,
    limit: int = 10,
    user: Optional[Dict[str, Any]] = Depends(optional_auth)
):
    """
    Get explanation history for a model type.
    
    Args:
        model_type: Type of model
        limit: Number of recent explanations
        user: Optional authenticated user
        
    Returns:
        Explanation history
    """
    try:
        logger.info(f"Explanation history request for {model_type}")
        
        # TODO: Integrate with actual explanation logging
        # For now, return mock data
        history = []
        for i in range(min(limit, 5)):
            history.append({
                "instance_id": f"instance_{i}",
                "timestamp": str(pd.Timestamp.now() - pd.Timedelta(hours=i)),
                "method": np.random.choice(["shap", "lime"]),
                "confidence": round(np.random.uniform(0.7, 0.95), 3)
            })
        
        return {
            "success": True,
            "model_type": model_type,
            "count": len(history),
            "history": history
        }
    except Exception as e:
        logger.error(f"Error getting explanation history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get explanation history")
