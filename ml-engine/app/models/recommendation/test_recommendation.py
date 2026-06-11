"""
Recommendation Engine – Test Suite
Unit tests for Collaborative Filtering, Content-Based Filtering,
Hybrid Recommender, and Registry.
"""

import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from ml_engine.app.models.recommendation import (
    CollaborativeFilteringModel,
    ContentBasedFilteringModel,
    HybridRecommender,
    RecommendationRegistry,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def rng():
    return np.random.default_rng(42)


@pytest.fixture(scope="module")
def synthetic_data(rng):
    n_customers, n_products, n_orders = 100, 50, 1000
    customers = [f"CUST_{i:03d}" for i in range(n_customers)]
    products = [f"PROD_{i:03d}" for i in range(n_products)]
    orders_df = pd.DataFrame({
        "customer_id": rng.choice(customers, n_orders),
        "product_id": rng.choice(products, n_orders),
        "order_id": [f"ORD_{i:06d}" for i in rng.integers(0, n_orders // 2, n_orders)],
        "quantity": rng.integers(1, 4, n_orders),
    })
    products_df = pd.DataFrame({
        "product_id": products,
        "product_category_name": rng.choice(["electronics", "clothing", "home"], n_products),
        "price": rng.uniform(10, 300, n_products).round(2),
        "average_rating": rng.uniform(3.0, 5.0, n_products).round(1),
    })
    ratings_df = pd.DataFrame({
        "customer_id": rng.choice(customers, 300),
        "product_id": rng.choice(products, 300),
        "review_score": rng.integers(1, 6, 300),
    })
    segments_df = pd.DataFrame({
        "customer_id": customers,
        "segment": rng.choice(["Champions", "Loyal Customers", "New Customers"], n_customers),
    })
    return {
        "orders": orders_df,
        "products": products_df,
        "ratings": ratings_df,
        "segments": segments_df,
        "customers": customers,
        "products_list": products,
    }


# ---------------------------------------------------------------------------
# CollaborativeFilteringModel
# ---------------------------------------------------------------------------

class TestCollaborativeFilteringModel:

    def test_fit_returns_self(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        result = model.fit(
            synthetic_data["orders"],
            synthetic_data["ratings"],
            synthetic_data["segments"],
        )
        assert result is model
        assert model.is_trained

    def test_recommend_known_customer(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"], synthetic_data["ratings"])
        customer_id = synthetic_data["customers"][0]
        recs = model.recommend(customer_id, n=5, method="hybrid")
        assert len(recs) <= 5
        for r in recs:
            assert 0.0 <= r.score <= 1.0
            assert 0.0 <= r.confidence <= 1.0
            assert r.product_id
            assert r.explanation

    def test_recommend_unknown_customer_fallback(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        recs = model.recommend("UNKNOWN_CUST", n=5, method="hybrid")
        assert isinstance(recs, list)  # fallback returns list (may be empty or popularity)

    def test_recommend_methods(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        cid = synthetic_data["customers"][0]
        for method in ("user_based", "item_based", "mf", "hybrid"):
            recs = model.recommend(cid, n=5, method=method)
            assert isinstance(recs, list)

    def test_scores_sorted_descending(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        cid = synthetic_data["customers"][0]
        recs = model.recommend(cid, n=10, method="hybrid")
        if len(recs) > 1:
            scores = [r.score for r in recs]
            assert scores == sorted(scores, reverse=True)

    def test_exclude_purchased(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        cid = synthetic_data["customers"][0]
        purchased = model._purchased_products(cid)
        recs = model.recommend(cid, n=10, exclude_purchased=True)
        rec_pids = {r.product_id for r in recs}
        assert not (purchased & rec_pids), "Purchased products should be excluded"

    def test_similar_users(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        cid = synthetic_data["customers"][0]
        similar = model.similar_users(cid, n=3)
        assert isinstance(similar, list)
        for u in similar:
            assert "customer_id" in u
            assert "similarity_score" in u

    def test_get_training_stats(self, synthetic_data):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        stats = model.get_training_stats()
        assert stats["is_trained"] is True
        assert "n_users" in stats
        assert "n_items" in stats
        assert "sparsity" in stats

    def test_save_and_load(self, synthetic_data, tmp_path):
        model = CollaborativeFilteringModel(n_factors=10, n_neighbors=5)
        model.fit(synthetic_data["orders"])
        path = str(tmp_path / "cf_model.pkl")
        model.save(path)
        loaded = CollaborativeFilteringModel.load(path)
        assert loaded.is_trained
        cid = synthetic_data["customers"][0]
        recs = loaded.recommend(cid, n=3)
        assert isinstance(recs, list)


# ---------------------------------------------------------------------------
# ContentBasedFilteringModel
# ---------------------------------------------------------------------------

class TestContentBasedFilteringModel:

    def test_fit_returns_self(self, synthetic_data):
        model = ContentBasedFilteringModel()
        result = model.fit(synthetic_data["products"])
        assert result is model
        assert model.is_trained

    def test_recommend_for_product(self, synthetic_data):
        model = ContentBasedFilteringModel()
        model.fit(synthetic_data["products"])
        pid = synthetic_data["products_list"][0]
        recs = model.recommend_for_product(pid, n=5)
        assert len(recs) <= 5
        for r in recs:
            assert r.product_id != pid
            assert 0.0 <= r.score <= 1.0
            assert 0.0 <= r.confidence <= 1.0
            assert r.explanation

    def test_recommend_for_customer(self, synthetic_data):
        model = ContentBasedFilteringModel()
        model.fit(synthetic_data["products"])
        history = synthetic_data["products_list"][:3]
        recs = model.recommend_for_customer(history, n=5)
        assert isinstance(recs, list)

    def test_unknown_product_returns_empty(self, synthetic_data):
        model = ContentBasedFilteringModel()
        model.fit(synthetic_data["products"])
        recs = model.recommend_for_product("UNKNOWN_PRODUCT", n=5)
        assert recs == []

    def test_product_similarity_dict(self, synthetic_data):
        model = ContentBasedFilteringModel()
        model.fit(synthetic_data["products"])
        pid = synthetic_data["products_list"][0]
        sim = model.product_similarity(pid)
        assert isinstance(sim, dict)
        assert pid not in sim

    def test_save_and_load(self, synthetic_data, tmp_path):
        model = ContentBasedFilteringModel()
        model.fit(synthetic_data["products"])
        path = str(tmp_path / "cb_model.pkl")
        model.save(path)
        loaded = ContentBasedFilteringModel.load(path)
        assert loaded.is_trained


# ---------------------------------------------------------------------------
# HybridRecommender
# ---------------------------------------------------------------------------

class TestHybridRecommender:

    def _trained_model(self, synthetic_data):
        hybrid = HybridRecommender(cf_weight=0.55)
        hybrid.fit(
            orders_df=synthetic_data["orders"],
            products_df=synthetic_data["products"],
            ratings_df=synthetic_data["ratings"],
            segments_df=synthetic_data["segments"],
        )
        return hybrid

    def test_fit(self, synthetic_data):
        hybrid = self._trained_model(synthetic_data)
        assert hybrid.is_trained

    def test_recommend_returns_list(self, synthetic_data):
        hybrid = self._trained_model(synthetic_data)
        cid = synthetic_data["customers"][0]
        recs = hybrid.recommend(cid, n=5)
        assert isinstance(recs, list)
        assert len(recs) <= 5

    def test_recommendation_fields(self, synthetic_data):
        hybrid = self._trained_model(synthetic_data)
        cid = synthetic_data["customers"][0]
        recs = hybrid.recommend(cid, n=3)
        for r in recs:
            assert r.product_id
            assert 0.0 <= r.score <= 1.0
            assert 0.0 <= r.confidence <= 1.0
            assert 0.0 <= r.cf_score <= 1.0
            assert 0.0 <= r.cb_score <= 1.0
            assert r.explanation
            assert r.rank >= 1

    def test_similar_products(self, synthetic_data):
        hybrid = self._trained_model(synthetic_data)
        pid = synthetic_data["products_list"][0]
        similar = hybrid.similar_products(pid, n=5)
        assert isinstance(similar, list)
        pids = [s.product_id for s in similar]
        assert pid not in pids, "Source product should not appear in similar list"

    def test_frequently_bought_together(self, synthetic_data):
        hybrid = self._trained_model(synthetic_data)
        pid = synthetic_data["products_list"][0]
        fbt = hybrid.frequently_bought_together(pid, n=5)
        assert isinstance(fbt, list)
        for item in fbt:
            assert item.product_id
            assert 0.0 <= item.score <= 1.0

    def test_save_and_load(self, synthetic_data, tmp_path):
        hybrid = self._trained_model(synthetic_data)
        path = str(tmp_path / "hybrid.pkl")
        hybrid.save(path)
        loaded = HybridRecommender.load(path)
        assert loaded.is_trained

    def test_untrained_raises(self, synthetic_data):
        hybrid = HybridRecommender()
        with pytest.raises(RuntimeError):
            hybrid.recommend("CUST_001", n=5)


# ---------------------------------------------------------------------------
# RecommendationRegistry
# ---------------------------------------------------------------------------

class TestRecommendationRegistry:

    def test_register_and_retrieve(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        model_id = registry.register(
            model_name="hybrid_recommender",
            model_type="SVD+CB",
            model_path=str(tmp_path / "model.pkl"),
            metrics={"precision@10": 0.32, "recall@10": 0.28},
            set_as_production=True,
        )
        assert model_id
        meta = registry.get(model_id)
        assert meta is not None
        assert meta.is_production

    def test_production_retrieval(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        registry.register("cf", "SVD", str(tmp_path / "cf.pkl"), set_as_production=True)
        prod = registry.get_production("cf")
        assert prod is not None

    def test_versioning(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        id1 = registry.register("hybrid_recommender", "SVD", str(tmp_path / "m1.pkl"))
        id2 = registry.register("hybrid_recommender", "SVD", str(tmp_path / "m2.pkl"))
        m1 = registry.get(id1)
        m2 = registry.get(id2)
        assert m1.version != m2.version

    def test_list_models(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        registry.register("cf", "SVD", str(tmp_path / "a.pkl"))
        registry.register("cb", "TF-IDF", str(tmp_path / "b.pkl"))
        all_models = registry.list_models()
        assert len(all_models) >= 2

    def test_delete(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        mid = registry.register("cf", "NMF", str(tmp_path / "del.pkl"))
        assert registry.delete(mid)
        assert registry.get(mid) is None

    def test_summary(self, tmp_path):
        registry = RecommendationRegistry(str(tmp_path))
        summary = registry.summary()
        assert "total_models" in summary
        assert "production_models" in summary
