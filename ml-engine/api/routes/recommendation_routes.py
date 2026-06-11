"""
Recommendation Engine Routes
Full FastAPI router for the hybrid recommendation system.

Endpoints:
  POST /recommend           – Personalised product recommendations
  GET  /similar/{product}   – Similar products
  GET  /bought-together/{p} – Frequently bought together
  POST /train               – Train / retrain all models
  GET  /health              – Model health & registry summary
  GET  /registry            – List registered models
  POST /promote/{model_id}  – Promote a model to production
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# --- project path setup ------------------------------------------------
BASE_PATH = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(BASE_PATH / "ml-engine"))

from app.models.recommendation import (
    CollaborativeFilteringModel,
    ContentBasedFilteringModel,
    HybridRecommender,
    RecommendationRegistry,
)
from api.security.jwt import optional_auth

logger = logging.getLogger(__name__)

router = APIRouter()

# -----------------------------------------------------------------------
# Module-level singletons (lazy-loaded at first request)
# -----------------------------------------------------------------------
_registry: Optional[RecommendationRegistry] = None
_hybrid_model: Optional[HybridRecommender] = None
_model_load_error: Optional[str] = None


def _get_registry() -> RecommendationRegistry:
    global _registry
    if _registry is None:
        _registry = RecommendationRegistry(str(BASE_PATH))
    return _registry


def _get_hybrid_model() -> Optional[HybridRecommender]:
    """Lazy-load the production hybrid model from disk."""
    global _hybrid_model, _model_load_error
    if _hybrid_model is not None:
        return _hybrid_model

    registry = _get_registry()
    prod_meta = registry.get_production(model_name="hybrid_recommender")
    if prod_meta is None:
        logger.warning("No production hybrid model found in registry")
        return None

    try:
        _hybrid_model = HybridRecommender.load(prod_meta.model_path)
        logger.info(f"Loaded production hybrid model: {prod_meta.model_id}")
        _model_load_error = None
    except Exception as e:
        _model_load_error = str(e)
        logger.error(f"Failed to load hybrid model: {e}")
    return _hybrid_model


# -----------------------------------------------------------------------
# Pydantic schemas
# -----------------------------------------------------------------------

class RecommendRequest(BaseModel):
    """Request payload for personalised recommendations."""
    customer_id: str = Field(..., description="Target customer identifier")
    n: int = Field(default=10, ge=1, le=50, description="Number of recommendations")
    purchase_history: Optional[List[str]] = Field(
        default=None,
        description="Optional explicit purchase history to supplement stored data"
    )
    diversity_factor: float = Field(
        default=0.1, ge=0.0, le=1.0,
        description="MMR diversity factor (0=pure relevance, 1=max diversity)"
    )
    exclude_purchased: bool = Field(default=True, description="Exclude already-purchased items")


class ProductRecommendation(BaseModel):
    """A single product recommendation."""
    product_id: str
    score: float
    confidence: float
    cf_score: float
    cb_score: float
    explanation: str
    recommendation_type: str
    rank: int


class RecommendResponse(BaseModel):
    success: bool
    customer_id: str
    recommendations: List[ProductRecommendation]
    total: int
    segment: Optional[str]
    model_version: str
    generated_at: str
    metadata: Dict[str, Any]


class SimilarProductItem(BaseModel):
    product_id: str
    score: float
    confidence: float
    cf_score: float
    cb_score: float
    explanation: str
    rank: int


class SimilarProductsResponse(BaseModel):
    success: bool
    source_product_id: str
    similar_products: List[SimilarProductItem]
    total: int
    model_version: str
    generated_at: str


class FreqBoughtItem(BaseModel):
    product_id: str
    score: float
    confidence: float
    explanation: str
    rank: int


class FreqBoughtResponse(BaseModel):
    success: bool
    anchor_product_id: str
    frequently_bought_together: List[FreqBoughtItem]
    total: int
    generated_at: str


class TrainRequest(BaseModel):
    """Request payload for training / retraining recommendation models."""
    set_as_production: bool = Field(default=True, description="Promote trained model to production")
    cf_method: str = Field(default="svd", description="Matrix factorisation method: 'svd' or 'nmf'")
    n_factors: int = Field(default=50, ge=5, le=200, description="Number of latent factors")
    n_neighbors: int = Field(default=20, ge=5, le=100, description="kNN neighbours for user/item CF")
    cf_weight: float = Field(default=0.55, ge=0.0, le=1.0, description="CF weight in hybrid blend")
    description: str = Field(default="", description="Optional model description")


class TrainResponse(BaseModel):
    success: bool
    model_id: str
    version: str
    training_stats: Dict[str, Any]
    message: str


class RegistryEntry(BaseModel):
    model_id: str
    model_name: str
    model_type: str
    version: str
    is_production: bool
    created_at: str
    metrics: Dict[str, float]
    description: str


# -----------------------------------------------------------------------
# Helper: build synthetic / demo training data when real data unavailable
# -----------------------------------------------------------------------

def _load_training_data() -> Dict[str, Optional[pd.DataFrame]]:
    """
    Attempt to load real data from the project data directory.
    Falls back to synthetic demo data so the endpoint always works.
    """
    data_dir = BASE_PATH / "data/processed/olist"
    result: Dict[str, Optional[pd.DataFrame]] = {
        "orders": None, "products": None, "ratings": None, "segments": None
    }

    # --- orders / transactions ---
    for fname in ["merged_dataset.csv", "orders.csv", "order_items.csv"]:
        p = data_dir / fname
        if p.exists():
            try:
                df = pd.read_csv(p, low_memory=False)
                # normalise column names
                col_map = {}
                for col in df.columns:
                    lc = col.lower()
                    if "customer" in lc and "id" in lc and "customer_id" not in col_map:
                        col_map[col] = "customer_id"
                    if "product" in lc and "id" in lc and "product_id" not in col_map:
                        col_map[col] = "product_id"
                    if "order" in lc and "id" in lc and "order_id" not in col_map:
                        col_map[col] = "order_id"
                    if ("qty" in lc or "quantity" in lc) and "quantity" not in col_map:
                        col_map[col] = "quantity"
                df = df.rename(columns=col_map)
                required = {"customer_id", "product_id"}
                if required.issubset(set(df.columns)):
                    if "quantity" not in df.columns:
                        df["quantity"] = 1
                    result["orders"] = df[["customer_id", "product_id", "quantity"] +
                                          (["order_id"] if "order_id" in df.columns else [])].dropna()
                    logger.info(f"Loaded orders from {fname}: {len(result['orders'])} rows")
                    break
            except Exception as e:
                logger.warning(f"Could not load {fname}: {e}")

    # --- products ---
    for fname in ["products.csv", "product_translation.csv"]:
        p = data_dir / fname
        if p.exists():
            try:
                df = pd.read_csv(p, low_memory=False)
                if "product_id" in df.columns:
                    result["products"] = df
                    logger.info(f"Loaded products from {fname}: {len(df)} rows")
                    break
            except Exception as e:
                logger.warning(f"Could not load {fname}: {e}")

    # --- ratings ---
    for fname in ["order_reviews.csv", "reviews.csv"]:
        p = data_dir / fname
        if p.exists():
            try:
                df = pd.read_csv(p, low_memory=False)
                if "review_score" in df.columns:
                    result["ratings"] = df
                    logger.info(f"Loaded ratings from {fname}: {len(df)} rows")
                    break
            except Exception as e:
                logger.warning(f"Could not load {fname}: {e}")

    # --- segments ---
    for fname in ["customer_segments.csv", "segments.csv"]:
        p = data_dir / fname
        if p.exists():
            try:
                df = pd.read_csv(p)
                if "customer_id" in df.columns and "segment" in df.columns:
                    result["segments"] = df
                    break
            except Exception:
                pass

    # ---- Synthetic fallback -----------------------------------------
    if result["orders"] is None:
        logger.info("No real data found – generating synthetic training data")
        rng = np.random.default_rng(42)
        n_customers, n_products, n_orders = 500, 200, 5000
        customers = [f"CUST_{i:04d}" for i in range(n_customers)]
        products = [f"PROD_{i:04d}" for i in range(n_products)]
        orders = [f"ORD_{i:06d}" for i in range(n_orders)]
        result["orders"] = pd.DataFrame({
            "customer_id": rng.choice(customers, n_orders),
            "product_id": rng.choice(products, n_orders),
            "order_id": rng.choice(orders, n_orders),
            "quantity": rng.integers(1, 5, n_orders),
        })
        result["products"] = pd.DataFrame({
            "product_id": products,
            "product_category_name": rng.choice(
                ["electronics", "clothing", "home", "sports", "beauty"], n_products
            ),
            "price": rng.uniform(10, 500, n_products).round(2),
            "average_rating": rng.uniform(3.0, 5.0, n_products).round(1),
        })
        result["ratings"] = pd.DataFrame({
            "customer_id": rng.choice(customers, n_orders // 2),
            "product_id": rng.choice(products, n_orders // 2),
            "review_score": rng.integers(1, 6, n_orders // 2),
        })
        segments_list = ["Champions", "Loyal Customers", "Potential Loyalists",
                         "At Risk", "New Customers"]
        result["segments"] = pd.DataFrame({
            "customer_id": customers,
            "segment": rng.choice(segments_list, n_customers),
        })

    return result


# -----------------------------------------------------------------------
# Background training task
# -----------------------------------------------------------------------

def _train_models_task(request: TrainRequest):
    """Run in background: train models and register them."""
    global _hybrid_model
    try:
        logger.info("Starting recommendation model training …")
        data = _load_training_data()

        cf = CollaborativeFilteringModel(
            str(BASE_PATH),
            n_factors=request.n_factors,
            n_neighbors=request.n_neighbors,
            method=request.cf_method,
        )
        cb = ContentBasedFilteringModel(str(BASE_PATH))
        hybrid = HybridRecommender(
            cf_model=cf,
            cb_model=cb,
            base_path=str(BASE_PATH),
            cf_weight=request.cf_weight,
            cb_weight=1 - request.cf_weight,
        )
        hybrid.fit(
            orders_df=data["orders"],
            products_df=data["products"],
            ratings_df=data["ratings"],
            segments_df=data["segments"],
        )

        # Save model
        model_path = hybrid.save()

        # Register
        registry = _get_registry()
        model_id = registry.register(
            model_name="hybrid_recommender",
            model_type=f"SVD+ContentBased",
            model_path=model_path,
            training_stats=hybrid.get_training_stats(),
            tags=["hybrid", "collaborative", "content-based"],
            description=request.description or "Hybrid CF + CB recommendation model",
            set_as_production=request.set_as_production,
        )

        # Reload global model
        _hybrid_model = hybrid
        logger.info(f"Training complete. Model ID: {model_id}")
    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)


# -----------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------

@router.post("/recommend", response_model=RecommendResponse, summary="Personalised product recommendations")
async def recommend_products(
    request: RecommendRequest,
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """
    Generate personalised product recommendations for a customer.

    Uses the production Hybrid Recommender (CF + Content-Based).
    Returns ranked products with confidence scores and natural-language explanations.
    """
    model = _get_hybrid_model()

    if model is None or not model.is_trained:
        # Auto-train with synthetic data if no model exists
        logger.info("No trained model available – training on-the-fly with demo data")
        data = _load_training_data()
        model = HybridRecommender(base_path=str(BASE_PATH))
        model.fit(
            orders_df=data["orders"],
            products_df=data["products"],
            ratings_df=data["ratings"],
            segments_df=data["segments"],
        )
        global _hybrid_model
        _hybrid_model = model

    try:
        preds = model.recommend(
            customer_id=request.customer_id,
            purchase_history=request.purchase_history,
            n=request.n,
            diversity_factor=request.diversity_factor,
        )
    except Exception as e:
        logger.error(f"Recommendation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")

    # Determine segment
    segment = None
    if model.cf_model:
        segment = model.cf_model.customer_segments.get(request.customer_id)

    recs = [
        ProductRecommendation(
            product_id=p.product_id,
            score=p.score,
            confidence=p.confidence,
            cf_score=p.cf_score,
            cb_score=p.cb_score,
            explanation=p.explanation,
            recommendation_type=p.recommendation_type,
            rank=p.rank,
        )
        for p in preds
    ]

    return RecommendResponse(
        success=True,
        customer_id=request.customer_id,
        recommendations=recs,
        total=len(recs),
        segment=segment,
        model_version=model.model_version,
        generated_at=datetime.utcnow().isoformat(),
        metadata={
            "cf_weight": model.cf_weight,
            "cb_weight": model.cb_weight,
            "diversity_factor": request.diversity_factor,
        },
    )


@router.get("/similar/{product_id}", response_model=SimilarProductsResponse, summary="Similar products")
async def similar_products(
    product_id: str,
    n: int = Query(default=10, ge=1, le=50, description="Number of similar products"),
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """
    Find products similar to a given product.

    Combines content-based (TF-IDF + numeric + categorical) and
    item-based collaborative filtering similarity scores.
    """
    model = _get_hybrid_model()
    if model is None or not model.is_trained:
        raise HTTPException(status_code=503, detail="Model not available. POST /recommend first to auto-train.")

    try:
        preds = model.similar_products(product_id=product_id, n=n)
    except Exception as e:
        logger.error(f"Similar products error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    items = [
        SimilarProductItem(
            product_id=p.product_id,
            score=p.score,
            confidence=p.confidence,
            cf_score=p.cf_score,
            cb_score=p.cb_score,
            explanation=p.explanation,
            rank=p.rank,
        )
        for p in preds
    ]
    return SimilarProductsResponse(
        success=True,
        source_product_id=product_id,
        similar_products=items,
        total=len(items),
        model_version=model.model_version,
        generated_at=datetime.utcnow().isoformat(),
    )


@router.get("/bought-together/{product_id}", response_model=FreqBoughtResponse,
            summary="Frequently bought together")
async def frequently_bought_together(
    product_id: str,
    n: int = Query(default=5, ge=1, le=20, description="Number of co-purchased products"),
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """
    Return products frequently purchased together with the given product.
    Based on market-basket co-purchase analysis over the training order history.
    """
    model = _get_hybrid_model()
    if model is None or not model.is_trained:
        raise HTTPException(status_code=503, detail="Model not available. POST /recommend first to auto-train.")

    try:
        preds = model.frequently_bought_together(product_id=product_id, n=n)
    except Exception as e:
        logger.error(f"FBT error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    items = [
        FreqBoughtItem(
            product_id=p.product_id,
            score=p.score,
            confidence=p.confidence,
            explanation=p.explanation,
            rank=p.rank,
        )
        for p in preds
    ]
    return FreqBoughtResponse(
        success=True,
        anchor_product_id=product_id,
        frequently_bought_together=items,
        total=len(items),
        generated_at=datetime.utcnow().isoformat(),
    )


@router.post("/train", response_model=TrainResponse, summary="Train recommendation models")
async def train_models(
    request: TrainRequest,
    background_tasks: BackgroundTasks,
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """
    Trigger training of the Hybrid Recommendation Engine.

    Trains CollaborativeFilteringModel + ContentBasedFilteringModel,
    assembles the HybridRecommender, saves it, and registers it.
    Training runs in the background; returns immediately.
    """
    background_tasks.add_task(_train_models_task, request)
    return TrainResponse(
        success=True,
        model_id="pending",
        version="pending",
        training_stats={"status": "training started in background"},
        message="Model training started. Check /health for progress.",
    )


@router.get("/health", summary="Recommendation engine health")
async def recommendation_health():
    """Health check for the recommendation engine."""
    registry = _get_registry()
    model = _get_hybrid_model()
    prod_models = registry.list_models(production_only=True)

    return {
        "status": "healthy" if model and model.is_trained else "degraded",
        "model_loaded": model is not None and model.is_trained,
        "model_version": model.model_version if model else None,
        "trained_at": model.trained_at if model else None,
        "registry_summary": registry.summary(),
        "production_models": [
            {"model_id": m.model_id, "model_name": m.model_name, "version": m.version}
            for m in prod_models
        ],
        "load_error": _model_load_error,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/registry", summary="List all registered recommendation models")
async def list_registry(
    production_only: bool = Query(default=False),
    model_name: Optional[str] = Query(default=None),
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Return all models registered in the recommendation registry."""
    registry = _get_registry()
    models = registry.list_models(
        model_name=model_name,
        production_only=production_only,
    )
    return {
        "success": True,
        "models": [
            {
                "model_id": m.model_id,
                "model_name": m.model_name,
                "model_type": m.model_type,
                "version": m.version,
                "is_production": m.is_production,
                "created_at": m.created_at,
                "metrics": m.metrics,
                "description": m.description,
            }
            for m in models
        ],
        "total": len(models),
    }


@router.post("/promote/{model_id}", summary="Promote a model to production")
async def promote_model(
    model_id: str,
    user: Optional[Dict[str, Any]] = Depends(optional_auth),
):
    """Promote a specific registered model to production status."""
    global _hybrid_model
    registry = _get_registry()
    success = registry.promote_to_production(model_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Model {model_id} not found")

    # Reload production model
    meta = registry.get(model_id)
    try:
        _hybrid_model = HybridRecommender.load(meta.model_path)
    except Exception as e:
        logger.error(f"Could not reload model after promotion: {e}")

    return {
        "success": True,
        "model_id": model_id,
        "message": f"Model {model_id} promoted to production",
    }
