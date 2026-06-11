"""
Hybrid Recommender
Combines Collaborative Filtering + Content-Based Filtering with
dynamic weight blending, customer-segment awareness, and
frequently-bought-together (market-basket) logic.
"""

import numpy as np
import pandas as pd
from pathlib import Path
import logging
import joblib
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, asdict, field
from collections import defaultdict
from itertools import combinations

from .collaborative_filtering import CollaborativeFilteringModel, CFPrediction
from .content_based_filtering import ContentBasedFilteringModel, CBPrediction

logger = logging.getLogger(__name__)


@dataclass
class HybridPrediction:
    """A single hybrid recommendation result."""
    product_id: str
    score: float
    confidence: float
    cf_score: float
    cb_score: float
    explanation: str
    recommendation_type: str   # "personalized" | "similar" | "frequently_bought"
    matched_features: List[str] = field(default_factory=list)
    rank: int = 0


class HybridRecommender:
    """
    Hybrid Recommendation Engine.

    Blending strategy:
    - Personalized recommendations : dynamic CF / CB weighting per customer
    - Similar-product lookups       : content-based + item-based CF ensemble
    - Frequently-bought-together    : market-basket association rules
    - Segment-aware boosting        : per-segment weight adjustment
    - Confidence calibration        : score + rank + history depth
    - Full natural-language explanations
    """

    SEGMENT_CF_WEIGHTS: Dict[str, float] = {
        "Champions":           0.65,
        "Loyal Customers":     0.60,
        "Potential Loyalists": 0.55,
        "At Risk":             0.45,
        "Lost Customers":      0.35,
        "New Customers":       0.30,
        "default":             0.50,
    }

    def __init__(
        self,
        cf_model: Optional[CollaborativeFilteringModel] = None,
        cb_model: Optional[ContentBasedFilteringModel] = None,
        base_path: str = None,
        cf_weight: float = 0.55,
        cb_weight: float = 0.45,
        min_co_purchases: int = 3,
    ):
        """
        Initialize HybridRecommender.

        Args:
            cf_model        : Pre-trained CollaborativeFilteringModel
            cb_model        : Pre-trained ContentBasedFilteringModel
            base_path       : Project root directory
            cf_weight       : Default CF contribution (0–1)
            cb_weight       : Default CB contribution (0–1)
            min_co_purchases: Minimum co-purchase count for basket rules
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        self.base_path = Path(base_path)
        self.cf_model = cf_model
        self.cb_model = cb_model
        self.cf_weight = cf_weight
        self.cb_weight = cb_weight
        self.min_co_purchases = min_co_purchases

        # Market basket: {frozenset(product_ids)} -> count
        self.basket_counts: Dict[frozenset, int] = {}
        # Item-level co-purchase: {product_id -> {product_id -> count}}
        self.co_purchase_map: Dict[str, Dict[str, int]] = defaultdict(dict)

        self.is_trained: bool = False
        self.model_version = "1.0.0"
        self.trained_at: Optional[str] = None
        self.training_stats: Dict[str, Any] = {}

        logger.info("HybridRecommender initialised")

    # ------------------------------------------------------------------
    # Fit
    # ------------------------------------------------------------------

    def fit(
        self,
        orders_df: pd.DataFrame,
        products_df: Optional[pd.DataFrame] = None,
        ratings_df: Optional[pd.DataFrame] = None,
        segments_df: Optional[pd.DataFrame] = None,
        customer_id_col: str = "customer_id",
        product_id_col: str = "product_id",
        order_id_col: str = "order_id",
        quantity_col: str = "quantity",
        rating_col: str = "review_score",
    ) -> "HybridRecommender":
        """
        Train both sub-models and the basket association layer.

        Args:
            orders_df      : Transaction data
            products_df    : Product metadata (for CB model)
            ratings_df     : Explicit ratings
            segments_df    : Customer segment assignments
            …column names  : Column name overrides

        Returns:
            self (fitted)
        """
        logger.info("Fitting HybridRecommender …")

        # ---- Collaborative Filtering --------------------------------
        if self.cf_model is None:
            self.cf_model = CollaborativeFilteringModel(str(self.base_path))
        self.cf_model.fit(
            orders_df, ratings_df, segments_df,
            customer_id_col, product_id_col, quantity_col, rating_col
        )

        # ---- Content-Based Filtering --------------------------------
        if products_df is not None:
            if self.cb_model is None:
                self.cb_model = ContentBasedFilteringModel(str(self.base_path))
            self.cb_model.fit(products_df, product_id_col)

        # ---- Market-Basket Association ------------------------------
        logger.info("  Building co-purchase map …")
        self._build_basket_associations(orders_df, customer_id_col, product_id_col, order_id_col)

        self.is_trained = True
        self.trained_at = datetime.utcnow().isoformat()
        self.training_stats = {
            "cf_stats": self.cf_model.get_training_stats() if self.cf_model else {},
            "cb_stats": self.cb_model.get_training_stats() if self.cb_model else {},
            "n_co_purchase_pairs": sum(len(v) for v in self.co_purchase_map.values()),
        }
        logger.info("HybridRecommender training complete")
        return self

    def _build_basket_associations(
        self,
        orders_df: pd.DataFrame,
        customer_id_col: str,
        product_id_col: str,
        order_id_col: str,
    ):
        """Build item co-purchase counts from order data."""
        # Group by order
        order_col = order_id_col if order_id_col in orders_df.columns else customer_id_col
        order_baskets = (
            orders_df
            .groupby(order_col)[product_id_col]
            .apply(list)
            .to_dict()
        )
        for basket in order_baskets.values():
            unique_items = list(set(basket))
            for a, b in combinations(unique_items, 2):
                self.co_purchase_map[a][b] = self.co_purchase_map[a].get(b, 0) + 1
                self.co_purchase_map[b][a] = self.co_purchase_map[b].get(a, 0) + 1
        logger.info(f"  Co-purchase map built with {len(self.co_purchase_map)} source products")

    # ------------------------------------------------------------------
    # Recommend – personalised
    # ------------------------------------------------------------------

    def recommend(
        self,
        customer_id: str,
        purchase_history: Optional[List[str]] = None,
        n: int = 10,
        diversity_factor: float = 0.1,
    ) -> List[HybridPrediction]:
        """
        Generate personalised hybrid recommendations.

        Args:
            customer_id      : Target customer
            purchase_history : Optional explicit history list (fallback for CB)
            n                : Number of recommendations
            diversity_factor : Penalise very similar results to increase diversity

        Returns:
            Ranked list of HybridPrediction
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call fit() first.")

        # Determine per-customer CF/CB weights based on segment
        segment = self.cf_model.customer_segments.get(customer_id, "default") if self.cf_model else "default"
        cf_w = self.SEGMENT_CF_WEIGHTS.get(segment, self.cf_weight)
        cb_w = 1.0 - cf_w

        # ---- CF scores ----------------------------------------------
        cf_scores: Dict[str, float] = {}
        if self.cf_model and self.cf_model.is_trained:
            cf_preds = self.cf_model.recommend(customer_id, n=n * 3, method="hybrid")
            cf_scores = {p.product_id: p.score for p in cf_preds}

        # ---- CB scores (using purchase history) ---------------------
        cb_scores: Dict[str, float] = {}
        if self.cb_model and self.cb_model.is_trained:
            history = purchase_history or list(
                self.cf_model._purchased_products(customer_id)
                if self.cf_model else []
            )
            cb_preds = self.cb_model.recommend_for_customer(history, n=n * 3)
            cb_scores = {p.product_id: p.score for p in cb_preds}

        # ---- Blend --------------------------------------------------
        all_products = set(cf_scores) | set(cb_scores)
        blended: List[Tuple[str, float, float, float]] = []
        for pid in all_products:
            cf_s = cf_scores.get(pid, 0.0)
            cb_s = cb_scores.get(pid, 0.0)
            combined = cf_w * cf_s + cb_w * cb_s
            blended.append((pid, combined, cf_s, cb_s))

        blended.sort(key=lambda x: x[1], reverse=True)

        # Apply MMR diversity
        if diversity_factor > 0 and self.cb_model and self.cb_model.is_trained:
            blended = self._mmr_rerank(blended, diversity_factor, n * 2)

        results = []
        for rank, (pid, score, cf_s, cb_s) in enumerate(blended[:n]):
            confidence = self._calibrate_confidence(score, cf_s, cb_s, rank, n)
            explanation = self._personalised_explanation(customer_id, pid, cf_s, cb_s, segment)
            results.append(HybridPrediction(
                product_id=pid,
                score=round(score, 4),
                confidence=round(confidence, 4),
                cf_score=round(cf_s, 4),
                cb_score=round(cb_s, 4),
                explanation=explanation,
                recommendation_type="personalized",
                rank=rank + 1,
            ))
        return results

    # ------------------------------------------------------------------
    # Similar products
    # ------------------------------------------------------------------

    def similar_products(self, product_id: str, n: int = 10) -> List[HybridPrediction]:
        """
        Find products similar to a given product (content + item-CF ensemble).

        Args:
            product_id : Source product
            n          : Number of similar products

        Returns:
            Ranked list of HybridPrediction
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call fit() first.")

        cb_scores: Dict[str, float] = {}
        if self.cb_model and self.cb_model.is_trained:
            cb_preds = self.cb_model.recommend_for_product(product_id, n=n * 3)
            cb_scores = {p.product_id: p.score for p in cb_preds}

        # Item-CF: use item-similarity row
        cf_scores: Dict[str, float] = {}
        if self.cf_model and self.cf_model.is_trained and product_id in self.cf_model.item_idx:
            iid = self.cf_model.item_idx[product_id]
            sim_row = self.cf_model.item_similarity[iid]
            for i, sim in enumerate(sim_row):
                pid = self.cf_model.idx_item.get(i)
                if pid and pid != product_id and sim > 0:
                    cf_scores[pid] = float(sim)

        all_products = set(cb_scores) | set(cf_scores)
        blended = []
        for pid in all_products:
            cb_s = cb_scores.get(pid, 0.0)
            cf_s = cf_scores.get(pid, 0.0)
            combined = 0.6 * cb_s + 0.4 * cf_s
            blended.append((pid, combined, cf_s, cb_s))

        blended.sort(key=lambda x: x[1], reverse=True)
        results = []
        for rank, (pid, score, cf_s, cb_s) in enumerate(blended[:n]):
            confidence = self._calibrate_confidence(score, cf_s, cb_s, rank, n)
            explanation = self._similarity_explanation(product_id, pid, cb_s, cf_s)
            results.append(HybridPrediction(
                product_id=pid,
                score=round(score, 4),
                confidence=round(confidence, 4),
                cf_score=round(cf_s, 4),
                cb_score=round(cb_s, 4),
                explanation=explanation,
                recommendation_type="similar",
                rank=rank + 1,
            ))
        return results

    # ------------------------------------------------------------------
    # Frequently bought together
    # ------------------------------------------------------------------

    def frequently_bought_together(
        self, product_id: str, n: int = 5
    ) -> List[HybridPrediction]:
        """
        Products frequently purchased together with product_id.

        Args:
            product_id : Anchor product
            n          : Number of results

        Returns:
            Ranked list of HybridPrediction
        """
        co_map = self.co_purchase_map.get(product_id, {})
        # Filter by minimum support
        filtered = {
            pid: cnt for pid, cnt in co_map.items()
            if cnt >= self.min_co_purchases
        }
        if not filtered:
            # Lower threshold to at-least-1 if no results
            filtered = dict(co_map)

        sorted_items = sorted(filtered.items(), key=lambda x: x[1], reverse=True)[:n]
        total = sum(v for _, v in sorted_items) or 1
        results = []
        for rank, (pid, count) in enumerate(sorted_items):
            score = round(count / total, 4)
            confidence = round(min(count / max(self.min_co_purchases * 2, 1), 1.0), 4)
            results.append(HybridPrediction(
                product_id=pid,
                score=score,
                confidence=confidence,
                cf_score=score,
                cb_score=0.0,
                explanation=(
                    f"Purchased together with {product_id} in {count} orders – "
                    f"customers often buy these as a set"
                ),
                recommendation_type="frequently_bought",
                rank=rank + 1,
            ))
        return results

    # ------------------------------------------------------------------
    # MMR Diversity
    # ------------------------------------------------------------------

    def _mmr_rerank(
        self,
        candidates: List[Tuple],
        diversity_factor: float,
        top_k: int,
    ) -> List[Tuple]:
        """Maximal Marginal Relevance reranking for diversity."""
        if not candidates or self.cb_model is None or not self.cb_model.is_trained:
            return candidates

        selected = []
        remaining = list(candidates)

        while remaining and len(selected) < top_k:
            if not selected:
                selected.append(remaining.pop(0))
                continue

            best_score = -np.inf
            best_idx = 0
            selected_pids = [s[0] for s in selected]

            for i, cand in enumerate(remaining):
                rel = cand[1]  # relevance score
                # Max similarity to already selected
                max_sim = 0.0
                for sel_pid in selected_pids:
                    sim = self.cb_model.product_similarity(sel_pid).get(cand[0], 0.0)
                    max_sim = max(max_sim, sim)
                mmr = (1 - diversity_factor) * rel - diversity_factor * max_sim
                if mmr > best_score:
                    best_score = mmr
                    best_idx = i

            selected.append(remaining.pop(best_idx))

        return selected

    # ------------------------------------------------------------------
    # Confidence calibration
    # ------------------------------------------------------------------

    def _calibrate_confidence(
        self, score: float, cf_s: float, cb_s: float, rank: int, total: int
    ) -> float:
        """Calibrate confidence using score, signal agreement, and rank."""
        # Signal agreement bonus (both CF and CB agree → higher confidence)
        agreement = 1.0 - abs(cf_s - cb_s)
        rank_decay = 1.0 - (rank / max(total, 1)) * 0.2
        raw = (score * 0.6 + agreement * 0.2 + rank_decay * 0.2)
        return min(max(raw, 0.0), 1.0)

    # ------------------------------------------------------------------
    # Explanations
    # ------------------------------------------------------------------

    def _personalised_explanation(
        self, customer_id: str, product_id: str,
        cf_s: float, cb_s: float, segment: str
    ) -> str:
        dominant = "your purchase history" if cf_s >= cb_s else "product attributes similar to items you love"
        seg_text = f" ({segment} customer)" if segment != "default" else ""
        return (
            f"Recommended for you{seg_text} based on {dominant}. "
            f"Collaborative signal: {cf_s:.2f} | Content signal: {cb_s:.2f}."
        )

    def _similarity_explanation(
        self, src_pid: str, tgt_pid: str, cb_s: float, cf_s: float
    ) -> str:
        if cb_s > cf_s:
            return f"Highly similar to {src_pid} in category, price range, and description."
        return f"Customers who bought {src_pid} also frequently purchased this product."

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, path: str = None) -> str:
        if path is None:
            path = self.base_path / "ml-engine/saved_models/recommendation/hybrid_recommender.pkl"
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)
        logger.info(f"HybridRecommender saved to {path}")
        return str(path)

    @classmethod
    def load(cls, path: str) -> "HybridRecommender":
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")
        model = joblib.load(path)
        logger.info(f"HybridRecommender loaded from {path}")
        return model

    def get_training_stats(self) -> Dict[str, Any]:
        return {
            "is_trained": self.is_trained,
            "trained_at": self.trained_at,
            "model_version": self.model_version,
            "cf_weight": self.cf_weight,
            "cb_weight": self.cb_weight,
            **self.training_stats,
        }
