"""
Collaborative Filtering Model
Matrix Factorization (SVD/NMF) + User-based and Item-based CF.
Leverages purchase history, ratings, and customer segments.
"""

import numpy as np
import pandas as pd
from pathlib import Path
import logging
import joblib
import json
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, asdict, field
from sklearn.decomposition import TruncatedSVD, NMF
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import csr_matrix

logger = logging.getLogger(__name__)


@dataclass
class CFPrediction:
    """A single collaborative-filtering recommendation."""
    product_id: str
    score: float
    confidence: float
    explanation: str
    method: str  # "user_based" | "item_based" | "matrix_factorization"


class CollaborativeFilteringModel:
    """
    Collaborative Filtering Recommender.

    Supports:
    - User-based CF  : find nearest-neighbour users, recommend their purchases
    - Item-based CF  : find co-purchased items, recommend co-items
    - Matrix Factorization (SVD / NMF) for latent-factor modelling
    - Customer-segment boosting
    - Confidence scores derived from prediction certainty
    - Human-readable explanations for every recommendation
    """

    def __init__(self, base_path: str = None, n_factors: int = 50,
                 n_neighbors: int = 20, method: str = "svd"):
        """
        Initialize CollaborativeFilteringModel.

        Args:
            base_path   : Project root directory
            n_factors   : Latent factors for matrix factorisation
            n_neighbors : k for kNN-based CF
            method      : 'svd' | 'nmf' (matrix factorisation algorithm)
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        self.base_path = Path(base_path)
        self.n_factors = n_factors
        self.n_neighbors = n_neighbors
        self.method = method.lower()

        # Internal state (populated on fit)
        self.user_item_matrix: Optional[pd.DataFrame] = None
        self.item_user_matrix: Optional[pd.DataFrame] = None
        self.user_similarity: Optional[np.ndarray] = None
        self.item_similarity: Optional[np.ndarray] = None
        self.mf_model: Optional[Any] = None          # SVD or NMF
        self.user_factors: Optional[np.ndarray] = None
        self.item_factors: Optional[np.ndarray] = None
        self.scaler = MinMaxScaler()
        self.is_trained: bool = False

        # Index maps
        self.user_idx: Dict[str, int] = {}
        self.item_idx: Dict[str, int] = {}
        self.idx_user: Dict[int, str] = {}
        self.idx_item: Dict[int, str] = {}

        # Customer segment map  {customer_id -> segment_label}
        self.customer_segments: Dict[str, str] = {}

        self.model_version = "1.0.0"
        self.trained_at: Optional[str] = None
        self.training_stats: Dict[str, Any] = {}

        logger.info(f"CollaborativeFilteringModel initialised (method={self.method})")

    # ------------------------------------------------------------------
    # Fit / Train
    # ------------------------------------------------------------------

    def fit(
        self,
        orders_df: pd.DataFrame,
        ratings_df: Optional[pd.DataFrame] = None,
        segments_df: Optional[pd.DataFrame] = None,
        customer_id_col: str = "customer_id",
        product_id_col: str = "product_id",
        quantity_col: str = "quantity",
        rating_col: str = "review_score",
    ) -> "CollaborativeFilteringModel":
        """
        Train the collaborative filtering model.

        Args:
            orders_df      : Purchase history with at minimum customer_id, product_id, quantity
            ratings_df     : Optional explicit ratings (customer_id, product_id, review_score)
            segments_df    : Optional customer-segment mapping (customer_id, segment)
            customer_id_col: Column name for customer identifier
            product_id_col : Column name for product identifier
            quantity_col   : Column name for purchase quantity
            rating_col     : Column name for explicit rating

        Returns:
            self (fitted instance)
        """
        logger.info("Training CollaborativeFilteringModel …")

        # ---- build interaction matrix (implicit + explicit) ----------
        interaction = self._build_interaction_matrix(
            orders_df, ratings_df,
            customer_id_col, product_id_col, quantity_col, rating_col
        )

        self.user_item_matrix = interaction
        self.item_user_matrix = interaction.T

        # Build index maps
        users = list(interaction.index)
        items = list(interaction.columns)
        self.user_idx = {u: i for i, u in enumerate(users)}
        self.item_idx = {p: i for i, p in enumerate(items)}
        self.idx_user = {i: u for u, i in self.user_idx.items()}
        self.idx_item = {i: p for p, i in self.item_idx.items()}

        # ---- user similarity (cosine) --------------------------------
        logger.info("  Computing user similarity …")
        sparse_ui = csr_matrix(interaction.values)
        self.user_similarity = cosine_similarity(sparse_ui)

        # ---- item similarity (cosine) --------------------------------
        logger.info("  Computing item similarity …")
        sparse_iu = csr_matrix(self.item_user_matrix.values)
        self.item_similarity = cosine_similarity(sparse_iu)

        # ---- matrix factorisation ------------------------------------
        logger.info(f"  Fitting {self.method.upper()} decomposition …")
        self._fit_matrix_factorisation(sparse_ui)

        # ---- customer segments ---------------------------------------
        if segments_df is not None:
            self._load_segments(segments_df, customer_id_col)

        self.is_trained = True
        self.trained_at = datetime.utcnow().isoformat()
        self.training_stats = {
            "n_users": len(users),
            "n_items": len(items),
            "n_interactions": int((interaction > 0).sum().sum()),
            "sparsity": 1 - (interaction > 0).sum().sum() / (len(users) * len(items)),
            "method": self.method,
        }
        logger.info(f"Training complete: {self.training_stats}")
        return self

    def _build_interaction_matrix(
        self,
        orders_df: pd.DataFrame,
        ratings_df: Optional[pd.DataFrame],
        customer_id_col: str,
        product_id_col: str,
        quantity_col: str,
        rating_col: str,
    ) -> pd.DataFrame:
        """Build a user×item interaction matrix combining implicit + explicit signals."""
        # Implicit signal: log(1 + quantity purchased)
        implicit = (
            orders_df
            .groupby([customer_id_col, product_id_col])[quantity_col]
            .sum()
            .reset_index()
        )
        implicit["implicit_score"] = np.log1p(implicit[quantity_col])

        pivot = implicit.pivot_table(
            index=customer_id_col,
            columns=product_id_col,
            values="implicit_score",
            aggfunc="sum",
            fill_value=0.0,
        )

        # Explicit signal: merge ratings if available
        if ratings_df is not None and rating_col in ratings_df.columns:
            ratings_pivot = ratings_df.pivot_table(
                index=customer_id_col,
                columns=product_id_col,
                values=rating_col,
                aggfunc="mean",
                fill_value=0.0,
            )
            # Align on same users/items, combine 40% implicit + 60% explicit
            pivot, ratings_pivot = pivot.align(ratings_pivot, fill_value=0.0)
            pivot = 0.4 * pivot + 0.6 * ratings_pivot

        # Scale to [0, 1]
        vals = pivot.values
        if vals.max() > 0:
            pivot = pd.DataFrame(
                self.scaler.fit_transform(vals),
                index=pivot.index,
                columns=pivot.columns,
            )
        return pivot

    def _fit_matrix_factorisation(self, sparse_matrix: csr_matrix):
        """Fit SVD or NMF on the sparse user-item matrix."""
        n_factors = min(self.n_factors, min(sparse_matrix.shape) - 1)
        if self.method == "nmf":
            self.mf_model = NMF(n_components=n_factors, random_state=42, max_iter=300)
        else:
            self.mf_model = TruncatedSVD(n_components=n_factors, random_state=42)

        self.user_factors = self.mf_model.fit_transform(sparse_matrix)
        self.item_factors = self.mf_model.components_.T  # shape: (n_items, n_factors)

    def _load_segments(self, segments_df: pd.DataFrame, customer_id_col: str):
        """Load customer-segment mapping."""
        if "segment" in segments_df.columns:
            self.customer_segments = dict(
                zip(segments_df[customer_id_col], segments_df["segment"])
            )
        logger.info(f"Loaded {len(self.customer_segments)} customer segments")

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def recommend(
        self,
        customer_id: str,
        n: int = 10,
        method: str = "hybrid",
        exclude_purchased: bool = True,
    ) -> List[CFPrediction]:
        """
        Generate top-N collaborative-filtering recommendations.

        Args:
            customer_id       : Target customer
            n                 : Number of recommendations
            method            : 'user_based' | 'item_based' | 'mf' | 'hybrid'
            exclude_purchased : If True, exclude already-purchased products

        Returns:
            List of CFPrediction objects sorted by score descending
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call fit() first.")

        is_known = customer_id in self.user_idx

        if not is_known:
            logger.warning(f"Unknown customer {customer_id} – falling back to popularity")
            return self._popularity_fallback(n)

        scores_map: Dict[str, float] = {}

        if method in ("user_based", "hybrid"):
            ub = self._user_based_scores(customer_id)
            for pid, sc in ub.items():
                scores_map[pid] = scores_map.get(pid, 0.0) + (0.35 * sc)

        if method in ("item_based", "hybrid"):
            ib = self._item_based_scores(customer_id)
            for pid, sc in ib.items():
                scores_map[pid] = scores_map.get(pid, 0.0) + (0.30 * sc)

        if method in ("mf", "hybrid"):
            mf = self._mf_scores(customer_id)
            for pid, sc in mf.items():
                scores_map[pid] = scores_map.get(pid, 0.0) + (0.35 * sc)

        # Remove already purchased
        if exclude_purchased:
            purchased = self._purchased_products(customer_id)
            scores_map = {k: v for k, v in scores_map.items() if k not in purchased}

        # Sort and build predictions
        sorted_items = sorted(scores_map.items(), key=lambda x: x[1], reverse=True)[:n]
        predictions = []
        for rank, (pid, score) in enumerate(sorted_items):
            confidence = self._compute_confidence(score, rank, len(sorted_items))
            explanation = self._build_cf_explanation(customer_id, pid, method)
            predictions.append(CFPrediction(
                product_id=pid,
                score=round(float(score), 4),
                confidence=round(confidence, 4),
                explanation=explanation,
                method=method,
            ))
        return predictions

    def _user_based_scores(self, customer_id: str) -> Dict[str, float]:
        """Score all items using k-NN user neighbours."""
        uid = self.user_idx[customer_id]
        sim_row = self.user_similarity[uid]

        # Get top-k neighbours (excluding self)
        neighbour_idxs = np.argsort(sim_row)[::-1][1: self.n_neighbors + 1]
        scores: Dict[str, float] = {}

        for nidx in neighbour_idxs:
            sim = float(sim_row[nidx])
            if sim <= 0:
                continue
            neighbour_row = self.user_item_matrix.iloc[nidx]
            for pid, val in neighbour_row.items():
                if val > 0:
                    scores[pid] = scores.get(pid, 0.0) + sim * float(val)

        # Normalise
        if scores:
            max_s = max(scores.values())
            if max_s > 0:
                scores = {k: v / max_s for k, v in scores.items()}
        return scores

    def _item_based_scores(self, customer_id: str) -> Dict[str, float]:
        """Score unseen items by similarity to already-purchased items."""
        purchased = self._purchased_products(customer_id)
        if not purchased:
            return {}

        scores: Dict[str, float] = {}
        for pur_pid in purchased:
            if pur_pid not in self.item_idx:
                continue
            iid = self.item_idx[pur_pid]
            sim_row = self.item_similarity[iid]
            purchase_weight = float(
                self.user_item_matrix.loc[customer_id, pur_pid]
                if customer_id in self.user_item_matrix.index
                else 1.0
            )
            for cand_iid, sim in enumerate(sim_row):
                cand_pid = self.idx_item.get(cand_iid)
                if cand_pid and cand_pid not in purchased and sim > 0:
                    scores[cand_pid] = scores.get(cand_pid, 0.0) + sim * purchase_weight

        if scores:
            max_s = max(scores.values())
            if max_s > 0:
                scores = {k: v / max_s for k, v in scores.items()}
        return scores

    def _mf_scores(self, customer_id: str) -> Dict[str, float]:
        """Score all items using matrix-factorisation latent factors."""
        uid = self.user_idx[customer_id]
        user_vec = self.user_factors[uid]            # shape: (n_factors,)
        raw_scores = self.item_factors @ user_vec    # shape: (n_items,)
        # Normalise to [0, 1]
        min_s, max_s = raw_scores.min(), raw_scores.max()
        if max_s > min_s:
            norm = (raw_scores - min_s) / (max_s - min_s)
        else:
            norm = np.zeros_like(raw_scores)
        return {self.idx_item[i]: float(norm[i]) for i in range(len(norm))}

    def _purchased_products(self, customer_id: str) -> set:
        """Return the set of products already purchased by customer_id."""
        if customer_id not in self.user_item_matrix.index:
            return set()
        row = self.user_item_matrix.loc[customer_id]
        return set(row[row > 0].index.tolist())

    def _popularity_fallback(self, n: int) -> List[CFPrediction]:
        """Return most popular products for cold-start / unknown users."""
        if self.user_item_matrix is None:
            return []
        pop_scores = self.user_item_matrix.sum(axis=0).sort_values(ascending=False)
        max_s = pop_scores.iloc[0] if len(pop_scores) else 1.0
        results = []
        for rank, (pid, sc) in enumerate(pop_scores.head(n).items()):
            score = float(sc / max_s) if max_s > 0 else 0.0
            results.append(CFPrediction(
                product_id=pid,
                score=round(score, 4),
                confidence=round(0.5 - rank * 0.02, 4),
                explanation="Popular product recommended for new customers",
                method="popularity_fallback",
            ))
        return results

    def _compute_confidence(self, score: float, rank: int, total: int) -> float:
        """Derive a confidence value from score and rank position."""
        rank_factor = 1.0 - (rank / max(total, 1)) * 0.3
        return min(max(score * rank_factor, 0.0), 1.0)

    def _build_cf_explanation(self, customer_id: str, product_id: str, method: str) -> str:
        """Generate human-readable explanation."""
        segment = self.customer_segments.get(customer_id, "")
        seg_text = f" in the '{segment}' segment" if segment else ""
        explanations = {
            "user_based":  f"Customers{seg_text} with similar purchase patterns bought this product",
            "item_based":  f"Frequently co-purchased with items you already bought",
            "mf":          f"Latent preference patterns{seg_text} suggest you will enjoy this",
            "hybrid":      f"Recommended based on your purchase history, co-purchase patterns, and latent preferences{seg_text}",
        }
        return explanations.get(method, "Recommended based on collaborative filtering")

    # ------------------------------------------------------------------
    # Similar users
    # ------------------------------------------------------------------

    def similar_users(self, customer_id: str, n: int = 10) -> List[Dict[str, Any]]:
        """Return n most similar users."""
        if not self.is_trained or customer_id not in self.user_idx:
            return []
        uid = self.user_idx[customer_id]
        sim_row = self.user_similarity[uid]
        top_idxs = np.argsort(sim_row)[::-1][1: n + 1]
        return [
            {
                "customer_id": self.idx_user[i],
                "similarity_score": round(float(sim_row[i]), 4),
                "segment": self.customer_segments.get(self.idx_user[i], "unknown"),
            }
            for i in top_idxs
        ]

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, path: str = None) -> str:
        """Persist the trained model to disk."""
        if path is None:
            path = self.base_path / "ml-engine/saved_models/recommendation/collaborative_filtering.pkl"
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)
        logger.info(f"CollaborativeFilteringModel saved to {path}")
        return str(path)

    @classmethod
    def load(cls, path: str) -> "CollaborativeFilteringModel":
        """Load a persisted model from disk."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")
        model = joblib.load(path)
        logger.info(f"CollaborativeFilteringModel loaded from {path}")
        return model

    def get_training_stats(self) -> Dict[str, Any]:
        """Return training metadata and statistics."""
        return {
            "is_trained": self.is_trained,
            "trained_at": self.trained_at,
            "model_version": self.model_version,
            "method": self.method,
            "n_factors": self.n_factors,
            "n_neighbors": self.n_neighbors,
            **self.training_stats,
        }
