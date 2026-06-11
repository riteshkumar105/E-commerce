"""
Recommendation Registry
Manages model persistence, versioning, and lifecycle for the recommendation engine.
"""

import json
import logging
import joblib
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict, field

logger = logging.getLogger(__name__)


@dataclass
class RecommendationModelMetadata:
    """Metadata for a saved recommendation model."""
    model_id: str
    model_name: str         # "collaborative_filtering" | "content_based" | "hybrid"
    model_type: str
    version: str
    created_at: str
    model_path: str
    is_production: bool = False
    metrics: Dict[str, float] = field(default_factory=dict)
    training_stats: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    description: str = ""


class RecommendationRegistry:
    """
    Registry for recommendation model versions.

    Features:
    - Register, retrieve, and promote recommendation models
    - Track training stats and evaluation metrics
    - Version management (auto-increment)
    - Production model management
    """

    def __init__(self, base_path: str = None):
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        self.base_path = Path(base_path)
        self.registry_dir = self.base_path / "ml-engine/saved_models/recommendation"
        self.registry_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.registry_dir / "recommendation_registry.json"
        self.models: Dict[str, RecommendationModelMetadata] = {}
        self._load()
        logger.info("RecommendationRegistry initialised")

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self):
        if self.registry_file.exists():
            try:
                with open(self.registry_file) as f:
                    raw = json.load(f)
                self.models = {
                    mid: RecommendationModelMetadata(**meta)
                    for mid, meta in raw.items()
                }
                logger.info(f"Loaded {len(self.models)} models from registry")
            except Exception as e:
                logger.error(f"Error loading registry: {e}")
                self.models = {}

    def _save(self):
        try:
            data = {mid: asdict(m) for mid, m in self.models.items()}
            with open(self.registry_file, "w") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving registry: {e}")

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register(
        self,
        model_name: str,
        model_type: str,
        model_path: str,
        metrics: Optional[Dict[str, float]] = None,
        training_stats: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
        description: str = "",
        set_as_production: bool = False,
    ) -> str:
        """
        Register a recommendation model.

        Args:
            model_name      : e.g. 'collaborative_filtering'
            model_type      : e.g. 'SVD', 'NMF', 'content_based', 'hybrid'
            model_path      : Path to the .pkl file
            metrics         : Evaluation metrics dict
            training_stats  : Stats returned by the model's get_training_stats()
            tags            : Optional labels
            description     : Human-readable description
            set_as_production: Promote immediately to production

        Returns:
            model_id (str)
        """
        version = self._next_version(model_name)
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        model_id = f"{model_name}_{model_type.lower()}_{timestamp}"

        if set_as_production:
            self._demote_current_production(model_name)

        meta = RecommendationModelMetadata(
            model_id=model_id,
            model_name=model_name,
            model_type=model_type,
            version=version,
            created_at=datetime.utcnow().isoformat(),
            model_path=str(model_path),
            is_production=set_as_production,
            metrics=metrics or {},
            training_stats=training_stats or {},
            tags=tags or [],
            description=description,
        )
        self.models[model_id] = meta
        self._save()
        logger.info(f"Registered {model_name} v{version} → {model_id}")
        return model_id

    def _next_version(self, model_name: str) -> str:
        existing = [
            m.version for m in self.models.values()
            if m.model_name == model_name
        ]
        if not existing:
            return "1.0.0"
        tuples = [tuple(map(int, v.split("."))) for v in existing]
        major, minor, patch = max(tuples)
        return f"{major}.{minor}.{patch + 1}"

    def _demote_current_production(self, model_name: str):
        for m in self.models.values():
            if m.model_name == model_name and m.is_production:
                m.is_production = False

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def get(self, model_id: str) -> Optional[RecommendationModelMetadata]:
        return self.models.get(model_id)

    def get_production(self, model_name: str) -> Optional[RecommendationModelMetadata]:
        for m in self.models.values():
            if m.model_name == model_name and m.is_production:
                return m
        return None

    def list_models(
        self,
        model_name: Optional[str] = None,
        model_type: Optional[str] = None,
        production_only: bool = False,
    ) -> List[RecommendationModelMetadata]:
        models = list(self.models.values())
        if model_name:
            models = [m for m in models if m.model_name == model_name]
        if model_type:
            models = [m for m in models if m.model_type == model_type]
        if production_only:
            models = [m for m in models if m.is_production]
        models.sort(key=lambda x: x.created_at, reverse=True)
        return models

    def promote_to_production(self, model_id: str) -> bool:
        meta = self.models.get(model_id)
        if not meta:
            return False
        self._demote_current_production(meta.model_name)
        meta.is_production = True
        self._save()
        logger.info(f"Promoted {model_id} to production")
        return True

    def delete(self, model_id: str, delete_file: bool = False) -> bool:
        meta = self.models.get(model_id)
        if not meta:
            return False
        if delete_file:
            p = Path(meta.model_path)
            if p.exists():
                p.unlink()
        del self.models[model_id]
        self._save()
        logger.info(f"Deleted {model_id}")
        return True

    def summary(self) -> Dict[str, Any]:
        """Return a summary of the registry."""
        return {
            "total_models": len(self.models),
            "production_models": [
                {"model_name": m.model_name, "model_id": m.model_id, "version": m.version}
                for m in self.models.values() if m.is_production
            ],
            "model_names": list({m.model_name for m in self.models.values()}),
        }
