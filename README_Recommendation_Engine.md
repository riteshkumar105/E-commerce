# Phase 8 – Recommendation Engine

A production-grade, hybrid recommendation system for the e-commerce analytics platform.

---

## Architecture

```
ml-engine/
├── app/models/recommendation/
│   ├── __init__.py                    # Package exports
│   ├── collaborative_filtering.py     # CF model (SVD/NMF + kNN)
│   ├── content_based_filtering.py     # CB model (TF-IDF + numeric + categorical)
│   ├── hybrid_recommender.py          # Hybrid engine + market-basket
│   ├── recommendation_registry.py     # Model lifecycle registry
│   └── test_recommendation.py         # Full test suite
└── api/routes/
    └── recommendation_routes.py       # FastAPI router (Phase 8 endpoints)
```

---

## Models

### 1 – Collaborative Filtering (`CollaborativeFilteringModel`)

| Feature | Detail |
|---------|--------|
| Algorithms | User-based kNN · Item-based kNN · Matrix Factorisation (SVD / NMF) |
| Inputs | Purchase history · Explicit ratings · Customer segments |
| Hybrid blend | 35% user-CF + 30% item-CF + 35% matrix factorisation |
| Cold start | Popularity-based fallback for unknown customers |
| Confidence | Derived from normalised score × rank-decay |
| Explanations | Human-readable per-method text, segment-aware |

### 2 – Content-Based Filtering (`ContentBasedFilteringModel`)

| Feature | Detail |
|---------|--------|
| Text features | TF-IDF on name / description / category (bigrams, 5k vocab) |
| Numeric features | Price · Rating · Sales velocity (MinMax normalised) |
| Categorical | Category · Sub-category · Brand (one-hot) |
| Weighted blend | 50% text + 30% numeric + 20% categorical (configurable) |
| Customer profile | Aggregate similarity over purchase history |
| Matched features | Each result reports which feature groups drove the match |

### 3 – Hybrid Recommender (`HybridRecommender`)

| Feature | Detail |
|---------|--------|
| Blending | Dynamic per-segment CF/CB weights |
| Segment weights | Champions → 65% CF, New Customers → 30% CF |
| Diversity | MMR (Maximal Marginal Relevance) reranking |
| Basket analysis | Pairwise co-purchase counting over order history |
| Confidence calibration | Score × signal-agreement × rank-decay |

---

## API Endpoints (`/api/v2/recommendation/`)

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/recommend` | Personalised recommendations for a customer |
| `GET` | `/similar/{product_id}` | Similar products (content + item-CF) |
| `GET` | `/bought-together/{product_id}` | Frequently bought together |
| `POST` | `/train` | Train / retrain models (background task) |
| `GET` | `/health` | Model health & registry summary |
| `GET` | `/registry` | List all registered models |
| `POST` | `/promote/{model_id}` | Promote a model to production |

---

## Request / Response Examples

### POST `/api/v2/recommendation/recommend`

```json
{
  "customer_id": "CUST_0042",
  "n": 10,
  "diversity_factor": 0.15,
  "exclude_purchased": true
}
```

```json
{
  "success": true,
  "customer_id": "CUST_0042",
  "segment": "Champions",
  "model_version": "1.0.0",
  "recommendations": [
    {
      "product_id": "PROD_0123",
      "score": 0.8742,
      "confidence": 0.8314,
      "cf_score": 0.9100,
      "cb_score": 0.8200,
      "explanation": "Recommended for you (Champions customer) based on your purchase history. Collaborative signal: 0.91 | Content signal: 0.82.",
      "recommendation_type": "personalized",
      "rank": 1
    }
  ]
}
```

### GET `/api/v2/recommendation/similar/PROD_0001?n=5`

```json
{
  "success": true,
  "source_product_id": "PROD_0001",
  "similar_products": [
    {
      "product_id": "PROD_0055",
      "score": 0.7823,
      "confidence": 0.7412,
      "explanation": "Highly similar to PROD_0001 in category, price range, and description.",
      "rank": 1
    }
  ]
}
```

### GET `/api/v2/recommendation/bought-together/PROD_0001?n=5`

```json
{
  "success": true,
  "anchor_product_id": "PROD_0001",
  "frequently_bought_together": [
    {
      "product_id": "PROD_0077",
      "score": 0.4200,
      "confidence": 0.8500,
      "explanation": "Purchased together with PROD_0001 in 17 orders – customers often buy these as a set.",
      "rank": 1
    }
  ]
}
```

---

## Confidence Score Methodology

```
confidence = score × (1 - |cf_score - cb_score|) × (1 - rank_position × 0.2)
```

- **score** – blended relevance signal (0–1)  
- **signal agreement** – penalises results where CF and CB disagree  
- **rank decay** – items ranked lower receive a small confidence penalty

---

## Model Persistence

All models are saved to `ml-engine/saved_models/recommendation/`:

| File | Contents |
|------|----------|
| `hybrid_recommender.pkl` | Full HybridRecommender (includes sub-models) |
| `collaborative_filtering.pkl` | CF model only |
| `content_based_filtering.pkl` | CB model only |
| `recommendation_registry.json` | Version registry |

---

## Running Tests

```bash
cd ecommerce-analytics-platform
pytest ml-engine/app/models/recommendation/test_recommendation.py -v
```

---

## Training via API

```bash
curl -X POST http://localhost:8000/api/v2/recommendation/train \
  -H "Content-Type: application/json" \
  -d '{"set_as_production": true, "cf_method": "svd", "n_factors": 50}'
```

The endpoint queues training as a background task and responds immediately.
Check `/api/v2/recommendation/health` for completion status.
