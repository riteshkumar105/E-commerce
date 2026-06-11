"""
Model Registry
Centralized registry for managing model versions, metadata, and lifecycle.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import joblib
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict
import hashlib
import sys

logger = logging.getLogger(__name__)


@dataclass
class ModelMetadata:
    """Metadata for a registered model."""
    model_id: str
    model_name: str
    model_type: str
    version: str
    created_at: str
    created_by: str
    metrics: Dict[str, float]
    hyperparameters: Dict[str, Any]
    data_version: str
    model_path: str
    is_production: bool = False
    tags: List[str] = None
    description: str = ""
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class ModelRegistry:
    """
    Centralized registry for managing model versions and metadata.
    
    Features:
    - Model versioning
    - Metadata tracking
    - Production model management
    - Model comparison
    - Model lineage tracking
    """
    
    def __init__(self, base_path: str = None):
        """
        Initialize ModelRegistry.
        
        Args:
            base_path: Base directory path for the project
        """
        if base_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
        
        self.base_path = Path(base_path)
        self.registry_path = self.base_path / 'ml-engine/saved_models/registry'
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self.registry_file = self.registry_path / 'model_registry.json'
        self.models: Dict[str, ModelMetadata] = {}
        
        # Load existing registry
        self._load_registry()
        
        logger.info("ModelRegistry initialized")
    
    def _load_registry(self):
        """Load model registry from disk."""
        if self.registry_file.exists():
            try:
                with open(self.registry_file, 'r') as f:
                    data = json.load(f)
                
                for model_id, metadata in data.items():
                    self.models[model_id] = ModelMetadata(**metadata)
                
                logger.info(f"Loaded {len(self.models)} models from registry")
            except Exception as e:
                logger.error(f"Error loading registry: {e}")
                self.models = {}
    
    def _save_registry(self):
        """Save model registry to disk."""
        try:
            data = {model_id: asdict(metadata) for model_id, metadata in self.models.items()}
            
            with open(self.registry_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            logger.info("Registry saved successfully")
        except Exception as e:
            logger.error(f"Error saving registry: {e}")
    
    def register_model(
        self,
        model_name: str,
        model_type: str,
        model_path: str,
        metrics: Dict[str, float],
        hyperparameters: Dict[str, Any],
        data_version: str,
        created_by: str = "system",
        tags: List[str] = None,
        description: str = "",
        set_as_production: bool = False
    ) -> str:
        """
        Register a new model in the registry.
        
        Args:
            model_name: Name of the model
            model_type: Type of model (e.g., 'prophet', 'xgboost', 'lstm')
            model_path: Path to the saved model file
            metrics: Dictionary of evaluation metrics
            hyperparameters: Dictionary of hyperparameters
            data_version: Version of data used for training
            created_by: User or system that created the model
            tags: List of tags for the model
            description: Description of the model
            set_as_production: Whether to set as production model
            
        Returns:
            Model ID
        """
        logger.info(f"Registering model: {model_name}")
        
        # Generate model ID
        model_id = self._generate_model_id(model_name, model_type)
        
        # Get next version
        version = self._get_next_version(model_name)
        
        # Create metadata
        metadata = ModelMetadata(
            model_id=model_id,
            model_name=model_name,
            model_type=model_type,
            version=version,
            created_at=datetime.utcnow().isoformat(),
            created_by=created_by,
            metrics=metrics,
            hyperparameters=hyperparameters,
            data_version=data_version,
            model_path=model_path,
            is_production=set_as_production,
            tags=tags or [],
            description=description
        )
        
        # If setting as production, unset previous production models
        if set_as_production:
            self._unset_previous_production(model_name)
        
        # Register model
        self.models[model_id] = metadata
        
        # Save registry
        self._save_registry()
        
        logger.info(f"Model registered with ID: {model_id}")
        return model_id
    
    def _generate_model_id(self, model_name: str, model_type: str) -> str:
        """Generate unique model ID."""
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        hash_input = f"{model_name}_{model_type}_{timestamp}"
        model_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]
        return f"{model_name}_{model_type}_{model_hash}"
    
    def _get_next_version(self, model_name: str) -> str:
        """Get next version number for a model."""
        existing_versions = [
            metadata.version for metadata in self.models.values()
            if metadata.model_name == model_name
        ]
        
        if not existing_versions:
            return "1.0.0"
        
        # Parse versions and get max
        version_numbers = [tuple(map(int, v.split('.'))) for v in existing_versions]
        max_version = max(version_numbers)
        
        # Increment patch version
        new_version = list(max_version)
        new_version[2] += 1
        
        return ".".join(map(str, new_version))
    
    def _unset_previous_production(self, model_name: str):
        """Unset previous production models of the same name."""
        for metadata in self.models.values():
            if metadata.model_name == model_name and metadata.is_production:
                metadata.is_production = False
    
    def get_model(self, model_id: str) -> Optional[ModelMetadata]:
        """
        Get model metadata by ID.
        
        Args:
            model_id: Model ID
            
        Returns:
            ModelMetadata or None if not found
        """
        return self.models.get(model_id)
    
    def get_production_model(self, model_name: str) -> Optional[ModelMetadata]:
        """
        Get production model by name.
        
        Args:
            model_name: Model name
            
        Returns:
            ModelMetadata or None if not found
        """
        for metadata in self.models.values():
            if metadata.model_name == model_name and metadata.is_production:
                return metadata
        return None
    
    def list_models(
        self,
        model_name: Optional[str] = None,
        model_type: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> List[ModelMetadata]:
        """
        List models with optional filters.
        
        Args:
            model_name: Filter by model name
            model_type: Filter by model type
            tags: Filter by tags
            
        Returns:
            List of ModelMetadata
        """
        models = list(self.models.values())
        
        if model_name:
            models = [m for m in models if m.model_name == model_name]
        
        if model_type:
            models = [m for m in models if m.model_type == model_type]
        
        if tags:
            models = [m for m in models if any(tag in m.tags for tag in tags)]
        
        # Sort by creation date (newest first)
        models.sort(key=lambda x: x.created_at, reverse=True)
        
        return models
    
    def compare_models(self, model_ids: List[str]) -> pd.DataFrame:
        """
        Compare multiple models.
        
        Args:
            model_ids: List of model IDs to compare
            
        Returns:
            DataFrame with comparison
        """
        comparison_data = []
        
        for model_id in model_ids:
            metadata = self.models.get(model_id)
            if metadata:
                comparison_data.append({
                    'model_id': metadata.model_id,
                    'model_name': metadata.model_name,
                    'model_type': metadata.model_type,
                    'version': metadata.version,
                    'created_at': metadata.created_at,
                    'is_production': metadata.is_production,
                    **metadata.metrics
                })
        
        return pd.DataFrame(comparison_data)
    
    def set_production_model(self, model_id: str) -> bool:
        """
        Set a model as production model.
        
        Args:
            model_id: Model ID
            
        Returns:
            True if successful, False otherwise
        """
        metadata = self.models.get(model_id)
        if not metadata:
            logger.error(f"Model {model_id} not found")
            return False
        
        # Unset previous production models
        self._unset_previous_production(metadata.model_name)
        
        # Set as production
        metadata.is_production = True
        
        # Save registry
        self._save_registry()
        
        logger.info(f"Model {model_id} set as production")
        return True
    
    def delete_model(self, model_id: str, delete_file: bool = False) -> bool:
        """
        Delete a model from registry.
        
        Args:
            model_id: Model ID
            delete_file: Whether to delete the model file
            
        Returns:
            True if successful, False otherwise
        """
        metadata = self.models.get(model_id)
        if not metadata:
            logger.error(f"Model {model_id} not found")
            return False
        
        # Delete model file if requested
        if delete_file:
            try:
                model_file = Path(metadata.model_path)
                if model_file.exists():
                    model_file.unlink()
                    logger.info(f"Deleted model file: {metadata.model_path}")
            except Exception as e:
                logger.error(f"Error deleting model file: {e}")
        
        # Remove from registry
        del self.models[model_id]
        
        # Save registry
        self._save_registry()
        
        logger.info(f"Model {model_id} deleted from registry")
        return True
    
    def get_model_lineage(self, model_id: str) -> Dict[str, Any]:
        """
        Get model lineage information.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dictionary with lineage information
        """
        metadata = self.models.get(model_id)
        if not metadata:
            return {}
        
        lineage = {
            'model_id': metadata.model_id,
            'model_name': metadata.model_name,
            'version': metadata.version,
            'created_at': metadata.created_at,
            'data_version': metadata.data_version,
            'hyperparameters': metadata.hyperparameters,
            'related_models': []
        }
        
        # Find related models (same name, different versions)
        for other_metadata in self.models.values():
            if (other_metadata.model_name == metadata.model_name and 
                other_metadata.model_id != metadata.model_id):
                lineage['related_models'].append({
                    'model_id': other_metadata.model_id,
                    'version': other_metadata.version,
                    'created_at': other_metadata.created_at
                })
        
        return lineage
    
    def export_registry(self, export_path: str = None) -> str:
        """
        Export registry to JSON file.
        
        Args:
            export_path: Path to export to
            
        Returns:
            Path to exported file
        """
        if export_path is None:
            export_path = self.registry_path / f'registry_export_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}.json'
        
        export_path = Path(export_path)
        
        data = {model_id: asdict(metadata) for model_id, metadata in self.models.items()}
        
        with open(export_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        logger.info(f"Registry exported to {export_path}")
        return str(export_path)
    
    def import_registry(self, import_path: str, merge: bool = False):
        """
        Import registry from JSON file.
        
        Args:
            import_path: Path to import from
            merge: Whether to merge with existing registry
        """
        import_path = Path(import_path)
        
        if not import_path.exists():
            logger.error(f"Import file not found: {import_path}")
            return
        
        with open(import_path, 'r') as f:
            data = json.load(f)
        
        if not merge:
            self.models = {}
        
        for model_id, metadata in data.items():
            self.models[model_id] = ModelMetadata(**metadata)
        
        self._save_registry()
        logger.info(f"Registry imported from {import_path}")


if __name__ == '__main__':
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Example usage
    base_path = Path(__file__).parent.parent.parent.parent
    registry = ModelRegistry(str(base_path))
    
    # Register a model
    model_id = registry.register_model(
        model_name="demand_forecast",
        model_type="xgboost",
        model_path="ml-engine/saved_models/xgboost_model.pkl",
        metrics={"mae": 10.5, "rmse": 15.2, "mape": 8.3, "r2": 0.85},
        hyperparameters={"n_estimators": 100, "max_depth": 6},
        data_version="v1.0",
        tags=["forecasting", "demand"],
        description="XGBoost demand forecasting model",
        set_as_production=True
    )
    
    print(f"Registered model: {model_id}")
    
    # List models
    models = registry.list_models()
    print(f"\nTotal models: {len(models)}")
    for model in models:
        print(f"  - {model.model_name} v{model.version} ({model.model_type})")
    
    # Get production model
    prod_model = registry.get_production_model("demand_forecast")
    if prod_model:
        print(f"\nProduction model: {prod_model.model_id}")
